# Adding a chart type

This page is the one place that says how to add a Datawrapper chart type as a new
chart class, or give an existing class new settings. It is written for people and for
AI assistants. An assistant can load it through the `new-chart-type` skill in
`.claude/skills/` (if your checkout has it). The details of each check live in
[Design notes](design-notes.md), [live checks](live-checks.md) and `tests/README.md`; this page puts them in order.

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

   Where to look: the Academy "examples" page for your type **and for its sibling types**
   (dot and range plots share "Examples of Datawrapper dot and range plots"; split bars,
   bullet bars, grouped columns and multiple lines each have an examples page under
   `datawrapper.de/docs/`), the docs how-to page, and the blog. One page can mix types: the
   dot plot page had twelve charts and eight were range plots. So probe every id with
   `capture_sample.py CHART_ID FOLDER NAME --dry-run`, which prints the chart's title, type and version, and keep
   only the ids of your type.
4. **Ask about credits.** Live checks spend Datawrapper API credits. Ask the maintainer
   how many charts you may create before you start. Ask separately about the gallery: each
   gallery example is a chart that stays in the account for good.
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
settings that need live evidence, then the changelog and the mentions in other docs.

### 1. Capture samples

Capture at least four published examples per type. One must have annotations (unless the
type has none, see below) and one must use non-default key settings (custom colors, ranges,
ticks or sorting).

**Finding the examples.** Start with the Academy examples page of the type, but expect to
look wider:

- One examples page often mixes several types (the pie and donut page holds 18 charts of
  five types, and only two are pies). Probe every id with `--dry-run`, which prints the
  type, and keep only yours.
- The "how to create a ..." Academy page and Datawrapper's blog posts hold more charts of
  the type. A newer version of a chart you already have is a fair second sample when its
  saved settings differ (the newer pie saves `base_color`, the older `base-color`).
- Datawrapper's own 404 pages come back with content and carry the demo ids `363df` and
  `abcde`. Ignore those ids, and do not take a download for proof the page exists.
- Gallery pages (`/charts/<type>`) load their examples with JavaScript, so a plain download
  holds no ids. Ask the maintainer to open the page in a browser and send the ids.
- **A rare type may have fewer than four published examples** (the election donut has two).
  Stop and ask the maintainer. If they approve fewer, state it openly in a comment above the class,
  the docs page, the changelog and the pull request, add the class to
  `GRANDFATHERED_SAMPLE_COUNTS` in `tests/unit/test_chart_class_contract.py` with the
  reason, and raise `MAX_GRANDFATHERED` for "sample counts" in `tests/unit/test_ratchets.py`
  by one. These are the only places the four-sample rule lives.
- **A type with no annotation controls is exempt from the annotation sample** (pies, donuts,
  multiple pies and multiple donuts have none, and the empty annotation lists in their
  samples are left over from other chart types). Say so in the pull request. Check
  Datawrapper's chart script (below) before you decide a type has none.

```bash
uv run python scripts/capture_sample.py CHART_ID FOLDER NAME --dry-run
uv run python scripts/capture_sample.py CHART_ID FOLDER NAME
```

Name each sample after what the chart shows, in lower case with dashes (`nuclear-power`);
the dry run prints the chart's title so you can choose the name before you capture. The CSV
is saved with plain line endings and a final newline.
`FOLDER` is the class name in lower snake case without "Chart", "Plot" or "Map" (a class
called `GroupedBarChart` uses `grouped_bar`); the script warns that it is a new folder. The script removes
account identifiers, writes `<name>.json` and `<name>.csv`, and adds the sample to
`tests/samples/manifest.json` with its source link. The saved JSON is a document of the
form `chart.crdt.data.metadata` (not `metadata` at the top), which matters when you write a
quick script to inspect a sample. The script adds your entry to the manifest without moving any other entry (a new entry
goes at its sorted place), and trims spaces at the end of CSV lines, so the diff holds only
your samples. Check `git diff` shows just your files and lines. Check the manifest entry's `exercises`
block (annotation counts and key settings), and add a row for the folder to the table in
`tests/samples/README.md`. Rules and the fallback for unpublished charts are in
`tests/samples/README.md`.

Three things to check on every sample before you build on it:

