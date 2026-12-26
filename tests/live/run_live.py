#!/usr/bin/env python3
"""Spec 049 — live scenario suite: the real JuraDrop.app, one check per scenario.

    python3 tests/live/run_live.py            every check that needs no extra setup
    python3 tests/live/run_live.py zones ...  only the named groups or check names

FUNCTIONAL COVERAGE INVENTORY: the rows of specs/SCENARIOS.md. Each check names
the SC-ids it validates and is the only thing allowed to call them passed.

Drop checks move the real pointer. Local only: never in CI or the default gates.
"""

import sys
import traceback

from harness import CheckFailed, record

import checks_engine
import checks_first_run
import checks_real_model
import checks_startup_settings
import checks_tiers
import checks_updater
import checks_zones

GROUPS = {
    "zones": checks_zones.CHECKS,
    "first-run": checks_first_run.CHECKS,
    "tiers": checks_tiers.CHECKS,
    "startup": checks_startup_settings.CHECKS,
    "updater": checks_updater.CHECKS,
    "real-model": checks_real_model.CHECKS,
    "engine": checks_engine.CHECKS,
}
SIMULATED = {"updater": "fake engine, local update server", "real-model": "", "engine": ""}


def main() -> int:
    wanted = sys.argv[1:]
    failed = 0
    for group, checks in GROUPS.items():
        for ids, check in checks:
            if wanted and group not in wanted and check.__name__ not in wanted:
                continue
            try:
                evidence = check()
            except Exception as error:  # noqa: BLE001 — one broken check must not stop the run
                failed += 1
                if not isinstance(error, CheckFailed):
                    traceback.print_exc()
                evidence = {sc: (False, f"{type(error).__name__}: {error}") for sc in ids}
            for sc in ids:
                result = evidence.get(sc, (False, "check returned no evidence"))
                ok, text = result if isinstance(result, tuple) else (True, result)
                record(sc, ok, text, SIMULATED.get(group, "fake engine"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
