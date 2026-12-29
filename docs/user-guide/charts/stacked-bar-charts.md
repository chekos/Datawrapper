# StackedBarChart

A stacked bar chart splits each bar into segments, to show how a total is made up.

## A simple example

The block below shows how students in three grades pick their school lunch. Each row is one bar and each other column becomes a segment. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedBarChart(
    title="School lunch choices",
    data=pd.DataFrame(
        {
            "Grade": ["Grade 6", "Grade 7", "Grade 8"],
            "Hot lunch": [55, 48, 40],
            "Packed lunch": [35, 40, 47],
            "Skipped": [10, 12, 13],
        }
    ),
    stack_percentages=True,
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="School lunch choices" aria-label="Stacked Bars" id="datawrapper-chart-t79iu" src="https://datawrapper.dwcdn.net/t79iu/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example recreates [a diverging stacked bar chart published by Datawrapper](https://datawrapper.dwcdn.net/yAViP/) about trust in media reporting on four topics. It colors the levels of trust from blue to red, centers each bar between low and high trust, sorts the rows by the share with low trust and writes the values as percentages.

```{gallery-example} stacked_bar/media-trust
```

## The data

One row per bar, with one column for each segment: every column after the first becomes a segment of the stacked bar.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedBarChart(
    title="Do you trust the media?",
    data=pd.DataFrame({"Group": ["A", "B"], "Yes": [40, 50], "No": [60, 50]}),
    stack_percentages=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `stack_percentages` | Show each bar as percentages of its total. | `False` |
| `sort_bars` | Sort the bars. `sort_by` picks the column to sort on. | `False` |
| `highlighted_series` | Rows to highlight, as a list of row labels. The others are faded. | none |
| `reverse_order` | Reverse the order of the segments. | `False` |
| `value_label_mode` | Where the labels over the bars go. | `"left"` |
| `negative_color` | A color for negative values, if you want one. | `None` |
| `totals_labels` | Show a total for each stack. `totals_labels_position` puts it `"before"` or `"after"` the stack. | `False` |
| `show_value_labels` | Show the value labels on the stacks. `value_label_visibility` can be `"always"` or `"hover"`. | `True` |
| `stack_show_absolute` | Show absolute values next to the percentages. Only matters when `stack_percentages` is on. | `False` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `force_grid` | Show the grid. `custom_grid_lines` sets where the lines go, as a list of numbers. | `False` |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `axis_label_format` | How the axis labels are formatted. | `""` |
| `label_alignment` | Align the bar labels to the `"left"` or `"right"`. | `"left"` |
| `value_label_alignment` | Datawrapper saves this as `"left"` or `"right"`, but no visible effect on stacked bars is known. | `"left"` |
| `swap_labels` | Swap the labels and the values. | `False` |
| `show_group_labels` | Show the group labels when the bars are grouped. | `True` |
| `rules` | Draw rules between the bars. | `False` |
| `stack_color_legend` | Stack the color key. | `False` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |
| `thick_bars` | Draw thicker bars. | `False` |
| `groups_column` | A column to group the bars by. `group_by_column` switches the grouping on or off. | `None` |
| `color_category` | Colors for particular segments, as a dictionary of name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.StackedBarChart
