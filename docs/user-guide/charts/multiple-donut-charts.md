# MultipleDonutChart

A multiple donut chart draws one donut for each number column of your data, so you can compare how several groups split into the same parts.

## A simple example

The block below shows how three groups of adults share the wealth in a country. Each number column becomes one donut, and each row becomes one slice.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleDonutChart(
    title="Who owns the wealth?",
    data=pd.DataFrame(
        {
            "Group": ["Bottom 50%", "Next 40%", "Top 10%"],
            "France": [5, 35, 60],
            "Germany": [3, 29, 68],
        }
    ),
    show_percent=True,
)
chart.create()
```

## The data

One row for each slice and one number column for each donut. The first column holds the slice names, and the header of each number column becomes the title of its donut.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleDonutChart(
    title="Where the money goes",
    data=pd.DataFrame(
        {
            "Spending": ["Rent", "Food", "Other"],
            "Household A": [900, 400, 200],
            "Household B": [1200, 300, 500],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `donut_hole_size` | How wide the hole is, as a percent of the donut. | `50` |
| `slice_order` | Order the slices `"descending"`, `"ascending"` or by the `"original"` row order. | `"descending"` |
| `show_percent` | Show values as percents of the whole. | `False` |
| `group_num_slices` | How many slices to show before the rest are grouped. `group_text` names the grouped slice. | `5` |
| `base_color`, `color_category` | The first slice color, and a color for each slice name. | `0`, none |
| `color_key` | Show the color key. `color_key_position` puts it at the `"top"` or `"left"`. | `True` |
| `donut_center_label` | Write the total (or one chosen row) in the hole of each donut. | `False` |
| `inside_labels` | Write labels inside the slices. | `True` |
| `value_label_format` | How the values are formatted, such as `"0%"`. | `"0,0.[00]"` |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleDonutChart
```
