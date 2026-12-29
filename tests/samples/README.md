# Test samples

These are saved Datawrapper charts that the tests read. A test builds a chart class
from each one, writes it back out, and checks that nothing was lost or changed. That
is how we find settings the library does not yet understand.

## Where they come from

The samples are real chart exports taken from Datawrapper's own Academy and chart
example pages. We chose them because Datawrapper treats them as worth showing to
everyone. Nothing in them is invented, with one exception: `multiple_column/y-grid-ticks`
is a small hand-written file made for a y-grid test (its chart ID is `xxxxx`).

## How the existing samples were captured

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
- We did not record the source URL of each existing sample (the manifest says so).

## What is in each file

Each chart is two files in a folder named for the chart class:

- `<name>.json` is the capture. `chart.crdt.data` is the chart as the API describes
  it (type, title, language, `metadata`, and so on). Tests read exactly that part. The
  rest (`timestamps`, `pathsToItemArrays` and `clock`) is kept as captured.
  The `data` key sits beside `chart`. In 30 of the 31 files it holds only the
  placeholder `"0-0"`, not the table. The only file whose `data` is a real table is
  `multiple_column/y-grid-ticks.json`.
- `<name>.csv` is the chart's table, so the data is kept apart from the settings.
  A locator map has no table. It has `<name>.markers` instead, its marker file (JSON)
  as Datawrapper serves it, and the `data` key of its `.json` is empty so the large
  file is only saved once.

`tests/utils/roundtrip.py` (`sample_names`, `load_sample`) finds samples by looking
for `*.json` in a folder, and reads `chart.crdt.data` from it. The table comes from
the `.csv` beside it. Other tests read the `.csv` files directly.

`bar/european-turnout.csv` was not saved with its settings. It was downloaded later from
the published chart the sample is a copy of.

## What each folder holds

