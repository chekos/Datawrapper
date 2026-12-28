# RangePlot

A range plot draws one row for each item, with a dot at the start value, a dot at the end value and a bold line between them, so the size of each gap is easy to see.

## A simple example

The block below shows the lowest and highest January temperatures in three cities. Each row is one city, drawn from its low to its high, with the line fading from blue at the low to orange at the high. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.RangePlot(
    title="January temperatures",
    data=pd.DataFrame(
        {
            "City": ["Oslo", "Madrid", "Cairo"],
            "Low": [-6, 2, 9],
            "High": [0, 10, 19],
        }
    ),
    start_column="Low",
    end_column="High",
    base_color="#2a7fb8",
    base_color2="#e8743b",
    range_color="gradient",
)
chart.create()
```

The chart this code makes:

<iframe title="January temperatures" aria-label="Range Plot" id="datawrapper-chart-hLV2l" src="https://datawrapper.dwcdn.net/hLV2l/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example recreates [a range plot published by Datawrapper](https://datawrapper.dwcdn.net/gnL2p/3/) about what women and men earn at each level of education in the United States. It fixes the ends of the axis, puts a grid line every 20,000 dollars, shortens the numbers (`0a` writes 20,000 as 20k), colors each line from the start color to the end color, labels both ends of every line, shades a range of the axis and adds a note placed by the row it belongs to.

```{gallery-example} range/pay-gap-custom-axis
```

## The data

One row per range. Name the column the ranges start at with `start_column` and the column they end at with `end_column`; `label_column` names the column of row labels, and `groups_column` an optional column to group the rows by.

```python
import pandas as pd
import datawrapper as dw

chart = dw.RangePlot(
    title="Daily opening hours",
    data=pd.DataFrame(
        {
            "Shop": ["Bakery", "Library"],
            "Opens": [6, 9],
            "Closes": [14, 20],
        }
    ),
    start_column="Opens",
    end_column="Closes",
    label_column="Shop",
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `start_column`, `end_column` | The columns the ranges start and end at. | `None` |
| `range_color` | How the line between the dots is colored: `"fixed"`, `"gradient"`, `"highest"` or `"lowest"`. | `"fixed"` |
| `base_color`, `base_color2` | The colors of the start dots and the end dots. | `0`, Datawrapper's own |
| `fixed_range_color` | The line color when `range_color` is `"fixed"`. | `"#cccccc"` |
| `highlight_range` | Emphasize the range lines. | `False` |
| `show_range_ends`, `range_end_shape` | Draw a mark at each end, a `"circle"` or a `"line"`. | `True`, `"circle"` |
| `range_value_labels` | Which value labels to show: `"start"`, `"both"` or `"diff"`. | `"start"` |
| `value_label_format` | How the value labels are formatted, such as `"0a"`. | `"0,0.[00]"` |
| `value_label_format_percentage` | How the labels are formatted when `range_value_labels` is `"change"` and they show a percentage, such as `"0.000%"` for +50.000%. | `"0.[0]%"` |
| `sort_ranges`, `sort_by` | Sort the rows by `"start"`, `"end"` or `"diff"`. `reverse_order` flips the order. | `False`, `"start"` |
| `range_extent`, `custom_range` | Fit the axis to the data, or fix its ends as a pair such as `[0, 100]`. | `"nice"`, `["", ""]` |
| `custom_grid_lines`, `tick_position` | Where the grid lines go, and whether the axis labels sit at the `"top"` or `"bottom"`. | none, `"bottom"` |
| `show_color_key`, `color_category` | Show a color key, with colors for particular columns. | `False`, none |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.RangePlot
```
