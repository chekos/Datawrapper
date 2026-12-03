# Upgrading

This page lists the changes in the next release (after 2.1.0) that can affect code you
already have. The [changelog](../changelog.md) has the complete list.

The changes come in three groups: [what you must change](#what-you-must-change) so
your code keeps working, [what looks different](#what-looks-different) in charts you
build or save, and [what is new](#new).

## What you must change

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
`InvalidRequestError` instead.

`publish()` follows the same rule: a failed request raises `FailedRequestError` or
`InvalidRequestError` instead of a bare `Exception`, and every error carries the
original problem as its cause. `except Exception` still works.

`Datawrapper.get_workspace_team_members` is refused by Datawrapper when you call it with
an API token (the answer is a 401 "Session not found": the endpoint only works for a
logged-in website session). It now raises `InvalidRequestError` with a plain message
that says so, and `FailedRequestError` has a `status_code`. Nothing you could do with an
API token worked before, so there is nothing to change except any `except` clause that
relied on the old error type.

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

- **`update()` sends `forkable`.** Before, changing `forkable` on a fetched chart and
  calling `update()` did nothing. The legacy `create_chart()` and `update_chart()`
  methods now send `forkable=False` instead of leaving it out.
- **A different `access_token` is used.** A token passed on a later call to a chart
  method is now used, instead of the first token being reused.

## Other changes you may notice

- **Multiple-column charts load as `MultipleColumnChart`.** `get_chart()` used to fall
  back to the generic `BaseChart` for them.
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
- **Arrow annotations:** `ArrowChart` has `text_annotations` and `range_annotations`
  (`ArrowTextAnnotation` and `ArrowRangeAnnotation`), which read and write the shape
  Datawrapper stores for arrow plots.
- **Exports:** `theme` renders an export with another theme, `height="auto"` lets
  Datawrapper size the height, `unit` and `mode` are available, `sizes_own_height`
  tells you which charts size themselves, and `export_variants` makes several sizes in
  one call. See [Exporting charts](exporting.md).
- **Data:** `ChartDataReader` reads chart data, and `Datawrapper` takes an optional
  `data_reader`. See [Working with chart data](chart-data.md).

## New requirements

The package now depends on `clevercsv` to guess the delimiter of chart data, and on
`chardet` below version 6 and `regex`, which it needs. The `rich` and
`exceptiongroup` packages are no longer required.
