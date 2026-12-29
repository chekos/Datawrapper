---
name: new-chart-type
description: Use when adding a Datawrapper chart type to this library as a new chart class, or when extending an existing chart class with new settings. Needs from the maintainer, before any work, example chart ids from Datawrapper's Academy or chart example pages, and the number of API credits (charts) live checks may spend.
---

# Add a chart type

The full procedure is `docs/agents/new-chart-types.md`. Read it first. This file is the short version for an assistant; it does not replace the page. The checks are explained in `docs/agents/design-notes.md` ("Checks every chart class must pass" and "Checking defaults against Datawrapper"; live checks are in `docs/agents/live-checks.md`).

## Ask the maintainer first

1. Which chart type (or which settings of which class)?
2. Example chart ids from Datawrapper's own Academy or chart example pages (at least four per new type; one with annotations unless the type has none, one with non-default key settings; a rare type with fewer needs the maintainer's written approval and a `GRANDFATHERED_SAMPLE_COUNTS` entry, see the page), and whether scripted fetching and reuse of them are allowed. Do not invent charts.
3. The API credit budget for live checks (how many charts you may create). If none is given, do not run live checks.

## Rules that never bend

- Merge only under the rules in `AGENTS.md` (green CI, no conflict, no open review threads), from the top of a stack. Otherwise leave merging to the maintainer.
- Never print, log or write the token (`DATAWRAPPER_ACCESS_TOKEN`). Do not read `.env` files.
- Stop at the first 402 ("Insufficient API credits"). Do not retry or work around it.
- Reuse one chart for live checks. Run `uv run python scripts/live_find_strays.py` at the end (add `--delete --yes` to remove leftovers).
- Evidence rule: add a setting only if a real sample uses it or a live render shows it changes the picture.
- `--yes` is the guard for spending. Every live script refuses without it (it prints what it would do and sends nothing). Why: a token can reach any `uv run` here because `UV_ENV_FILE` loads the token file, and `env -u DATAWRAPPER_ACCESS_TOKEN` does not stop it; a builder once created a real chart that way while "testing a refusal". Never add `--yes` to a command you were not asked to run live. Test scripts with `--help` or the offline fakes, never with real arguments.
- Builders finish offline and end their report with a ready list: exact command, folder, expected output (`SAME`) and chart count. The lead runs them one at a time and views every PNG.
- Live steps are run by the lead session. A chat approval from the maintainer applies to the lead only, and a subagent's live commands may be denied. Either the lead runs them, or the maintainer adds a permission rule for `scripts/live_*.py` and `scripts/make_example_chart.py`. If a command is denied, stop and ask.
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
   Find ids on the Academy examples page of the type and of its sibling types (a page mixes types: probe every id with `--dry-run`, which prints the type, and keep your type only; also scan the type's "how to" page and blog posts, ignore the demo ids `363df` and `abcde`, and ask the maintainer for ids from a browser when a gallery page loads its examples with JavaScript). Before you build on a sample, check that it loads (empty annotation text, blank first CSV header or a misread tab header: choose another sample), its `transpose` setting, and stale keys left from a chart-type conversion (leave those in `raw_metadata`; the type's own chart script and its `-migrate.js` show which keys are legacy; round charts end up with a low by-field share, which is normal). The page explains each.
   Name samples after what they show (`nuclear-power`). `capture_sample.py` adds only your entries to `tests/samples/manifest.json` and leaves the rest alone. Check `git diff` shows only the files you expect, and add a row to the table in `tests/samples/README.md`. The samples branch cannot pass `make test` alone (no class for the folder yet); `git add` before `make manifest-check`.
3. Start the class by copying the closest one into a new file (copy, do not subclass; see the page). Decide what to keep from the samples, not from the "missing" list: the saved definition is incomplete. If a setting is in some samples only, make it `bool | None = None` and write it only when set (a shared mixin that always writes a flag, like `ColorByColumnMixin`, invents it for samples without it: write it only when set; color maps can hold palette numbers, so use `dict[str, str | int]`). Use the shared annotation models; add a small subclass only if sample annotations place text differently (no `y`; see "position_keys" in the page). Export the class from `datawrapper/charts/__init__.py` and `datawrapper/__init__.py`, and add it to `CHART_CLASSES` in `datawrapper/charts/registry.py`. Do not copy a sibling's annotation classes: reuse the shared ones. Format settings default to `None`. The page has the full "files to touch" list (it is longer than you expect: CHANGELOG, `docs/index.md`, `models.rst`, `exporting.md`, the factory and type-map tests, the all-fields round trip, the sizes test, the sample README and manifest, the parity and coverage tables). A type sizes its own height if it lacks `supportsFitHeight` in `GET /v3/visualizations/<type>` (no token needed). The docs page belongs in this same branch. Type settings dictionaries as `JsonObject` (a dictionary of JSON values, never `dict[str, Any]` or an alias of it), read them with `SettingsReader` in `deserialize_model` and write them through `writable_section` (see "Typed settings" in `docs/agents/design-notes.md`), because the `Any` limit only goes down. Every existing class already works this way, so the pinned count in `tests/unit/test_ratchets.py` is the baseline: a new class must not raise it, and `serialize_model()` must return `JsonObject`.
4. Build one group of settings per branch. After each:
   ```bash
   uv run python scripts/sample_coverage.py --list
   make test
   ```
   Fix every round-trip difference; avoid new known-difference exceptions. Pin coverage in `tests/unit/test_sample_coverage_floor.py`.
