# PieChart

A pie chart cuts one circle into a slice for each row of your data, so you can show how a whole divides into a few parts.

## A simple example

The block below shows how three parties split the seats in a council. The first column names the slices and the number column sets how big each one is. With `show_percent` on, the numbers are drawn as shares of the whole. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.PieChart(
    title="Seats on the town council",
    data=pd.DataFrame(
        {
            "Party": ["Greens", "Reds", "Blues"],
            "Seats": [48, 31, 12],
        }
    ),
    show_percent=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Seats on the town council" aria-label="Pie Chart" id="datawrapper-chart-WxIa2" src="https://datawrapper.dwcdn.net/WxIa2/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

A pie chart shows one number column as slices of a whole. This example recreates [a pie chart published by Datawrapper](https://datawrapper.dwcdn.net/oMYwQ/7/) about how land in Germany is used. It gives each kind of land its own color, puts the color key on the right with the number beside each name, and leaves the slice names off the pie itself.

```{gallery-example} pie/land-use-germany
```

## The data

One row per slice. The first column holds the names of the slices. A pie draws one number column. By default Datawrapper picks the first one, and `slices_column` picks another. The numbers do not need to add up to 100: use `show_percent` to turn them into shares of the whole. Datawrapper's pie chart has no annotations.

```python
import pandas as pd
import datawrapper as dw

chart = dw.PieChart(
    title="Which way did you vote?",
    data=pd.DataFrame(
        {
            "Answer": ["Yes", "No", "Not sure"],
            "Votes": [310, 240, 50],
            "Last year": [280, 260, 60],
        }
    ),
    slices_column="Last year",
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.PieChart
```
