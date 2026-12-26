// Spec 035 — panic-site ratchet (production code only; tests exempt via cfg_attr).
#![cfg_attr(
    not(test),
    deny(clippy::unwrap_used, clippy::expect_used, clippy::panic)
)]

// Tauri command surface exposed to the WebView.
// Per spec 002 contracts/tauri-commands.md.

use std::sync::Arc;
use std::time::{Duration, Instant};

use chrono::Utc;
use parking_lot::RwLock;
use tauri::{AppHandle, Emitter, Manager};

use super::client::{ClientError, OllamaClient, PullEvent};
use super::consent::{self, ConsentRecord};
use super::disk_space;
use super::log_safe::Redacted;
use super::manager::OllamaSidecar;
use super::status::{AppStatus, ConsentChoice, ModelStatus, SidecarStatus, UserVisibleStatus};
use crate::updater::state::{SharedUpdater, Updater};
use crate::zones::ZoneId;

/// Default model the PoC bundles. Spec 002 contracts/ollama-api-usage.md +
/// spec.allium `ModelArtifact::TagIsDefault` invariant.
pub(crate) const DEFAULT_MODEL: &str = crate::settings::tier_map::ModelTier::Smart.model_id();

/// GAP-8: extract the PullOnlyAfterConsent gate into a named, testable
/// function. The runtime path in `after_sidecar_ready` calls this rather
/// than inlining the condition — keeps the invariant easy to audit and
/// catches consent-gate regressions at unit-test time.
pub fn should_trigger_pull(model_present: bool, consent: ConsentChoice) -> bool {
    !model_present && consent == ConsentChoice::Fortsatt
}

/// Spec 027 /tla GAP-2 — the bundled (Smart) pull must NOT run concurrently
/// with a user-initiated tier download (one Ollama pull path; avoid
/// contention). In practice the readiness gating already prevents the overlap
/// (a tier download only starts once the app is Klar with the bundled model
/// present), but this is the belt-and-braces guard for a sidecar crash+restart
/// that lands `after_sidecar_ready` mid-download.
pub fn should_trigger_bundled_pull(
    model_present: bool,
    consent: ConsentChoice,
    tier_download_active: bool,
) -> bool {
    should_trigger_pull(model_present, consent) && !tier_download_active
}

/// Disk-space pre-check threshold — F2/F3, T047, spec.allium
/// `minimum_disk_free_gb`, raised from 4 to 7 with the ~6.1 GB
/// Gemma 4 default (spec 053). Pull is refused if `statvfs` reports fewer
/// available GiB at the app data root.
const MIN_FREE_GB_FOR_PULL: u64 = 7;

/// Returns true if the app data root has at least `MIN_FREE_GB_FOR_PULL`
/// GiB free. statvfs failures fail-open (returns true) — see disk_space.rs.
pub fn has_sufficient_disk_for_pull(app: &AppHandle) -> bool {
    let path = match app.path().app_data_dir() {
        Ok(p) => p,
        Err(_) => return true, // Path resolution failed → fail open.
    };
    let free_gb = disk_space::available_gb(&path);
    free_gb >= MIN_FREE_GB_FOR_PULL
}