- **Does it load?** Real published charts sometimes fail to load: a text annotation with
  empty text, a blank first CSV header, or a tab-separated header the older reader misreads
  (`test_reader_matches_previous_parser` fails). `capture_sample.py` checks the annotation
  text and runs that same reader check, and refuses the chart with a plain message
  (`--allow-unloadable` overrides it; do not). Do not add a special case or a new
  exception for it. Choose another sample, and drop the broken one before you add the
  manifest entry (dropping it later changes the manifest and the coverage numbers).
- **`transpose`.** Samples differ in `metadata.data.transpose`. An example built from a
  sample must set it too (`transformations={"transpose": True}`), or it draws the other way
  round.
- **Stale keys.** Some old samples carry settings left over from a chart-type conversion
  (a dot plot that began as a line chart still holds `line-symbols`, `y-grid` and so on).
  "Model everything the samples use" is wrong for those. Decide by two questions: does the
  setting change the render (one live check), and does Datawrapper's definition for your
  type list it? If the answer to both is no, leave the key in `raw_metadata` and do not
  add a field. Two quick ways to answer: read the type's own chart script
  (`datawrapper.dwcdn.net/lib/vis/<type>.*.js`, linked from any embed page) and search it
  for the key, and read the type's `<type>-migrate.js` under
  `app.datawrapper.de/lib/plugins/visualizations/static/`, which lists renamed (legacy)
  keys. Round-chart samples are full of stale keys (line chart and donut leftovers), so
  expect a low "by field" share for them (about 30 percent for pies and donuts). That is
  normal, not a gap.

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
when set; a plain default makes the round trip invent the key. Shared mixins can do this
too: `ColorByColumnMixin` writes `color-by-column` always (on when a color map exists), so
samples that have a color map and no flag failed the round trip with an invented key.
Write the flag only when it is set. Likewise a color map can hold palette numbers
(`"Oxygen": 2`), so its type is `dict[str, str | int]`, not `dict[str, str]`.

A copied class also pulls in everything it depends on. Do not copy a sibling's annotation
classes. The shared `TextAnnotation` and `RangeAnnotation` already carry an optional `id`
(kept as read), `y_axis`, the two visibility flags and `is_valid`, and the connector line's
`use_axis_color`; use them. Add a small subclass only for a different position shape (see
below). Copy the closest class's settings, but write
the value Datawrapper stores, not an older class's habit (copying `ColumnChart`'s grid
mixin wrote `y-grid` and `grid-lines: True`, which real samples do not have and the round
trip rejects).

For a format setting such as a tooltip format, a `None` default (written only when set)
avoids a `KNOWN_DIFFERENCES` entry: the definition says `null`, and a default of `''`
would differ. The parity test ignores keys the library leaves out, so a setting with a
non-null definition default that only some samples have can also be `None`.

Check the sample annotations' `position` keys. If they match `TextAnnotation` (an `x` and
a `y`), use the shared class as it is. If they differ, add a small subclass that names the
extra keys in its `position_keys` setting: `RowTextAnnotation` already covers `rowIndex` and
`rowOffset` with no `y` (the dot and range plots use it), and `ArrowTextAnnotation` adds a
`group`. If samples carry a switched-off connector line, set `keep_disabled_connector_line`
on the subclass (`StoredConnectorTextAnnotation` is the one-line example). The shared
`deserialize_model` already uses `cls`, so a subclass needs no override.

Files to touch. Every one of the seven classes added in the first wave had to edit all
of these (the ones marked "if" only when they apply). They are the files that conflicted on
nearly every branch, so expect to merge by hand when branches stack:

- **The class.** `datawrapper/charts/<name>.py`; `datawrapper/charts/__init__.py` and
  `datawrapper/__init__.py` (both `__all__` lists, and any annotation class); `CHART_CLASSES`
  and its imports in `datawrapper/charts/registry.py`. From then on the contract checks run.
  `datawrapper/charts/serializers/color_category.py` only if the samples' `color-category`
  map holds something it rejects (it accepts palette numbers as well as hex text).
- **Samples.** `tests/samples/<folder>/` and `tests/samples/manifest.json` (a JSON file:
  merge it as JSON, never as text), and a row in the table in `tests/samples/README.md`.
