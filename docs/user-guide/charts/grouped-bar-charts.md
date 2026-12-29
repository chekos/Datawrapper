# GroupedBarChart

A grouped bar chart draws a cluster of bars for each item, so you can compare several numbers side by side.

## A simple example

This chart compares the number of children and older adults in Iowa's five largest counties. Each row is one cluster, and each other column becomes a bar in it.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "County": ["Polk", "Linn", "Scott", "Johnson", "Black Hawk"],
        "Under 18": [123450, 51284, 39542, 30228, 29014],
        "65 and over": [75057, 42089, 32641, 22795, 24099],
    }
)

chart = dw.GroupedBarChart(
    title="Children outnumber older adults in Iowa's largest counties",
    intro="Residents in 2024",
    source_name="U.S. Census Bureau",
    data=df,
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Children outnumber older adults in Iowa's largest counties" aria-label="Grouped Bars" id="datawrapper-chart-v5Wco" src="https://datawrapper.dwcdn.net/v5Wco/3/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more grouped bar charts, each with its code.

```{gallery-strip} GroupedBarChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per cluster, with one column for each bar in the cluster: the first column holds the labels, and every column after it becomes a series, drawn in the same order in each cluster.

In the example above, `County` holds the labels, and `Under 18` and `65 and over` are the two bars in each cluster.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | Colors for particular series, as a dictionary of series name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the series in the color key, as a list of names. | none |
| `show_color_key` | Show the color key. | `False` |
| `sort_bars` | Sort the clusters. `sort_by` names the column to sort by, and nothing is sorted without it. `reverse_order` flips the order. | `False` |
| `highlighted_series` | Rows to highlight, as a list of row labels. The others are faded. | none |
| `show_value_labels` | Show the value labels. `value_label_visibility` can be `"always"` or `"hover"`. | `True` |
| `value_label_format` | How the value labels are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `value_label_alignment` | Align the value labels to the `"left"` or `"right"`. `"diverging"` puts each one at the left end of its bar, also below zero. | `"left"` |
| `thick_bars` | Draw thicker bars. | `False` |
| `rules` | Draw rules between the clusters. | `False` |
| `background` | Fill the space each bar could reach with a light color. | `False` |
| `block_labels` | Put each row label on its own line above its bars. | `False` |
| `label_alignment` | Align the row labels to the `"left"` or `"right"`. | `"left"` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `force_grid` | Show the grid. `custom_grid_lines` sets where the lines go, as a list of numbers. | `False` |
| `axis_label_format` | The number format of the grid labels, such as `"0,0.0"`, `"$0,0"` or `"0.0a"`. Only shows when the grid is on. | `None` (automatic) |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the clusters by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.GroupedBarChart
```
