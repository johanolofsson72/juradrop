// Spec 010 / T007 — the central ModelTier → Ollama model-ID mapping.
//
// Single source of truth. Clarification Q1 pinned the three model IDs;
// they live HERE and nowhere else in the codebase. A grep test in
// settings_invariants.rs asserts that no `gemma4:e2b-it-qat`, `gemma4:e4b-it-qat`,
// or `gemma4:12b-it-qat` literal appears in `src/**` (TypeScript). The Rust
// side derives `DEFAULT_MODEL` from this file.
//
// Spec 053 re-evaluated the pins on the app's own prompts: all three are
// quantization-aware-trained Gemma 4 GGUF builds. Pin explicit GGUF tags; the
// bundled engine ships without the MLX libraries.
//
// `model_id()` is `const` because every dispatch reads it on the hot
// path; folding the match at compile time matters.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize, Default)]
pub enum ModelTier {
    Snabb,
    #[default]
    Smart,
    Stor,
}

impl ModelTier {
    pub const fn model_id(self) -> &'static str {
        match self {
            ModelTier::Snabb => "gemma4:e2b-it-qat",
            ModelTier::Smart => "gemma4:e4b-it-qat",
            ModelTier::Stor => "gemma4:12b-it-qat",
        }
    }

    pub const fn size_badge(self) -> &'static str {
        match self {
            ModelTier::Snabb => "~4.3 GB",
            ModelTier::Smart => "~6.1 GB",
            ModelTier::Stor => "~7.2 GB",
        }
    }

    pub const ALL: [ModelTier; 3] = [ModelTier::Snabb, ModelTier::Smart, ModelTier::Stor];
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn model_id_pinned_per_clarification_q1() {
        assert_eq!(ModelTier::Snabb.model_id(), "gemma4:e2b-it-qat");
        assert_eq!(ModelTier::Smart.model_id(), "gemma4:e4b-it-qat");
        assert_eq!(ModelTier::Stor.model_id(), "gemma4:12b-it-qat");
    }

    #[test]
    fn size_badges_pinned_per_clarification_q3() {
        assert_eq!(ModelTier::Snabb.size_badge(), "~4.3 GB");
        assert_eq!(ModelTier::Smart.size_badge(), "~6.1 GB");
        assert_eq!(ModelTier::Stor.size_badge(), "~7.2 GB");
    }

    #[test]
    fn all_three_tiers_present_in_canonical_order() {
        assert_eq!(ModelTier::ALL.len(), 3);
        assert_eq!(ModelTier::ALL[0], ModelTier::Snabb);
        assert_eq!(ModelTier::ALL[1], ModelTier::Smart);
        assert_eq!(ModelTier::ALL[2], ModelTier::Stor);
    }

    #[test]
    fn default_is_smart() {
        assert_eq!(ModelTier::default(), ModelTier::Smart);
    }

    /// Spec 050 FR-006 — the frontend's single download-size constant
    /// (src/lib/model-download.ts) and the wizard copy must say the same
    /// size as the Smart badge. They drifted before: the wizard said
    /// "cirka 2 GB" and the ETA assumed 2 GiB for a ~6.1 GB pull.
    #[test]
    fn frontend_download_size_matches_the_smart_badge() {
        let badge = ModelTier::Smart.size_badge(); // "~6.1 GB"
        let swedish = badge.trim_start_matches('~').replace('.', ",");
        let ts = include_str!("../../../src/lib/model-download.ts");
        assert!(
            ts.contains(&format!("label: '{swedish}'")),
            "TS label drifted from {badge}"
        );
        let gb: f64 = badge
            .trim_start_matches('~')
            .trim_end_matches(" GB")
            .parse()
            .unwrap();
        let bytes = format!("{}", (gb * 1e9) as u64);
        let ts_digits: String = ts.chars().filter(|c| c.is_ascii_digit()).collect();
        assert!(
            ts_digits.contains(&bytes),
            "TS byte count drifted from {badge}"
        );
        let fixture = include_str!("../../tests/fixtures/wizard-strings.json");
        assert!(
            fixture.contains(&format!("cirka {swedish}")),
            "wizard copy drifted from {badge}"
        );
    }
}
