# DotPlot

A dot plot puts one dot for each value on a row, so you can compare several numbers for the same item along one shared axis. It is like a bar chart that does not have to start at zero.

## A simple example

The block below shows the median age of men and women in three countries. Each row is one country with a dot for each column, `highlight_range` shades the gap between the dots, and `show_color_key` adds a key. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.DotPlot(
    title="Median age of men and women",
    data=pd.DataFrame(
        {
            "Country": ["Japan", "Italy", "Brazil"],
            "Men": [46.0, 44.4, 31.9],
            "Women": [48.7, 46.5, 34.4],
        }
    ),
    highlight_range=True,
    show_color_key=True,
)
chart.create()
```

## The data

One row per item. The first column holds the labels, and every column after it is a set of dots. To use other columns for the labels or the groups, name them with `label_column` and `groups_column`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.DotPlot(
    title="Median age by region",
    data=pd.DataFrame(
        {
            "Region": ["Europe", "Europe", "Asia", "Asia"],
            "Country": ["Italy", "Greece", "Japan", "India"],
            "Men": [44.4, 44.9, 48.4, 27.6],
            "Women": [46.5, 48.6, 51.1, 29.5],
        }
    ),
    label_column="Country",
    groups_column="Region",
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.DotPlot
```
