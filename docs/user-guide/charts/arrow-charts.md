# ArrowChart

An arrow chart shows how a number moved from one value to another for each item.

## A simple example

The block below shows monthly rent in three cities, before and after a rent rise. Each row is one arrow, with a label, a start and an end. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ArrowChart(
    title="Monthly rent, 2020 and 2024",
    data=pd.DataFrame(
        {
            "City": ["Austin", "Denver", "Boston"],
            "2020": [1450, 1600, 2400],
            "2024": [1700, 1750, 2300],
        }
    ),
)
chart.create()
```

The chart this code makes:

<iframe title="Monthly rent, 2020 and 2024" aria-label="Arrow Plot" id="datawrapper-chart-j4exU" src="https://datawrapper.dwcdn.net/j4exU/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example recreates [an arrow chart published by Datawrapper](https://datawrapper.dwcdn.net/cjX4C/) about income inequality before and after taxes. It sorts the countries by where the arrows end, fixes the ends of the axis, shows a value at both ends of every arrow and picks out the United States and Mexico in red.

```{gallery-example} arrow/inequality
```

## The data

One row per arrow. By default the first column holds the labels, the next column where each arrow starts and the one after it where it ends. To use other columns, name them with `label_column`, `start_column` and `end_column`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ArrowChart(
    title="Income before and after",
    data=pd.DataFrame({"Country": ["A", "B"], "Start": [10, 20], "End": [15, 18]}),
    label_column="Country",
    start_column="Start",
    end_column="End",
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `label_column` | The column with the labels. | `None` |
| `start_column` | The column where each arrow starts. | `None` |
| `end_column` | The column where each arrow ends. | `None` |
| `color_column` | A column to color the arrows by. | `None` |
| `thick_arrows` | Draw thicker arrows. | `False` |
| `range_extent` | How the axis range is chosen. | `"nice"` |
| `custom_range` | Set the minimum and maximum of the axis. | none |
| `sort_ranges` | Sort the arrows. `sort_by` picks how. | `False` |
| `axis_label_format` | How the axis labels are formatted. | `""` |
| `custom_grid_lines` | Where to draw grid lines, as a list of numbers. | none |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"bottom"` |
| `label_alignment` | Align the labels to the `"left"` or `"right"`. | `"left"` |
| `show_value_labels` | Show the values at the ends of the arrows. | `True` |
| `show_group_labels` | Show the group labels when the arrows are grouped. | `True` |
| `value_label_format_percentage` | How the percentage labels are written when `range_value_labels` is `"change"`, such as `"0.000%"`. | `"0.[0]%"` |
| `show_color_key` | Show a color key. `stack_color_legend` set to `True` stacks its entries on top of each other. | `False` |
| `date_label_format` | How dates in the labels are written. | `"YYYY"` |
| `arrow_key` | Add a label to the first arrow that names the columns. | `False` |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.ArrowChart
