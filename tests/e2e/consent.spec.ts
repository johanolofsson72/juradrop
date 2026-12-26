import { test, expect } from './support/fixtures';
import { withCanned } from './support/canned-state';

// US3 — the consent gate (privacy-load-bearing, FR-019 lineage) and its IPC
// wiring. The first-run wizard's welcome screen is the one consent surface;
// spec 049 removed the older modal that covered it.

test.use({
  canned: withCanned({
    status: {
      visible: 'begar_samtycke',
      sidecar: 'ready',
      model: 'not_present',
      progress_percent: null,
      consent: 'not_asked',
    },
  }),
});

function consentDialog(page: import('@playwright/test').Page) {
  return page.getByRole('dialog').filter({ hasText: 'från ollama.com' });
}

test.describe('US3 — consent gate', () => {
  test('shows one consent surface on begar_samtycke (AS1)', async ({ page }) => {
    await page.goto('/');
    await expect(consentDialog(page)).toBeVisible();
    await expect(page.getByRole('dialog')).toHaveCount(1);
  });

  test('Fortsätt invokes give_consent (AS2)', async ({ page, juradrop }) => {
    await page.goto('/');
    const dialog = consentDialog(page);
    await expect(dialog).toBeVisible();
    await dialog.getByRole('button', { name: 'Fortsätt' }).click();
    const invocations = await juradrop.invocations();
    expect(invocations.some((i) => i.command === 'give_consent' && i.result === 'resolved')).toBe(
      true,
    );
    expect(invocations.some((i) => i.command === 'cancel_consent')).toBe(false);
  });

  test('Avbryt invokes cancel_consent (AS3)', async ({ page, juradrop }) => {
    await page.goto('/');
    const dialog = consentDialog(page);
    await expect(dialog).toBeVisible();
    await dialog.getByRole('button', { name: 'Avbryt' }).click();
    const invocations = await juradrop.invocations();
    expect(invocations.some((i) => i.command === 'cancel_consent' && i.result === 'resolved')).toBe(
      true,
    );
    expect(invocations.some((i) => i.command === 'give_consent')).toBe(false);
  });
});
