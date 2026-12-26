// Spec 007 / T004 — UpdateFailure Swedish vocabulary + plugin error mapping.
//
// Six-variant enum carrying the Swedish copy. Independent of
// `ZoneFailure` because update failures are app-global, not per-zone.

use serde::{Deserialize, Serialize};

/// FR-013 — six Swedish-localised failure variants. Each Swedish copy
/// satisfies the SwedishCopy invariants from spec 003: ≤ 80 chars,
/// no English `Error:` prefix, non-empty.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, thiserror::Error)]
#[serde(rename_all = "snake_case")]
pub enum UpdateFailure {
    #[error("Kan inte nå GitHub — kontrollera nätverksanslutningen")]
    NoNetwork,

    #[error("Uppdateringsservern svarade med ogiltigt innehåll")]
    ManifestMalformed,

    #[error("Säkerhetskontrollen misslyckades — uppdateringen installeras inte")]
    SignatureInvalid,

    #[error("Nedladdningen avbröts — försök igen")]
    DownloadInterrupted,

    #[error("Kunde inte installera uppdateringen")]
    InstallFailed,

    #[error("Den nya versionen kräver en nyare macOS — uppdatera macOS först")]
    UnsupportedPlatform,
}

impl UpdateFailure {
    pub const ALL: [Self; 6] = [
        Self::NoNetwork,
        Self::ManifestMalformed,
        Self::SignatureInvalid,
        Self::DownloadInterrupted,
        Self::InstallFailed,
        Self::UnsupportedPlatform,
    ];

    pub fn snake_case_key(self) -> &'static str {
        match self {
            Self::NoNetwork => "no_network",
            Self::ManifestMalformed => "manifest_malformed",
            Self::SignatureInvalid => "signature_invalid",
            Self::DownloadInterrupted => "download_interrupted",
            Self::InstallFailed => "install_failed",
            Self::UnsupportedPlatform => "unsupported_platform",
        }
    }
}

// T009 — plugin error → UpdateFailure mapping. The plugin's `Error`
// shape may shift between minor versions; we match conservatively.
// Note: tauri-plugin-updater's Error enum is not pub-exposed in
// a stable shape across versions, so we map via the Display string.
impl UpdateFailure {
    pub fn from_plugin_error(e: &dyn std::fmt::Display) -> Self {
        let s = format!("{e}").to_lowercase();
        // "error sending request for url (…)" is all reqwest prints when the
        // Mac is offline; the cause is only in the error's source (spec 049).
        if s.contains("sending request")
            || s.contains("connect")
            || s.contains("timed out")
            || s.contains("timeout")
            || s.contains("dns")
            || s.contains("unreachable")
        {
            Self::NoNetwork
        } else if s.contains("minisign") || s.contains("signature") {
            Self::SignatureInvalid
        } else if s.contains("minimum") && s.contains("version") {
            Self::UnsupportedPlatform
        } else if s.contains("json") || s.contains("parse") || s.contains("malformed") {
            Self::ManifestMalformed
        } else if s.contains("install") || s.contains("write") || s.contains("rename") {
            Self::InstallFailed
        } else if s.contains("io") || s.contains("disconnect") || s.contains("broken pipe") {
            Self::DownloadInterrupted
        } else {
            // Conservative fallback — unknown plugin errors look like
            // bad manifest content from the user's POV.
            Self::ManifestMalformed
        }
    }