/// Post-sidecar-ready bootstrap sequence — GAP-4 helper called by both the
/// initial setup task AND the retry listener after a successful re-spawn.
/// 1. Clear any stale `error_override` (GAP-1).
/// 2. List models and flip `ModelStatus` accordingly.
/// 3. If the model is missing and consent was previously granted, do the
///    disk-space pre-check (T047/F2/F3) and kick the pull task.
pub async fn after_sidecar_ready(app: AppHandle, state: AppState) {
    // GAP-1: sidecar is reachable; whatever stale error we showed before
    // (e.g. FelOvantat from a crash, FelKundeInteStarta from a failed
    // initial spawn) is no longer the truth. Reset.
    *state.error_override.write() = None;

    match list_tags_with_retry(&state).await {
        Ok(tags) => {
            let present = tags.iter().any(|t| t == DEFAULT_MODEL);
            *state.model_status.write() = if present {
                ModelStatus::Ready
            } else {
                ModelStatus::NotPresent
            };
            crate::settings::commands::fall_back_to_installed_tier(&app, &tags);
            let _ = app.emit("juradrop://status", state.snapshot());

            let tier_active = app
                .try_state::<Arc<crate::settings::tier_download::TierDownloadHandle>>()
                .map(|h| h.is_downloading())
                .unwrap_or(false);
            if should_trigger_bundled_pull(present, state.consent.read().choice, tier_active) {
                if !has_sufficient_disk_for_pull(&app) {
                    *state.error_override.write() = Some(UserVisibleStatus::FelDiskFull);
                    let _ = app.emit("juradrop://status", state.snapshot());
                } else if matches!(
                    claim_pull_slot(&mut state.model_status.write()),
                    PullClaim::Claimed { .. }
                ) {
                    // Same atomic claim as give_consent: a concurrent
                    // Fortsätt can't start a second pull (security 3a).
                    *state.progress.write() = Some(0);
                    let _ = app.emit("juradrop://status", state.snapshot());
                    spawn_pull_task(app, state);
                }
            }
        }
        Err(e) => {
            // Spec 050 FR-008 — never sit on "Startar…" silently; the
            // FelOvantat screen carries the existing retry affordance.
            eprintln!("[juradrop] /api/tags failed after {TAGS_ATTEMPTS} attempts: {e}");
            // TLA+ FirstRun GAP-2 — the model's presence is unconfirmed, so
            // don't keep claiming Ready (that left a dead Avbryt on the error
            // panel). Fortsätt re-verifies via a pull, which is near-instant
            // when the model is in fact present.
            *state.model_status.write() = ModelStatus::NotPresent;
            *state.error_override.write() = Some(UserVisibleStatus::FelOvantat);
            let _ = app.emit("juradrop://status", state.snapshot());
        }
    }
}

/// Spec 050 FR-008 — attempts for the boot-time `/api/tags` probe.
const TAGS_ATTEMPTS: u32 = 3;

/// Backoff before retry `attempt` (1-based): 1 s, then 2 s.
pub fn tags_retry_backoff(attempt: u32) -> Duration {
    Duration::from_secs(u64::from(attempt))
}

async fn list_tags_with_retry(state: &AppState) -> Result<Vec<String>, ClientError> {
    let mut attempt = 1;
    loop {
        match state.client.list_tags().await {
            Ok(tags) => return Ok(tags),
            Err(e) if attempt >= TAGS_ATTEMPTS => return Err(e),
            Err(e) => {
                eprintln!("[juradrop] /api/tags attempt {attempt} failed: {e}; retrying");
                tokio::time::sleep(tags_retry_backoff(attempt)).await;
                attempt += 1;
            }
        }
    }
}

#[derive(Clone)]
pub struct AppState {
    pub sidecar: Arc<OllamaSidecar>,
    pub client: Arc<OllamaClient>,
    pub model_status: Arc<RwLock<ModelStatus>>,
    pub progress: Arc<RwLock<Option<u8>>>,
    pub consent: Arc<RwLock<ConsentRecord>>,
    // T046: explicit error override. When Some, snapshot()'s derive result
    // is replaced with this — used for sidecar errors (PortBusy,
    // BundledBinaryMissing, …) whose distinction is otherwise lost in the
    // (sidecar, model, consent) tuple.
    pub error_override: Arc<RwLock<Option<UserVisibleStatus>>>,
    /// Spec 004 — six drop zones, one per ZoneId. Each owns its own
    /// single-flight job slot, visible state machine, and event channel
    /// (`juradrop://zone/<slug>`). Constructed at AppState::new and
    /// never mutated afterwards.
    pub zones: std::collections::HashMap<ZoneId, Arc<crate::zones::sammanfatta::DropZone>>,
    /// Spec 007 — shared updater state machine. Wrapped in
    /// `Arc<RwLock<Updater>>` so commands + the 4-hour tick task both
    /// mutate it under the same lock. See `crate::updater::state`.
    pub updater: SharedUpdater,
    /// Spec 008 — cancellation token for the in-flight model pull.
    /// Tripped by `cancel_model_pull` (FR-013). Reset to a fresh
    /// token at the start of every `spawn_pull_task` invocation so
    /// each pull has its own cancellation surface.
    pub pull_cancel: Arc<RwLock<tokio_util::sync::CancellationToken>>,
}

