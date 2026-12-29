# MultipleColumnChart

A multiple column chart draws one small column chart for each series, side by side, so each one is easy to read.

## A simple example

This chart shows how much rain and snow fell on four Iowa cities over four years, one small chart per city. The first column of the data is the x axis and each other column becomes a panel.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Year": ["2022", "2023", "2024", "2025"],
        "Des Moines": [30.62, 24.96, 36.52, 35.20],
        "Dubuque": [31.48, 32.29, 40.56, 32.16],
        "Sioux City": [15.35, 27.63, 32.29, 27.57],
        "Waterloo": [34.08, 22.65, 40.98, 35.49],
    }
)

chart = dw.MultipleColumnChart(
    title="Wet and dry years in four Iowa cities",
    intro="Rain and melted snow, in inches",
    source_name="NOAA",
    data=df,
)
chart.create()
```

The chart this code makes:

<iframe title="Wet and dry years in four Iowa cities" aria-label="Small multiple column chart" id="datawrapper-chart-QN5q6" src="https://datawrapper.dwcdn.net/QN5q6/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more multiple column charts, each with its code.

```{gallery-strip} MultipleColumnChart
```

[See the full gallery](../../gallery/index.md).

## The data

The first column is the x axis, and every other column becomes a small chart of its own, called a panel.

In the example above, `Year` is the x axis and each city is a panel.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `panels` | Settings for individual panels. | none |
| `grid_layout` | Whether the panels use a fixed number of columns or fit the width. | `"fixedCount"` |
| `grid_column` | How many panels go across on a desktop. | `4` |
| `grid_row_height` | The height of each row of panels. | `140` |
| `grid_row_height_mode` | Set the row height as a fixed height (`"fixed"`) or as a ratio of the panel width (`"ratio"`, with `grid_row_height_ratio`). | `"fixed"` |
| `independent_y_scales` | Give every panel its own y axis scale. `independent_y_scales_rounded` rounds them to tidy numbers. | `False` |
| `color_panel_titles` | Color the panel titles like the columns. | `False` |
| `panel_sort_indexes` | The position of each panel, by column name. | none |
| `highlights` | Columns to highlight. | none |
| `overlays` | Colored bars or ranges behind or over the columns, as `BarOverlay` objects. | none |
| `sort` | Sort the panels. `sort_by` picks how, and `sort_reverse` flips the order. | `False` |
| `show_value_labels` | Show value labels on the columns. | `"off"` |
| `value_labels_prevent_overlap` | Hide value labels that would run into each other. | `True` |
| `reverse_order` | Reverse the order of the columns in every panel. | `False` |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | `"auto"` |
| `x_grid_alignment` | Where the x axis labels sit when the data has negative values: `"baseline"` (along the zero line) or `"bottom"` (at the bottom of the chart). | `"baseline"` |
| `y_grid_label_all_columns` | Show the y axis labels in every column of panels, not just the leftmost. Only shows when `y_grid_labels` is on. | `False` |
| `x_grid_labels` | Show the labels of the x axis. | `"on"` |
| `y_grid_labels` | Where the y axis labels go: `"inside"`, `"outside"` or `"off"`. `y_grid_label_align` puts them on the `"left"` or `"right"`. | `"inside"` |
| `negative_color` | A color for negative values, if you want one. | `None` |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |
| `exclude_from_color_key` | Columns to leave out of the color key, as a list of names. | none |
| `stack_color_legend` | Stack the color key items vertically instead of side by side. Only shows when `show_color_key` is on. | `False` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

### Chart parameters

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnChart
```

### MultipleColumnTextAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnTextAnnotation
```

### MultipleColumnRangeAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnRangeAnnotation
```

### MultipleColumnXRangeAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnXRangeAnnotation
```

### MultipleColumnYRangeAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnYRangeAnnotation
```

### MultipleColumnXLineAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnXLineAnnotation
```

### MultipleColumnYLineAnnotation

```{eval-rst}
.. parameter-table:: datawrapper.charts.MultipleColumnYLineAnnotation
```
