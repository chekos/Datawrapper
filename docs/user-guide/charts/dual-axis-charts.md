# DualAxisChart

A dual axis chart draws data columns against two vertical axes, a left one and a right one, so you can put two measures with different units in one chart.

```{note}
This class was built from nine published example charts and is checked against Datawrapper's own definition of the type. The definition is served from `GET /v3/workspaces/{slug}/visualizations/dual-axis`, not from the older `GET /v3/visualizations`. In three places the definition does not match what Datawrapper draws: it says the color key and the tick-and-grid lines are on, but a chart with nothing saved draws no color key and tick-style grids on both axes. A live check (`scripts/live_check_defaults.py DualAxisChart`) draws a chart with nothing saved and one with the library defaults, and both come out the same, so the defaults here follow what is drawn. The type has a fixed height, because its definition has `supportsFitHeight`, so exports keep the height you ask for.
```

## A simple example

The block below plots monthly rainfall as columns against the right axis and temperature as a line against the left axis. The left axis (the blue line) is the temperature and the right axis (the dark columns) is the rainfall. Datawrapper reads month names such as "Jan" as dates, so the first label also shows a year. The detailed example and "Key settings" below show what else you can change.

<iframe title="Rain and temperature, January to April" aria-label="Dual axis chart" id="datawrapper-chart-bnusC" src="https://datawrapper.dwcdn.net/bnusC/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

chart = dw.DualAxisChart(
    title="Rain and temperature, January to April",
    data=pd.DataFrame(
        {
            "Month": ["Jan", "Feb", "Mar", "Apr"],
            "Temperature (°C)": [31, 32, 29, 25],
            "Rainfall (mm)": [16, 13, 20, 38],
        }
    ),
    y_columns=["Temperature (°C)"],
    y2_columns=["Rainfall (mm)"],
    other_mark_type="column",
    other_mark_axis="y2",
)
chart.create()
```

## A detailed example

This example is adapted from one of the sample charts, a [published Datawrapper example](https://datawrapper.dwcdn.net/JiXNq/2/) of rainfall and temperature in Perth, Australia (first four months of its data). It puts both temperatures on the left axis and rainfall on the right, with chosen colors, friendlier names in the color key and a title on each axis. It has not been drawn live, so there is no embedded picture.

<iframe title="Rainfall and temperature in Perth, Australia" aria-label="Dual axis chart" id="datawrapper-chart-CtkDD" src="https://datawrapper.dwcdn.net/CtkDD/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Month": ["January", "February", "March", "April"],
        "Mean max temperature": [31.4, 31.7, 29.7, 26],
        "Mean min temperature": [18.2, 18.4, 16.9, 13.8],
        "Mean rainfall in mm": [15.9, 12.7, 20, 35.1],
    }
)

chart = dw.DualAxisChart(
    title="Rainfall and temperature in Perth, Australia",
    data=df,
    # Both temperatures on the left axis, rainfall on the right
    y_columns=["Mean max temperature", "Mean min temperature"],
    y2_columns=["Mean rainfall in mm"],
    # The columns of the right axis are drawn as columns
    other_mark_type="column",
    other_mark_axis="y2",
    # One color for each series
    color_category={
        "Mean max temperature": "#c71e1d",
        "Mean min temperature": "#15607a",
        "Mean rainfall in mm": "#c0e8ea",
    },
    # Names to show in the color key
    category_labels={
        "Mean max temperature": "Max temp.",
        "Mean min temperature": "Min temp.",
        "Mean rainfall in mm": "Rainfall",
    },
    # A title on each axis
    axis_title_y="Temperature (°C)",
    axis_title_y2="Rainfall (mm)",
    show_y_axis_titles=True,
)
chart.create()
```

## The data

The first column holds the labels or dates along the bottom. Every other column is a series. Name the series that belong to the left axis in `y_columns` and the ones that belong to the right axis in `y2_columns`. The samples show how the two axes are drawn: `other_mark_axis` says which axis holds the series drawn as `other_mark_type` (`"column"`, `"line"` or `"area"`), and in the samples the series of the other axis carry an entry in `lines`, the per-series settings (line width, symbols, value labels and interpolation).