impl AppState {
    pub fn new() -> Self {
        use crate::zones::sammanfatta::DropZone;
        let mut zones = std::collections::HashMap::with_capacity(ZoneId::ALL.len());
        for id in ZoneId::ALL {
            zones.insert(id, DropZone::new(id));
        }
        Self {
            sidecar: OllamaSidecar::new(),
            client: Arc::new(OllamaClient::new()),
            model_status: Arc::new(RwLock::new(ModelStatus::NotPresent)),
            progress: Arc::new(RwLock::new(None)),
            consent: Arc::new(RwLock::new(ConsentRecord::default())),
            error_override: Arc::new(RwLock::new(None)),
            zones,
            updater: Arc::new(RwLock::new(Updater::new())),
            pull_cancel: Arc::new(RwLock::new(tokio_util::sync::CancellationToken::new())),
        }
    }

    /// Spec 004 — convenience accessor for a single zone by id.
    pub fn zone(&self, id: ZoneId) -> Option<&Arc<crate::zones::sammanfatta::DropZone>> {
        self.zones.get(&id)
    }

    /// The one readiness truth, the same one the window shows: engine up AND
    /// model known to be there. Drops are refused until then (FR-012).
    pub fn is_ready(&self) -> bool {
        self.snapshot().visible == UserVisibleStatus::Klar
    }

    pub fn snapshot(&self) -> AppStatus {
        let mut s = AppStatus::derive(
            self.sidecar.status(),
            *self.model_status.read(),
            *self.progress.read(),
            self.consent.read().choice,
        );
        if let Some(override_) = *self.error_override.read() {
            s.visible = override_;
        }
        s
    }
}

impl Default for AppState {
    fn default() -> Self {
        Self::new()
    }
}

fn emit_status(app: &AppHandle, snapshot: &AppStatus) {
    let _ = app.emit("juradrop://status", snapshot);
}

