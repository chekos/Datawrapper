# StackedBarChart

A stacked bar chart splits each bar into segments, to show how a total is made up.

## A simple example

This chart shows how each of Iowa's congressional districts voted for the U.S. House in 2024. Each row is one bar and each other column becomes a segment of it. `stack_percentages` turns the vote counts into shares.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "District": ["1st", "2nd", "3rd", "4th"],
        "Republican": [206955, 233340, 213746, 250522],
        "Democratic": [206156, 169740, 197962, 122175],
        "Other": [967, 5722, 1197, 1127],
    }
)

chart = dw.StackedBarChart(
    title="How Iowa voted for the U.S. House in 2024",
    source_name="Clerk of the U.S. House of Representatives",
    data=df,
    stack_percentages=True,
    show_color_key=True,
    color_category={"Republican": "#c71e1d", "Democratic": "#1d81a2", "Other": "#999"},
)
chart.create()
```

The chart this code makes:

<iframe title="How Iowa voted for the U.S. House in 2024" aria-label="Stacked Bars" id="datawrapper-chart-t79iu" src="https://datawrapper.dwcdn.net/t79iu/3/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more stacked bar charts, each with its code.

```{gallery-strip} StackedBarChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per bar, with one column for each segment: every column after the first becomes a segment of the stacked bar.

In the example above, `District` holds the labels, and `Republican`, `Democratic` and `Other` are the three segments of each bar.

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

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.StackedBarChart
