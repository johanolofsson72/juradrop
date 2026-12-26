// Spec 039 — Anonymisera deterministic-scrub integration tests (T006-T010).
//
// Proof shape: the scrub runs on the INPUT, so the strongest assertions are
// on the recorded /api/generate request prompts (raw PII absent, bracketed
// placeholders present) — independent of what any model would do. Output-
// side behavior (sweep banner) is driven with crafted mock responses.

mod common;

use std::time::Duration;

use common::{long_doc_with_sentinels, ok_generate, ChunkedSetup};
use juradrop_lib::zones::chunking::{split_into_chunks, CONCAT_CHUNK_CHAR_TARGET};
use juradrop_lib::zones::ZoneId;

const SETTLE: Duration = Duration::from_secs(10);

const PNR: &str = "19850312-1234";
const PHONE_A: &str = "070-123 45 67";
const PHONE_B: &str = "08-555 12 34";
const EMAIL: &str = "david.dahl@dahl.exempel.se";
// Spec 045 — canonical spaced postnummer.
const POSTNR_A: &str = "114 35";
const POSTNR_B: &str = "902 47";
// Spec 046 — Swedish street addresses.
const STREET_A: &str = "Storgatan 5";
const STREET_B: &str = "Hamngatan 8";

// ===== T006 — US1/SC-001: structured PII never reaches the model ==========

#[tokio::test]
async fn anonymisera_prompt_carries_placeholders_never_raw_pii() {
    let doc = format!(
        "Kärande: Anna Andersson, {PNR}, nås på {PHONE_A} eller {EMAIL}. \
         Svarande: Bolaget AB. Anna Andersson yrkar ersättning."
    );
    // Mock response in the post-039 convention the model is instructed to keep.
    let setup = ChunkedSetup::new(
        ZoneId::Anonymisera,
        &doc,
        vec![ok_generate(
            "Person A ([Personnr 1]) nås på [Telefon 1] eller [E-post 1]. \
             Svarande: Företag X. Person A yrkar ersättning.",
        )],
    )
    .await;
    setup.drop_file().await;
    let sidecar = setup.wait_settled(SETTLE).await.expect("sidecar written");

    // INPUT-side proof (model-independent): the request prompt holds the
    // placeholders and ZERO raw values.
    let bodies = setup.generate_bodies().await;
    assert_eq!(bodies.len(), 1);
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    assert!(prompt.contains("[Personnr 1]"), "prompt: {prompt}");
    assert!(prompt.contains("[Telefon 1]"));
    assert!(prompt.contains("[E-post 1]"));
    assert!(!prompt.contains(PNR), "raw personnummer reached the model");
    assert!(!prompt.contains(PHONE_A), "raw phone reached the model");
    assert!(!prompt.contains(EMAIL), "raw email reached the model");

    // OUTPUT side: placeholders pass the sweep unflagged — no banner.
    assert!(sidecar.contains("[Personnr 1]"));
    assert!(
        !sidecar.contains("Automatisk kontroll hittade"),
        "clean placeholders must not trigger the sweep banner"
    );
}

// ===== T007 — US3/SC-003: fabricated PII still triggers the net ===========

#[tokio::test]
async fn fabricated_pii_in_model_output_still_warns() {
    let doc = format!("Anna Andersson ({PNR}) väcker talan mot Bolaget AB.");
    // The model hallucinates a NEW phone number not present in the input.
    let setup = ChunkedSetup::new(
        ZoneId::Anonymisera,
        &doc,
        vec![ok_generate(&format!(
            "Person A ([Personnr 1]) väcker talan. Ring {PHONE_B} för info."
        ))],
    )
    .await;
    setup.drop_file().await;
    let sidecar = setup.wait_settled(SETTLE).await.expect("sidecar written");

    assert!(
        sidecar.contains("Automatisk kontroll hittade"),
        "fabricated phone must trigger the spec-014 banner"
    );
    assert!(sidecar.contains("1 telefonnummer"));
}

// ===== T008 — US1/SC-002: global indices across chunks ====================

