# DotPlot

A dot plot puts one dot for each value on a row, so you can compare several numbers for the same item along one shared axis. It is like a bar chart that does not have to start at zero.

## A simple example

This chart shows the median age of men and women in Iowa's five largest counties. Each row is one county with a dot for each column, `highlight_range` shades the gap between the dots, and `show_color_key` adds a key.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "County": ["Polk", "Linn", "Scott", "Johnson", "Black Hawk"],
        "Men": [35.6, 38.5, 39.0, 31.4, 34.7],
        "Women": [37.0, 40.0, 40.4, 32.2, 36.4],
    }
)

chart = dw.DotPlot(
    title="Women tend to be older than men in Iowa's largest counties",
    intro="Median age in 2024",
    source_name="U.S. Census Bureau",
    data=df,
    highlight_range=True,
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Women tend to be older than men in Iowa's largest counties" aria-label="Dot Plot" id="datawrapper-chart-Y1xWK" src="https://datawrapper.dwcdn.net/Y1xWK/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more dot plots, each with its code.

```{gallery-strip} DotPlot
```

[See the full gallery](../../gallery/index.md).

## The data

One row per item. The first column holds the labels, and every column after it is a set of dots. To use other columns for the labels or the groups, name them with `label_column` and `groups_column`.

In the example above, `County` holds the labels, and `Men` and `Women` are the two sets of dots.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `highlight_range` | Shade the range between the lowest and highest dot in each row. | `False` |
| `color_category` | Colors for each column of dots, as a dictionary of column name to color. | none |
| `base_color` | The color for dots that have no color of their own. | `0` |
| `show_color_key` | Show a color key. | `False` |
| `replace_flags` | Replace country codes such as `:jp:` with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `label_column` | The column with the labels. | `None` |
| `groups_column` | A column to group the rows by. | `None` |
| `start_column`, `end_column` | The columns that bound the shaded range. | `None` |
| `sort_bars`, `sort_by` | Sort the rows, by the column named in `sort_by`. | not set |
| `reverse_order` | Reverse the order of the rows. | `False` |
| `range_extent` | How the axis range is chosen. | `"nice"` |
| `custom_range` | Set the minimum and maximum of the axis. | none |
| `axis_label_format` | How the axis labels are formatted. | not set |
| `custom_grid_lines` | Where to draw grid lines, as a list of numbers. | none |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"bottom"` |
| `value_label_format` | How the value labels are formatted. | `"0,0.[00]"` |
| `show_value_labels` | Show the values next to the dots. | `True` |
| `value_label_visibility` | Show value labels always or only on hover. | not set |
| `show_group_labels` | Show the group labels when the rows are grouped. | `True` |
| `label_alignment` | Align the labels to the `"left"` or `"right"`. | `"left"` |
| `date_label_format` | How dates in the labels are written. | `"YYYY"` |
| `text_annotations`, `range_annotations` | Notes on the chart. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.DotPlot
```
