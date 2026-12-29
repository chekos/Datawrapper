# MultiplePieChart

A multiple pie chart draws one small pie for each number column of your data, side by side, so you can compare how the same slices are split in different places or groups.

## A simple example

This chart compares the ages of people in three Iowa counties. Each number column becomes its own pie, and each row is one slice. `slice_order` keeps the ages in order, from youngest to oldest.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Age": ["Under 18", "18 to 64", "65 and older"],
        "Story": [16.0, 70.1, 13.9],
        "Polk": [23.9, 61.5, 14.5],
        "Dickinson": [18.6, 51.7, 29.7],
    }
)

chart = dw.MultiplePieChart(
    title="Dickinson County is older than Story and Polk counties",
    intro="Percent of residents in each age group, 2024",
    source_name="U.S. Census Bureau",
    data=df,
    show_percent=True,
    slice_order="original",
)
chart.create()
```

The chart this code makes:

<iframe title="Dickinson County is older than Story and Polk counties" aria-label="Small multiple pie chart" id="datawrapper-chart-3SWcd" src="https://datawrapper.dwcdn.net/3SWcd/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more multiple pie charts, each with its code.

```{gallery-strip} MultiplePieChart
```

[See the full gallery](../../gallery/index.md).

## The data

The first column holds the slice names. Every number column after it draws one pie, and the column name is the label above that pie. If you want more than about five slices in each pie, a stacked bar chart is usually easier to read.

In the example above, `Age` names the slices, and each county is a pie.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `show_percent` | Show each slice as a percent of its pie. | `False` |
| `slice_order` | Order the slices `"descending"` (largest first), `"ascending"` or as in the `"original"` data. | `"descending"` |
| `group_num_slices` | Keep this many slices in each pie and join the rest into one group. `group_text` names the group. `group_color` sets its color (a hex color, not saved unless set). It shows only when the slice colors come from a color map (`color_category` with `color_by_column=True`). | `5` |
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

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultiplePieChart
```
