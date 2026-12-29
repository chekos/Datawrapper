# Upgrading

This page lists the changes in 3.0.0 (since 2.1.0) that can affect code you
already have. The [changelog](../changelog.md) has the complete list.

The changes come in three groups: [what you must change](#what-you-must-change) so
your code keeps working, [what looks different](#what-looks-different) in charts you
build or save, and [what is new](#new). If you add chart types to the library, see
[for people who add chart types](#for-people-who-add-chart-types).

## What you must change

### Python 3.11 or newer is required

Python 3.10 is no longer supported. The package is tested on Python 3.11, 3.12, 3.13 and
3.14. On Python 3.10, `pip` keeps installing 2.1.0.

### Settings with a fixed list of choices now reject other text

Before, a setting that has a fixed list of choices accepted any text, and Datawrapper
quietly ignored what it did not know. Now the chart raises `ValueError` as soon as you
build it. The same goes for numbers outside their range and for ranges that do not have
exactly two values.

```python
# Before: accepted, and the grid setting did nothing
chart = dw.ColumnChart(title="...", data=data, y_grid="sometimes")

# Now: ValueError. Pick one of the real choices
chart = dw.ColumnChart(title="...", data=data, y_grid="lines")
```

What is checked:

- **Choices:** `x_grid`, `y_grid`, `y_grid_labels`, `y_grid_label_align`, `x_grid_all`,
  `value_label_alignment`, `value_labels_placement`, `show_value_labels` (column and
  multiple column charts), `StackedBarChart.value_label_mode`, and on `ScatterPlot`
  `x_position`, `y_position`, `x_grid_lines`, `y_grid_lines`, `size`, `fixed_shape` and
  `regression_method`.
- **Numbers:** `opacity` and `area_opacity` must be between 0 and 1 (this includes bar
  overlays and line symbols), `bar_padding` at least 0, and `grid_column` and
  `grid_column_mobile` at least 1.
- **Ranges:** `custom_range`, `custom_range_x`, `custom_range_y`, `x_range` and
  `y_range` must hold exactly two values, or none.
- **Export logo:** `export_png()`, `export_pdf()` and `export_svg()` accept `"auto"`,
  `"on"` or `"off"` for `logo`, and nothing else.
- **Annotation positions:** `x` and `y` on text annotations and `x0`, `x1`, `y0` and
  `y1` on range annotations take a number or text such as `"2024-01-01"`. A date object
  or anything else that cannot be sent as JSON is rejected right away.

**What to do:** run your charts once and fix any `ValueError`. The message names the
setting and the choices it accepts. Settings that take your own text or a column name,
such as `StackedBarChart.sort_by`, `ScatterPlot.shape` and the format fields, are not
checked.

### `StackedBarChart.sort_ranges` is gone

The setting was never sent to Datawrapper, so it did nothing. Passing it now gives the
usual "unrecognized field" warning and is ignored.

```python
# Before: no effect
chart = dw.StackedBarChart(title="...", data=data, sort_ranges=True)

# Now: use the settings that do sort a stacked bar chart
chart = dw.StackedBarChart(title="...", data=data, sort_bars=True, sort_by="Total")
```

`ArrowChart.sort_ranges` is unchanged.

### `StackedBarChart.range_value_labels` is gone

The setting had no effect on a stacked bar chart. Datawrapper lists `range-value-labels`
only for arrow and range plots, and a live check found that every value drew the same
picture as leaving it empty (#832). Passing it now gives the usual "unrecognized field"
warning and is ignored. There is nothing to change except removing the argument. A
chart you load with `get()` that holds the key still saves it back, because the
original settings are kept in `raw_metadata`. To send the key on a new chart anyway, put
it in `raw_metadata`:

```python
# Before: no effect
chart = dw.StackedBarChart(title="...", data=data, range_value_labels="total")

# Now: nothing to do. To still send the key, use raw_metadata
chart = dw.StackedBarChart(
    title="...",
    data=data,
    raw_metadata={"visualize": {"range-value-labels": "total"}},
)
```

### Settings Datawrapper ignores are gone

Live render tests found that these settings never changed the picture, so they were
removed. Passing one now gives the usual "unrecognized field" warning and is ignored.
Charts you load with `get()` keep working: the matching keys in Datawrapper are simply
not read or written back.

| Chart | Removed | Use instead |
| --- | --- | --- |
| `MultipleColumnChart` | `plot_height_mode` | `grid_row_height_mode` |
| `MultipleColumnChart` | `plot_height_fixed` | `grid_row_height` |
| `MultipleColumnChart` | `plot_height_ratio` | `grid_row_height_ratio` |
| `MultipleColumnChart` | `label_colors` | Nothing. Datawrapper never used it. |
| `MultipleColumnChart` | `label_margin` | Nothing. Datawrapper never used it. |
| `ArrowChart` | `y_grid` | Nothing. Datawrapper never used it. |

```python
# Before: no effect on the picture
chart = dw.MultipleColumnChart(title="...", data=data, plot_height_fixed=200)

# Now: set the height of the rows
chart = dw.MultipleColumnChart(
    title="...", data=data, grid_row_height_mode="fixed", grid_row_height=200
)
```

`y_grid` on the other chart types, including `MultipleColumnChart`, is unchanged.

### `get()` raises the package's own errors

`get()` now raises `FailedRequestError` or `InvalidRequestError` where it used to raise
a bare `Exception`, and a reply without a chart type is an `InvalidRequestError` instead
of an `AssertionError`. Both are still ordinary `Exception`s, so `except Exception`
keeps working.

```python
# Before
try:
    chart = dw.BarChart.get("abc12")
except Exception as error:
    ...

# Now: you can catch just the problems you expect
from datawrapper import FailedRequestError, InvalidRequestError

try:
    chart = dw.BarChart.get("abc12")
except (FailedRequestError, InvalidRequestError) as error:
    ...
```

If you caught `AssertionError` to detect a reply without a chart type, catch
`InvalidRequestError` instead. (`get_chart()` checks the type itself first and raises
`ValueError` for a chart with no type, as before.)

`publish()` follows the same rule: a failed request raises `FailedRequestError` or
`InvalidRequestError` instead of a bare `Exception`, and every error carries the
original problem as its cause. `except Exception` still works.

The legacy client's `update_my_account()`, `update_my_settings()`, `update_workspace()`,
`update_workspace_team()`, `update_user()` and `update_settings()` do the same: when the
updates are empty, or a password change is missing its partner, they raise
`InvalidRequestError` instead of a bare `Exception`.

`Datawrapper.get_workspace_team_members` is refused by Datawrapper when you call it with
an API token (the answer is a 401 "Session not found": the endpoint only works for a
logged-in website session). It now raises `InvalidRequestError` with a plain message
that says so, and `FailedRequestError` has a `status_code`. Nothing you could do with an
API token worked before, so there is nothing to change except any `except` clause that
relied on the old error type.

### `get_chart()` returns `TableChart` for tables

A table used to load as a plain `BaseChart`, with a warning. It now loads as a
[TableChart](charts/table-charts.md). Code that tests `type(chart) is BaseChart` will no
longer see tables, and settings the class has fields for, such as search, sorting and
column settings, are written from those fields. A change you make to them in
`raw_metadata` is now ignored.

A table also reads its data more carefully. A column is read as numbers only when they
write back as the same text, so a column holding `20.50` and `3.00` is now text:
convert it with `pd.to_numeric` before doing math. New data must still contain the
`sort_by` column. To rename it, set `sort_by = None`, then the data, then `sort_by`.

```python
chart = dw.get_chart("abc12")

# Before: edit the saved settings
chart.raw_metadata["visualize"]["searchable"] = True

# Now: set the field
chart.searchable = True
```

### `get_chart()` returns `LocatorMap` for locator maps

A locator map (`locator-map`) used to load as a plain `BaseChart`, with a warning. It
now loads as a [LocatorMap](charts/locator-maps.md), whose markers are `chart.markers`;
`chart.data` is empty. Code that tests `type(chart) is BaseChart`, or that reads the
marker file from `chart.data`, has to change. Settings the class has fields for are
written from those fields, so a change you make to them in `raw_metadata` is ignored.

### `get_chart()` returns `SymbolMap` for symbol maps

A symbol map (`d3-maps-symbols`) used to load as a plain `BaseChart`, with a warning.
It now loads as a [SymbolMap](charts/symbol-maps.md). Code that tests
`type(chart) is BaseChart` will no longer see these maps, and settings the class has
fields for are written from those fields. A change you make to them in `raw_metadata`
is now ignored. A map that still uses Datawrapper's old radius, cluster or color key
settings is saved with the current ones instead, and a map keeps the text of its data
when it loads.

### `get_chart()` returns `ChoroplethMap` for choropleth maps

A choropleth map (`d3-maps-choropleth`) used to load as a plain `BaseChart`, with a
warning. It now loads as a [ChoroplethMap](charts/choropleth-maps.md). Code that tests
`type(chart) is BaseChart` will no longer see these maps, and settings the class has
fields for, such as the base map, colors and tooltips, are written from those fields. A
change you make to them in `raw_metadata` is now ignored.

A map keeps the text of its data when it loads, so convert a column (for example with
`pd.to_numeric`) before doing math. A map that still uses the old `legend` setting is
saved with the current `legends` setting instead.

```python
chart = dw.get_chart("abc12")

# Before: edit the saved settings
chart.raw_metadata["visualize"]["hide-region-borders"] = True

# Now: set the field
chart.hide_region_borders = True
```

### Saving a table can clear its column and row settings first

Datawrapper keeps whatever a save leaves out. So when a column or row setting that was
saved is gone, or when you give `columns` or `rows` to a table you did not load,
`TableChart.update()` makes two requests: the first clears the saved column or row
settings and the second sends them all. If the second one fails, the earlier settings
are sent back once, and a warning says whether that worked.

**What to do:** if `update()` raises, read the warning, check the table and call
`update()` again.

### `custom`, `raw_metadata` and `transformations` must hold plain JSON

These three settings are now checked when you build the chart, and again when you set
them later. They may hold only what JSON can hold: text, numbers, true or false, `None`,
lists, and dictionaries with text keys. Before, anything was accepted and the problem
only showed up when the chart was sent.

```python
import datetime

# Before: accepted, then failed when the chart was sent to Datawrapper
chart = dw.BarChart(title="...", data=data, custom={"when": datetime.date(2024, 1, 1)})

# Now: pydantic's ValidationError (a ValueError) right away:
#   custom.when: input was not a valid JSON value
# Turn the value into text yourself
chart = dw.BarChart(title="...", data=data, custom={"when": "2024-01-01"})
```

What you will see: a `datetime`, a `date`, a `set` or a DataFrame inside `custom` or
`raw_metadata` raises the error above, and so does a dictionary key that is not text.
A dictionary given as `transformations` is read as a `Transform` object first. Keys it
knows (`column-format`, for example) are checked, and a wrong value under one raises. Keys
it does not know are dropped, with one `UserWarning` ("unrecognized transformations
key(s)") that names them, so a `datetime` stored under an unknown key is not an error but
is also not kept. Charts read from Datawrapper never give this warning, because
Datawrapper may send keys the library does not know.

### `serialize_model()` is typed as a JSON dictionary

Every chart class, `BaseChart` included, now has `serialize_model()` typed as a
dictionary of JSON values. Running code is not affected. If you annotate the result for a
type checker, use `Mapping[str, object]` or `dict[str, Any]`. `dict[str, object]` is
rejected, because a dictionary of JSON values cannot be assigned to it.

```python
from collections.abc import Mapping

settings: Mapping[str, object] = chart.serialize_model()
```

### The install extras `dev`, `test` and `docs` are gone

`pip install "datawrapper[dev]"` (and `[test]`, `[docs]`) no longer adds anything. The
development tools now live in dependency groups. If you work on the library, run
`make bootstrap` from a clone, or `uv sync --all-groups`. Using the library is
unchanged: `pip install datawrapper`. The old `mypy` group is removed, and `ty` 1.0 or
newer is the type checker.

### Columns without a header are called `X.1`, `X.2`

When the data of a fetched chart has a column with no header, it used to be called
`Unnamed: 0` (pandas' name for it). It is now `X.1`, then `X.2` and so on, the names
Datawrapper itself uses in a chart's settings.

**What to do:** if you pick such a column by name, as in `chart.data["Unnamed: 0"]`,
use `chart.data["X.1"]`. A column that really is called `Unnamed: 3` keeps its name.

More in [Working with chart data](chart-data.md#columns-without-a-header).

### A fetched chart keeps the text of its data

`get_chart()` and `get()` on the chart classes no longer let pandas guess the types of
your data. Cells keep the text Datawrapper has, so a code such as `05001` stays
`05001`, and only empty cells count as missing. `update()` uploads that data again, so
saving a chart no longer changes it.

**What to look for:** a column that holds `NA`, `-`, values padded with spaces or
codes with leading zeros now arrives as text, so arithmetic on it raises an error. A
column of clean numbers is still numeric, but a number can come back written another
way (`20.50` as `20.5`); the chart is drawn the same.

**What to do:** convert the column when you need numbers:

```python
values = pd.to_numeric(chart.data["population"], errors="coerce")
```

`Datawrapper.get()` on a data URL is not affected. More in
[Working with chart data](chart-data.md#the-data-keeps-its-text).

### A new chart gets your team's and theme's footer and logo

A chart created from code used to turn off the logo, "Get the data", the download
buttons and the embed button unless you set them. That overrode the defaults your team
and theme apply to charts made in the editor. Now a setting you do not set is left out,
so the team's and theme's defaults apply.

**What to look for:** a chart made from code may now show a logo, a "Get the data"
link or download buttons that it did not before.

**What to do:** to keep one off, set it to `False`:

```python
chart = dw.BarChart(title="...", data=data, logo=False, get_the_data=False)
```

Charts you fetch with `get_chart()` keep the settings they have. The settings are
`logo` (with `logo_id`), `get_the_data`, `download_image`, `download_pdf`,
`download_svg` and `embed`.

## What looks different

These changes do not break code, but a chart you build or save can look different from
before.

### Defaults now match Datawrapper's own

A chart built in code with default settings used to differ from one started in the
Datawrapper editor. Sixteen defaults now match the editor, so **a chart you build
without setting them looks different**. To keep the old look, pass the old value:

```python
# Before: areas side by side, 80 percent opaque
chart = dw.AreaChart(title="...", data=data)

# Now the same call gives stacked areas at 50 percent opacity.
# To get the old picture, say so:
chart = dw.AreaChart(title="...", data=data, stack_areas=False, area_opacity=0.8)
```

| Chart | Setting | Old default | New default |
| --- | --- | --- | --- |
| `MultipleColumnChart` | `bar_padding` | `30` | `60` |
| `MultipleColumnChart` | `grid_column` (panels across on a desktop) | `2` | `4` |
| `MultipleColumnChart` | `sync_multiple_tooltips` | `False` | `True` |
| `AreaChart` | `area_opacity` | `0.8` | `0.5` |
| `AreaChart` | `show_color_key` | `False` | `True` |
| `AreaChart` | `stack_areas` | `False` | `True` |
| `AreaChart` | `area_separator_color` | `"#4682b4"` | `0` (use the area's own color) |
| `LineChart` | `connector_lines` | `False` | `True` |
| `LineChart` | `value_label_colors` | `False` | `True` |
| `ArrowChart` | `sort_by` | `"end"` | `"start"` |
| `ArrowChart` | `thick_arrows` | `True` | `False` |
| `ArrowChart` | `range_value_labels` | `""` | `"start"` |
| `ScatterPlot` | `max_size` | `25` | `10` |
| `ScatterPlot` | `color_outline` | `"#000000"` | `"#fff"` |
| `ScatterPlot` | `size_legend_title_enabled` | `False` | `True` |
| `ScatterPlot` | `size_legend_label_position` | `"below"` | `"right"` |

Settings not in the table are unchanged. Charts you fetch with `get_chart()` keep the
settings they were saved with.

### Scatter plots

- **Sizes now show.** A scatter plot with a size column and no `size` chosen is saved
  with `size="dynamic"`. Before it was `"fixed"`, which hid the sizes. Set
  `size="fixed"` to keep the old result.
- **The y axis is on the left.** `y_position` now defaults to `"left"` (it was
  `"bottom"`), which is what Datawrapper uses.
- **The point shape now takes effect.** `fixed_shape` is saved under the key
  Datawrapper reads (`fixed-symbol`). Before, it was saved under one Datawrapper
  ignores, so a shape you set was never drawn. A chart that sets `fixed_shape` will now
  show it.
- **Point size matches Datawrapper's.** The new `shape_size_version` setting (default
  `1`) is always saved, so points are drawn at the size Datawrapper itself draws.
- **`size_legend_values` is `None` until you set it.** It was an empty list. It is saved
  as `null`, which is what Datawrapper itself saves, and the picture is the same. Code
  that loops over `chart.size_legend_values` on a chart with none set should check for
  `None` first.

### Multiple column charts: the y-axis labels

`y_grid_labels` and `y_grid_label_align` are now saved under the keys Datawrapper
reads. Before, Datawrapper ignored them, so turning the labels off or moving them did
nothing. `y_grid_labels` defaults to `"inside"`, which is what Datawrapper draws, so an
unchanged chart looks the same, but a chart where you set these now responds:

```python
# Before: no effect. Now the labels move outside the panels.
chart = dw.MultipleColumnChart(title="...", data=data, y_grid_labels="outside")
```

### Column chart grids

`ColumnChart.x_grid` is now saved as `grid-lines-x`, the key Datawrapper reads, so
`"ticks"` and `"lines"` are drawn. `"on"` and `True` mean `"lines"`; `"off"` and
`False` turn the grid off.

### Saving and sharing

- **`forkable` is set when a chart is created, not changed later.** Datawrapper does not
  allow changing `forkable` on an existing chart, so `update()` leaves it out and
  `create()` sets it. The legacy `create_chart()` and `update_chart()` methods now send
  `forkable=False` instead of leaving it out; Datawrapper answers an `update_chart()` that
  asks for `forkable` with an error.
- **A different `access_token` is used.** A token passed on a later call to a chart
  method is now used, instead of the first token being reused.

## Other changes you may notice

- **Removing a setting now sticks.** `update()` removes what you take out of a chart you
  read or saved: an entry in a dictionary (such as one color, label or line), a column
  choice, or a setting set back to `None`. Before, Datawrapper kept the old value.
- **More chart types load as their own classes.** `get_chart()` used to fall back to the
  generic `BaseChart` (with a warning) for chart types the library had no class for. It
  now returns a class for each of these types: `multiple-columns` (`MultipleColumnChart`),
  `d3-bars-grouped` (`GroupedBarChart`), `multiple-lines`, `d3-dot-plot`,
  `stacked-column-chart`, `d3-bars-split`, `grouped-column-chart`, `d3-bars-bullet`,
  `d3-range-plot`, `d3-pies`, `d3-donuts`, `d3-multiple-pies`, `d3-multiple-donuts`,
  `election-donut-chart`, `dual-axis`, `waterfall` and `tables`. Their settings are fields you can
  read and change. Code that tests `type(chart) is BaseChart` to spot an unsupported type
  will no longer see these charts; `isinstance(chart, BaseChart)` still works, because
  every class builds on it.
- **Switched-off connector lines are kept.** On area charts and scatter plots, a text
  annotation that Datawrapper saved with a connector line turned off used to read with
  `connector_line` set to `None`. It is now a `StoredConnectorLine` with `enabled=False`,
  and is written back as stored. The picture does not change. Code that tests
  `annotation.connector_line is None` to mean "no visible line" should also check
  `connector_line.enabled`. (Import it with `from datawrapper import StoredConnectorLine`.)
- **Line chart label margin is kept.** A line chart whose label margin was set in the
  Datawrapper editor (saved as `labelMargin`) now reads it into `label_margin`. Before,
  saving the chart through the library reset it to automatic.
- **Line chart label margin is saved as `labelMargin`.** `LineChart.label_margin` used to
  be written as the deprecated `label-margin` number. It is now written as the
  `labelMargin` object (`custom` true and `size` set to your number; `0` sets `custom` to
  false), and `label-margin` is no longer written. The picture is the same. Code that reads
  `serialize_model()["metadata"]["visualize"]["label-margin"]` should read
  `["labelMargin"]["size"]` instead.
- **Scatter plots keep the old-style tooltip.** `tooltip_legacy` holds the tooltip block
  some charts carry and writes it back exactly. A new chart does not get one.
- **A setting of the wrong kind is ignored when a chart is read.** If Datawrapper sends
  text where a number goes, or `null` where text goes, the field keeps its default and the
  chart loads. Before, some of these stopped the load. For example, a bar chart whose
  `thick` setting is the text `"yes"` loads with `thick_bars=False`, and a scatter plot
  whose `max-size` is `"huge"` loads with `max_size=10`. The JSON the library saves is
  unchanged.
- **Column charts read a text `grid-lines` setting.** Datawrapper's own default is the
  text `"show"`, and a chart saved with it (or `"hide"`, `"off"`, `"ticks"`) used to fail
  with a validation error when fetched. It now loads with `y_grid=True`; only a stored
  `false` turns the grid off.
- **Area chart opacity of 0 is kept** instead of coming back as `0.8`.
- **Settings the library does not model are kept** when you save a fetched chart.
  Before, saving could reset the number formatting under "Describe", switch
  `sharing.auto` off, and drop publish settings such as `edit-in-datawrapper`.
- **Color and grouping flags stay as they were.** `color-by-column` and
  `group-by-column` were switched on whenever a chart had a color map or a grouping
  column, which changed how some charts were drawn. They are now read and written back
  as stored. The bar, column, scatter, arrow, stacked bar and multiple column charts
  have a `color_by_column` setting, and the bar, arrow and stacked bar charts a
  `group_by_column` setting. Charts built in code behave as before.
- **A multiple-column chart keeps its y grid** when you save a fetched chart.
- **Annotations stored with text or decimal numbers** (an opacity of `"10"`, an offset of
  `-29.5`) no longer stop a fetched chart from being saved.
- **Column number formats are sent** when you create or update a chart.
- **A chart with no data can be fetched.** It comes back with an empty table.
- **Data separated by semicolons, tabs or pipes** can be read, not only commas.

## New

- **More settings:** scatter, column, area, multiple column, stacked bar, bar and arrow
  charts have settings they did not have before, such as overlays and sorting on column
  charts, panel settings on multiple column charts, and axis, label and total settings
  on stacked bar charts. A chart that does not set them looks the same as before. The
  [changelog](../changelog.md) lists each one.
- **Maps:** the new `ChoroplethMap` class builds and edits choropleth maps, with color
  scales, legends, patterns, place labels, an inset map and `check_regions()`, which lists
  the names in your data that are not on the map. See
  [ChoroplethMap](charts/choropleth-maps.md). The new `SymbolMap` class puts symbols,
  spikes or arrows on a base map, with size and color legends, clustering, a search
  box and `check_points()`, which lists the rows that will not be drawn. See
  [SymbolMap](charts/symbol-maps.md). The new `LocatorMap` class puts points, areas,
  lines and arrows on a map of anywhere in the world, with a key and an inset map. See
  [LocatorMap](charts/locator-maps.md).
- **Tables:** the new `TableChart` class builds and edits Datawrapper tables, with
  column and row settings, bars, mini charts and heatmaps. See
  [TableChart](charts/table-charts.md).
- **Grouped bar charts:** the new `GroupedBarChart` class is for Datawrapper's
  `d3-bars-grouped` type. It adds `value_label_visibility` and
  `RowTextAnnotation` notes, placed by `row_index` and `row_offset`. See
  [GroupedBarChart](charts/grouped-bar-charts.md).
- **Arrow annotations:** `ArrowChart` has `text_annotations` and `range_annotations`
  (`ArrowTextAnnotation` and `ArrowRangeAnnotation`), which read and write the shape
  Datawrapper stores for arrow plots.
- **Exports:** `theme` renders an export with another theme, `height="auto"` lets
  Datawrapper size the height, `unit` and `mode` are available, `sizes_own_height`
  tells you which charts size themselves, and `export_variants` makes several sizes in
  one call. See [Exporting charts](exporting.md).
- **Data:** `ChartDataReader` reads chart data, and `Datawrapper` takes an optional
  `data_reader`. See [Working with chart data](chart-data.md).

## For people who add chart types

If you work on the library itself, adding a chart type now has a written procedure and
automatic checks. Start with Adding a chart type (`docs/agents/new-chart-types.md`); the
`new-chart-type` skill in `.claude/skills/new-chart-type/SKILL.md` is the short version
for AI assistants. In short:

- Chart classes are listed once, in `datawrapper/charts/registry.py`. A class added there
  is held to the checks in `tests/unit/test_chart_class_contract.py` and
  `tests/unit/test_ratchets.py` (limits such as the count of `Any` hints, which may only
  go down), and `get_chart()` reads the same list.
- A test compares each class's defaults with Datawrapper's own saved defaults.
- Scripts capture sample charts, report how much of each sample a class understands, and
  compare a new type with the closest class. Other scripts run live checks against the
  real Datawrapper service with a budget of API credits; they are never part of the
  normal test run.

## New requirements

The package now depends on `clevercsv` to guess the delimiter of chart data, and on
`chardet` below version 6 and `regex`, which it needs. The `rich` and
`exceptiongroup` packages are no longer required.