#[tokio::test]
async fn multi_chunk_scrub_keeps_global_placeholder_indices() {
    // Same phone planted at the very start AND the very end (boundary
    // positions, T010); a distinct phone in the middle.
    let mut doc = long_doc_with_sentinels(15_000, &["MITT-AVSNITT", "SLUT-AVSNITT"]);
    doc.insert_str(0, &format!("Ring {PHONE_A} först. "));
    let mid = doc.len() / 2;
    doc.insert_str(mid, &format!(" Växel: {PHONE_B}. "));
    doc.push_str(&format!(" Ring {PHONE_A} igen sist."));

    let plan = split_into_chunks(&doc, CONCAT_CHUNK_CHAR_TARGET);
    assert!(plan.chunks.len() >= 2, "fixture must be multi-chunk");

    let n = plan.chunks.len();
    let templates = (0..n)
        .map(|i| ok_generate(&format!("Anonymiserad del {i}.")))
        .collect();
    let setup = ChunkedSetup::new(ZoneId::Anonymisera, &doc, templates).await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    assert_eq!(bodies.len(), n, "concat zone: chunk passes only");
    let prompts: Vec<&str> = bodies
        .iter()
        .map(|b| b["prompt"].as_str().expect("prompt"))
        .collect();

    // No raw number in ANY chunk prompt.
    for p in &prompts {
        assert!(!p.contains(PHONE_A) && !p.contains(PHONE_B));
    }
    // PHONE_A appears first → [Telefon 1] in BOTH first and last chunk
    // (global numbering across chunks); PHONE_B → [Telefon 2].
    assert!(
        prompts[0].contains("[Telefon 1]"),
        "first chunk: {}",
        &prompts[0][..200.min(prompts[0].len())]
    );
    assert!(
        prompts[n - 1].contains("[Telefon 1]"),
        "last chunk must reuse the SAME index for the same value"
    );
    assert!(
        prompts.iter().any(|p| p.contains("[Telefon 2]")),
        "distinct number gets the next index"
    );
}

// ===== T009 — SC-004: every other zone gets byte-identical raw input ======

#[tokio::test]
async fn other_zones_receive_raw_unscrubbed_input() {
    let doc = format!("Anna Andersson ({PNR}, {PHONE_A}, {EMAIL}) yrkar ersättning.");
    let setup = ChunkedSetup::new(
        ZoneId::Sammanfatta,
        &doc,
        vec![ok_generate("En sammanfattning.")],
    )
    .await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // The scrub is Anonymisera-only — Sammanfatta must see the document
    // exactly as written (a summary of "[Telefon 1]" would be wrong).
    assert!(prompt.contains(PNR));
    assert!(prompt.contains(PHONE_A));
    assert!(prompt.contains(EMAIL));
    assert!(!prompt.contains("[Personnr"));
}

// ===== Spec 045 — postnummer (T007 / SC-001) ==============================

#[tokio::test]
async fn anonymisera_prompt_scrubs_standalone_postnummer() {
    // Spec 047: a postnummer INSIDE an address line is folded into [Adress N]
    // (see the whole-line tests). This proves a STANDALONE postnummer (no street
    // before it) is still replaced with [Postnr N] before the model.
    let doc = format!("Svarande når oss via postnr {POSTNR_A}, utan gatuadress.");
    let setup = ChunkedSetup::new(
        ZoneId::Anonymisera,
        &doc,
        vec![ok_generate(
            "Svarande når oss via postnr [Postnr 1], utan gatuadress.",
        )],
    )
    .await;
    setup.drop_file().await;
    let sidecar = setup.wait_settled(SETTLE).await.expect("sidecar written");

    // INPUT-side proof: the raw postnummer never reaches the model.
    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    assert!(
        !prompt.contains(POSTNR_A),
        "raw postnummer reached the model: {prompt}"
    );
    // OUTPUT side: the placeholder passes the sweep unflagged — no banner.
    assert!(sidecar.contains("[Postnr 1]"));
    assert!(
        !sidecar.contains("Automatisk kontroll hittade"),
        "scrubbed postnummer must not trigger the banner"
    );
}

// ===== Spec 047 — whole-line address collapse ============================

#[tokio::test]
async fn anonymisera_collapses_whole_address_line() {
    // The exact second-live-test shape: a full party address line.
    let doc = format!("KÄRANDE bor på {STREET_A}, {POSTNR_A} Stockholm. Talan väcks.");
    let setup = ChunkedSetup::new(
        ZoneId::Anonymisera,
        &doc,
        vec![ok_generate("KÄRANDE bor på [Adress 1]. Talan väcks.")],
    )
    .await;
    setup.drop_file().await;
    let sidecar = setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // The WHOLE line collapsed to [Adress 1] before the model — street, raw
    // postnummer and city are all gone from the document portion of the prompt.
    assert!(
        !prompt.contains(STREET_A),
        "raw street reached the model: {prompt}"
    );
    assert!(
        !prompt.contains(POSTNR_A),
        "raw postnummer reached the model"
    );
    assert!(
        !prompt.contains("Stockholm. Talan"),
        "city left in cleartext: {prompt}"
    );
    assert!(!sidecar.contains("Automatisk kontroll hittade"));
}