| Folder (chart class) | Samples | Notes |
| --- | --- | --- |
| `area` (`AreaChart`) | migration, plastic, population, tate | Text annotations on all four (6, 6, 6 and 1). Range annotations on migration (2), plastic (1) and population (1). |
| `arrow` (`ArrowChart`) | babies, english, ev, inequality | Text annotations on babies (1), english (3) and ev (4); range annotations on english (3). inequality has none. |
| `bar` (`BarChart`) | european-turnout, happiness-scores | No annotations. happiness-scores has overlays. |
| `bullet_bar` (`BulletBarChart`) | commute-by-travel-mode, olympics-excitement, project-budget-overruns, web-tracking-reach | Text annotations on project-budget-overruns (1) and web-tracking-reach (2). No range annotations or overlays. Sorting on commute-by-travel-mode and project-budget-overruns; project-budget-overruns and web-tracking-reach use thick bars; olympics-excitement groups bars. Captured with `capture_sample.py` from the Datawrapper bullet bar examples and how-to pages; the manifest holds each source link. |
| `choropleth` (`ChoroplethMap`) | antarctic-claims, australian-ages, books-read, internet-use, italian-density, life-expectancy, minimum-wage, passport-power, swedish-spring, thuringia-unemployment, unemployment, voter-turnout | Text annotations on australian-ages (2), internet-use (4), minimum-wage (1), passport-power (5) and swedish-spring (8). Maps have no range annotations. swedish-spring and life-expectancy use an uploaded base map; thuringia-unemployment keeps the older `legend` setting. passport-power was fed by a Google spreadsheet; its two spreadsheet addresses are replaced by `REMOVED`. Captured with `capture_sample.py` from Datawrapper's choropleth examples and how-to pages; the maintainer approved these chart ids and their reuse, and the manifest holds each source link. |
| `election_donut` (`ElectionDonutChart`) | european-parliament-seats, us-house-majority | Only two samples: these are the only election donuts Datawrapper publishes on its own help pages, so the usual four (one with annotations, one with non-default key settings) could not be met. No annotations (the chart type has none). european-parliament-seats sets the grouping, sort order and party colors, and carries leftover settings from a conversion from another chart type, which are kept as saved. Captured with `capture_sample.py` from the Academy election donut how-to page and the pie and donut examples page; the manifest holds each source link. |
| `symbol` (`SymbolMap`) | asian-cities, city-density, city-growth, earthquakes, european-warming, farmers-markets, german-students, marriage-age, new-york-birthplaces, polling-stations, texas-population, us-unemployment | Text annotations on city-growth (1), texas-population (1), us-unemployment (2), european-warming (1), new-york-birthplaces (1) and earthquakes (4). Maps have no range annotations. farmers-markets (2019) keeps the oldest saved forms; marriage-age uses an uploaded base map; earthquakes is fed from a US Geological Survey address. marriage-age was fed by a Google spreadsheet; its two spreadsheet addresses are replaced by `REMOVED`. Captured with `capture_sample.py` from Datawrapper's symbol, arrow and spike map examples, how-to pages and blog; the maintainer approved these chart ids and their reuse, and the manifest holds each source link. |
| `locator` (`LocatorMap`) | amsterdam-sights, belgium, berlin-christmas-markets, berlin-street-trees, camp-fire, circles, hong-kong-money, leaving-africa, liechtenstein-to-trento, los-angeles-population, mount-yotei | Marker files in place of tables. No annotations or key annotations: locator maps have none. Points, areas, lines, arrows and groups; oldest saved forms in liechtenstein-to-trento, the old region highlight in belgium and berlin-christmas-markets, a globe in leaving-africa. Shapes and imported fields come from OpenStreetMap (ODbL), the US Geological Survey and other public agencies, Berlin open data and ITC Trade Map, as each map credits. Every marker file was read for personal details before it was committed. Captured with `capture_sample.py` from Datawrapper's locator map examples and how-to pages; the maintainer approved these chart ids and their reuse, and the manifest holds each source link. |
| `column` (`ColumnChart`) | claims, payrolls, working-hours | No annotations. working-hours uses the `en-AP` language setting. `unemployment.csv` has no settings file; it stays because the documentation of earlier releases loads it. |
| `donut` (`DonutChart`) | land-use-germany-basic, land-use-germany-howto, land-use-germany-labels, trump-tweeting-locations | Donuts have no annotations, so none of the four has any (the annotation lists are empty). trump-tweeting-locations uses the non-default settings: outside labels, no color key, a custom text in the hole and a different hole and donut size. The three land-use samples are Datawrapper's own "Land use in Germany" chart at three stages (versions 1, 2 and 8), with percentages, a color key at the right and the total in the hole. Captured with `capture_sample.py` from the Datawrapper pie and donut examples, how-to and blog pages; the manifest holds each source link. |
| `dot` (`DotPlot`) | energy-emissions, germany-oldest, japan-age, loneliness | Text annotations on japan-age (2). No range annotations. germany-oldest uses `sort-bars`, a shaded range between two columns and flags; japan-age uses flags and a custom range. energy-emissions and loneliness carry leftover line-chart settings, which are kept as saved. Captured with `capture_sample.py` from the Academy dot chart examples; the manifest holds each source link. |
| `grouped_bar` (`GroupedBarChart`) | meat-consumption, motorway-accidents, nuclear-power, social-security, students-ai | Text annotations on nuclear-power (1) and students-ai (2). No range annotations or overlays. nuclear-power and students-ai use `sort-bars`; meat-consumption, motorway-accidents, nuclear-power and students-ai use `rules`. Captured with `capture_sample.py` from the Academy grouped bar examples; the manifest holds each source link. |
| `grouped_column` (`GroupedColumnChart`) | ai-dealmaking, continent-population-share, fifa-revenue, nurses-and-doctors, olympic-gold-medals | Text annotations on ai-dealmaking (2), fifa-revenue (1), nurses-and-doctors (7) and olympic-gold-medals (2); range annotations on fifa-revenue, nurses-and-doctors and olympic-gold-medals (1 each). ai-dealmaking and nurses-and-doctors use `sort-values` with `sort-by`; fifa-revenue and continent-population-share keep the older object form of `color-key`. Captured with `capture_sample.py` from the Datawrapper grouped column examples page; the manifest holds each source link. |
| `split_bar` (`SplitBarChart`) | ai-gender-gap, milk-impact, movie-return, nobel-age, nobel-gender, population-pyramid, social-networks, time-alone | Text annotations on ai-gender-gap (2), nobel-age (2) and nobel-gender (1). No range annotations or overlays. ai-gender-gap, nobel-gender and population-pyramid mirror the bars (`mirror-bars`); milk-impact, movie-return and nobel-age use `independent-scales`; nobel-gender uses `compact-group-labels` and groups. Captured with `capture_sample.py` from the Academy split bar examples; the manifest holds each source link. |
| `line` (`LineChart`) | cigarettes, covid, crypto, land-temps | Text annotations on cigarettes (4) and covid (4); range annotations on covid (2) and crypto (1). land-temps has none. covid uses `en-IE`. |
| `multiple_column` (`MultipleColumnChart`) | jobs, population, social-media, uk-spending, y-grid-ticks | population has text (5) and range (2) annotations; uk-spending has 3 text annotations and custom ticks. y-grid-ticks is the hand-written one. |
| `multiple_donut` (`MultipleDonutChart`) | hydrogen-atoms, married-germans-berliners, meat-dairy-vs-plant-based, nonviolent-campaigns, partners-told-i-love-you, wealth-slices, website-background-loads | No annotations: Datawrapper's multiple donuts have none (the empty annotation lists in the samples are left over from other chart types). hydrogen-atoms and partners-told-i-love-you write a total or chosen row in each hole; wealth-slices has a value label above each donut; website-background-loads is transposed. Captured with `capture_sample.py` from the Academy pie and donut examples page; the manifest holds each source link. |
| `multiple_line` (`MultipleLineChart`) | bike-sales, food-prices, german-age-groups, german-election-results, humanities-degrees, memory-prices, tv-season-wait-times, uk-house-prices | Text annotations on all eight (7, 2, 6, 7, 8, 5, 2 and 1, in the order listed); range annotations on bike-sales (1), german-age-groups (1), humanities-degrees (4), tv-season-wait-times (9) and uk-house-prices (1). bike-sales and memory-prices draw symbols; german-election-results and tv-season-wait-times use step lines; uk-house-prices uses monotone lines with an area fill to a named panel. Captured with `capture_sample.py` from the Academy multiple lines examples page; the manifest holds each source link. |
| `multiple_pie` (`MultiplePieChart`) | married-germans-berliners, monthly-expenses-new-york-vienna, pies-googled-by-state, women-mps-europe | No annotations: Datawrapper's multiple pies chart has no text or range annotations, and none of the four published examples has any. Key settings: all four color by slice (`color-by-column`); monthly-expenses-new-york-vienna and married-germans-berliners set custom slice colors, a left or top color key and custom pie sizes; women-mps-europe sorts slices ascending and ignores five columns; pies-googled-by-state shows ten pies and uses palette numbers. Captured with `capture_sample.py` from the Academy pie and donut examples page and the multiple pies chart page; the manifest holds each source link. |
| `range` (`RangePlot`) | animal-hearing-ranges, berlin-round-trip-prices, berlin-summer-holidays, daylight-saving-opinions, long-research-no-cure, pay-gap-custom-axis, pay-gap-highlighted, pleistocene-to-holocene, uk-student-subjects, vaccine-development | Text annotations on pay-gap-custom-axis (1), pay-gap-highlighted (1), pleistocene-to-holocene (2), uk-student-subjects (6) and daylight-saving-opinions (3); range annotations on pay-gap-custom-axis (1), pay-gap-highlighted (1) and pleistocene-to-holocene (3). The ten samples cover all four `range-color` values, both end shapes, custom axis ends and grid lines, `sort-range` by start and by difference, and the three `range-value-labels` choices. Captured with `capture_sample.py` from the Academy dot and range plot examples and the range plot pages; the manifest holds each source link. |
| `scatter` (`ScatterPlot`) | automation, elements, german-students, life-expectancy, policy-poll | Text annotations on automation (4), german-students (2), life-expectancy (6) and policy-poll (4). No range annotations. |
| `stacked_bar` (`StackedBarChart`) | candy, capitals, media-trust, sugar | No annotations. The table of sugar was corrected from the published chart: three food names with commas had no quotes, and four values were in the wrong column or are not drawn. |
| `stacked_column` (`StackedColumnChart`) | chart-types, government-spending, government-spending-annotated, press-freedom | Text (1) and range (1) annotations on government-spending-annotated. press-freedom has 100 percent stacking (`normalize`), chart-types and government-spending use custom label space and padding. Captured with `capture_sample.py` from Datawrapper's stacked column examples (the how-to guide, the Academy article and the chart type blog posts); the manifest holds each source link. |
| `pie` (`PieChart`) | browser-share, browser-share-blog, land-use-germany, race-relations-poll, race-relations-poll-blog | No annotations, because Datawrapper's pie chart has none. land-use-germany sets a color for every slice, puts the color key on the right with values and leaves the names off the slices; browser-share and race-relations-poll set a base color, the color key on one side and outside labels (browser-share). The two `-blog` samples are the versions published on Datawrapper's blog, which save the older `base_color` key. They also carry settings left over from line charts and donuts, which stay in `raw_metadata`. Captured with `capture_sample.py` from the Datawrapper pie and donut examples, how-to and blog pages; the manifest holds each source link. |
| `dual_axis` (`DualAxisChart`) | cafe-bills-weather, candy-problems, exxon-crash, global-deals, green-hotel-guests, lung-cancer-smoking, nyc-april-warming, nyc-summer-cooling, perth-rainfall-temperature | Text annotations on all nine (2, 2, 1, 1, 1, 1, 2, 3 and 1, in the order listed); range annotations on all but nyc-summer-cooling and perth-rainfall-temperature (cafe-bills-weather has 2, the others 1). Captured with `capture_sample.py` from the Datawrapper dual-axis chart blog post and examples page; the manifest holds each source link. The NASA budget chart (7zhsa, UFyZn) is left out because its data table is read two ways. No class exists yet, so this branch alone cannot pass `make test`. |
| `table` (`TableChart`) | art-museums, card-layout, covid-country-cases, covid-doubling-rate, eu-election-polls, life-expectancy, nintendo-consoles, population-growth, presidential-elections, running-streak, temperature-change, unemployment-rate | No annotation sample, because Datawrapper's tables have no annotations (the annotation entries in nintendo-consoles are left over from an area chart, and are kept as saved). art-museums has search, row numbers, stripes, bars and flags; card-layout saves the older `pagination: true` and uses the phone card layout; five of the samples are heatmaps. Captured with `capture_sample.py` from Datawrapper's table, heatmap and how-to pages; the maintainer approved these chart ids and their reuse, and the manifest holds each source link. |
| `waterfall` (`WaterfallChart`) | fiction-inventory, german-electricity, german-population, hiring-departures, nintendo-cash, revenue-growth | Text annotations on all six (4, 3, 4, 4, 3 and 2, in the order listed); range annotations on fiction-inventory (1), german-electricity (1), german-population (2) and nintendo-cash (1). Captured with `capture_sample.py` from the Datawrapper waterfall chart blog post; the manifest holds each source link. |