    /// The manifest was already read when a download fails, so an error
    /// without a clearer cause is an interrupted download.
    pub fn from_download_error(e: &dyn std::fmt::Display) -> Self {
        match Self::from_plugin_error(e) {
            Self::ManifestMalformed => Self::DownloadInterrupted,
            other => other,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn no_variant_starts_with_english_error_prefix() {
        for v in UpdateFailure::ALL {
            let s = v.to_string();
            assert!(
                !s.starts_with("Error:"),
                "UpdateFailure::{v:?} has English `Error:` prefix"
            );
            assert!(
                !s.to_lowercase().contains("error"),
                "UpdateFailure::{v:?} contains the English word 'error'"
            );
        }
    }

    #[test]
    fn every_variant_at_most_80_chars() {
        for v in UpdateFailure::ALL {
            let len = v.to_string().chars().count();
            assert!(len <= 80, "{v:?} is {len} chars; spec FR-014 caps at 80");
        }
    }

    #[test]
    fn every_variant_non_empty() {
        for v in UpdateFailure::ALL {
            assert!(!v.to_string().is_empty());
        }
    }

    #[test]
    fn snake_case_serialization_matches_key() {
        for v in UpdateFailure::ALL {
            let json = serde_json::to_string(&v).unwrap();
            assert_eq!(json, format!("\"{}\"", v.snake_case_key()));
        }
    }

    #[test]
    fn round_trips_through_serde() {
        for v in UpdateFailure::ALL {
            let json = serde_json::to_string(&v).unwrap();
            let back: UpdateFailure = serde_json::from_str(&json).unwrap();
            assert_eq!(v, back);
        }
    }

    #[test]
    fn connection_error_string_maps_to_no_network() {
        struct StubErr(&'static str);
        impl std::fmt::Display for StubErr {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(self.0)
            }
        }
        assert_eq!(
            UpdateFailure::from_plugin_error(&StubErr("connect refused")),
            UpdateFailure::NoNetwork
        );
        assert_eq!(
            UpdateFailure::from_plugin_error(&StubErr("dns lookup failed")),
            UpdateFailure::NoNetwork
        );
        assert_eq!(
            UpdateFailure::from_plugin_error(&StubErr("timeout after 30s")),
            UpdateFailure::NoNetwork
        );
    }

    // T025 — focused regression test that the typical Display
    // strings produced by `reqwest::Error` for network-class failures
    // still route to NoNetwork. We deliberately do NOT depend on
    // reqwest internals (the Display format is the only stable
    // surface across versions). One representative phrase per
    // category covered by tauri-plugin-updater's error path.
    #[test]
    fn reqwest_style_network_phrases_map_to_no_network() {
        struct StubErr(&'static str);
        impl std::fmt::Display for StubErr {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(self.0)
            }
        }
        let phrases = [
            "error sending request for url (https://github.com/latest.json)",
            "error sending request: failed to connect to api.github.com:443",
            "operation timed out",
            "request timeout",
            "connection refused (os error 61)",
            "no route to host: host is unreachable",
            "could not resolve dns for github.com",
        ];
        for phrase in phrases {
            assert_eq!(
                UpdateFailure::from_plugin_error(&StubErr(phrase)),
                UpdateFailure::NoNetwork,
                "phrase {phrase:?} should map to NoNetwork"
            );
        }
    }

    #[test]
    fn download_errors_never_blame_the_manifest() {
        let of = |s: &str| UpdateFailure::from_download_error(&s);
        assert_eq!(
            of("error decoding response body"),
            UpdateFailure::DownloadInterrupted
        );
        assert_eq!(
            of("`Download request failed with status: 404 Not Found`"),
            UpdateFailure::DownloadInterrupted
        );
        assert_eq!(
            of("The signature verification failed"),
            UpdateFailure::SignatureInvalid
        );
        assert_eq!(of("error sending request"), UpdateFailure::NoNetwork);
    }

    #[test]
    fn signature_error_string_maps_to_signature_invalid() {
        struct StubErr;
        impl std::fmt::Display for StubErr {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str("minisign verification failure")
            }
        }
        assert_eq!(
            UpdateFailure::from_plugin_error(&StubErr),
            UpdateFailure::SignatureInvalid
        );
    }

    #[test]
    fn unknown_error_falls_back_to_manifest_malformed() {
        struct StubErr;
        impl std::fmt::Display for StubErr {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str("something completely unexpected")
            }
        }
        assert_eq!(
            UpdateFailure::from_plugin_error(&StubErr),
            UpdateFailure::ManifestMalformed
        );
    }
}
