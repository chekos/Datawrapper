# BulletBarChart

A bullet bar chart draws a thin bar inside a wider bar for each item, so you can compare two numbers in the same unit, such as a plan and what really happened.

## A simple example

The block below compares what three school lunch programs planned to serve with what they served. The first number column sets the long, light bar and the second sets the thin, dark bar drawn inside it. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BulletBarChart(
    title="School lunches planned and served, 2024",
    data=pd.DataFrame(
        {
            "Program": ["North", "Central", "South"],
            "Planned": [900, 1200, 700],
            "Served": [820, 1310, 540],
        }
    ),
    thick_bars=True,
)
chart.create()
```

## A detailed example

A bullet bar chart draws two bars for each row of the data, one inside the other. This example, drawn from [Datawrapper's bullet bar chart examples](https://www.datawrapper.de/docs/bullet-bar-charts-examples), compares the planned costs of large public building projects in Germany with what they ended up costing. It sorts the bars, uses custom colors for the two bars, draws thicker bars with rules between them, and adds one note placed by row.

```python
import pandas as pd
import datawrapper as dw

# Billions of euros
df = pd.DataFrame(
    {
        "Project": [
            "Elbphilharmonie",
            "Electronic Health Insurance Card",
            "Berlin Airport",
            "Stuttgart 21",
        ],
        "Planned costs": [0.07, 1.6, 2.0, 2.0],
        "Actual costs": [0.6, 5.0, 4.3, 6.8],
    }
)

chart = dw.BulletBarChart(
    # Chart title
    title="How projects overshot their budgets",
    # Introductory text
    intro="Comparison of the original budget vs. actual costs, billions of euros",
    # Data source attribution
    source_name="SPIEGEL",
    source_url="http://www.spiegel.de/wirtschaft/grafik-wie-die-kosten-bei-grossprojekten-explodieren-a-877965.html",
    # Data from pandas DataFrame
    data=df,
    # The color of the long bar and of the thin bar inside it
    base_color="#a1c4d7",
    base_color2="#1d81a2",
    # Longest actual costs first
    sort_bars=True,
    # Draw thicker bars with rules between the rows
    thick_bars=True,
    rules=True,
    # Show the color key
    show_color_key=True,
    # A note beside the first row
    text_annotations=[
        {
            "text": "Costs rose 15-fold, from 70 to 600 million euros.",
            "x": "0.73",
            "row_index": 0,
            "row_offset": -1,
        }
    ],
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per item. The first column holds the labels. The next column sets the length of the long outer bar, and the column after it sets the length of the thin inner bar. Keep both in the same unit.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BulletBarChart(
    title="Votes needed and votes won",
    data=pd.DataFrame(
        {
            "District": ["First", "Second"],
            "Needed": [5000, 6200],
            "Won": [5400, 5100],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `base_color` | Color of the long outer bar, a palette number or a hex color. | `0` |
| `base_color2` | Color of the thin inner bar, a palette number or a hex color. | `1` |
| `show_color_key` | Show the color key. | `False` |
| `color_category` | Colors and names for the two bars in the color key. | none |
| `sort_bars` | Sort the rows. `reverse_order` flips the order. | `False` |
| `show_value_labels` | Show the value labels. `value_label_visibility` can be `"always"` or `"hover"`. | `True` |
| `value_label_format` | How the value labels are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `value_label_alignment` | Align the value labels to the `"left"` or `"right"`. | `"left"` |
| `thick_bars` | Draw thicker bars. | `False` |
| `rules` | Draw rules between the rows. | `False` |
| `background` | Fill the space each bar could reach with a light color. | `False` |
| `block_labels` | Put each row label on its own line above its bars. | `False` |
| `label_alignment` | Align the row labels to the `"left"` or `"right"`. | `"left"` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `force_grid` | Show the grid. `custom_grid_lines` sets where the lines go, as a list of numbers. | `False` |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.BulletBarChart
```
