# SplitBarChart

A split bar chart draws a separate panel of bars for each number you want to compare, side by side, with the rows lined up across the panels.

## A simple example

This chart shows how many men and women live in Iowa in each age group. Turning on `mirror_bars` flips the first panel to face the second, which makes a population pyramid.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Age": ["65 and over", "45-64", "25-44", "18-24", "Under 18"],
        "Men": [281819, 380819, 420657, 169198, 374972],
        "Women": [330560, 373175, 396604, 158081, 355603],
    }
)

chart = dw.SplitBarChart(
    title="Iowa's population by age",
    intro="Residents in 2024",
    source_name="U.S. Census Bureau",
    data=df,
    mirror_bars=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Iowa's population by age" aria-label="Split Bars" id="datawrapper-chart-jEsER" src="https://datawrapper.dwcdn.net/jEsER/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more split bar charts, each with its code.

```{gallery-strip} SplitBarChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per item, with one column for each panel: the first column holds the labels, and every column after it becomes its own panel, drawn in the same row order.

In the example above, `Age` holds the labels, and `Men` and `Women` each become a panel.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `mirror_bars` | Flip the first panel to face the second, as in a population pyramid. | `False` |
| `independent_scales` | Give each panel its own value axis scale. | `False` |
| `space_between_cols` | The space between the panels, in pixels. | `10` |
| `compact_group_labels` | Shorten the group labels so they take less room. | `False` |
| `color_category` | Colors for particular panels, as a dictionary of column name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names. | none |
| `show_color_key` | Show the color key. | `False` |
| `sort_bars` | Sort the rows. `sort_by` names the column to sort by, and nothing is sorted without it. `reverse_order` flips the order. | `False` |
| `highlighted_series` | Rows to highlight, as a list of row labels. The others are faded. The name of a panel sets its title in bold. | none |
| `show_value_labels` | Show the value labels. | `True` |
| `value_label_format` | How the value labels are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `value_label_alignment` | Align the value labels to the `"left"` or `"right"`. `"diverging"` puts each one at the left end of its bar, also below zero. | `"left"` |
| `thick_bars` | Draw thicker bars. | `False` |
| `rules` | Draw rules between the rows. | `False` |
| `background` | Fill the space each bar could reach with a light color. | `False` |
| `block_labels` | Put each row label on its own line above its bars. | `False` |
| `label_alignment` | Align the row labels to the `"left"` or `"right"`. | `"left"` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `column`, `row_index` and `row_offset`. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.SplitBarChart
```