/// Spawn a background task that drives `/api/pull` for the bundled model and
/// reflects every step into shared state + Tauri events. Idempotent in the
/// sense that the caller is responsible for not starting a second pull while
/// one is in flight (current state: `ModelStatus::Downloading`).
///
/// Throttling per `contracts/tauri-events.md`: emit `juradrop://progress` only
/// when the percent has changed by ≥ 1 OR more than 500 ms have passed since
/// the last emit. Status events always fire on terminal transitions.
pub fn spawn_pull_task(app: AppHandle, state: AppState) {
    // Spec 008 — replace the cancellation token with a fresh one at
    // the start of every pull. Each pull owns its own cancel surface.
    let cancel = tokio_util::sync::CancellationToken::new();
    *state.pull_cancel.write() = cancel.clone();

    tauri::async_runtime::spawn(async move {
        let app_inner = app.clone();
        let state_inner = state.clone();
        let mut last_pct: Option<u8> = None;
        let mut last_emit: Instant = Instant::now()
            .checked_sub(Duration::from_secs(1))
            .unwrap_or_else(Instant::now);

        let pull_future = state.client.pull(DEFAULT_MODEL, |event| match event {
            PullEvent::Progress { percent, .. } => {
                *state_inner.progress.write() = Some(percent);
                let now = Instant::now();
                let changed = last_pct != Some(percent);
                let elapsed = now.duration_since(last_emit) > Duration::from_millis(500);
                if changed || elapsed {
                    last_pct = Some(percent);
                    last_emit = now;
                    #[derive(serde::Serialize, Clone)]
                    struct ProgressPayload {
                        percent: u8,
                    }
                    let _ = app_inner.emit("juradrop://progress", ProgressPayload { percent });
                }
            }
            PullEvent::Completed => {
                *state_inner.model_status.write() = ModelStatus::Ready;
                *state_inner.progress.write() = None;
                emit_status(&app_inner, &state_inner.snapshot());
            }
            PullEvent::Failed(_) => {
                *state_inner.model_status.write() = ModelStatus::DownloadFailed;
                *state_inner.progress.write() = None;
                emit_status(&app_inner, &state_inner.snapshot());
            }
        });

        // Spec 008 — race the pull against the cancellation token. The cancel_model_pull command trips the
        // token; we then exit early WITHOUT touching model_status
        // because the command owns the status flip (single-responsibility).
        tokio::select! {
            biased;
            _ = cancel.cancelled() => {
                eprintln!("[juradrop] pull cancelled by user");
                // Status flip is owned by the cancel_model_pull command.
                // We just exit cleanly.
            }
            // Spec 050 FR-004 — no total-duration cap: a slow but progressing
            // ~6 GB pull must finish. The client's 90 s stall detector
            // (PULL_STREAM_IDLE_TIMEOUT) is the only time-based failure.
            result = pull_future => {
                if let Err(err) = result {
                    eprintln!("[juradrop] pull failed: {err}");
                    *state.model_status.write() = ModelStatus::DownloadFailed;
                    *state.progress.write() = None;
                    if matches!(err, ClientError::DiskFull) {
                        *state.error_override.write() = Some(UserVisibleStatus::FelDiskFull);
                    }
                    emit_status(&app, &state.snapshot());
                }
            }
        }
    });
}

#[tauri::command]
pub fn get_status(state: tauri::State<'_, AppState>) -> AppStatus {
    state.snapshot()
}

#[tauri::command]
pub async fn give_consent(app: AppHandle, state: tauri::State<'_, AppState>) -> Result<(), String> {
    // GAP-3 + spec 050 security review 3a: claim the pull slot ATOMICALLY,
    // before the first `.await`. A check-then-set across `consent::save`
    // let two concurrent invokes both pass the guard and spawn two pulls
    // (the first one orphaned, its cancel token overwritten).
    let claim = claim_pull_slot(&mut state.model_status.write());
    let previous = match claim {
        PullClaim::AlreadyRunning => return Ok(()),
        PullClaim::NoPullNeeded => None,
        PullClaim::Claimed { previous } => Some(previous),
    };
    let release = |state: &AppState| {
        if let Some(prev) = previous {
            *state.model_status.write() = prev;
        }
    };

    let mut consent = state.consent.write().clone();
    consent.choice = ConsentChoice::Fortsatt;
    consent.asked_at = Some(Utc::now());
    consent.schema_version = 1;
    if let Err(e) = consent::save(&app, &consent).await {
        release(state.inner());
        return Err(e.to_string());
    }
    *state.consent.write() = consent;

    // Spec 050 FR-002 — a stale override (ModellSaknasAvbruten after a
    // cancel, FelDiskFull from the previous attempt) would otherwise keep
    // masking the new truth in snapshot(), leaving the download invisible.
    *state.error_override.write() = None;

    // Spec 050 / TLA+ FirstRun GAP-1 — the model can already be present
    // (e.g. an external Ollama that has it) while consent was never asked.
    // Then consent is all that was missing: no disk check (it would show a
    // bogus "diskutrymme" error with a dead Avbryt) and no re-download.
    if previous.is_none() {
        emit_status(&app, &state.snapshot());
        return Ok(());
    }

    // F2/F3 (T047): refuse the pull early if there isn't enough disk to
    // hold the model. The consent record was just persisted — the user did
    // opt in — but acting on it requires space.
    if !has_sufficient_disk_for_pull(&app) {
        release(state.inner());
        *state.error_override.write() = Some(UserVisibleStatus::FelDiskFull);
        emit_status(&app, &state.snapshot());
        return Ok(());
    }

    *state.progress.write() = Some(0);
    let snapshot = state.snapshot();
    emit_status(&app, &snapshot);
    spawn_pull_task(app.clone(), state.inner().clone());
    Ok(())
}