5. Defaults: add the class to `LIBRARY_ONLY_COUNTS` in `tests/unit/test_default_settings_parity.py`; match Datawrapper's definition values, but expect the definition to be wrong for padding, color key, background and tick position: run `live_check_defaults.py` early (it must say SAME), find the matching value with one chart, and record a known difference with the evidence. Refresh the saved defaults only if the type is missing (`uv run --env-file .env python scripts/refresh_default_settings.py`, which the maintainer should run if you may not read `.env`). Explain any `KNOWN_DIFFERENCES` entry with a plain reason backed by a live check.
6. Live checks (only with a budget):
   ```bash
   make live-credits
   uv run python scripts/live_check_defaults.py ClassName --yes
   uv run python scripts/live_check_settings.py CASES.json --yes
   make live-strays
   ```
   `scripts/examples/live_cases_example.json` shows the case file format (`visualize` settings only; the baseline must hold every key and inner key a case sets, and should start from what the class itself writes, or Datawrapper may answer the draw with a 500). The defaults check uses 1 or 2 charts, a settings file 1, `live-credits` 1; the scripts delete their charts. A setting a sample uses stays even if a live render shows no change; one with neither is dropped.
7. Look at the picture: render the simple example live (`make live-example LIVE_ARGS="PAGE"`, see the page), view the PNG, and read every sentence on the page against it (grouped columns: rows are the colored bars, columns the clusters, unless `transpose`).
8. Docs: `docs/user-guide/charts/<name>-charts.md` with "A simple example" first (one Python block, about 15 lines, a real public figure about Iowa, never made-up numbers, written inline as `df` and then the chart with its `source_name`; no download; no bare month names in the first column unless a date format is set, or Datawrapper reads them as dates in the current year; the chart may be at most 600 pixels tall at the width the tool draws it, and the tool checks this: about five rows is typical, a chart whose height does not grow with its rows or a table with pagination may use all 99 counties, and there is no row maximum; ends with `chart.create()`; the contract check runs it; by convention, also a real published chart embedded under it, made by `exec`-ing that very block then `chart.publish()`, kept in the account: ask the maintainer to run it or provide credits, see `new-chart-types.md`), then "More examples" (a `gallery-strip` and a link to the gallery, where longer examples go), "The data", "Key settings", "Reference" (older pages are being moved to this layout); add it to `docs/index.md`, with a 512x320 home page picture of the chart without its title or footer at `docs/chart-types/<stem>.png` (see `new-chart-types.md`); add a page to `docs/user-guide/api/charts/` and list it in `docs/user-guide/api/chart-classes.rst`; changelog entry under `Unreleased`; an upgrade note in `docs/user-guide/upgrading.md` if the change breaks existing code.
9. Gallery: at least one example in `docs/gallery/examples/<folder>/` (a test checks it). `scripts/draft_example.py` writes a draft; rewrite it by hand, compare it with `scripts/compare_gallery.py`, and add the class to `FAMILIES` in `scripts/gallery.py`. Publishing makes a chart that stays in the account, so ask the maintainer to approve the number first. Step 8 of `new-chart-types.md` explains each part.

## Shell notes

zsh does not split a list held in a variable: run loops over lists with `bash -c`. `sd -F` with multi-line text silently changes nothing: use a small Python edit.

## Pull requests

One small branch per group of settings, each stacked on the previous. The description says what was missing, what was added, the live evidence, and how you verified it, and names the Datawrapper example page of each sample. End with `Part of #N` (and `Fixes #N` on the last). Open them, and merge only under the rules in `AGENTS.md` (green CI, no conflict, no open review threads, from the top of the stack).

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

Then tick the "Definition of done" list in `docs/agents/new-chart-types.md`, and confirm no stray charts are left (`make live-strays`) and no token appears in any file, log or description.
