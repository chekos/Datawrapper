# DonutChart

A donut chart cuts one ring into a slice for each row of the data, so you can see how a whole is shared out. It is a pie chart with a hole in the middle, which can hold a total or a short note.

## A simple example

The block below splits one town's electricity supply by source. The slices are drawn from the biggest to the smallest, `show_percent` prints each share as a percent and `center_label` prints the total in the hole. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.DonutChart(
    title="Where the town's electricity comes from",
    data=pd.DataFrame(
        {
            "Source": ["Wind", "Solar", "Gas", "Coal"],
            "Share": [40, 25, 20, 15],
        }
    ),
    show_percent=True,
    center_label=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Where the town's electricity comes from" aria-label="Donut Chart" id="datawrapper-chart-YQAj0" src="https://datawrapper.dwcdn.net/YQAj0/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

A donut chart gives each row of the data one slice. This example is drawn from [Datawrapper's pie and donut chart examples](https://www.datawrapper.de/docs/examples-of-datawrapper-pie-donut-charts). It shows how land is used in Germany: it picks a color for each kind of land, makes the hole a little smaller, shows each share as a percent, moves the color key to the right with the values in it, and prints the total in the hole.

<iframe title="Land use in Germany" aria-label="Donut Chart" id="datawrapper-chart-ibefU" src="https://datawrapper.dwcdn.net/ibefU/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Square kilometers
df = pd.DataFrame(
    {
        "Kind of land": [
            "Housing & traffic",
            "Other land",
            "Agriculture",
            "Forest",
            "Water",
        ],
        "square km": [49254, 11300, 182637, 106170, 8219],
    }
)

chart = dw.DonutChart(
    # Chart title
    title="Land use in Germany",
    # Introductory text
    intro="How are the 357,580 km² used that cover the territory of Germany?",
    # Data source attribution
    source_name="Umweltbundesamt",
    source_url="https://www.umweltbundesamt.de/daten/flaeche-boden-land-oekosysteme/flaeche/struktur-der-flaechennutzung#textpart-1",
    # Data from pandas DataFrame
    data=df,
    # One color for each kind of land, taken from the color map
    color_by_column=True,
    color_category={
        "Housing & traffic": "#bf9988",
        "Other land": "#989898",
        "Agriculture": "#97cb7c",
        "Forest": "#468340",
        "Water": "#62a0bd",
    },
    # A smaller hole and a bigger ring
    donut_hole_size=45,
    size_with_inside_labels=85,
    # Show each share as a percent
    show_percent=True,
    # Put the color key to the right of the donut, with the values in it
    color_key_position="right",
    color_key_values=True,
    # Print the total in the hole
    center_label=True,
    center_label_total_text="Total",
    # Join everything past the fifth slice into one called "Other"
    group_num_slices=5,
    group_text="Other",
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per slice. The first column holds the names of the slices and the second column holds their sizes, as numbers. Datawrapper works out each share of the whole itself. Rows past the fifth biggest are joined into one slice (change this with `group_num_slices`).

```python
import pandas as pd
import datawrapper as dw

chart = dw.DonutChart(
    title="Votes by party",
    data=pd.DataFrame(
        {
            "Party": ["Red", "Blue", "Green"],
            "Votes": [5200, 4100, 900],
        }
    ),
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.DonutChart
```