/// Outcome of trying to claim the single first-run pull slot.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PullClaim {
    /// A pull is in flight — this call is a no-op (GAP-3).
    AlreadyRunning,
    /// The model is present; consent is all that was missing (TLA+ GAP-1).
    NoPullNeeded,
    /// The slot is now ours (`status` = Downloading); `previous` is what to
    /// restore if the pull cannot start after all.
    Claimed { previous: ModelStatus },
}

/// Spec 050 security review 3a — check-and-set in ONE critical section,
/// called with the `model_status` write lock held.
pub fn claim_pull_slot(status: &mut ModelStatus) -> PullClaim {
    match *status {
        ModelStatus::Downloading => PullClaim::AlreadyRunning,
        ModelStatus::Ready => PullClaim::NoPullNeeded,
        previous @ (ModelStatus::NotPresent | ModelStatus::DownloadFailed) => {
            *status = ModelStatus::Downloading;
            PullClaim::Claimed { previous }
        }
    }
}

/// Spec 050 FR-003 — `cancel_consent` is honoured on the welcome screen
/// (`NotAsked`) AND on the first-run error panel (`Fortsatt` with no model
/// and no pull in flight), whose "Avbryt" must lead back to welcome.
/// GAP-3 idempotency still holds: a decided `Avbryt`, a running download
/// and a ready model are all no-ops.
pub fn cancel_consent_allowed(choice: ConsentChoice, model: ModelStatus) -> bool {
    match choice {
        ConsentChoice::NotAsked => true,
        ConsentChoice::Avbryt => false,
        ConsentChoice::Fortsatt => {
            matches!(model, ModelStatus::NotPresent | ModelStatus::DownloadFailed)
        }
    }
}

#[tauri::command]
pub async fn cancel_consent(
    app: AppHandle,
    state: tauri::State<'_, AppState>,
) -> Result<(), String> {
    if !cancel_consent_allowed(state.consent.read().choice, *state.model_status.read()) {
        return Ok(());
    }
    let mut consent = state.consent.write().clone();
    consent.choice = ConsentChoice::Avbryt;
    consent.asked_at = Some(Utc::now());
    consent.schema_version = 1;
    consent::save(&app, &consent)
        .await
        .map_err(|e| e.to_string())?;
    *state.consent.write() = consent;
    *state.error_override.write() = None;
    let snapshot = state.snapshot();
    emit_status(&app, &snapshot);
    Ok(())
}

/// Spec 008 / T016 — cancel the in-flight model pull.
///
/// Behaviour per `specs/008-first-run-wizard/contracts/tauri-commands.md`:
///   1. Acquires the model_status write-lock.
///   2. If model_status == Ready → silent no-op (the race was won by
///      completion; the wizard never "uncompletes" a finished download).
///   3. If model_status != Downloading → silent no-op (idempotent).
///   4. Else trips state.pull_cancel, flips status to NotPresent,
///      sets error_override = ModellSaknasAvbruten, emits status event.
/// Does NOT touch the consent record (see FR-013).
#[tauri::command]
pub async fn cancel_model_pull(
    app: AppHandle,
    state: tauri::State<'_, AppState>,
) -> Result<(), String> {
    // Two-phase to release the lock before the emit() call.
    let should_emit = {
        let mut status = state.model_status.write();
        match *status {
            ModelStatus::Ready => false,
            ModelStatus::Downloading => {
                state.pull_cancel.read().cancel();
                *status = ModelStatus::NotPresent;
                drop(status);
                *state.progress.write() = None;
                *state.error_override.write() = Some(UserVisibleStatus::ModellSaknasAvbruten);
                true
            }
            ModelStatus::NotPresent | ModelStatus::DownloadFailed => false,
        }
    };
    if should_emit {
        emit_status(&app, &state.snapshot());
    }
    Ok(())
}

