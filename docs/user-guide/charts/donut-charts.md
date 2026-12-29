# DonutChart

A donut chart cuts one ring into a slice for each row of the data, so you can see how a whole is shared out. It is a pie chart with a hole in the middle, which can hold a total or a short note.

## A simple example

This chart shows how much of Iowa's population lives in its three largest counties. Each row is one slice, `show_percent` turns the numbers into shares, and `center_label` prints the total in the hole.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "County": ["Polk", "Linn", "Scott", "The other 96"],
        "Population": [516185, 231762, 175601, 2317940],
    }
)

chart = dw.DonutChart(
    title="More than a quarter of Iowans live in three counties",
    intro="Share of the state's population, 2024",
    source_name="U.S. Census Bureau",
    data=df,
    show_percent=True,
    center_label=True,
    size_with_inside_labels=60,
)
chart.create()
```

The chart this code makes:

<iframe title="More than a quarter of Iowans live in three counties" aria-label="Donut Chart" id="datawrapper-chart-YQAj0" src="https://datawrapper.dwcdn.net/YQAj0/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more donut charts, each with its code.

```{gallery-strip} DonutChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per slice. The first column holds the names of the slices and the second column holds their sizes, as numbers. Datawrapper works out each share of the whole itself. Rows past the fifth biggest are joined into one slice (change this with `group_num_slices`).

In the example above, `County` names the slices and `Population` sets their sizes.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `donut_hole_size` | How wide the hole is, as a percent of the donut. | `50` |
| `size_with_inside_labels`, `size_with_outside_labels` | How big the donut is, as a percent, when labels sit inside or outside the slices. | `75`, `50` |
| `slice_order` | The order of the slices, such as `"descending"`. | `"descending"` |
| `group_num_slices` | How many slices are drawn before the rest are joined into one. `group_text` names the joined slice. `group_color` sets its color (a hex color, not saved unless set). It shows only when the slice colors come from a color map (`color_category` with `color_by_column=True`). | `5` |
| `show_percent` | Show each slice's share as a percent. | `False` |
| `label_text_slices`, `label_values_slices` | Print the name or the value of each slice. | `True`, `True` |
| `inside_labels` | Put labels inside the slices. | `True` |
| `outside_labels` | Put labels outside the slices. `outside_labels_color` colors them like their slice and `outside_labels_edge` lines them up at the edge. | `False` |
| `center_label` | Print a label in the hole. `center_label_type` is `"total"`, `"single"` (one row, chosen with `center_label_row`) or `"custom"` (your own text in `center_label_custom_text`). | `False` |
| `value_label_format` | How the values are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `show_color_key` | Show the color key. `color_key_position`, `stack_color_key` and `color_key_values` change where it goes and what is in it. | `True` |
| `base_color` | The color of the first slice and where the palette starts. | `0` |
| `color_category` | A color for each slice, by name. Set `color_by_column=True` with it so the colors are used. `category_labels` renames slices in the color key. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.DonutChart
```
