# ElectionDonutChart

An election donut is a half donut that shows how many seats each party won. Its slices add up to the whole house, so the numbers are seats, not percentages.

```{note}
This class was built from only two published examples. Datawrapper shows only two election donuts on its own help pages, so the usual four (one with notes, one with non-default key settings) could not be met. The chart type has no text or range annotations. It models the few settings those two examples use.
```

## A simple example

The block below shows how a small council's 12 seats were split between three parties. Each party gets its own color. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ElectionDonutChart(
    title="Seats on the town council, 2026",
    data=pd.DataFrame(
        {
            "Party": ["Greens", "Reform", "Unity"],
            "Seats": [5, 3, 4],
        }
    ),
    color_category={"Greens": "#47b641", "Reform": "#589fe0", "Unity": "#d62728"},
)
chart.create()
```

The chart this code makes:

<iframe title="Seats on the town council, 2026" aria-label="Election donut chart" id="datawrapper-chart-WSkbf" src="https://datawrapper.dwcdn.net/WSkbf/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example is drawn from the "European Parliament MEPs" chart on [Datawrapper's election donut how-to page](https://www.datawrapper.de/academy/how-to-create-an-election-donut). It shows the seats won by each political group in 2024. It keeps the rows in the order of the data (`sort_values=False`), so the groups sit left to right in the order they are listed, and gives every group its own color.

<iframe title="European Parliament MEPs" aria-label="Election donut chart" id="datawrapper-chart-bGKwb" src="https://datawrapper.dwcdn.net/bGKwb/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Groups": [
            "The Left",
            "S&D",
            "Greens/EFA",
            "Renew",
            "EPP",
            "ECR",
            "PfE",
            "ESN",
            "Non-attached",
        ],
        "Seats": [45, 135, 53, 78, 184, 84, 85, 27, 28],
    }
)

chart = dw.ElectionDonutChart(
    # Chart title
    title="European Parliament MEPs",
    # Introductory text
    intro="Seats by political group, 2024-2029",
    # Data source attribution
    source_name="European Parliament, 2026",
    source_url="https://results.elections.europa.eu/en/tools/widget-country/2024-2029/",
    # Data from pandas DataFrame
    data=df,
    # Keep the groups in the order of the data instead of biggest first
    sort_values=False,
    # Show every group as its own slice
    group_after=9,
    # One color for each group
    color_category={
        "The Left": "#d23b33",
        "S&D": "#ea3323",
        "Greens/EFA": "#72bb66",
        "Renew": "#4397f7",
        "EPP": "#22549b",
        "ECR": "#1e76b4",
        "PfE": "#123262",
        "ESN": "#242f3b",
        "Non-attached": "#989898",
    },
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per party. The first column holds the party names and the next column holds the number of seats each party won. Datawrapper draws the slices in a half circle that adds up to all the seats.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ElectionDonutChart(
    title="Seats won",
    data=pd.DataFrame({"Party": ["Red", "Blue"], "Seats": [60, 40]}),
)
```

To leave the party names off the slices:

```python
import pandas as pd
import datawrapper as dw

chart = dw.ElectionDonutChart(
    title="Seats won",
    data=pd.DataFrame({"Party": ["Red", "Blue"], "Seats": [60, 40]}),
    color_category={"Red": "#d62728", "Blue": "#589fe0"},
    label_text_slices=False,
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.ElectionDonutChart
```