#[tauri::command]
#[cfg(debug_assertions)]
pub async fn run_roundtrip_dev(state: tauri::State<'_, AppState>) -> Result<u64, String> {
    if state.sidecar.status() != SidecarStatus::Ready {
        return Err("sidecar not ready".into());
    }
    if *state.model_status.read() != ModelStatus::Ready {
        return Err("model not ready".into());
    }
    let prompt = Redacted::new(String::from("Säg hej."));
    let response = state
        .client
        .generate(DEFAULT_MODEL, prompt)
        .await
        .map_err(|e| e.to_string())?;
    Ok(response.len() as u64)
}

#[tauri::command]
#[cfg(not(debug_assertions))]
pub async fn run_roundtrip_dev(_state: tauri::State<'_, AppState>) -> Result<u64, String> {
    Err("not available in release build".into())
}

/// Spec 003 / T020 — cancel an in-flight Sammanfatta summarization.
/// Idempotent: silent no-op when `zone_id`/`job_id` doesn't match the
/// current in-flight job for that zone (per
/// `specs/004-all-six-zones/contracts/tauri-commands.md`).
#[tauri::command]
pub async fn cancel_summary(
    state: tauri::State<'_, AppState>,
    zone_id: ZoneId,
    job_id: String,
) -> Result<(), String> {
    if let Some(zone) = state.zones.get(&zone_id) {
        zone.cancel(&job_id);
    }
    Ok(())
}

/// Spec 004 / T021 — route a file drop to the right zone. The WebView
/// resolves the zone via `document.elementFromPoint(x, y)` after
/// receiving the `juradrop://file-dropped` event and invokes this
/// command. The path(s) flow through the Rust event payload + this
/// command — never through the HTML5 drag-drop blob (privacy
/// boundary).
#[tauri::command]
pub async fn dispatch_to_zone(
    app: AppHandle,
    state: tauri::State<'_, AppState>,
    settings: tauri::State<'_, crate::settings::snapshot::SettingsState>,
    zone_id: ZoneId,
    paths: Vec<std::path::PathBuf>,
    instruction: Option<String>,
) -> Result<(), String> {
    let zone = state
        .zones
        .get(&zone_id)
        .cloned()
        .ok_or_else(|| format!("unknown zone_id: {zone_id:?}"))?;
    let client = state.client.clone();
    let sidecar_ready = state.is_ready();
    // Spec 010 / T011 — pin the active model_id at dispatch time so
    // in-flight runs are immune to tier switches (FR-010 +
    // InFlightRunsImmuneToTierSwitch invariant).
    let model_id = settings.active_model_id();
    // Spec 041 — normalize the per-drop user instruction AT the trust
    // boundary (contract A): trim, empty ⇒ None, cap at
    // MAX_INSTRUCTION_CHARS chars (defense in depth — the UI already
    // caps at 500, but the command must not rely on it). Pinned by
    // value from here on (FR-006).
    let user_instruction = normalize_instruction(instruction);
    tauri::async_runtime::spawn(async move {
        zone.handle_drop(
            app,
            client,
            sidecar_ready,
            model_id,
            paths,
            user_instruction,
        )
        .await;
    });
    Ok(())
}