- **Tests that name classes.**
  - `tests/doctest_modules.txt` (the new module).
  - `tests/unit/test_sample_coverage_floor.py` (`PINNED` and `PINNED_BY_FIELD`).
  - `tests/unit/test_default_settings_parity.py` (`LIBRARY_ONLY_COUNTS`, and
    `KNOWN_DIFFERENCES` only with live evidence). The count includes every setting a sample
    uses that the definition lacks, and you can only learn it by running the test.
  - `tests/unit/test_sizes_own_height.py` (see "Does the type size its own height?" below).
  - `tests/integration/test_all_fields_roundtrip.py`: a value override for each new settings
    model and annotation class, and the exclusion tuples that name annotation classes
    (and its imports, which ruff wants sorted).
  - `tests/functional/test_chart_factory.py`: a test that `get_chart` returns the class. An
    older test there, and one in `tests/unit/test_chart_factory_type_map.py`, may use your
    type as the example of a type with no class; point it at a type that is never planned
    (`made-up-map`).
  - `tests/utils/roundtrip.py` if the samples store something it does not fold yet
    (for example `independentYScales` saved as plain `true`).
- **Docs.** The docs page, `docs/index.md` (toctree), a page in
  `docs/user-guide/api/charts/` listed in `docs/user-guide/api/chart-classes.rst`,
  `docs/user-guide/api/models.rst` (every annotation or panel class you add; only
  `test_api_docs_cover_exports` catches a miss), and the sentence in
  `docs/user-guide/exporting.md` that lists the classes sizing their own height (if yours does).
  The README does not list chart types, so it needs no change.
- **Home page picture.** `docs/chart-types/<stem>.png` (see step 7).
- **`CHANGELOG.md`**, a new entry under `Unreleased`.

The autoclass blocks in `models.rst` share a tail, so when two
branches add blocks at the same place, close the first block by hand.

The `Any` limit in `tests/unit/test_ratchets.py` only goes down, and its pinned number is
the baseline every chart class now meets: a new class adds none. Use exact types where you
can. Type settings dictionaries as `JsonObject` (a dictionary of JSON values, from
`datawrapper.charts.base`), read them with `SettingsReader` in `deserialize_model`, and
write them through `writable_section`. Return `JsonObject` from `serialize_model()` and `InitData` from `deserialize_model()`. Do not write `dict[str, Any]`, and do not make an
alias of it: a test fails on both. "Typed settings" in `docs/agents/design-notes.md`
has a short example.

#### Does the type size its own height?

`tests/unit/test_sizes_own_height.py` lists the classes whose charts size their own height.
The rule is the opposite of what the name suggests: it is the reverse of `supportsFitHeight`
in Datawrapper's definition. Types **without** `supportsFitHeight` size their own height.
This holds for all the bar-style types, and the dot, arrow and range plots. To check, ask
Datawrapper for the type's definition (a read; it spends no credits) and see whether the key is there.
Use the workspace route, because `GET /v3/visualizations` is deprecated and lists only the types every user
can use. It leaves out types a workspace has early access to, such as `waterfall` and `dual-axis`. The
workspace slug is in `workspaces` on `GET /v3/me`:

```bash
curl -s -H "Authorization: Bearer $DATAWRAPPER_ACCESS_TOKEN" \
  https://api.datawrapper.de/v3/workspaces/SLUG/visualizations/d3-dot-plot | jq 'has("supportsFitHeight")'
```

`false` means the type sizes its own height, and your class goes in the list; `true` means it
has a fixed height. The saved copy of the defaults does not hold this key.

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
Pin the class's numbers in `tests/unit/test_sample_coverage_floor.py` (both the first
two, and the "by field" number).

The report has two measures. "Modelled" counts a setting the class has no field for as
covered, because `raw_metadata` writes it back out. "By field" empties that pass-through
first, so it counts only settings the class itself writes. Judge your class by the "by
field" column: the `--list` output names the settings no field accounts for. A setting a
sample uses and no field covers needs a field, or a reason (a stale key from another
chart type: see the sample checks above).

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