## Adding a sample

Samples come from Datawrapper's published example charts, such as the ones embedded on
the [Academy](https://www.datawrapper.de/academy) pages. A published chart has a public
page and a public data table, so you need no login, API token or credits.

1. Find the chart's five-character ID. On an Academy page, the embed code holds it
   (`datawrapper.dwcdn.net/<id>/`).
2. Run the capture script from the repository root:

   ```bash
   uv run python scripts/capture_sample.py CHART_ID FOLDER NAME
   ```

   `FOLDER` is a sample folder such as `bar`, or a new name for a new chart class (the
   script warns you). `NAME` is a short name for the file. Add `--dry-run` to check
   without writing anything, `--out DIR` to write somewhere else, and `--force` to replace
   a sample that exists. The script runs plain `curl` and does not disguise itself. If a
   request is refused, or the page no longer looks as expected, it stops and tells you
   why. Do not work around a refusal.
3. The script writes `<name>.json` and `<name>.csv`, with the same table in both, and
   adds or refreshes the sample's entry in `manifest.json`. Check that
   `git diff` shows only the files you expect. For a locator map it writes
   `<name>.markers` in place of the `.csv`, and the manifest counts the markers of
   each kind. **Read the whole marker file before committing it**: titles, tooltips
   and imported `data` can hold personal details, and every coordinate becomes public.
   Do not add a map that records a private person's movements.
4. Run `uv run python scripts/sample_coverage.py --list` to see which settings the class
   does not model yet, and run the tests.
   The report ignores `null` settings, folds maps named after your data (series, column
   or panel names) to one `*` entry, and counts the two spellings of
   `independentYScales` as one. See "What the coverage report folds" in
   `docs/user-guide/design-notes.md`.

If a chart is not published, copy it into your own account and use the bookmarklet route
described above. That route needs a browser where you are logged in, and its output has to
be cleaned and added to the manifest by hand, so prefer a published example.

## The manifest

`manifest.json` has one entry per sample: the path, chart type, source link, published
version, capture date, number of data rows, and plain facts about what the sample
exercises (text annotations, range annotations, overlays, how many `visualize` settings
hold a value, and notable settings such as custom colors or ranges). Of the samples
captured before the manifest, 25 are copies of a published example: they link to it, but
have no version or date, because we do not know which version was copied or when. Five say
`not recorded` and have no link. A test pins that number so it can only go down: when you
find where one came from, fill it in and lower the number in
`tests/unit/test_sample_manifest.py`.

## Rules for new samples

- Copy samples from Datawrapper's own published examples, and say which one in the
  pull request. The source link is recorded in the manifest.
- Account identifiers must be removed (the script does this and checks it). The chart's
  own public ID is kept, as in the existing samples.
- Keep the real data table beside the settings: the same table goes in the `.csv` and in
  the JSON `data` key. (A locator map keeps its `.markers` file only.)
- Aim for at least four samples per chart type, including one with annotations and one
  with non-default key settings (custom colors, ranges, ticks or sorting).
- A new setting the class does not model will fail the coverage check
  (`tests/unit/test_sample_coverage_floor.py`). Model it, or explain in the pull request
  why not.

Today the 31 existing samples are not clean. All 31 still carry an `authorId`, 29 carry
an `organizationId`, and they also carry workspace, folder and `publicUrl` fields. They
are left alone for now.
