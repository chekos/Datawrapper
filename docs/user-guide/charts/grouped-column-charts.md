# GroupedColumnChart

A grouped column chart draws a cluster of columns for each item, so you can compare several numbers side by side.

## A simple example

The block below compares how many riders two bus lines carried in two seasons. Each row is one cluster, and each other column becomes a column in it. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.GroupedColumnChart(
    title="Daily riders on two bus lines",
    data=pd.DataFrame(
        {
            "Line": ["Red", "Blue", "Green"],
            "Winter": [1200, 950, 600],
            "Summer": [1500, 700, 880],
        }
    ),
    show_value_labels="always",
)
chart.create()
```

## A detailed example

A grouped column chart draws one cluster of columns for each row of the data, one column per data column, side by side. This example, drawn from [Datawrapper's grouped column chart examples](https://www.datawrapper.de/docs/grouped-column-charts-examples), compares the number of nurses and doctors per 1,000 people in four places. It uses custom colors, labels inside the columns, no grid or axis labels, sorted and reversed clusters, and a wider gap between the clusters.

<iframe title="Finland has more than five nurses for every doctor" aria-label="Grouped Columns" id="datawrapper-chart-hfDPZ" src="https://datawrapper.dwcdn.net/hfDPZ/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Practicing doctors and nurses per 1,000 people, 2021 or nearest year
df = pd.DataFrame(
    {
        "Place": ["Norway", "Switzerland", "OECD", "Finland"],
        "Doctors": [5.2, 4.4, 3.7, 3.6],
        "Nurses": [18.3, 18.4, 9.2, 18.9],
    }
)

chart = dw.GroupedColumnChart(
    # Chart title
    title="Finland has more than five nurses for every doctor",
    # Introductory text
    intro="Practicing doctors and nurses per 1,000 people, 2021 (or nearest year)",
    # Data source attribution
    source_name="OECD",
    source_url="https://www.oecd.org/en/publications/society-at-a-glance-2024_918d8db3-en/full-report/component-33.html",
    # Data from pandas DataFrame
    data=df,
    # One color for each series (each column after the first)
    color_category={"Nurses": "#3488f4", "Doctors": "#002f99"},
    # Sort the clusters by the last series, largest first
    sort_values=True,
    sort_by="last",
    reverse_order=True,
    # More space between the clusters
    series_padding=43,
    # Show the value labels inside the columns
    show_value_labels="always",
    value_labels_placement="inside",
    value_labels_format="0.[0]",
    # No grid lines or axis labels
    y_grid=False,
    y_grid_labels="off",
    # Keep the labels under the columns flat
    rotate_labels="off",
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per cluster, with one column for each column in the cluster: the first column holds the labels, and every column after it becomes a series, drawn in the same order in each cluster.

```python
import pandas as pd
import datawrapper as dw

chart = dw.GroupedColumnChart(
    title="Gold medals at the Olympics",
    data=pd.DataFrame(
        {
            "Games": ["Los Angeles 1984", "Athens 2004", "Paris 2024"],
            "USA": [83, 36, 40],
            "China": [15, 32, 40],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | Colors for particular series, as a dictionary of series name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the series in the color key, as a list of names. | none |
| `color_key` | Show the color key. `show_color_key` and `stack_color_legend` change how it looks. | `True` |
| `series_padding` | The space between the clusters, as a percentage of the cluster width. | `60` |
| `sort_values` | Sort the clusters. `sort_by` picks the series to sort by (`"first"` or `"last"`), and `reverse_order` flips the order. | `False` |
| `show_value_labels` | Show the value labels: `"always"`, `"hover"` or `"off"`. `value_labels_placement` puts them `"outside"` or `"inside"`. | `"hover"` |
| `value_labels_format` | How the value labels are formatted, such as `"0%"`. | `""` |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`) or keep them flat (`"off"`). | `"auto"` |
| `custom_range_y` | Fix the ends of the vertical axis as a pair, such as `[0, 100]`. | none |
| `custom_ticks_y` | Where the vertical axis labels go, as a list of numbers. | none |
| `y_grid` | Draw the horizontal grid lines. `y_grid_format` formats the axis labels. | `True` |
| `y_grid_labels` | Put the axis labels `"outside"`, `"inside"` or turn them `"off"`. | `"outside"` |
| `plot_height_mode`, `plot_height_fixed` | Fix the height of the plot, or scale it with the width. | `"fixed"`, `300` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.GroupedColumnChart
```
