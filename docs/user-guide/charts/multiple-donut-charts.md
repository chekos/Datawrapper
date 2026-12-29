# MultipleDonutChart

A multiple donut chart draws one donut for each number column of your data, so you can compare how several groups split into the same parts.

## A simple example

This chart shows how Iowa's sources of electricity changed over twenty years. Each number column becomes one donut, and each row is one slice.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Source": ["Wind", "Coal", "Natural gas", "Nuclear", "Other"],
        "2004": [2.4, 81.6, 1.9, 11.4, 2.7],
        "2014": [28.7, 59.3, 2.4, 7.3, 2.3],
        "2024": [62.8, 20.5, 13.9, 0, 2.8],
    }
)

chart = dw.MultipleDonutChart(
    title="Wind now makes most of Iowa's electricity",
    intro="Percent of electricity generated from each source",
    source_name="U.S. Energy Information Administration",
    data=df,
    show_percent=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Wind now makes most of Iowa's electricity" aria-label="Small multiple donut chart" id="datawrapper-chart-bWf47" src="https://datawrapper.dwcdn.net/bWf47/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more multiple donut charts, each with its code.

```{gallery-strip} MultipleDonutChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row for each slice and one number column for each donut. The first column holds the slice names, and the header of each number column becomes the title of its donut.

In the example above, `Source` names the slices, and each year is a donut.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `donut_hole_size` | How wide the hole is, as a percent of the donut. | `50` |
| `slice_order` | Order the slices `"descending"`, `"ascending"` or by the `"original"` row order. | `"descending"` |
| `highlighted_series` | Slices to highlight, as a list of names. The others are faded. | none |
| `show_percent` | Show values as percents of the whole. | `False` |
| `group_num_slices` | How many slices to show before the rest are grouped. `group_text` names the grouped slice. `group_color` sets its color (a hex color, not saved unless set). It shows only when the slice colors come from a color map (`color_category` with `color_by_column=True`). | `5` |
| `base_color`, `color_category` | The first slice color, and a color for each slice name. | `0`, none |
| `color_key` | Show the color key. `color_key_position` puts it at the `"top"` or `"left"`. | `True` |
| `donut_center_label` | Write the total (or one chosen row) in the hole of each donut. | `False` |
| `inside_labels` | Write labels inside the slices. | `True` |
| `pie_size`, `min_column_width` | How much of its space each donut fills (a percent), and the narrowest a donut's cell in the grid can be (pixels). | `75`, `120` |
| `group_value_label` | Write a value under each donut: the `"total"`, or one chosen row (`group_value_label_type="single"` with `group_value_label_row`). | `False` |
| `value_label_format` | How the values are formatted, such as `"0%"`. | `"0,0.[00]"` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleDonutChart
```
