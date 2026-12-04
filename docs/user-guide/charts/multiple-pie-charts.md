# MultiplePieChart

A multiple pie chart draws one small pie for each number column of your data, side by side, so you can compare how the same slices are split in different places or groups.

## A simple example

The block below compares how people in two towns travel to work. Each number column (`Hillside` and `Harbor`) becomes its own pie, and the first column names the slices. The "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultiplePieChart(
    title="How people get to work",
    data=pd.DataFrame(
        {
            "Mode": ["Car", "Bus", "Bike", "Walk"],
            "Hillside": [60, 20, 5, 15],
            "Harbor": [30, 35, 15, 20],
        }
    ),
    show_percent=True,
)
chart.create()
```

## The data

The first column holds the slice names. Every number column after it draws one pie, and the column name is the label above that pie. If you want more than about five slices in each pie, a stacked bar chart is usually easier to read.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultiplePieChart(
    title="Seats won",
    data=pd.DataFrame(
        {
            "Party": ["Red", "Blue", "Green"],
            "2020": [48, 41, 11],
            "2024": [44, 40, 16],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `show_percent` | Show each slice as a percent of its pie. | `False` |
| `slice_order` | Order the slices `"descending"` (largest first), `"ascending"` or as in the `"original"` data. | `"descending"` |
| `group_num_slices` | Keep this many slices in each pie and join the rest into one group. `group_text` names the group. | `5` |
| `inside_labels` | Put the labels inside the slices. | `True` |
| `pie_size` | How large each pie is, as a percent of the space it has. | `75` |
| `value_label_format` | How the values are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `base_color` | The base color of the slices, a palette number or a hex color. | `0` |
| `color_category` | A color for each slice name, as a hex color or a palette number. `color_by_column` turns on coloring by slice. | none |
| `category_labels`, `category_order` | Rename and reorder the slices in the color key. | none |
| `show_color_key` | Show the color key. `color_key_position` is `"top"`, `"bottom"`, `"left"` or `"right"`, and `stack_color_key` stacks it. | `True` |
| `min_col_grid_width` | The narrowest a pie's column in the grid can be, in pixels. | `120` |
| `group_value_label_enabled` | Show a total (or one row's value) above each pie. | `False` |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultiplePieChart
```