```python
import pandas as pd
import datawrapper as dw

chart = dw.DualAxisChart(
    title="Guests and nightly rate",
    data=pd.DataFrame(
        {
            "Year": [2015, 2016, 2017],
            "Domestic guests": [12400, 12900, 13300],
            "International guests": [8600, 9100, 9800],
            "Avg nightly rate (€)": [89, 93, 97],
        }
    ),
    y_columns=["Domestic guests", "International guests"],
    y2_columns=["Avg nightly rate (€)"],
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them. Defaults follow Datawrapper's definition, except where a live check showed otherwise (see the note at the top).

| Setting | What it does | Default |
|---|---|---|
| `y_columns`, `y2_columns` | The series drawn against the left and the right axis, as lists of column names. | not set |
| `other_mark_type`, `other_mark_axis` | How the series of one axis are drawn (`"column"`, `"line"` or `"area"`) and which axis (`"y"` or `"y2"`) that is. | `"column"`, `"y"` |
| `sort_areas` | The order of stacked areas, from the bottom: `"keep"` (the order of the data columns), `"asc"` (smallest at the bottom) or `"desc"` (largest at the bottom). | `"keep"` |
| `stack` | Whether columns or areas (whichever are the other marks) are stacked on top of each other. Turn it off to draw them side by side or overlapping. | `True` |
| `stack_to_100` | Show stacked columns or areas as shares, so that every total adds up to 100%. | `False` |
| `totals_labels` | Show the total on top of each stacked column. It does nothing if some columns mix positive and negative values. | `False` |
| `rotate_labels` | Turn text labels on the horizontal axis sideways: `"on"`, `"off"`, or `"auto"` (turn them only when they would overlap). | `"auto"` |
| `area_separator_lines` | Draw lines between stacked areas. It only shows when the other marks are areas. | `False` |
| `area_separator_color` | The color of those lines, as a hex color such as `"#ffffff"` or a number for a color in the palette. It only matters when `area_separator_lines` is on. | `0` |
| `area_opacity` | How solid areas are, from `0` (see-through) to `1` (solid). Values outside that range are refused. | `0.5` |
| `lines` | Settings for single series, as a dictionary of column name to Datawrapper's own settings (width, symbols, value labels, interpolation). | none |
| `interpolation`, `interpolation_y2` | How lines are joined on each axis, such as `"linear"`, `"step"` or `"monotone-x"`. | `"linear"` |
| `bar_padding` | The space between columns, as a percentage. | `60` |
| `color_category` | Colors for particular series, as a dictionary of column name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names. | none |
| `base_color`, `base_color_y2` | The base color of each axis. `use_base_colors` switches them on or off. | `0`, not set |
| `show_color_key` | Show the color key. `legend_split` is `"horizontal"` or `"combined"`. | `True` |
| `axis_title_y`, `axis_title_y2` | Titles for the two axes. `show_y_axis_titles` shows them. | empty, `False` |
| `custom_range_y`, `custom_range_y2` | Fix the ends of an axis as a pair, such as `[0, 100]`. | not set |
| `custom_ticks_y`, `custom_ticks_y2` | Where the ticks go on an axis. | not set |
| `x_grid`, `y_grid`, `y2_grid` | Grid lines: `"on"`, `"off"` or `"ticks"`. | `"off"`, `"on"`, `"on"` |
| `y_grid_format`, `y2_grid_format` | How the axis labels are formatted, such as `"0a"`. | not set |
| `dual_y_ticks_aligned` | Line up the ticks of the two axes. | `True` |
| `value_labels` | Show value labels (`enabled`) and where they go (`placement`). `value_labels_format` and `value_labels_format_y2` format them. | off |
| `plot_height_mode` | `"fixed"` (with `plot_height_fixed`) or `"ratio"` (with `plot_height_ratio`). | `"fixed"` |
| `show_tooltips`, `tooltip_x_format` | Tooltips on hover and how the x value is formatted. | `True`, not set |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges. A note can name the axis its y value belongs to with `y_axis` (`"y"` or `"y2"`), and `use_axis_color` (notes) takes that axis's color. | none |

A few settings in the samples stay in `raw_metadata` without a field of their own: they appear with the same value in nearly every sample (`scale-y`, `label-colors`, and others), or in a single sample as left-overs that look like they came from a multiple lines chart (`gridLayout`, `panels`, `sort`, `symbols`). They are read and written back unchanged.

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.DualAxisChart
```
