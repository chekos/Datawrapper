# Test samples

These are saved Datawrapper charts that the tests read. A test builds a chart class
from each one, writes it back out, and checks that nothing was lost or changed. That
is how we find settings the library does not yet understand.

## Where they come from

The samples are real chart exports taken from Datawrapper's own Academy and chart
example pages. We chose them because Datawrapper treats them as worth showing to
everyone. Nothing in them is invented, with one exception: `multiple_column/y-grid-ticks`
is a small hand-written file made for a y-grid test (its chart ID is `xxxxx`).

## How they were captured

The maintainer copied an example chart into their own Datawrapper account so it
could be opened in the editor. From the chart's editing page (a URL like
`https://app.datawrapper.de/edit/xyxy12/visualize`) the
[Datawrapper JSON bookmarklet](https://github.com/palewire/datawrapper-json-bookmarklet/)
([docs](https://palewi.re/docs/datawrapper-json-bookmarklet/)) opens
`https://app.datawrapper.de/api/v3/collaboration/charts/<chart id>` in a new tab. That
page shows the chart's configuration as JSON, and the page was saved as the sample.

Things to know about that page:

- It belongs to the Datawrapper app itself, which the editor uses. An ordinary API
  token gets a 401 "Session not found" from it, so it only works in a browser where
  you are logged in. Samples cannot be fetched with the API token.
- It is not part of Datawrapper's documented public API, so its shape can change.
- We did not record the source URL of each existing sample.

## What is in each file

Each chart is two files in a folder named for the chart class:

- `<name>.json` is the capture. `chart.crdt.data` is the chart as the API describes
  it (type, title, language, `metadata`, and so on). Tests read exactly that part. The
  rest (`timestamps`, `pathsToItemArrays` and `clock`) is kept as captured.
  The `data` key sits beside `chart`. In 30 of the 31 files it holds only the
  placeholder `"0-0"`, not the table. The only file whose `data` is a real table is
  `multiple_column/y-grid-ticks.json`.
- `<name>.csv` is the chart's table, so the data is kept apart from the settings.

`tests/utils/roundtrip.py` (`sample_names`, `load_sample`) finds samples by looking
for `*.json` in a folder, and reads `chart.crdt.data` from it. The table comes from
the `.csv` beside it when there is one, and from the JSON's `data` key otherwise
(only `bar/european-turnout`, which has just the placeholder). Other tests read the
`.csv` files directly.

One exception: `bar/european-turnout.json` has no `.csv`. Its tests
(`tests/integration/test_sample_charts.py`, `test_chart_get_method.py` and the round
trip test) do not need one: the round trip only checks settings, and the `get()` test
supplies a two-row table written inside the test. We do not have the real table, so we
did not invent a file.

## What each folder holds

| Folder (chart class) | Samples | Notes |
| --- | --- | --- |
| `area` (`AreaChart`) | migration, plastic, population, tate | Text annotations on all four (6, 6, 6 and 1). Range annotations on migration (2), plastic (1) and population (1). |
| `arrow` (`ArrowChart`) | babies, english, ev, inequality | Text annotations on babies (1), english (3) and ev (4); range annotations on english (3). inequality has none. |
| `bar` (`BarChart`) | european-turnout, happiness-scores | No annotations. happiness-scores has overlays. european-turnout has no `.csv` (see above). |
| `column` (`ColumnChart`) | claims, payrolls, unemployment | No annotations. unemployment uses the `en-AP` language setting. |
| `line` (`LineChart`) | cigarettes, covid, crypto, land-temps | Text annotations on cigarettes (4) and covid (4); range annotations on covid (2) and crypto (1). land-temps has none. covid uses `en-IE`. |
| `multiple_column` (`MultipleColumnChart`) | jobs, population, social-media, uk-spending, y-grid-ticks | population has text (5) and range (2) annotations; uk-spending has 3 text annotations and custom ticks. y-grid-ticks is the hand-written one. |
| `scatter` (`ScatterPlot`) | automation, elements, german-students, life-expectancy, policy-poll | Text annotations on automation (4), german-students (2), life-expectancy (6) and policy-poll (4). No range annotations. |
| `stacked_bar` (`StackedBarChart`) | candy, capitals, media-trust, sugar | No annotations. |

## Rules for new samples

- Copy samples from Datawrapper's own published examples, and say which one in the
  pull request.
- Remove account identifiers before committing.

Today the existing samples are not clean. All 31 still carry an `authorId`, 29 carry
an `organizationId`, and they also carry workspace, folder and `publicUrl` fields.
A script that captures a sample and cleans it, plus a list of where each sample came
from, are planned in
[issue #665](https://github.com/chekos/Datawrapper/issues/665). The existing
sample files are left alone until then.