#[tokio::test]
async fn multi_chunk_whole_line_keeps_global_index() {
    let line = format!("{STREET_A}, {POSTNR_A} Stockholm");
    let mut doc = long_doc_with_sentinels(15_000, &["MITT-AVSNITT", "SLUT-AVSNITT"]);
    doc.insert_str(0, &format!("Bor på {line}. "));
    doc.push_str(&format!(" Äger {line} likaså."));

    let plan = split_into_chunks(&doc, CONCAT_CHUNK_CHAR_TARGET);
    assert!(plan.chunks.len() >= 2, "fixture must be multi-chunk");
    let n = plan.chunks.len();
    let templates = (0..n).map(|i| ok_generate(&format!("Del {i}."))).collect();
    let setup = ChunkedSetup::new(ZoneId::Anonymisera, &doc, templates).await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompts: Vec<&str> = bodies
        .iter()
        .map(|b| b["prompt"].as_str().expect("prompt"))
        .collect();
    for p in &prompts {
        assert!(!p.contains(STREET_A), "raw street leaked");
        assert!(!p.contains(POSTNR_A), "raw postnummer leaked");
    }
    // Scrubbing shortens the text, so there can be fewer sections than in the
    // raw document.
    assert!(prompts.len() >= 2);
    // The same full line in the first and last chunk → same [Adress N] index.
    assert!(prompts[0].contains("[Adress 1]"));
    assert!(
        prompts[prompts.len() - 1].contains("[Adress 1]"),
        "last chunk must reuse the same index for the same address line"
    );
}

#[tokio::test]
async fn other_zone_gets_raw_whole_address_line() {
    let doc = format!("Bolaget på {STREET_A}, {POSTNR_A} Stockholm, sammanfattas.");
    let setup = ChunkedSetup::new(
        ZoneId::Sammanfatta,
        &doc,
        vec![ok_generate("En sammanfattning.")],
    )
    .await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // No scrub outside Anonymisera — the raw line reaches Sammanfatta intact.
    assert!(
        prompt.contains(STREET_A),
        "raw street expected for Sammanfatta"
    );
    assert!(prompt.contains(POSTNR_A));
    assert!(!prompt.contains("[Adress"));
}

// ===== Spec 045 — global postnummer indices across chunks (SC-003) ========

#[tokio::test]
async fn multi_chunk_scrub_keeps_global_postnummer_indices() {
    // Same postnummer at the start AND end (boundary positions); a distinct
    // one in the middle — proves the registry is global, not per-chunk.
    let mut doc = long_doc_with_sentinels(15_000, &["MITT-AVSNITT", "SLUT-AVSNITT"]);
    doc.insert_str(0, &format!("Postort {POSTNR_A} först. "));
    let mid = doc.len() / 2;
    doc.insert_str(mid, &format!(" Annan ort: {POSTNR_B}. "));
    doc.push_str(&format!(" Postort {POSTNR_A} igen sist."));

    let plan = split_into_chunks(&doc, CONCAT_CHUNK_CHAR_TARGET);
    assert!(plan.chunks.len() >= 2, "fixture must be multi-chunk");

    let n = plan.chunks.len();
    let templates = (0..n)
        .map(|i| ok_generate(&format!("Anonymiserad del {i}.")))
        .collect();
    let setup = ChunkedSetup::new(ZoneId::Anonymisera, &doc, templates).await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompts: Vec<&str> = bodies
        .iter()
        .map(|b| b["prompt"].as_str().expect("prompt"))
        .collect();

    for p in &prompts {
        assert!(!p.contains(POSTNR_A) && !p.contains(POSTNR_B));
    }
    // POSTNR_A first → [Postnr 1] in BOTH first and last chunk; POSTNR_B → [Postnr 2].
    assert!(prompts[0].contains("[Postnr 1]"), "first chunk");
    assert!(
        prompts[n - 1].contains("[Postnr 1]"),
        "last chunk reuses the same index for the same postnummer"
    );
    assert!(
        prompts.iter().any(|p| p.contains("[Postnr 2]")),
        "distinct postnummer gets the next index"
    );
}

// ===== Spec 045 — other zones get the raw postnummer (SC-005/FR-009) =======

