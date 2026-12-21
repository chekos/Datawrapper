# MultipleLineChart

A multiple line chart draws one small line chart for each series, side by side, so each line is easy to read.

## A simple example

The block below shows the daily high temperature in three cities over four months, one small chart per city. The first column is the x axis and each other column becomes a panel. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleLineChart(
    title="Daily high temperature (°C)",
    data=pd.DataFrame(
        {
            "Month": ["Jun", "Jul", "Aug", "Sep"],
            "Oslo": [18, 21, 20, 14],
            "Cairo": [35, 36, 36, 33],
            "Lima": [19, 18, 18, 19],
        }
    ),
    grid_column=3,
)
chart.create()
```

The chart this code makes:

<iframe title="Daily high temperature (°C)" aria-label="Small multiple line chart" id="datawrapper-chart-lKG3f" src="https://datawrapper.dwcdn.net/lKG3f/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example is drawn from [Datawrapper's multiple lines examples](https://www.datawrapper.de/docs/examples-of-datawrapper-multiple-lines-charts). It shows the number of regular bikes and e-bikes sold in Germany, with a name for each panel, symbols at the ends of the lines, a light area fill, a shaded range and a note. The data is typed in, so it runs offline.

<iframe title="Bike sales in Germany are flat, but e-bikes have taken a growing share" aria-label="Small multiple line chart" id="datawrapper-chart-HUSuF" src="https://datawrapper.dwcdn.net/HUSuF/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Year": [str(year) for year in range(2014, 2026)],
        "Bike sales": [3.6, 3.8, 3.5, 3.1, 3.2, 3.0, 3.1, 2.7, 2.4, 1.9, 1.8, 1.8],
        "E-bike sales": [0.5, 0.5, 0.6, 0.7, 1.0, 1.4, 2.0, 2.0, 2.2, 2.1, 2.1, 2.0],
    }
)
df["Both"] = (df["Bike sales"] + df["E-bike sales"]).round(1)

chart = dw.MultipleLineChart(
    # Chart title and notes
    title="Bike sales in Germany are flat, but e-bikes have taken a growing share",
    intro="Bikes sold, in millions, 2014 to 2025",
    source_name="ZIV",
    data=df,
    # Two panels across, with each panel a little wider than it is tall
    grid_column=2,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=0.57,
    # Give every panel its own y axis scale
    independent_y_scales=True,
    # Name each panel
    panels=[
        dw.MultipleColumnPanel(column="Bike sales", title="Regular bikes"),
        dw.MultipleColumnPanel(column="E-bike sales", title="E-bikes"),
        dw.MultipleColumnPanel(column="Both", title="Bikes and e-bikes together"),
    ],
    # One color for each line
    color_category={
        "Bike sales": "#f86c4d",
        "E-bike sales": "#b64f74",
        "Both": "#fa8c00",
    },
    # Draw a symbol at the first and last point of every line
    symbols=dw.MultipleLineSymbols(enabled=True, on="both", size=4),
    # Fill the area under each line in the line's own color
    area_fill=dw.MultipleLineAreaFill(enabled=True, use_line_color=True, opacity=0.14),
    # Axis labels
    custom_ticks_x=[2014, 2017, 2020, 2025],
    y_grid_format="0.[0]",
    # Shade the Covid years and add a note on one panel
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            type="x",
            x0="2019/06/29",
            x1="2022/05/22",
            plot="Both",
            show_in_all_plots=True,
        ),
    ],
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            text="Covid-19", x="2020/11/23", y=3.6, plot="Both", align="tc", italic=True
        ),
    ],
)
chart.create()
```

## The data

The first column is the x axis, usually dates or years. Every other column becomes a small chart of its own, called a panel, named after the column.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleLineChart(
    title="Population by region",
    data=pd.DataFrame(
        {"Year": ["2019", "2020", "2021"], "Asia": [3, 4, 5], "Europe": [4, 3, 3]}
    ),
    grid_column=2,
    sort=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `panels` | Settings for individual panels, such as a title or hiding one. | none |
| `grid_layout` | Whether the panels use a fixed number of columns or fit the width. | `"fixedCount"` |
| `grid_column` | How many panels go across on a desktop. | `4` |
| `grid_row_height` | The height of each row of panels. | `140` |
| `grid_row_height_mode` | Set the row height as a fixed height (`"fixed"`) or as a ratio of the panel width (`"ratio"`, with `grid_row_height_ratio`). | `"fixed"` |
| `independent_y_scales` | Give every panel its own y axis scale. `independent_y_scales_rounded` rounds them to tidy numbers. `independent_y_scales_extend_to_zero` extends every scale to include zero (written only when you set it). | `False` |
| `color_panel_titles` | Color the panel titles like the lines. | `False` |
| `panel_sort_indexes` | The position of each panel, by column name. | none |
| `sort` | Sort the panels. `sort_by` picks how, and `sort_reverse` flips the order. | `False` |
| `interpolation` | How the lines are drawn between points: `"linear"`, `"step"`, `"monotone-x"` and others. | `"linear"` |
| `symbols` | Symbols on the lines, as a `MultipleLineSymbols` object (`enabled`, `on`, `shape`, `size`, `style`, `opacity`). | off |
| `area_fill` | The fill under the lines, as a `MultipleLineAreaFill` object. Use `to` to fill up to another column. | off |
| `custom_area_fills` | Fills between two lines, as a list of `AreaFill` objects. | none |
| `lines` | Settings for single lines (a title, width, repeated background line), in the form Datawrapper saves. | none |
| `scale_y` | A `"linear"` or `"log"` y axis. | `"linear"` |
| `y_grid_labels` | Where the y axis labels go: `"inside"`, `"outside"` or `"off"`. `y_grid_label_align` puts them on the `"left"` or `"right"`. | `"inside"` |
| `x_grid_label_all` | Show the x axis labels on every panel. | `False` |
| `sync_multiple_tooltips` | Show the tooltip on every panel at once. | `True` |
| `category_labels` | Names to show instead of the column names, as a dictionary of name to label. | none |
| `exclude_from_color_key` | Columns to leave out of the color key, as a list of names. | none |

## Reference

### Chart parameters

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineChart
```

### MultipleLineSymbols

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineSymbols
```

### MultipleLineAreaFill

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleLineAreaFill
```

### MultipleColumnTextAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnTextAnnotation
```

### MultipleColumnRangeAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnRangeAnnotation
```

Panels use `MultipleColumnPanel`, the same class as the
[MultipleColumnChart](multiple-column-charts.md).
