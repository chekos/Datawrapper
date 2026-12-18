# MultiplePieChart

A multiple pie chart draws one small pie for each number column of your data, side by side, so you can compare how the same slices are split in different places or groups.

## A simple example

The block below compares how people in two towns travel to work. Each number column (`Hillside` and `Harbor`) becomes its own pie, and the first column names the slices. The "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultiplePieChart(
    title="How people get to work",
    data=pd.DataFrame(
        {
            "Mode": ["Car", "Bus", "Bike", "Walk"],
            "Hillside": [60, 20, 5, 15],
            "Harbor": [30, 35, 15, 20],
        }
    ),
    show_percent=True,
)
chart.create()
```

The chart this code makes:

<iframe title="How people get to work" aria-label="Small multiple pie chart" id="datawrapper-chart-3SWcd" src="https://datawrapper.dwcdn.net/3SWcd/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example is drawn from the multiple pies in [Datawrapper's pie and donut chart examples](https://academy.datawrapper.de/article/188-examples-of-datawrapper-pie-donut-charts). It compares how many people in Germany and in Berlin are married, single, divorced or widowed. The pies show percentages, keep the slices in the order of the data (not largest first), use one custom color for each kind of marital status, and make the pies a little larger than the default.

<iframe title="44% of Germans are married, but only 30% of Berliners" aria-label="Small multiple pie chart" id="datawrapper-chart-JOo9F" src="https://datawrapper.dwcdn.net/JOo9F/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="419" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# People by marital status
df = pd.DataFrame(
    {
        "Marital status": [
            "Married & civil union",
            "Single",
            "Divorced",
            "Widowed",
        ],
        "Germany": [36202000, 35704000, 5692000, 5141000],
        "Berlin": [1117105, 2072744, 318316, 192412],
    }
)

chart = dw.MultiplePieChart(
    # Chart title
    title="44% of Germans are married, but only 30% of Berliners",
    # Data source attribution
    source_name="Amt für Statistik Berlin-Brandenburg & Destatis, 2024",
    source_url="https://www.statistik-berlin-brandenburg.de/datenportal/mats-bevoelkerungsstand",
    # Data from pandas DataFrame
    data=df,
    # Show each slice as a percent, in the order of the data
    show_percent=True,
    slice_order="original",
    # A color for each slice, and color the slices by name
    color_by_column=True,
    color_category={
        "Married & civil union": "#4339ca",
        "Single": "#849baf",
        "Divorced": "#adc0d0",
        "Widowed": "#c2d0dc",
    },
    # Larger pies, and put the color key above them
    pie_size=92,
    color_key_position="top",
)

# Create the chart in Datawrapper
chart.create()
```

## The data

The first column holds the slice names. Every number column after it draws one pie, and the column name is the label above that pie. If you want more than about five slices in each pie, a stacked bar chart is usually easier to read.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultiplePieChart(
    title="Seats won",
    data=pd.DataFrame(
        {
            "Party": ["Red", "Blue", "Green"],
            "2020": [48, 41, 11],
            "2024": [44, 40, 16],
        }
    ),
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultiplePieChart
```
