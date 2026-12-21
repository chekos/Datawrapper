# MultipleColumnChart

A multiple column chart draws one small column chart for each series, side by side, so each one is easy to read.

## A simple example

The block below shows visitors to three parks over four years, one small chart per park. The first column is the x axis and each other column becomes a panel. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleColumnChart(
    title="Park visitors (thousands)",
    data=pd.DataFrame(
        {
            "Year": ["2021", "2022", "2023", "2024"],
            "Elm Park": [210, 240, 260, 290],
            "Lake Park": [180, 175, 210, 205],
            "Hill Park": [90, 120, 115, 140],
        }
    ),
)
chart.create()
```

The chart this code makes:

<iframe title="Park visitors (thousands)" aria-label="Small multiple column chart" id="datawrapper-chart-QN5q6" src="https://datawrapper.dwcdn.net/QN5q6/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example, drawn from [Datawrapper's official documentation](https://www.datawrapper.de/docs/examples-of-datawrapper-multiple-column-charts), demonstrates how to create small multiple column charts showing population growth in major cities from 1950 to 2035.

<iframe title="Population of the world's largest cities, 1950 to 2035" aria-label="Multiple Columns" id="datawrapper-chart-qjyDH" src="https://datawrapper.dwcdn.net/qjyDH/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="460" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Load population data from GitHub
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_column/population.csv",
    sep="\t",
)

chart = dw.MultipleColumnChart(
    # Chart title
    title="Population of the world's largest cities, 1950 to 2035",
    # Data source attribution
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/urbanization",
    # Data from pandas DataFrame
    data=df,
    # Layout configuration - 4 columns on desktop, 2 on mobile
    grid_layout="fixedCount",
    grid_column=4,
    grid_column_mobile=2,
    grid_row_height=140,
    # Sort panels by end value (2035 population) in descending order
    sort=True,
    sort_by="end",
    sort_reverse=False,
    # Set custom column color with highlighted year for 2025
    base_color="#c9a291",
    color_category={"2025": "#c71e1d"},
    # Turn off the y grid lines
    y_grid=False,
    # Format y-axis with abbreviated numbers
    y_grid_format=dw.NumberFormat.ABBREVIATED_ONE_DECIMAL,
    y_grid_labels="inside",
    y_grid_label_align="left",
    # Custom panel titles with city and country information
    panels=[
        dw.MultipleColumnPanel(
            column="Delhi",
            title='Delhi, <span style="color:gray; font-weight: normal;">India</span>',
        ),
        dw.MultipleColumnPanel(
            column="Dhaka",
            title='Dhaka, <span style="color:gray; font-weight: normal;"> Bangladesh </span>',
        ),
        dw.MultipleColumnPanel(
            column="Lagos",
            title='Lagos, <span style="color:gray; font-weight: normal;">Nigeria</span>',
        ),
        dw.MultipleColumnPanel(
            column="Paris",
            title='Paris, <span style="color:gray; font-weight: normal;">France</span>',
        ),
        dw.MultipleColumnPanel(
            column="Tokyo",
            title='Tokyo, <span style="color:gray; font-weight: normal;">Japan</span>',
        ),
        dw.MultipleColumnPanel(
            column="Beijing",
            title='Beijing, <span style="color:gray; font-weight: normal;">China</span>',
        ),
        dw.MultipleColumnPanel(
            column="Mumbai (Bombay)",
            title='Mumbai, <span style="color:gray; font-weight: normal;">India</span>',
        ),
        dw.MultipleColumnPanel(
            column="New York-Newark",
            title='New York/Newark, <span style="color:gray; font-weight: normal;">U.S.</span>',
        ),
    ],
    # Add text annotations to label specific panels
    text_annotations=[
        # "Projection" label on Mumbai panel
        dw.MultipleColumnTextAnnotation(
            text="Projection",
            x="2018/04/30 15:23",
            y=36224085,
            dx=-21,
            dy=-8,
            plot="Mumbai (Bombay)",
            size=13,
            color="#858585",
            align=dw.TextAlign.TOP_RIGHT,
            width=37,
            connector_line=dw.ConnectorLine(
                enabled=True,
                type=dw.ConnectorLineType.STRAIGHT,
                stroke=dw.StrokeWidth.THIN,
                inherit_color=True,
                arrow_head=False,
            ),
            show_mobile=True,
            show_desktop=True,
        ),
        # "Paris 2035" label on Delhi panel
        dw.MultipleColumnTextAnnotation(
            text="Paris 2035",
            x="1947/07/03 01:00",
            y=16409201,
            dx=0,
            dy=0,
            plot="Delhi",
            size=13,
            color="#858585",
            align=dw.TextAlign.TOP_LEFT,
            width=37,
            show_mobile=True,
            show_desktop=True,
        ),
        # "2025 population: 34.7M" label on Delhi panel with HTML formatting
        dw.MultipleColumnTextAnnotation(
            text='<b style="color:#b73229">2025 population:</b>\n34.7M',
            x="2023/07/14 22:34",
            y=33128010,
            dx=-21,
            dy=-29,
            plot="Delhi",
            size=13,
            color="#494949",
            align=dw.TextAlign.TOP_RIGHT,
            outline=True,
            width=66,
            connector_line=dw.ConnectorLine(
                enabled=True,
                type=dw.ConnectorLineType.STRAIGHT,
                stroke=dw.StrokeWidth.THIN,
                inherit_color=False,
                arrow_head=False,
            ),
            show_mobile=True,
            show_desktop=True,
        ),
        # "Paris grew the most..." label on Paris panel
        dw.MultipleColumnTextAnnotation(
            text="Paris grew the most between 1851 to 1856 (by over 20%).",
            x="1947/10/03 18:05",
            y=43097373,
            dx=0,
            dy=0,
            plot="Paris",
            size=13,
            color="#494949",
            align=dw.TextAlign.TOP_LEFT,
            outline=True,
            width=66,
            show_mobile=True,
            show_desktop=True,
        ),
        # "Lagos is expected to double..." label on Lagos panel (hidden)
        dw.MultipleColumnTextAnnotation(
            text="Lagos is expected to double in size by 2035 compared to 2015.",
            x="1947/07/03 01:00",
            y=43096075,
            dx=0,
            dy=0,
            plot="Lagos",
            size=13,
            color="#494949",
            align=dw.TextAlign.TOP_LEFT,
            outline=True,
            width=72,
            show_mobile=False,
            show_desktop=False,
        ),
    ],
    # Add range annotation to highlight projection period
    range_annotations=[
        dw.MultipleColumnXRangeAnnotation(
            **{
                "x0": "2018/01/01",
                "x1": "2037/07/02",
                "y0": 0,
                "y1": 50000000,
                "color": "#888",
                "opacity": 18,
            }
        ),
        dw.MultipleColumnYLineAnnotation(
            **{
                "y0": 11765087.7143,
                "color": "#888",
                "opacity": 76,
                "stroke_width": dw.StrokeWidth.MEDIUM,
                "stroke_type": dw.StrokeType.DOTTED,
            }
        ),
    ],
)

# Create the chart in Datawrapper
chart.create()
```

## The data

The first column is the x axis, and every other column becomes a small chart of its own, called a panel.

```python
import pandas as pd
import datawrapper as dw

chart = dw.MultipleColumnChart(
    title="Population by region",
    data=pd.DataFrame(
        {"Year": ["2019", "2020", "2021"], "Asia": [3, 4, 5], "Europe": [4, 3, 3]}
    ),
    grid_column=3,
    sort=True,
)
```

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