**Expect the definition to be wrong for some settings.** Five classes in a row had a value
in the saved definition that is not what Datawrapper draws when nothing is saved:
`bar-padding` and `series-padding` draw 30, not 60; `show-color-key` draws off; `background`,
the color key, `tick-position` and `base-color2` differed too. Run `live_check_defaults.py`
early, before you write docs. When it says DIFFERENT, find the matching value with one chart
(change the setting, draw again), set the library default to it, and, if that makes the
parity test fail, record a known difference with the evidence (the chart ids and what the
picture did). A class copied from another one often inherits the same wrong value.

### 6. Live checks and the evidence rule

**A setting is added only if a real sample uses it, or a live render shows it changes
the picture.** A setting that draws the same with and without it does not belong in the
library. "No sample uses it" is not enough to leave a setting out: draw it first with
`scripts/local_render.py`, which needs no token or credits. Include a case you know changes
the picture, so that "no change" means something. Then say what you saw in `DECIDED` in
`scripts/check_schema_drift.py`. Run `make schema-drift`: it also tries every value
Datawrapper allows, and lists decisions that are out of date. With a token in your environment:

```bash
make live-credits
uv run python scripts/live_check_defaults.py BarChart --yes
uv run python scripts/live_check_settings.py scripts/examples/live_cases_example.json --yes
make live-strays
```

- Reuse one chart. Change its settings and draw it again; do not make a chart per case.
  `live_check_defaults.py` makes 1 chart if SAME and 2 if DIFFERENT; `live_check_settings.py`
  makes 1 per case file; `make live-credits` also makes 1. The scripts delete their charts.
- A case file can change only `visualize` settings (not `axes`), and its baseline must hold
  every key a case sets, including each inner key of an object such as `color-category`.
  A baseline that leaves out keys the class always writes can make Datawrapper fail to
  draw the chart (a 500 error from the draw call, with no hint which key). Start the
  baseline from what the class itself writes (`chart.serialize_model()["metadata"]["visualize"]`,
  with the names Datawrapper uses) and only then remove or change keys.
- A setting that a real sample uses is kept even if a live render shows no change on your
  data (note it in the pull request); a setting with no sample and no visible change is
  dropped (grouped bars: `axis-label-format`).
- Stay inside the budget the maintainer gave you (the default is 3 charts a session, never
  more than 20).
- Stop at the first 402 ("Insufficient API credits"). Do not retry.
- Never print or save the token.
- Every live script needs `--yes` on its command line and refuses without it. Add it only to
  a command you were asked to run live (a token can reach any `uv run` here, so the flag is
  the guard). Use `--help` to test a command.
- Run `make live-strays` at the end. Add `LIVE_ARGS="--delete --yes"` to remove leftovers.

### 7. Docs, exports and notes

- The class docstring is what AI tools read to choose a chart, so it starts the same way in
  every class: one line that says what the chart shows (`A line chart: how ...`), a
  paragraph that starts "Use it" and names the classes to use instead, and a paragraph that
  starts "Data:". How the class was built goes in a comment above it.
- Copy the first line into the list in `datawrapper/AI_GUIDE.md`.
  `tests/unit/test_ai_guides.py` checks both.

- `docs/user-guide/charts/<name>-charts.md` (or `-plots.md`). It starts with the title
  and a one-sentence description, then "A simple example" as the first `##` section,
  "More examples" (the `gallery-strip` of the class and a link to the gallery), "The
  data", "Key settings" and "Reference". Longer examples go in the gallery, not on the
  page. Older pages are being moved to this layout, so copy `bar-charts.md`. Examples
  run with `make docs-examples`.
- The simple example is one `python` block of about 15 lines (the check fails above 20)
  with `import pandas as pd` and `import datawrapper as dw`, a few rows of data written
  inline (no download, no `read_csv`, no files) as a DataFrame named `df`, then the
  chart built with a title, a `source_name`, the data and at most one or two telling
  settings, and `chart.create()` at the end. Put one plain sentence under the heading
  saying what it shows. The docs checker must run it, not skip it.
- The data is a real, public figure about Iowa (never made-up numbers), and
  `source_name` names where it came from.
- Keep the chart short: it may be at most 600 pixels tall at the width
  `scripts/make_example_chart.py` draws it, and the tool checks this. About five rows is
  typical. A chart whose height does not grow with its rows (such as a map or a scatter
  plot), or a table with pagination, may use all 99 counties. There is no row maximum.
  Read them from `docs/data/iowa-counties.csv`, by its GitHub address, which is the one
  file a simple example may read. It holds the U.S. Census Bureau's 2024 county
  estimates (`co-est2024-alldata.csv`): population, percent change since 2020, and
  births and deaths per 1,000 people.