/// Spec 041 contract A — instruction normalization at the command
/// boundary: trim surrounding whitespace, collapse empty to `None`, cap
/// at `MAX_INSTRUCTION_CHARS` CHARS (char-boundary safe for å/ä/ö and
/// emoji — a byte cap would split code points).
fn normalize_instruction(instruction: Option<String>) -> Option<String> {
    let raw = instruction?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return None;
    }
    Some(
        trimmed
            .chars()
            .take(crate::prompts::MAX_INSTRUCTION_CHARS)
            .collect(),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    // ── Spec 050 FR-003 — cancel_consent guard, exhaustive truth table ──
    #[test]
    fn cancel_consent_allowed_truth_table() {
        use ConsentChoice::*;
        use ModelStatus::*;
        for choice in [NotAsked, Fortsatt, Avbryt] {
            for model in [NotPresent, Downloading, Ready, DownloadFailed] {
                let expected = matches!(
                    (choice, model),
                    (NotAsked, _) | (Fortsatt, NotPresent) | (Fortsatt, DownloadFailed)
                );
                assert_eq!(
                    cancel_consent_allowed(choice, model),
                    expected,
                    "{choice:?} × {model:?}"
                );
            }
        }
    }

    #[test]
    fn cancel_consent_never_interrupts_a_download_or_a_ready_model() {
        for choice in [
            ConsentChoice::NotAsked,
            ConsentChoice::Fortsatt,
            ConsentChoice::Avbryt,
        ] {
            if choice != ConsentChoice::NotAsked {
                assert!(!cancel_consent_allowed(choice, ModelStatus::Downloading));
                assert!(!cancel_consent_allowed(choice, ModelStatus::Ready));
            }
        }
    }

    // ── Spec 050 — atomic pull-slot claim (TLA+ GAP-1 + security 3a/3b) ──
    #[test]
    fn claim_pull_slot_truth_table() {
        let cases = [
            (
                ModelStatus::Downloading,
                PullClaim::AlreadyRunning,
                ModelStatus::Downloading,
            ),
            (
                ModelStatus::Ready,
                PullClaim::NoPullNeeded,
                ModelStatus::Ready,
            ),
            (
                ModelStatus::NotPresent,
                PullClaim::Claimed {
                    previous: ModelStatus::NotPresent,
                },
                ModelStatus::Downloading,
            ),
            (
                ModelStatus::DownloadFailed,
                PullClaim::Claimed {
                    previous: ModelStatus::DownloadFailed,
                },
                ModelStatus::Downloading,
            ),
        ];
        for (start, want_claim, want_after) in cases {
            let mut status = start;
            assert_eq!(claim_pull_slot(&mut status), want_claim, "{start:?}");
            assert_eq!(status, want_after, "{start:?}");
        }
    }

    #[test]
    fn only_one_of_many_concurrent_claims_wins() {
        let status = Arc::new(RwLock::new(ModelStatus::NotPresent));
        let handles: Vec<_> = (0..32)
            .map(|_| {
                let status = status.clone();
                std::thread::spawn(move || claim_pull_slot(&mut status.write()))
            })
            .collect();
        let wins = handles
            .into_iter()
            .map(|h| h.join().unwrap())
            .filter(|c| matches!(c, PullClaim::Claimed { .. }))
            .count();
        assert_eq!(
            wins, 1,
            "exactly one concurrent give_consent may start a pull"
        );
    }

    // ── Spec 050 FR-008 — tags retry backoff 1 s, 2 s ──
    #[test]
    fn tags_retry_backoff_is_linear_and_bounded() {
        assert_eq!(tags_retry_backoff(1), Duration::from_secs(1));
        assert_eq!(tags_retry_backoff(2), Duration::from_secs(2));
        let total: u64 = (1..TAGS_ATTEMPTS)
            .map(|a| tags_retry_backoff(a).as_secs())
            .sum();
        assert_eq!(total, 3, "boot must add at most 3 s on a failing probe");
    }

    // ── Spec 041 contract A — instruction normalization at the trust
    // boundary. The UI caps at 500, but the command must hold alone
    // (destructive category 3: skip-steps via direct invoke).

    #[test]
    fn normalize_missing_is_none() {
        assert_eq!(normalize_instruction(None), None);
    }

    #[test]
    fn normalize_trims_surrounding_whitespace() {
        assert_eq!(
            normalize_instruction(Some("  fokusera på domskälen \n".into())),
            Some("fokusera på domskälen".to_string())
        );
    }

    #[test]
    fn normalize_whitespace_only_is_none() {
        assert_eq!(normalize_instruction(Some(" \n\t ".into())), None);
        assert_eq!(normalize_instruction(Some(String::new())), None);
    }

    #[test]
    fn normalize_caps_at_500_chars() {
        let long = "a".repeat(501);
        let n = normalize_instruction(Some(long)).expect("capped, not dropped");
        assert_eq!(n.chars().count(), 500);
    }

    #[test]
    fn normalize_cap_is_char_boundary_safe_for_multibyte() {
        // 600 å (2 bytes each) — a byte-indexed truncation would panic or
        // split a code point; the char cap must yield exactly 500 å.
        let long = "å".repeat(600);
        let n = normalize_instruction(Some(long)).expect("capped");
        assert_eq!(n.chars().count(), 500);
        assert!(n.chars().all(|c| c == 'å'));
        // And the same for an astral-plane emoji (4 bytes each).
        let emoji = "📜".repeat(501);
        let n = normalize_instruction(Some(emoji)).expect("capped");
        assert_eq!(n.chars().count(), 500);
    }

    #[test]
    fn normalize_exactly_500_passes_through_untouched() {
        let exact = "b".repeat(500);
        assert_eq!(normalize_instruction(Some(exact.clone())), Some(exact));
    }

    // GAP-7: `TagIsDefault` invariant — DEFAULT_MODEL must equal the
    // Smart tier pin. Catches a typo'd constant at PR time.
    #[test]
    fn default_model_matches_spec_allium() {
        assert_eq!(
            DEFAULT_MODEL, "gemma4:e4b-it-qat",
            "DEFAULT_MODEL must equal the Smart tier pin"
        );
    }

    // GAP-8: `PullOnlyAfterConsent` invariant — every (model_present, consent)
    // combination produces the right pull-trigger decision. The pull MUST
    // fire iff the model is missing AND consent was explicitly granted.
    #[test]
    fn pull_only_triggers_when_model_missing_and_consent_fortsatt() {
        assert!(should_trigger_pull(false, ConsentChoice::Fortsatt));
    }

    #[test]
    fn pull_does_not_trigger_when_model_present() {
        // No matter the consent state, present means no pull.
        for c in [
            ConsentChoice::NotAsked,
            ConsentChoice::Fortsatt,
            ConsentChoice::Avbryt,
        ] {
            assert!(!should_trigger_pull(true, c), "{c:?} + present");
        }
    }

    #[test]
    fn pull_does_not_trigger_without_explicit_consent() {
        // The whole reason this gate exists — no outbound network call
        // before explicit user opt-in.
        assert!(!should_trigger_pull(false, ConsentChoice::NotAsked));
        assert!(!should_trigger_pull(false, ConsentChoice::Avbryt));
    }

    #[test]
    fn bundled_pull_yields_to_an_active_tier_download() {
        // Spec 027 /tla GAP-2 — never run the bundled (Smart) pull
        // concurrently with a user-initiated tier download.
        // Would-pull conditions (model missing + consent) but a tier
        // download is active → suppressed.
        assert!(should_trigger_bundled_pull(
            false,
            ConsentChoice::Fortsatt,
            false
        ));
        assert!(!should_trigger_bundled_pull(
            false,
            ConsentChoice::Fortsatt,
            true
        ));
        // The consent/presence gate still dominates regardless of tier state.
        assert!(!should_trigger_bundled_pull(
            true,
            ConsentChoice::Fortsatt,
            false
        ));
        assert!(!should_trigger_bundled_pull(
            false,
            ConsentChoice::NotAsked,
            false
        ));
    }
}
