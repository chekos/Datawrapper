# GroupedColumnChart

A grouped column chart draws a cluster of columns for each item, so you can compare several numbers side by side.

## A simple example

This chart compares births and deaths in Iowa over four years. Each row of the data is drawn in its own color, and each other column is one cluster, so births and deaths sit side by side within each year.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Event": ["Births", "Deaths"],
        "2021": [35887, 35432],
        "2022": [36825, 35586],
        "2023": [36475, 32979],
        "2024": [36301, 32472],
    }
)

chart = dw.GroupedColumnChart(
    title="Births outnumber deaths in Iowa",
    intro="Years ending July 1",
    source_name="U.S. Census Bureau",
    data=df,
    show_value_labels="always",
)
chart.create()
```

The chart this code makes:

<iframe title="Births outnumber deaths in Iowa" aria-label="Grouped column chart" id="datawrapper-chart-yxIMs" src="https://datawrapper.dwcdn.net/yxIMs/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more grouped column charts, each with its code.

```{gallery-strip} GroupedColumnChart
```

[See the full gallery](../../gallery/index.md).

## The data

By default, each row is one color in the color key (the first column holds its name), and each other column is one cluster, labelled by its header. To draw one cluster for each row instead, flip the data with `transformations={"transpose": True}`.

In the example above, `Births` and `Deaths` are the two colors, and each year is a cluster.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `color_category` | Colors for particular bars, as a dictionary of name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the names in the color key, as a list. | none |
| `color_key` | Show the color key. `show_color_key` and `stack_color_legend` change how it looks. | `True` |
| `series_padding` | The space between the clusters, as a percentage of the cluster width. | `30` |
| `sort_values` | Sort the clusters. `sort_by` picks the bar to sort by (`"first"` or `"last"`), and `reverse_order` flips the order. | `False` |
| `show_value_labels` | Show the value labels: `"always"`, `"hover"` or `"off"`. `value_labels_placement` puts them `"outside"` or `"inside"`. | `"hover"` |
| `value_labels_format` | How the value labels are formatted, such as `"0%"`. | `""` |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | `"auto"` |
| `x_grid_alignment` | Where the x axis labels sit when the data has negative values: `"baseline"` (along the zero line) or `"bottom"` (at the bottom of the chart). | `"baseline"` |
| `custom_range_y` | Fix the ends of the vertical axis as a pair, such as `[0, 100]`. | none |
| `custom_ticks_y` | Where the vertical axis labels go, as a list of numbers. | none |
| `y_grid` | Draw the horizontal grid lines. `y_grid_format` formats the axis labels. | `True` |
| `y_grid_labels` | Put the axis labels `"outside"`, `"inside"` or turn them `"off"`. | `"outside"` |
| `plot_height_mode`, `plot_height_fixed` | Fix the height of the plot, or scale it with the width. | `"fixed"`, `300` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.GroupedColumnChart
```
