# ColumnChart

A column chart compares one number across a set of categories, or over time, with vertical columns.

## A simple example

This chart shows how many people Iowa gained in each of four years. Each row is one column: a label and a height.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Year": ["2021", "2022", "2023", "2024"],
        "New residents": [7472, 4207, 15594, 23074],
    }
)

chart = dw.ColumnChart(
    title="Iowa's population growth has picked up",
    intro="People added in the year ending July 1",
    source_name="U.S. Census Bureau",
    data=df,
    show_value_labels="always",
)
chart.create()
```

The chart this code makes:

<iframe title="Iowa's population growth has picked up" aria-label="Column Chart" id="datawrapper-chart-nfr6n" src="https://datawrapper.dwcdn.net/nfr6n/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more column charts, each with its code.

```{gallery-strip} ColumnChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per column, with one column of values. By default the first column holds the labels and the second column the heights, and further columns are not drawn. To compare several series side by side, see [multiple column charts](multiple-column-charts.md).

In the example above, `Year` holds the labels and `New residents` sets the heights.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `value_column` | The column of the data to draw. Only used while `disable_tabs` is `True`, as it is to begin with. | the first column of numbers |
| `base_color` | The color of the columns, as a palette index or a hex string. | `0` |
| `negative_color` | A color for negative values, if you want one. | `None` |
| `bar_padding` | The space between columns, as a percentage of a column's width. | `30` |
| `show_value_labels` | When to show value labels. | `"hover"` |
| `value_labels_format` | How to write the values. | empty |
| `value_labels_placement` | Where to put the value labels. | `"outside"` |
| `highlighted_series` | Columns to highlight. | none |
| `reverse_order` | Reverse the order of the columns. | `False` |
| `sort_values` | Sort the columns by their values. `sort_by` (`"first"` or `"last"`) is saved too, but has no visible effect: Datawrapper sorts by the column it draws. | `False` |
| `compare` | Compare two columns of values. `compare_difference_label` labels the difference, and `disable_tabs` set to `False` shows the tabs that switch views. | `False` |
| `overlays` | Colored bars or ranges behind or over the columns, as `BarOverlay` objects. Set `invisible=True` on an overlay to hide it. | none |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | `"auto"` |
| `x_grid_alignment` | Where the x axis labels sit when the data has negative values: `"baseline"` (along the zero line) or `"bottom"` (at the bottom of the chart). | `"baseline"` |
| `absolute_scale` | When several value columns are shown as tabs (`disable_tabs` set to `False`), use one shared scale on every tab so column heights stay comparable. | `False` |
| `stack_color_legend` | Stack the color key entries on top of each other. | `False` |
| `plot_height_mode` | Whether the plot height is fixed or a ratio. `plot_height_fixed` sets the fixed height. | `"fixed"` |
| `y_grid_labels` | Where the labels of the y axis go. | `"outside"` |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.ColumnChart
