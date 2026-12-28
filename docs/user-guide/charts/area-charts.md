# AreaChart

An area chart fills the space under each line, so you can see how a total builds up over time.

## A simple example

The block below stacks the coffee and tea sold at a cafe over four months. The first column is the x axis and each other column becomes an area. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.AreaChart(
    title="Drinks sold at the corner cafe",
    data=pd.DataFrame(
        {
            "Month": ["2024-01", "2024-02", "2024-03", "2024-04"],
            "Coffee": [320, 350, 410, 380],
            "Tea": [150, 160, 140, 170],
        }
    ),
    stack_areas=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Drinks sold at the corner cafe" aria-label="Area Chart" id="datawrapper-chart-AZ1Ec" src="https://datawrapper.dwcdn.net/AZ1Ec/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example recreates [a stacked area chart published by Datawrapper](https://datawrapper.dwcdn.net/HFvPh/) about immigration to the United States. It turns the table on its side so each region becomes an area, draws smooth edges between the points, gives each region or country its own color, hides the color key and labels the areas with text notes instead. Shaded ranges mark the two world wars.

```{gallery-example} area/migration
```

## The data

The first column is the x axis, and every other column becomes an area.

```python
import pandas as pd
import datawrapper as dw

chart = dw.AreaChart(
    title="Migration by region",
    data=pd.DataFrame(
        {"Year": ["2019", "2020", "2021"], "Asia": [3, 4, 5], "Europe": [4, 3, 3]}
    ),
    stack_areas=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `stack_areas` | Stack the areas on top of each other. `stack_to_100` makes them fill the full height. | `True` |
| `area_opacity` | How see-through the areas are. | `0.5` |
| `interpolation` | How the edges are drawn between points. | `"linear"` |
| `sort_areas` | How the areas are ordered. | `"keep"` |
| `show_color_key` | Show a color key above the chart. | `True` |
| `stack_color_legend` | Stack the color key entries on top of each other. | `False` |
| `reverse_color_legend` | Reverse the order of the color key. | `False` |
| `area_separator_lines` | Draw lines between the areas. | `False` |
| `plot_height_mode` | Whether the plot height is fixed or a ratio. | `"fixed"` |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.AreaChart
