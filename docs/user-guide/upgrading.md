# Upgrading to 3.0

This page lists the changes in 3.0.0 (since 2.1.0) that can break your code or change
how a chart looks. The [changelog](../changelog.md) has the complete list, including
everything new.

## What you must change

**Python 3.11 or newer.** Python 3.10 is no longer supported, and `pip` keeps
installing 2.1.0 there.

**Settings with a fixed list of choices reject other text.** Before, any text was
accepted and Datawrapper ignored what it did not know. Now the chart raises
`ValueError` when you build it. The same goes for numbers outside their range
(`opacity` must be 0 to 1, `grid_column` at least 1) and ranges that do not hold
exactly two values. Run your charts once and fix any `ValueError`. The message names
the setting and the choices it accepts.

```python
# Before: accepted, and the grid did nothing
chart = dw.ColumnChart(title="...", data=data, y_grid="sometimes")

# Now: ValueError. Pick a real choice
chart = dw.ColumnChart(title="...", data=data, y_grid="lines")
```

**`custom`, `raw_metadata` and `transformations` must hold plain JSON.** Text, numbers,
true or false, `None`, lists and dictionaries with text keys. A `date`, `datetime`, `set`
or DataFrame inside them raises a `ValidationError` (a `ValueError`) right away. Turn
the value into text first.

**Misspelled settings raise an error.** Version 2 gave a warning for an unknown setting on
a chart, and said nothing about one inside a line, an annotation or an overlay. Both now
raise a `ValidationError` (a `ValueError`) that suggests the closest real name:

```text
BarChart has no setting 'sort_bar'. Did you mean 'sort_bars'?
```

If your script stops here, the setting it names was never being used. Correct the name or
take it out. Charts you fetch with `get_chart()` still open when they hold settings the
library does not know. Dictionaries in `DualAxisChart(lines=...)` and
`MultipleColumnChart(highlights=...)` are not checked, because they are passed to
Datawrapper as they are.

**Settings that did nothing are gone.** Passing one raises that error. Charts you fetch with `get_chart()` keep working.

| Chart | Removed | Use instead |
| --- | --- | --- |
| `StackedBarChart` | `sort_ranges` | `sort_bars` and `sort_by` |
| `StackedBarChart` | `range_value_labels` | Nothing |
| `MultipleColumnChart` | `plot_height_mode`, `plot_height_fixed`, `plot_height_ratio` | `grid_row_height_mode`, `grid_row_height`, `grid_row_height_ratio` |
| `MultipleColumnChart` | `label_colors`, `label_margin` | Nothing |
| `ArrowChart` | `y_grid` | Nothing |

**Tables and maps load as their own classes.** `get_chart()` used to return a plain
`BaseChart` for tables and for locator, symbol and choropleth maps, and for several
other types. It now returns `TableChart`, `LocatorMap`, `SymbolMap`, `ChoroplethMap`,
and a class for each of the other types. Code that tests `type(chart) is BaseChart`
no longer sees them (`isinstance` still works). Settings these classes have fields
for are written from those fields, so a change made in `raw_metadata` is ignored:

```python
# Before
chart.raw_metadata["visualize"]["searchable"] = True

# Now
chart.searchable = True
```

On a locator map the markers are `chart.markers`, and `chart.data` is empty.

**A fetched chart keeps the text of its data.** Cells are no longer guessed into numbers.
A code such as `05001` stays `05001`, and a column holding `NA`, `-` or padded values is
text, so arithmetic on it raises an error. Convert it when you need numbers with
`pd.to_numeric(chart.data["population"], errors="coerce")`. A column with no header is
now `X.1`, `X.2` and so on, where it used to be `Unnamed: 0`. See
[Chart data](chart-operations.md#chart-data).

**New charts get your team's and theme's footer and logo.** A chart made from code used
to switch off the logo, "Get the data", the download buttons and the embed button unless
you set them. Now the defaults of your team and theme apply. To keep one off, set it to
`False`, for example `logo=False`.

**`get()` and `publish()` raise the package's own errors.** `FailedRequestError` or
`InvalidRequestError` replace a bare `Exception`, and a reply without a chart type is an
`InvalidRequestError` instead of an `AssertionError`. `except Exception` still works.

**`serialize_model()` is typed as a dictionary of JSON values.** If you annotate its
result, use `Mapping[str, object]` or `dict[str, Any]`.

**`Datawrapper.get_token_scopes()` is gone.** Datawrapper no longer has the address it
used, so it only raised an error. You choose what a token may do when you make it, on your
[API tokens page](https://app.datawrapper.de/account/api-tokens).

**`ArrowChart(sort_by="difference")` is now `sort_by="diff"`.** Datawrapper does not know the
old word, so such a chart was sorted by its start value instead.

**The `dev`, `test` and `docs` install extras are gone.** To work on the library, run
`make bootstrap` from a clone. `pip install datawrapper` is unchanged. The package now
needs `clevercsv`, `chardet` below version 6 and `regex`, and no longer needs `rich` or
`exceptiongroup`.

## What looks different

**Defaults match Datawrapper's own.** A chart built with default settings used to differ
from one started in the editor. Sixteen defaults now match, so a chart you build without
setting them looks different. To keep the old look, pass the old value:

```python
# Before: areas side by side, 80 percent opaque. Now: stacked, 50 percent.
chart = dw.AreaChart(title="...", data=data, stack_areas=False, area_opacity=0.8)
```

| Chart | Setting | Old default | New default |
| --- | --- | --- | --- |
| `MultipleColumnChart` | `bar_padding` | `30` | `60` |
| `MultipleColumnChart` | `grid_column` | `2` | `4` |
| `MultipleColumnChart` | `sync_multiple_tooltips` | `False` | `True` |
| `AreaChart` | `area_opacity` | `0.8` | `0.5` |
| `AreaChart` | `show_color_key` | `False` | `True` |
| `AreaChart` | `stack_areas` | `False` | `True` |
| `AreaChart` | `area_separator_color` | `"#4682b4"` | `0` (the area's own color) |
| `LineChart` | `connector_lines` | `False` | `True` |
| `LineChart` | `value_label_colors` | `False` | `True` |
| `ArrowChart` | `sort_by` | `"end"` | `"start"` |
| `ArrowChart` | `thick_arrows` | `True` | `False` |
| `ArrowChart` | `range_value_labels` | `""` | `"start"` |
| `ScatterPlot` | `max_size` | `25` | `10` |
| `ScatterPlot` | `color_outline` | `"#000000"` | `"#fff"` |
| `ScatterPlot` | `size_legend_title_enabled` | `False` | `True` |
| `ScatterPlot` | `size_legend_label_position` | `"below"` | `"right"` |

Charts you fetch with `get_chart()` keep the settings they were saved with.

**Settings that now take effect.** These used to be saved under keys Datawrapper
ignores, so setting them did nothing:

- `ScatterPlot.fixed_shape`, and a scatter plot with a size column now saves
  `size="dynamic"` (set `size="fixed"` for the old result). `y_position` now defaults to
  `"left"`.
- `MultipleColumnChart.y_grid_labels` and `y_grid_label_align`.
- `ColumnChart.x_grid`, where `"on"` and `True` mean `"lines"`.

**Saving and sharing.** `forkable` is set when a chart is created and not changed later.
A different `access_token` passed on a later call is now used.

**Removing a setting sticks.** `update()` removes what you take out of a chart you read
or saved, such as one color, a column choice or a setting set back to `None`.
