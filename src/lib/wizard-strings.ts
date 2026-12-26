// Spec 008 / T003 — TS mirror of the 12 Swedish wizard strings.
//
// Single source of truth lives in `src-tauri/tests/fixtures/wizard-strings.json`.
// The cross-language drift test (`WizardCopy.errors.test.tsx`) asserts this
// const matches the JSON fixture byte-for-byte. When updating either side,
// update both.

export type WizardStringKey =
  | 'welcome_title'
  | 'welcome_paragraph'
  | 'welcome_privacy_line'
  | 'welcome_download_note'
  | 'welcome_cta_primary'
  | 'welcome_cta_secondary'
  | 'welcome_sidecar_helper'
  | 'progress_label_downloading'
  | 'progress_label_waiting'
  | 'progress_cancel_button'
  | 'progress_eta_unknown'
  | 'progress_error_retry';

export const WIZARD_STRINGS: Record<WizardStringKey, string> = {
  welcome_title: 'Välkommen till JuraDrop',
  // Spec 042 — canonical vocabulary "din dator" + the never-leaves scope
  // widened to match the spec-041 instruction field (dokument,
  // instruktioner, resultat). Humanizer-reviewed 2026-06-04.
  welcome_paragraph:
    'JuraDrop läser dokument lokalt på din dator och hjälper dig sammanfatta, översätta, anonymisera, punktlista och förenkla juridisk text — utan att något skickas till någon molntjänst.',
  welcome_privacy_line: 'Dina dokument, instruktioner och resultat lämnar aldrig din dator.',
  welcome_download_note:
    'En AI-modell på cirka 6,1 GB laddas ner från ollama.com första gången du startar appen. Efter det fungerar allt utan nät.',
  welcome_cta_primary: 'Fortsätt',
  welcome_cta_secondary: 'Avbryt',
  welcome_sidecar_helper: 'Förbereder AI-motorn…',
  progress_label_downloading: 'Hämtar AI-modell…',
  progress_label_waiting: 'Väntar på nätverk…',
  progress_cancel_button: 'Avbryt nedladdning',
  progress_eta_unknown: '—',
  progress_error_retry: 'Försök igen',
};
