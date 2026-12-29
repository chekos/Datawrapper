# StackedColumnChart

A stacked column chart builds each column out of colored layers, so you can see both the total and the parts that make it up.

## A simple example

This chart shows how Iowa's sources of electricity changed over twenty years. Each row of the data is one layer, and each year becomes one column.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Source": ["Wind", "Coal", "Natural gas", "Nuclear", "Other"],
        "2000": [0.5, 35.1, 0.4, 4.5, 1.1],
        "2005": [1.6, 34.3, 2.5, 4.5, 1.2],
        "2010": [9.2, 41.3, 1.3, 4.5, 1.3],
        "2015": [17.9, 29.8, 2.4, 5.2, 1.3],
        "2020": [34.2, 14.1, 7.0, 2.9, 1.4],
    }
)

chart = dw.StackedColumnChart(
    title="Wind has passed coal as Iowa's top source of electricity",
    intro="Electricity generated, in millions of megawatt-hours",
    source_name="U.S. Energy Information Administration",
    data=df,
)
chart.create()
```

The chart this code makes:

<iframe title="Wind has passed coal as Iowa's top source of electricity" aria-label="Stacked column chart" id="datawrapper-chart-s0FSH" src="https://datawrapper.dwcdn.net/s0FSH/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more stacked column charts, each with its code.

```{gallery-strip} StackedColumnChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row for each layer of the stack, with one column for each column of the chart: the first column holds the names of the layers, and every column after it becomes a column of the chart, with the column's name on the horizontal axis.

In the example above, `Source` names the layers, and each year is one column of the chart.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | Colors for particular layers, as a dictionary of layer name to color. | none |
| `category_labels` | Names to show in the color key instead of the layer names, as a dictionary of name to label. | none |
| `category_order` | The order of the layers in the color key, as a list of names. | none |
| `show_color_key` | Show the color key. `stack_color_legend` stacks it, and `reverse_color_legend` reverses it. | `False` |
| `show_category_labels` | Write the layer names on the chart itself. `category_labels_position` says where, and `label_space` how much of the chart's width to keep free for them, as a percentage. | `True` |
| `label_colors` | Write each layer name in the color of its layer. | `False` |
| `connect_bars` | Draw pale bands that connect each layer to the same layer in the next column. | `False` |
| `totals_labels` | Show the total above each column. | `False` |
| `normalize` | Stretch every column to 100 percent. | `False` |
| `show_value_labels` | Show value labels `"always"`, on `"hover"` or `"off"`. `value_labels_format` formats them. | `"hover"` |
| `bar_padding` | The gap between columns, as a percentage of the column width. | `30` |
| `reverse_order` | Reverse the order of the layers. | `False` |
| `sort_values` | Sort the columns by their value. `sort_by` picks the layer to sort by (`"first"` or `"last"`). | `False` |
| `custom_range` | Fix the ends of the vertical axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `custom_ticks` | Choose where the vertical axis labels go. | none |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | `"auto"` |
| `x_grid_alignment` | Where the x axis labels sit when the data has negative values: `"baseline"` (along the zero line) or `"bottom"` (at the bottom of the chart). | `"baseline"` |
| `plot_height_mode`, `plot_height_fixed`, `plot_height_ratio` | How tall the plot is. | `"fixed"`, `300` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.StackedColumnChart
```
