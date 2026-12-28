# BarChart

A bar chart compares one number across a set of categories with horizontal bars.

## A simple example

The block below compares visits to four library branches. Each row is one bar: a label and a length. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Library visits last year",
    data=pd.DataFrame(
        {
            "Branch": ["Central", "Riverside", "Hilltop", "Eastgate"],
            "Visits": [52000, 31000, 18000, 24000],
        }
    ),
    sort_bars=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Library visits last year" aria-label="Bar Chart" id="datawrapper-chart-UrnUV" src="https://datawrapper.dwcdn.net/UrnUV/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example recreates [a bar chart published by Datawrapper](https://datawrapper.dwcdn.net/o7hof/) that ranks countries by happiness score. It colors the bars by continent, shows a color key and adds a bar overlay with a diagonal stripe pattern for the 95% confidence interval.

```{gallery-example} bar/happiness-scores
```

## The data

One row per bar. By default the first column holds the labels and the first column of numbers holds the bar lengths, and any further columns are ignored. To use other columns, name them with `label_column` and `bar_column`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Share by country",
    data=pd.DataFrame(
        {"Country": ["A", "B", "C"], "Share": [10, 20, 30], "Change": [3, 1, 2]}
    ),
    bar_column="Change",
    sort_bars=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `label_column` | The column with the bar labels. | empty |
| `bar_column` | The column with the bar values. | empty |
| `sort_bars` | Sort the bars by value. `reverse_order` flips the order. | `False` |
| `show_value_labels` | Show the value at the end of each bar. | `True` |
| `value_label_format` | How to write the values, for example with a `NumberFormat`. | empty |
| `date_label_format` | How dates in the labels are written. | `"YYYY"` |
| `thick_bars` | Draw thicker bars. | `False` |
| `base_color` | The default bar color, as a palette index or a hex string. | `0` |
| `color_category` | Colors for particular labels, as a dictionary of label to color. | none |
| `groups_column` | A column to group the bars by. `group_by_column` switches the grouping on or off. | `None` |
| `highlighted_series` | Labels to highlight. | none |
| `custom_range` | Set the minimum and maximum of the axis. | none |
| `category_labels` | Names to show in the color key instead of the category names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.BarChart
```
