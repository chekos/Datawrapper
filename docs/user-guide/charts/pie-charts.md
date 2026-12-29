# PieChart

A pie chart cuts one circle into a slice for each row of your data, so you can show how a whole divides into a few parts.

## A simple example

This chart shows how Iowa voted in the 2024 presidential election. Each row is one slice, and `show_percent` turns the vote counts into shares of the whole and `color_category` picks the colors.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Candidate": ["Donald Trump", "Kamala Harris", "Everyone else"],
        "Votes": [927019, 707278, 29209],
    }
)

chart = dw.PieChart(
    title="Donald Trump won more than half of Iowa's vote in 2024",
    intro="Share of votes for president",
    source_name="Clerk of the U.S. House of Representatives",
    data=df,
    show_percent=True,
    inside_labels_size=60,
    color_category={"Donald Trump": "#c71e1d", "Kamala Harris": "#15607a"},
)
chart.create()
```

The chart this code makes:

<iframe title="Donald Trump won more than half of Iowa's vote in 2024" aria-label="Pie Chart" id="datawrapper-chart-WxIa2" src="https://datawrapper.dwcdn.net/WxIa2/3/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more pie charts, each with its code.

```{gallery-strip} PieChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per slice. The first column holds the names of the slices. A pie draws one number column. By default Datawrapper picks the first one, and `slices_column` picks another. The numbers do not need to add up to 100: use `show_percent` to turn them into shares of the whole. Datawrapper's pie chart has no annotations.

In the example above, `Candidate` names the slices and `Votes` sets their sizes.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `slice_order` | Order the slices: `"descending"` (largest first), `"ascending"` (smallest first) or `"original"` (as in the data). | `"descending"` |
| `slices_column` | The number column that sets the size of the slices. | first number column |
| `base_color` | One color for all slices, a palette number or a hex color. | the theme's color |
| `color_category` | A color for each slice by name. Add `color_by_column=True` to use it. | none |
| `show_percent` | Turn the numbers into shares of the whole. | `False` |
| `value_label_format` | How the numbers are formatted, such as `"0,0.[00]"`. | `"0,0.[00]"` |
| `show_inside_labels` | Show labels inside the slices. `label_text_slices` and `label_values_slices` pick whether they hold the names and the numbers. | `True` |
| `show_outside_labels` | Show labels outside the pie instead. `outside_labels_color` colors them like their slices and `outside_labels_edge` moves them to the edge. | `False` |
| `inside_labels_size` | How much of the space the pie fills, in percent, with inside labels. `outside_labels_size` does the same with outside labels. | `75` |
| `show_color_key` | Show the color key. `color_key_position` puts it at the `"top"`, `"bottom"`, `"left"` or `"right"`; `stack_color_key` lists the names below each other; `color_key_values` adds the numbers. | `True` |
| `group_num_slices` | How many slices to show before the smallest are grouped into one. `group_text` names the grouped slice. `group_color` sets its color (a hex color, not saved unless set). It shows only when the slice colors come from a color map (`color_category` with `color_by_column=True`). | `5` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.PieChart
```
