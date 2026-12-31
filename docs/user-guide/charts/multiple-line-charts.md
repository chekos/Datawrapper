# MultipleLineChart

A multiple line chart draws one small line chart for each series, side by side, so each line is easy to read.

## A simple example

This chart follows the unemployment rate in three Iowa metro areas, one small chart per area. The first column of the data is the x axis and each other column becomes a panel.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Month": pd.date_range("2026-01", periods=10, freq="MS").strftime("%Y-%m"),
        "Des Moines": [3.8, 3.5, 3.3, 2.5, 2.9, 3.2, 3.4, 3.7, 3.3, 3.3],
        "Cedar Rapids": [3.8, 4.1, 3.4, 2.7, 3.0, 3.2, 3.7, 4.0, 3.5, 3.5],
        "Iowa City": [2.9, 2.9, 2.6, 2.0, 2.4, 2.8, 3.1, 2.9, 2.8, 2.7],
    }
)

chart = dw.MultipleLineChart(
    title="Unemployment is lower in Iowa City than in two larger metros",
    intro="Percent of the labor force, January to October 2026, not seasonally adjusted",
    source_name="U.S. Bureau of Labor Statistics",
    data=df,
    grid_column=3,
)
chart.create()
```

The chart this code makes:

<iframe title="Unemployment is lower in Iowa City than in two larger metros" aria-label="Small multiple line chart" id="datawrapper-chart-lKG3f" src="https://datawrapper.dwcdn.net/lKG3f/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more multiple line charts, each with its code.

```{gallery-strip} MultipleLineChart
```

## The data

The first column is the x axis, usually dates or years. Every other column becomes a small chart of its own, called a panel, named after the column.

In the example above, `Month` is the x axis and each metro area is a panel.

### Several lines in each panel

To put more than one line in a panel, use the grouped layout. Keep the x axis in the first column and put the name of the panel in the second. Every column after that holds the numbers for one line, and each line appears in every panel. Repeat the dates for each panel.

```text
Date      Panel      Lisbon   Berlin
01/15/26  Temperature  11.8      3.7
02/15/26  Temperature  12.7      4.0
01/15/26  Rainfall    110.0     66.5
02/15/26  Rainfall     80.0     54.7
```

Datawrapper spots this layout on its own. If you need to say so, set `dataset_type="auto"`.

Two settings help when the panels measure different things:

- Give a panel its own unit with `MultipleColumnPanel(column="Rainfall", override_format=True, append=" mm")`. The `column` is the panel's name, taken from the second column of your data.
- Use `independent_y_scales=True` so every panel fills its own height.

To shade the gap between two lines, such as a range from low to high, add the two columns and use `custom_area_fills`. The gallery example "What to expect when moving from Amsterdam to Lisbon" does all of this.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `x_column` | The column to use for the x axis. | the first column |
| `panels` | Settings for individual panels, such as a title or hiding one. | none |
| `grid_layout` | Whether the panels use a fixed number of columns or fit the width. | `"fixedCount"` |
| `grid_column` | How many panels go across on a desktop. | `4` |
| `grid_row_height` | The height of each row of panels. | `140` |
| `grid_row_height_mode` | Set the row height as a fixed height (`"fixed"`) or as a ratio of the panel width (`"ratio"`, with `grid_row_height_ratio`). | `"fixed"` |
| `independent_y_scales` | Give every panel its own y axis scale. `independent_y_scales_rounded` rounds them to tidy numbers. `independent_y_scales_extend_to_zero` extends every scale to include zero (written only when you set it). | `False` |
| `color_panel_titles` | Color the panel titles like the lines. | `False` |
| `panel_sort_indexes` | The position of each panel, by column name. | none |
| `sort` | Sort the panels. `sort_by` picks how, and `sort_reverse` flips the order. If your data has one row per point, `sort_column` names the column whose values are used. | `False` |
| `interpolation` | How the lines are drawn between points: `"linear"`, `"step"`, `"monotone-x"` and others. | `"linear"` |
| `symbols` | Symbols on the lines, as a `MultipleLineSymbols` object (`enabled`, `on`, `shape`, `size`, `style`, `opacity`). | off |
| `area_fill` | The fill under the lines, as a `MultipleLineAreaFill` object. Use `to` to fill up to another column. | off |
| `custom_area_fills` | Fills between two lines, as a list of `AreaFill` objects. | none |
| `lines` | Settings for single lines (a title, width, repeated background line), in the form Datawrapper saves. | none |
| `scale_y` | A `"linear"` or `"log"` y axis. | `"linear"` |
| `y_grid_labels` | Where the y axis labels go: `"inside"`, `"outside"` or `"off"`. `y_grid_label_align` puts them on the `"left"` or `"right"`. | `"inside"` |
| `x_grid_label_all` | Show the x axis labels on every panel. | `False` |
| `sync_multiple_tooltips` | Show the tooltip on every panel at once. | `True` |
| `category_labels` | Names to show instead of the column names, as a dictionary of name to label. | none |
| `exclude_from_color_key` | Columns to leave out of the color key, as a list of names. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

### Chart parameters

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineChart
```

### MultipleLineSymbols

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineSymbols
```

### MultipleLineAreaFill

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineAreaFill
```

### MultipleColumnTextAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnTextAnnotation
```

### MultipleColumnRangeAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnRangeAnnotation
```

Panels use `MultipleColumnPanel`, the same class as the
[MultipleColumnChart](multiple-column-charts.md).