- Do not put bare month names in the first column, because Datawrapper reads them as
  dates in the current year. If you need months, set a date format.
- By convention (not a test, because it needs the maintainer's Datawrapper account and
  credits), the simple example has a real published chart embedded right under its code
  block, after the sentence "The chart this code makes:". Make it from the very code
  shown: `scripts/make_example_chart.py PAGE --yes` (or `make live-example`) runs the block text
  from the page while `DATAWRAPPER_ACCESS_TOKEN` is set, calls `chart.publish()` on the
  resulting `chart` (the docs code itself stops at `chart.create()`), saves a PNG so you
  can check the chart is sensible, and prints `chart.get_iframe_code()` in the fixed form
  and in the responsive iframe-plus-script form the pages use. Paste the responsive form
  onto the page in the same style as the other pages. Keep these charts in the
  account (no "safe to delete" titles, no deleting) and make one per page, reusing it
  (`--reuse-id`) if you have to fix the example. For a new chart type, ask the maintainer
  to run it or to provide credits.
- **Look at the picture and read the page against it.** Render the simple example live
  (`make live-example LIVE_ARGS="<page>"` runs the block, publishes it, saves the PNG and
  prints the id, address and embed code; `--reuse-id ID` updates a chart you already
  made), look at the PNG, and read every sentence on the page against the
  picture. A page can describe the data backwards and still pass every test: the first
  grouped column page said the rows were the clusters, when rows are the colored bars by
  default and the columns are the clusters (the data step's `transpose` flips it). Only the
  picture showed it. Check the colors, the order, the legend and which way the data runs.
- Add the page to the toctree in `docs/index.md`. Name the class where chart classes are
  listed in `design-notes.md` and `chart-operations.md`.
- Add a picture for the home page at `docs/chart-types/<stem>.png`, where `<stem>` is the
  sample folder name (such as `stacked_bar`). It is 512x320 pixels, under 120,000 bytes,
  and shows the chart without its title or footer. A starting point is
  `chart.export_png(width=512, height=320, plain=True, zoom=1)` on the published example.
  Look at the result, and crop it if it is too tall.
- Add a page to `docs/user-guide/api/charts/` (copy another one) and list it in
  `docs/user-guide/api/chart-classes.rst`.
- Add a changelog entry under `Unreleased` in `CHANGELOG.md`.
- If the change can break existing code, add a note to `docs/user-guide/upgrading.md`.

### 8. Gallery examples

Every chart class has at least one example in the gallery, and a test checks it
(`test_every_chart_class_has_an_example`). Aim for one example for each sample, leaving out
near-duplicates.

1. **Draft it.** This writes a first version from the saved sample:

   ```bash
   uv run python scripts/draft_example.py funnel/sales-pipeline
   ```

   The file is `docs/gallery/examples/<folder>/<name>.py`, with the same folder and name as
   the sample. It is the only copy of the code: the gallery page, the tests and the
   publishing tool all read it.
2. **Rewrite it by hand.** The draft is a list of settings. A reader should be able to
   follow the finished example, so aim for under 80 lines, leave out leftovers and
   defaults, use a loop for repeated settings and comment the interesting ones. It ends
   with `chart.create()`.
3. **Fill in the opening text.** It holds the title, one or two sentences, a link to the
   original and a `Shows:` line. The words `Shows:` may use are listed as `TECHNIQUES` in
   `scripts/gallery.py`. They decide which buttons find the chart and which related charts
   its page suggests.
4. **Compare it with the original.** This lists the settings that differ and draws both
   charts side by side. Look at the picture:

   ```bash
   uv run python scripts/compare_gallery.py funnel/sales-pipeline
   ```

   Fix what is wrong. If a difference is fine, give the reason in
   `docs/gallery/differences.toml`.
5. **Add the class to `FAMILIES`** in `scripts/gallery.py`, which decides where it appears
   on the front page. Put `gallery-strip` under "More examples" on the guide page.
6. **Publish it.** Each new example makes one chart that stays in the account and uses an
   API credit. The maintainer has to approve the number first. With a token set:

   ```bash
   uv run python scripts/publish_gallery.py funnel/sales-pipeline --new --yes
   ```

   It saves the small picture and records the chart in `docs/gallery/published.json`. The
   tests fail for an example that is not published, so publish before merging. Then open
   the live chart and look at it beside the original.

To change an example later, edit its file and set `out_of_date` to `true` for it in
`published.json`. Someone with a token then publishes it again with the same script, without
`--new`, and the live chart is updated in place.

## Who runs the live steps

A chat approval from the maintainer ("go ahead with live checks") applies to the lead
session only. A subagent's or builder's live commands may still be denied by the permission
system, even with credits and a budget. Either the lead session runs the live steps for
everyone (defaults check, example charts, strays), or the maintainer adds a permission rule
that allows `scripts/live_*.py` and `scripts/make_example_chart.py` before the builders start.
If a live command is denied, stop and ask. Do not look for a way around it.

In wave 2 every builder's live commands were denied, so the lead ran them all. Make that
cheap: have each builder finish everything offline and end its report with a ready list for
the lead, one entry per step, with the exact command, the folder to run it in, what it
should print (`SAME`) and how many charts it uses. The lead runs them one at a time
(never in parallel, since they share one account), looks at every exported PNG, and pastes
the evidence into the pull request descriptions.

## Shell notes (zsh)

- A loop over a list held in a variable does not split in zsh (`for p in "a b"` runs once).
  Run loops over lists with `bash -c '...'`.
- `sd -F` with multi-line text silently changes nothing, and `sd` after `&&` over several
  files can do nothing without an error. Use a small Python edit for multi-line
  replacements and check the result with `git diff`.
- A file pattern that matches nothing is an error in zsh. Use `fd` or `find` when a match
  is not guaranteed.
- Do not use `pkill -f` on a test command when other sessions share the machine: it can stop
  their runs.

## Definition of done

The contract checks (`tests/unit/test_chart_class_contract.py`) and limits
(`tests/unit/test_ratchets.py`) enforce most of this. Tick every line.

- [ ] Registered in `CHART_CLASSES`, under the type string its `chart_type` field accepts.
- [ ] Exported from both `datawrapper` and `datawrapper.charts` (`__all__`).
- [ ] At least four samples in `tests/samples/<name>/`, each with `.json` and `.csv`,
      real data (not `"0-0"`), listed in `manifest.json` with a source link.
- [ ] One sample has annotations (unless the type has none; say so in the pull request) and
      one has non-default key settings. Fewer than four samples needs the maintainer's
      written approval and an entry in `GRANDFATHERED_SAMPLE_COUNTS`.
- [ ] Sample round trips and the every-setting round trip pass with no new exceptions.
- [ ] Sample coverage numbers pinned; no setting a sample uses is left unmodelled
      without a reason in the pull request.
- [ ] Defaults parity passes; every `KNOWN_DIFFERENCES` entry has a plain reason and a
      live check behind it.
- [ ] Every setting passes the evidence rule.
- [ ] The simple example was drawn live, the picture was viewed, and the page's
      sentences were read against it.
- [ ] Class docstring says what the chart shows, when to use it and what data it needs, and
      its first line is in `datawrapper/AI_GUIDE.md`.
- [ ] Docs page with "A simple example" (first section: about 15 lines, real Iowa data
      with its source, a chart no taller than 600 pixels, runs offline), "More examples",
      "The data", "Key settings" and "Reference"; `autoclass` entry.
- [ ] At least one gallery example, compared with its original, published with the
      maintainer's approval and looked at live.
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
- Merge only under the rules in `AGENTS.md` (green CI, no conflict, no open review threads), from the top of a stack. Otherwise leave merging to the maintainer.
- Keep dependency updates and unrelated refactors out of these branches.

## Which types are left

Wave 1 (stacked and grouped columns, split bars, dot, range and multiple lines, bullet
bars, #764), wave 2 (pies, donuts, multiple pies, multiple donuts and the election
donut, #788), tables (#747), choropleth maps (#744), symbol maps (#745) and locator
maps (#746) are done. Their lessons are folded into this page. To see what else
Datawrapper offers, run `uv run python scripts/compare_chart_types.py`.
