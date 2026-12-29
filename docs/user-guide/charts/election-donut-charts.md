# ElectionDonutChart

An election donut is a half donut that shows how many seats each party won. Its slices add up to the whole house, so the numbers are seats, not percentages.

```{note}
This class was built from only two published examples. Datawrapper shows only two election donuts on its own help pages, so the usual four (one with notes, one with non-default key settings) could not be met. The chart type has no text or range annotations. It models the few settings those two examples use.
```

## A simple example

This chart shows how the seats in the Iowa House of Representatives were split after the 2024 election. Each row is one party, and `color_category` gives each party its color.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Party": ["Republicans", "Democrats"],
        "Seats": [67, 33],
    }
)

chart = dw.ElectionDonutChart(
    title="Republicans won 67 of the 100 seats in the Iowa House",
    intro="Seats after the 2024 election",
    source_name="Iowa Legislature",
    data=df,
    color_category={"Republicans": "#c71e1d", "Democrats": "#15607a"},
)
chart.create()
```

The chart this code makes:

<iframe title="Republicans won 67 of the 100 seats in the Iowa House" aria-label="Election donut chart" id="datawrapper-chart-WSkbf" src="https://datawrapper.dwcdn.net/WSkbf/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more election donut charts, each with its code.

```{gallery-strip} ElectionDonutChart
```

[See the full gallery](../../gallery/index.md).

## The data

One row per party. The first column holds the party names and the next column holds the number of seats each party won. Datawrapper draws the slices in a half circle that adds up to all the seats.

In the example above, `Party` names the slices and `Seats` sets their sizes. To leave the party names off the slices, set `label_text_slices=False`.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | A color for each party, by party name. | none |
| `base_color` | Color of parties without a color of their own, a palette number or a hex color. | `0` |
| `sort_values` | Put the biggest slice first. Switch it off to keep the order of the data. | `True` |
| `group_after` | How many slices to show before the rest are grouped into one slice. | `5` |
| `group_label` | The label of the slice that holds the grouped rest. | none |
| `group_color` | The color of the slice that holds the grouped rest, as a hex color. It shows only when the party colors are on (see `color_by_column`). | not saved |
| `donut_shape` | `"extended-arc"` (what Datawrapper starts with) or `"semicircle"`, which gives the donut a flat bottom edge. Other text draws the default shape. | not saved |
| `color_by_column` | Whether the party colors in `color_category` are used. Datawrapper turns it on itself when there is a color map, so leave it alone unless you want the colors off (`False`). | not saved |
| `majority_line_enabled`, `majority_line_label`, `majority_line_show_label`, `majority_line_show_value` | Draw a line that bisects the donut, with the number of seats needed to win. The label shows only with `majority_line_show_label=True`; blank label text gives Datawrapper's own word, "Majority". `majority_line_show_value=False` hides the number. | not saved |
| `label_text_slices`, `label_values_slices` | Write the party name or the number of seats on each slice. | not saved |
| `show_color_key`, `stack_color_key`, `color_key_values` | Show a color legend (only when at least one slice has a custom color), stack its items vertically, and add the values next to the names. | `False` |
| `number_format` | How the numbers are formatted, such as `"0,0.[00]"`. | `"0,0.[00]"` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.ElectionDonutChart
```