#[tokio::test]
async fn other_zones_receive_raw_postnummer() {
    let doc = format!("Bolaget AB, {POSTNR_A} Stockholm, sammanfattas här.");
    let setup = ChunkedSetup::new(
        ZoneId::Sammanfatta,
        &doc,
        vec![ok_generate("En sammanfattning.")],
    )
    .await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // The postnummer scrub is Anonymisera-only — Sammanfatta sees the raw value.
    assert!(
        prompt.contains(POSTNR_A),
        "raw postnummer expected for Sammanfatta"
    );
    assert!(!prompt.contains("[Postnr"));
}

// ===== Spec 046 — gatuadress + phone-tail fix (the live-test doc) =========

#[tokio::test]
async fn anonymisera_scrubs_street_addresses_and_full_phone() {
    // The exact field-failure shape from the 2026-06-08 live test.
    let doc = format!(
        "KÄRANDE bor på {STREET_A}, {POSTNR_A} Stockholm, tel 070-123 45 67. \
         SVARANDE bor på {STREET_B}, {POSTNR_B} Malmö."
    );
    let setup = ChunkedSetup::new(
        ZoneId::Anonymisera,
        &doc,
        vec![ok_generate(
            "KÄRANDE bor på [Adress 1], [Postnr 1] Stockholm, tel [Telefon 1]. \
             SVARANDE bor på [Adress 2], [Postnr 2] Malmö.",
        )],
    )
    .await;
    setup.drop_file().await;
    let sidecar = setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // Streets replaced before the model — zero raw street strings reach it.
    assert!(prompt.contains("[Adress 1]"), "prompt: {prompt}");
    assert!(prompt.contains("[Adress 2]"));
    assert!(!prompt.contains(STREET_A), "raw street reached the model");
    assert!(!prompt.contains(STREET_B));
    // Phone captured in full — no "[Telefon 1] 67" tail in the prompt.
    assert!(prompt.contains("[Telefon 1]"));
    assert!(!prompt.contains("45 67"), "phone tail leaked: {prompt}");
    // Clean placeholders → no warning banner.
    assert!(!sidecar.contains("Automatisk kontroll hittade"));
}

#[tokio::test]
async fn multi_chunk_scrub_keeps_global_street_indices() {
    let mut doc = long_doc_with_sentinels(15_000, &["MITT-AVSNITT", "SLUT-AVSNITT"]);
    doc.insert_str(0, &format!("Adressen {STREET_A} först. "));
    let mid = doc.len() / 2;
    doc.insert_str(mid, &format!(" Annan: {STREET_B}. "));
    doc.push_str(&format!(" Åter {STREET_A} sist."));

    let plan = split_into_chunks(&doc, CONCAT_CHUNK_CHAR_TARGET);
    assert!(plan.chunks.len() >= 2, "fixture must be multi-chunk");

    let n = plan.chunks.len();
    let templates = (0..n)
        .map(|i| ok_generate(&format!("Anonymiserad del {i}.")))
        .collect();
    let setup = ChunkedSetup::new(ZoneId::Anonymisera, &doc, templates).await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompts: Vec<&str> = bodies
        .iter()
        .map(|b| b["prompt"].as_str().expect("prompt"))
        .collect();
    for p in &prompts {
        assert!(!p.contains(STREET_A) && !p.contains(STREET_B));
    }
    assert!(prompts[0].contains("[Adress 1]"), "first chunk");
    assert!(
        prompts[n - 1].contains("[Adress 1]"),
        "last chunk reuses the same index for the same street"
    );
    assert!(prompts.iter().any(|p| p.contains("[Adress 2]")));
}

#[tokio::test]
async fn other_zones_receive_raw_street_and_phone() {
    let doc = format!("Bolaget på {STREET_A}, tel 070-123 45 67, sammanfattas.");
    let setup = ChunkedSetup::new(
        ZoneId::Sammanfatta,
        &doc,
        vec![ok_generate("En sammanfattning.")],
    )
    .await;
    setup.drop_file().await;
    setup.wait_settled(SETTLE).await.expect("sidecar written");

    let bodies = setup.generate_bodies().await;
    let prompt = bodies[0]["prompt"].as_str().expect("prompt");
    // No scrub outside Anonymisera — the raw street and full phone reach Sammanfatta.
    assert!(
        prompt.contains(STREET_A),
        "raw street expected for Sammanfatta"
    );
    assert!(prompt.contains("070-123 45 67"));
    assert!(!prompt.contains("[Adress") && !prompt.contains("[Telefon"));
}
