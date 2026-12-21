# ColumnChart

A column chart compares one number across a set of categories, or over time, with vertical columns.

## A simple example

The block below shows the rain that fell in one town over five months. Each row is one column: a label and a height. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ColumnChart(
    title="Rainfall by month (mm)",
    data=pd.DataFrame(
        {
            "Month": ["May", "Jun", "Jul", "Aug", "Sep"],
            "Rain": [64, 48, 31, 40, 72],
        }
    ),
    show_value_labels="always",
)
chart.create()
```

The chart this code makes:

<iframe title="Rainfall by month (mm)" aria-label="Column Chart" id="datawrapper-chart-nfr6n" src="https://datawrapper.dwcdn.net/nfr6n/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example, drawn from <a href="https://www.datawrapper.de/charts/column">the Datawrapper documentation</a>, demonstrates how to customize a column chart with annotations and custom colors.

<iframe title="U.S. unemployment rate" aria-label="Column Chart" id="datawrapper-chart-smskc" src="https://datawrapper.dwcdn.net/smskc/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Load unemployment data from GitHub
url = "https://raw.githubusercontent.com/chekos/datawrapper/main/tests/samples/column/unemployment.csv"
df = pd.read_csv(url)

chart = dw.ColumnChart(
    # Chart headline
    title="U.S. unemployment rate",
    # Introductory text
    intro="January 2016-September 2020",
    # Data source attribution
    source_name="U.S. Bureau of Labor Statistics",
    source_url="https://www.bls.gov/",
    # Data from pandas DataFrame
    data=df,
    # Format labels with one decimal place and a percentage sign
    y_grid_format=dw.NumberFormat.PERCENT_UP_TO_ONE_DECIMAL,
    value_labels_format=dw.NumberFormat.PERCENT_UP_TO_ONE_DECIMAL,
    # Highlight specific columns with custom colors
    base_color="#CCCCCC",
    color_category={
        "2020/04": "rgb(21, 96, 122)",
        "2020/05": "rgb(21, 96, 122)",
        "2020/06": "rgb(21, 96, 122)",
        "2020/07": "rgb(21, 96, 122)",
        "2020/08": "rgb(21, 96, 122)",
        "2020/09": "rgb(21, 96, 122)",
    },
    # Annotations to highlight the COVID-19 period
    range_annotations=[
        dw.RangeAnnotation(
            x0="2020/01/01",
            x1="2020/09/30",
            color="#777777",
            opacity=10,
            type="x",
        )
    ],
    text_annotations=[
        dw.TextAnnotation(
            x="2020/04/01",
            y=14,
            dx=-50,
            dy=50,
            text="In <b>April 2020</b>, the unemployment rate rose to almost <b>15%</b>.",
            align="tr",
            size=14,
            color="rgb(21, 96, 122)",
            connector_line=dw.ConnectorLine(
                color="rgb(21, 96, 122)",
                type=dw.ConnectorLineType.CURVE_RIGHT,
            ),
        )
    ],
)

chart.create()
```

## The data

One row per column, with one column of values. By default the first column holds the labels and the second column the heights, and further columns are not drawn. To compare several series side by side, see [multiple column charts](multiple-column-charts.md).

```python
import pandas as pd
import datawrapper as dw

chart = dw.ColumnChart(
    title="Unemployment rate",
    data=pd.DataFrame({"Year": ["2020", "2021", "2022"], "Rate": [8.1, 5.4, 3.6]}),
    show_value_labels="always",
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `base_color` | The color of the columns, as a palette index or a hex string. | `0` |
| `negative_color` | A color for negative values, if you want one. | `None` |
| `bar_padding` | The space between columns, as a percentage of a column's width. | `30` |
| `show_value_labels` | When to show value labels. | `"hover"` |
| `value_labels_format` | How to write the values. | empty |
| `value_labels_placement` | Where to put the value labels. | `"outside"` |
| `highlighted_series` | Columns to highlight. | none |
| `reverse_order` | Reverse the order of the columns. | `False` |
| `sort_values` | Sort the columns by their values. | `False` |
| `compare` | Compare two columns of values. `compare_difference_label` labels the difference, and `disable_tabs` set to `False` shows the tabs that switch views. | `False` |
| `overlays` | Colored bars or ranges behind or over the columns, as `BarOverlay` objects. Set `invisible=True` on an overlay to hide it. | none |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | `"auto"` |
| `x_grid_alignment` | Where the x axis labels sit when the data has negative values: `"baseline"` (along the zero line) or `"bottom"` (at the bottom of the chart). | `"baseline"` |
| `absolute_scale` | When several value columns are shown as tabs (`disable_tabs` set to `False`), use one shared scale on every tab so column heights stay comparable. | `False` |
| `stack_color_legend` | Stack the color key entries on top of each other. | `False` |
| `plot_height_mode` | Whether the plot height is fixed or a ratio. `plot_height_fixed` sets the fixed height. | `"fixed"` |
| `y_grid_labels` | Where the labels of the y axis go. | `"outside"` |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.ColumnChart
