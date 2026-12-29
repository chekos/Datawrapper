# MultipleDonutChart

A multiple donut chart draws one donut for each number column of your data, so you can compare how several groups split into the same parts.

## A simple example

The block below shows how three groups of adults share the wealth in a country. Each number column becomes one donut, and each row becomes one slice.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleDonutChart(
    title="Who owns the wealth?",
    data=pd.DataFrame(
        {
            "Group": ["Bottom 50%", "Next 40%", "Top 10%"],
            "France": [5, 35, 60],
            "Germany": [3, 29, 68],
        }
    ),
    show_percent=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Who owns the wealth?" aria-label="Small multiple donut chart" id="datawrapper-chart-bWf47" src="https://datawrapper.dwcdn.net/bWf47/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example comes from [Datawrapper's pie and donut chart examples](https://academy.datawrapper.de/article/188-examples-of-datawrapper-pie-donut-charts). It shows how the wealth of three countries splits between the poorest half, the next 40 percent and the richest tenth of adults. Each country column is one donut, and each row is one slice. It sets a color for every slice, makes the hole a little smaller, puts the smallest slice first (`slice_order="ascending"`), formats the values as percents, and writes the share of the first row under each donut.

<iframe title="Who gets which slice of the pie?" aria-label="Multiple Donuts" id="datawrapper-chart-l1Q6p" src="https://datawrapper.dwcdn.net/l1Q6p/4/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Each country's shares of net personal wealth, in percent
df = pd.DataFrame(
    {
        "Group": ["bottom 50%", "next 40%", "top 10%"],
        "Denmark": [4.05, 45.69, 50.26],
        "China": [6.32, 25.63, 68.05],
        "USA": [0.96, 29.50, 69.54],
    }
)

chart = dw.MultipleDonutChart(
    # Chart title
    title="Who gets which slice of the pie?",
    # Introductory text
    intro="How much of the wealth of a country do the poorest 50% own? How much do the top 10% own?",
    # Data source attribution
    source_name="World Inequality Database",
    source_url="https://wid.world/data/",
    # A note under the chart
    notes="Data for 2024. Shares of net personal wealth among adults, with wealth split equally within couples.",
    # Data from pandas DataFrame
    data=df,
    # One color for each slice name
    color_category={
        "bottom 50%": "#c71e1d",
        "next 40%": "#f1e2c5",
        "top 10%": "#15607a",
    },
    # A smaller hole, and the smallest slice first
    donut_hole_size=40,
    slice_order="ascending",
    # Make the donuts fill more of their space and the grid cells narrower
    pie_size=97,
    min_column_width=115,
    # Format the values as percents with at most one decimal
    value_label_format="0.[0]%",
    # Write the first row's share under each donut
    group_value_label=True,
    group_value_label_type="single",
    group_value_label_row=0,
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row for each slice and one number column for each donut. The first column holds the slice names, and the header of each number column becomes the title of its donut.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleDonutChart(
    title="Where the money goes",
    data=pd.DataFrame(
        {
            "Spending": ["Rent", "Food", "Other"],
            "Household A": [900, 400, 200],
            "Household B": [1200, 300, 500],
        }
    ),
)
```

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

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleDonutChart
```
