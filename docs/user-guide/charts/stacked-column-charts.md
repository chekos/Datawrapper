# StackedColumnChart

A stacked column chart builds each column out of colored layers, so you can see both the total and the parts that make it up.

## A simple example

The block below shows how three areas of public spending grew over twenty years. Each row of the table is one layer, and each year becomes one column. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedColumnChart(
    title="Public spending in three areas",
    data=pd.DataFrame(
        {
            "Area": ["Health care", "Pensions", "Education"],
            "2000": [0.5, 0.5, 0.6],
            "2010": [1.1, 1.0, 0.9],
            "2020": [1.8, 1.4, 1.1],
        }
    ),
    totals_labels=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Public spending in three areas" aria-label="Stacked column chart" id="datawrapper-chart-s0FSH" src="https://datawrapper.dwcdn.net/s0FSH/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

A stacked column chart draws one column for each column of the data, and one colored layer in it for each row. This example recreates [a stacked column chart published by Datawrapper](https://datawrapper.dwcdn.net/ltX1J/1/) about United States government spending from 2000 to 2015. It uses custom colors for the layers, sets the gap between the columns and always shows the value labels.

```{gallery-example} stacked_column/government-spending
```

## The data

One row for each layer of the stack, with one column for each column of the chart: the first column holds the names of the layers, and every column after it becomes a column of the chart, with the column's name on the horizontal axis.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedColumnChart(
    title="Readers by plan",
    data=pd.DataFrame(
        {
            "Plan": ["Free", "Paid"],
            "2023": [120, 30],
            "2024": [150, 55],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | Colors for particular layers, as a dictionary of layer name to color. | none |
| `category_labels` | Names to show in the color key instead of the layer names, as a dictionary of name to label. | none |
| `category_order` | The order of the layers in the color key, as a list of names. | none |
| `show_color_key` | Show the color key. `stack_color_legend` stacks it, and `reverse_color_legend` reverses it. | `False` |
| `show_category_labels` | Write the layer names on the chart itself. `category_labels_position` says where, and `label_space` how much room to leave. | `True` |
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

```{eval-rst}
.. parameter-table:: datawrapper.charts.StackedColumnChart
```
