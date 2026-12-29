# BulletBarChart

A bullet bar chart draws a thin bar inside a wider bar for each item, so you can compare two numbers in the same unit, such as a plan and what really happened.

## A simple example

This chart compares the rain and snow that fell on four Iowa cities in 2025 with what they get in a normal year. Each row is one city. The first number sets the long, light bar and the second sets the thin, dark bar inside it.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "City": ["Dubuque", "Des Moines", "Waterloo", "Sioux City"],
        "Normal": [38.20, 36.55, 36.29, 29.27],
        "2025": [32.16, 35.20, 35.49, 27.57],
    }
)

chart = dw.BulletBarChart(
    title="2025 was drier than normal in four Iowa cities",
    intro="Rain and melted snow in 2025, in inches, inside the 1991-2020 average",
    source_name="NOAA",
    data=df,
    thick_bars=True,
)
chart.create()
```

The chart this code makes:

<iframe title="2025 was drier than normal in four Iowa cities" aria-label="Bullet Bars" id="datawrapper-chart-zErNx" src="https://datawrapper.dwcdn.net/zErNx/3/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more bullet bar charts, each with its code.

```{gallery-strip} BulletBarChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per item. The first column holds the labels. The next column sets the length of the long outer bar, and the column after it sets the length of the thin inner bar. Keep both in the same unit.

In the example above, `City` holds the labels, `Normal` sets the long bars and `2025` sets the thin ones.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `base_color` | Color of the long outer bar, a palette number or a hex color. | `0` |
| `base_color2` | Color of the thin inner bar, a palette number or a hex color. | `1` |
| `show_color_key` | Show the color key. | `False` |
| `color_category` | Colors and names for the two bars in the color key. | none |
| `sort_bars` | Sort the rows. `sort_by` names the column to sort by, and nothing is sorted without it. `reverse_order` flips the order. | `False` |
| `highlighted_series` | Rows to highlight, as a list of row labels. The others are faded. | none |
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
| `axis_label_format` | The number format of the grid labels, such as `"0,0.0"`, `"$0,0"` or `"0.0a"`. Only shows when the grid is on. | `None` (automatic) |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.BulletBarChart
```
