# Adding a chart type

This page is the one place that says how to add a Datawrapper chart type as a new
chart class, or give an existing class new settings. It is written for people and for
AI assistants. An assistant can load it through the `new-chart-type` skill in
`.claude/skills/` (if your checkout has it). The details of each check live in
[Design notes](design-notes.md) and `tests/README.md`; this page puts them in order.

The aim is that a new class is built from real charts, saves what Datawrapper itself
saves, draws what Datawrapper draws, and cannot skip any check without a test failing.

## Before you start

1. **Pick the type.** Run the offline comparison. It needs no token and no network:

   ```bash
   uv run python scripts/compare_chart_types.py
   uv run python scripts/compare_chart_types.py --type d3-dot-plot
   ```

   The first command lists every Datawrapper chart type without a class, the class it is
   closest to, and how many of its default settings are new. The second shows one type in
   detail: the settings it shares with that class, the new ones, and the ones the class
   has that the type lacks. The [triage table](#which-types-are-left) below is that
   output.
2. **Read Datawrapper's own definition.** The saved copy of what Datawrapper gives a new
   chart of each type is `tests/fixtures/datawrapper_default_settings.json`. Look up your
   type under `types`, then `defaultMetadata`. Those are the settings to model.
3. **Get example charts.** Samples come from the charts Datawrapper itself publishes on
   its [Academy](https://www.datawrapper.de/academy) and chart example pages, so nothing
   is invented. Ask the maintainer for example chart ids (five characters, found in the
   page's embed code as `datawrapper.dwcdn.net/<id>/`), and whether scripted fetching and
   reuse of those charts are allowed. You need no token for this.
4. **Ask about credits.** Live checks spend Datawrapper API credits. Ask the maintainer
   how many charts you may create before you start.
5. **Make a tracking issue** that says in plain words what the class will do, and one
   sub-issue per group of settings if the work is large.

## The steps, in order

Work in small branches that stack: each branch starts from the tip of the one before it
and adds one group of settings. Run `make check`, `make test`, `make doctest`,
`make type-regression`, `make docs-check` and `make manifest-check` before each push
(`git add` new files first, or `manifest-check` calls them missing).

Two checks cannot pass until a class exists: a sample folder with no class fails
`test_every_sample_folder_is_covered`, and a registered class with no docs page fails
the contract check. So the samples branch is red on its own (open it together with the
class branch), and the class branch must already include the docs page. Later branches add
settings that need live evidence, then the changelog and the mentions in the README and
other docs.

### 1. Capture samples

Capture at least four published examples per type. One must have annotations and one
must use non-default key settings (custom colors, ranges, ticks or sorting).

```bash
uv run python scripts/capture_sample.py CHART_ID FOLDER NAME --dry-run
uv run python scripts/capture_sample.py CHART_ID FOLDER NAME
```

Name each sample after what the chart shows, in lower case with dashes (`nuclear-power`).
`FOLDER` is the class name in lower snake case without "Chart" or "Plot" (a class
called `GroupedBarChart` uses `grouped_bar`); the script warns that it is a new folder. The script removes
account identifiers, writes `<name>.json` and `<name>.csv`, and adds the sample to
`tests/samples/manifest.json` with its source link. Check the manifest entry's `exercises`
block (annotation counts and key settings), and add a row for the folder to the table in
`tests/samples/README.md`. Rules and the fallback for unpublished charts are in
`tests/samples/README.md`.

### 2. Start the class from the closest one

Copy the class that `compare_chart_types.py --type ID` names into a new file, rename it,
and change what differs. Copy; do not subclass. A subclass cannot drop settings the type
lacks, would need the same `chart_type` override comment anyway, and
`isinstance(chart, BarChart)` would then be true for the new type.
`StackedBarChart` is a copy for the same reasons.

The "new" list is your work. Do not trust the "missing" list as a list to remove: the
saved definition is incomplete, and real samples can use settings it omits (grouped bars
use `sort-bars`, `swap-labels` and `show-category-labels`). Keep what the samples use,
and drop the rest only after `sample_coverage.py` and the round-trip tests agree. A setting
that some samples have and others lack should be `bool | None = None` and written only
when set; a plain default makes the round trip invent the key.

Check the sample annotations' `position` keys. If they differ from `TextAnnotation`
(for example `rowIndex` and `rowOffset` with no `y`), write a small subclass like
`ArrowTextAnnotation`, and keep the entry's `id` if Datawrapper saves annotations as a
list with ids inside.

Files to touch, found by the checks that fail otherwise:

- `datawrapper/charts/<name>.py`, `datawrapper/charts/__init__.py` and
  `datawrapper/__init__.py` (both `__all__` lists, and any annotation class), and
  `CHART_CLASSES` in `datawrapper/charts/registry.py`. From then on the contract checks run.
- `tests/doctest_modules.txt` (the new module), `tests/unit/test_sample_coverage_floor.py`
  (`PINNED`), `tests/unit/test_default_settings_parity.py` (`LIBRARY_ONLY_COUNTS`, and
  `KNOWN_DIFFERENCES` only with live evidence), `tests/unit/test_sizes_own_height.py` and
  the sentence in `docs/user-guide/exporting.md` if the type sizes its own height, and
  `tests/integration/test_all_fields_roundtrip.py` if the class has its own annotation
  class.
- `docs/user-guide/api/chart-classes.rst` and `models.rst`, the docs page, `docs/index.md`.
- A line in `tests/functional/test_chart_factory.py` that `get_chart` returns the class.

The `Any` limit in `tests/unit/test_ratchets.py` only goes down, and its pinned number is
the baseline every chart class now meets: a new class adds none. Use exact types where you
can. Type settings dictionaries as `JsonObject` (a dictionary of JSON values, from
`datawrapper.charts.base`), read them with `SettingsReader` in `deserialize_model`, and
write them through `writable_section`. Return `JsonObject` from `serialize_model()` and `InitData` from `deserialize_model()`. Do not write `dict[str, Any]`, and do not make an
alias of it: a test fails on both. "Typed settings" in `docs/user-guide/design-notes.md`
has a short example.

### 3. Build in groups of settings

Order the work by group (data columns, then sorting and ranges, then labels and
colors, then annotations). One branch per group. Do not try to model everything at once.

### 4. Round-trip tests and coverage

```bash
uv run python scripts/sample_coverage.py --list
make test
```

The coverage report lists the settings your samples use that the class does not model.
The round-trip tests read each sample, write it back, and list every difference. Fix
each, or explain it in the known-differences lists in
`tests/integration/test_roundtrip_samples.py`. New classes should need no exceptions.
Pin the class's numbers in `tests/unit/test_sample_coverage_floor.py`.

### 5. Defaults parity

Add the class to the class lists in `tests/unit/test_default_settings_parity.py`. If the
type is missing from the saved copy, refresh it (needs a token, reads only, no credits):

```bash
uv run --env-file .env python scripts/refresh_default_settings.py
```

For each difference, change the library default to match Datawrapper's definition. Only
if the way an empty value is written differs, or the definition does not match what is
drawn, prove it with a live check (below) and add an entry with a plain reason to
`KNOWN_DIFFERENCES`. A new class should need few or none. A listed difference that goes
away must be removed. Then run `scripts/live_check_defaults.py` for the class: it must say
SAME (a chart saved with the library's defaults draws the same as one with nothing
saved); if it says DIFFERENT it names the setting to fix. For grouped bars it caught
`show-color-key`, which the definition says is on but Datawrapper draws off.

### 6. Live checks and the evidence rule

**A setting is added only if a real sample uses it, or a live render shows it changes
the picture.** A setting that draws the same with and without it does not belong in the
library. With a token in your environment:

```bash
make live-credits
uv run python scripts/live_check_defaults.py BarChart
uv run python scripts/live_check_settings.py scripts/examples/live_cases_example.json
make live-strays
```

- Reuse one chart. Change its settings and draw it again; do not make a chart per case.
  `live_check_defaults.py` makes 1 chart if SAME and 2 if DIFFERENT; `live_check_settings.py`
  makes 1 per case file; `make live-credits` also makes 1. The scripts delete their charts.
- A case file can change only `visualize` settings (not `axes`), and its baseline must hold
  every key a case sets, including each inner key of an object such as `color-category`.
- A setting that a real sample uses is kept even if a live render shows no change on your
  data (note it in the pull request); a setting with no sample and no visible change is
  dropped (grouped bars: `axis-label-format`).
- Stay inside the budget the maintainer gave you (the default is 3 charts a session, never
  more than 20).
- Stop at the first 402 ("Insufficient API credits"). Do not retry.
- Never print or save the token.
- Run `make live-strays` at the end. Add `LIVE_ARGS=--delete` to remove leftovers.

### 7. Docs, exports and notes

- `docs/user-guide/charts/<name>-charts.md` (or `-plots.md`). It starts with the title
  and a one-sentence description, then "A simple example" as the first `##` section,
  then your detailed example (under "A detailed example"), "The data", "Key settings"
  and "Reference". Copy a neighbor. Examples run with `make docs-examples`.
- The simple example is one `python` block of about 15 lines (the check fails above 20)
  with `import pandas as pd` and `import datawrapper as dw`, a few rows of data written
  inline as a DataFrame (no download, no `read_csv`, no files), the chart built with a
  title, the data and at most one or two telling settings, and `chart.create()` at the
  end. Put one plain sentence under the heading saying what it shows. Pick a tiny story
  of its own, not the one in the detailed example. The docs checker must run it, not
  skip it.
- By convention (not a test, because it needs the maintainer's Datawrapper account and
  credits), the simple example has a real published chart embedded right under its code
  block, after the sentence "The chart this code makes:". Make it from the very code
  shown: run the block text from the page with `exec` while `DATAWRAPPER_ACCESS_TOKEN`
  is set, call `chart.publish()` on the resulting `chart` (the docs code itself stops
  at `chart.create()`), look at an exported PNG to check the chart is sensible, then
  paste `chart.get_iframe_code()` onto the page in the same style as the detailed
  examples. Keep these charts in the account (no "safe to delete" titles, no deleting)
  and make one per page, reusing it if you have to fix the example. For a new chart
  type, ask the maintainer to run it or to provide credits.
- Add the page to the toctree in `docs/index.md`. Name the class where chart classes are
  listed in `README.md`, `design-notes.md` and `chart-operations.md`.
- Add an `autoclass` entry to `docs/user-guide/api/chart-classes.rst`.
- Add a changelog entry under `Unreleased` in `CHANGELOG.md`.
- If the change can break existing code, add a note to `docs/user-guide/upgrading.md`.

## Definition of done

The contract checks (`tests/unit/test_chart_class_contract.py`) and limits
(`tests/unit/test_ratchets.py`) enforce most of this. Tick every line.

- [ ] Registered in `CHART_CLASSES`, under the type string its `chart_type` field accepts.
- [ ] Exported from both `datawrapper` and `datawrapper.charts` (`__all__`).
- [ ] At least four samples in `tests/samples/<name>/`, each with `.json` and `.csv`,
      real data (not `"0-0"`), listed in `manifest.json` with a source link.
- [ ] One sample has annotations; one has non-default key settings.
- [ ] Sample round trips and the every-setting round trip pass with no new exceptions.
- [ ] Sample coverage numbers pinned; no setting a sample uses is left unmodelled
      without a reason in the pull request.
- [ ] Defaults parity passes; every `KNOWN_DIFFERENCES` entry has a plain reason and a
      live check behind it.
- [ ] Every setting passes the evidence rule.
- [ ] Docs page with "A simple example" (first section: about 15 lines, a few rows of
      data written inline, runs offline), "The data", "Key settings" and "Reference";
      `autoclass` entry.
- [ ] `tests/type_checking/test_type_rules.py` covers the class; the number of `Any`
      type hints in `datawrapper/charts` did not go up (the pinned count is the baseline; see the limit above).
- [ ] Doctests pass, and the module is in `tests/doctest_modules.txt` if it has `>>>`.
- [ ] Changelog entry; upgrade note if breaking.
- [ ] No strays left in the Datawrapper account, and no token in any file or log.
- [ ] `make check`, `make test`, `make doctest`, `make type-regression`,
      `make docs-check`, `make manifest-check` and
      `uv run pre-commit run --all-files` all pass.

## Shaping the pull requests

- One small branch per group of settings, stacked on the one before. Open each as its own
  pull request against the one below it.
- The description says what was missing, what was added, the live evidence (which charts
  were drawn and what the picture did), and how you verified it (the commands above).
  Name the Datawrapper example page each sample came from.
- End with `Part of #N` on every pull request except the last, and `Fixes #N` on the last.
- Maintainers merge. Do not merge your own pull request.
- Keep dependency updates and unrelated refactors out of these branches.

## Which types are left

From `uv run python scripts/compare_chart_types.py` (16 types, closest class first).
"Overlap" is the share of default settings in common with the closest class; "new" is how
many settings the type has that the class lacks.

| Datawrapper type | Closest class | Overlap | New |
| --- | --- | --- | --- |
| `d3-dot-plot` | `ArrowChart` | 77% | 1 |
| `stacked-column-chart` | `ColumnChart` | 69% | 5 |
| `d3-bars-split` | `BarChart` | 69% | 4 |
| `grouped-column-chart` | `ColumnChart` | 67% | 2 |
| `multiple-lines` | `MultipleColumnChart` | 65% | 7 |
| `d3-range-plot` | `ArrowChart` | 65% | 6 |
| `d3-bars-bullet` | `BarChart` | 59% | 1 |
| `d3-multiple-pies` | `ArrowChart` | 12% | 7 |
| `d3-multiple-donuts` | `ArrowChart` | 12% | 9 |
| `d3-pies` | `ArrowChart` | 12% | 9 |
| `d3-donuts` | `ArrowChart` | 11% | 11 |
| `election-donut-chart` | `ColumnChart` | 8% | 5 |
| `d3-maps-symbols` | `ScatterPlot` | 7% | 22 |
| `d3-maps-choropleth` | `ScatterPlot` | 3% | 16 |
| `locator-map` | `ColumnChart` | 0% | 0 |
| `tables` | `ColumnChart` | 0% | 20 |

Recommended order:

1. **Done (the pilot): `d3-bars-grouped`** as `GroupedBarChart`. Its lessons are folded
   into this page.
2. **Next: `d3-dot-plot`**, close to `ArrowChart` with one new setting.
3. Then the types above 59 percent: stacked and grouped columns, split bars, bullet bars,
   range plot and multiple lines. Each is a variation on a class we have.
4. Pies, donuts and the election donut share about a tenth of their settings with
   anything we have. They are real new work; plan them as their own projects.
5. Maps (`d3-maps-choropleth`, `d3-maps-symbols`, `locator-map`) and `tables` are
   separate efforts with their own pull requests. `locator-map` has no default settings
   in the saved copy, so the comparison says nothing about it.
