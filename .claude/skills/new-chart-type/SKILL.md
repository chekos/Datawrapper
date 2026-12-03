---
name: new-chart-type
description: Use when adding a Datawrapper chart type to this library as a new chart class, or when extending an existing chart class with new settings. Needs from the maintainer, before any work, example chart ids from Datawrapper's Academy or chart example pages, and the number of API credits (charts) live checks may spend.
---

# Add a chart type

The full procedure is `docs/user-guide/new-chart-types.md`. Read it first. This file is the short version for an assistant; it does not replace the page. The checks are explained in `docs/user-guide/design-notes.md` ("Checks every chart class must pass", "Checking defaults against Datawrapper", "Live checks").

## Ask the maintainer first

1. Which chart type (or which settings of which class)?
2. Example chart ids from Datawrapper's own Academy or chart example pages (at least four per new type; one with annotations, one with non-default key settings). Do not invent charts.
3. The API credit budget for live checks (how many charts you may create). If none is given, do not run live checks.

## Rules that never bend

- Never merge a pull request. Maintainers merge.
- Never print, log or write the token (`DATAWRAPPER_ACCESS_TOKEN`). Do not read `.env` files.
- Stop at the first 402 ("Insufficient API credits"). Do not retry or work around it.
- Reuse one chart for live checks. Run `uv run python scripts/live_find_strays.py` at the end (add `--delete` to remove leftovers).
- Evidence rule: add a setting only if a real sample uses it or a live render shows it changes the picture.
- Work in a separate worktree and branch off an up-to-date `main`. Small stacked branches, one per group of settings.

## Phases

1. Pick and understand the type (offline, no token):
   ```bash
   uv run python scripts/compare_chart_types.py --type d3-bars-grouped
   ```
   It names the closest class, shared settings, new settings, and settings to drop. Datawrapper's own defaults are in `tests/fixtures/datawrapper_default_settings.json`.
2. Capture samples from the example ids (published charts; no token):
   ```bash
   uv run python scripts/capture_sample.py CHART_ID FOLDER NAME --dry-run
   uv run python scripts/capture_sample.py CHART_ID FOLDER NAME
   ```
   Check `git diff` shows only the files you expect. See `tests/samples/README.md`.
3. Start the class by copying the closest one. Export it from `datawrapper/charts/__init__.py` and `datawrapper/__init__.py`, and add it to `CHART_CLASSES` in `datawrapper/charts/registry.py`.
4. Build one group of settings per branch. After each:
   ```bash
   uv run python scripts/sample_coverage.py --list
   make test
   ```
   Fix every round-trip difference; avoid new known-difference exceptions. Pin coverage in `tests/unit/test_sample_coverage_floor.py`.
5. Defaults: add the class to `tests/unit/test_default_settings_parity.py`. Refresh the saved defaults only if the type is missing (`uv run --env-file .env python scripts/refresh_default_settings.py`, which the maintainer should run if you may not read `.env`). Explain any `KNOWN_DIFFERENCES` entry with a plain reason backed by a live check.
6. Live checks (only with a budget):
   ```bash
   make live-credits
   uv run python scripts/live_check_defaults.py ClassName
   uv run python scripts/live_check_settings.py CASES.json
   make live-strays
   ```
   `scripts/examples/live_cases_example.json` shows the case file format.
7. Docs: `docs/user-guide/charts/<name>-charts.md` with "The data", "Key settings", "Reference"; add it to `docs/index.md`; add an `autoclass` entry to `docs/user-guide/api/chart-classes.rst`; changelog entry under `Unreleased`; an upgrade note in `docs/user-guide/upgrading.md` if the change breaks existing code.

## Pull requests

One small branch per group of settings, each stacked on the previous. The description says what was missing, what was added, the live evidence, and how you verified it, and names the Datawrapper example page of each sample. End with `Part of #N` (and `Fixes #N` on the last). Open them; never merge them.

## Final self-check

Run, and fix until all pass:

```bash
uv run pytest tests/unit/test_chart_class_contract.py tests/unit/test_ratchets.py tests/unit/test_default_settings_parity.py
make check
make test
make doctest
make type-regression
make docs-check
make manifest-check
uv run pre-commit run --all-files
```

Then tick the "Definition of done" list in `docs/user-guide/new-chart-types.md`, and confirm no stray charts are left (`make live-strays`) and no token appears in any file, log or description.
