# RangePlot

A range plot draws one row for each item, with a dot at the start value, a dot at the end value and a bold line between them, so the size of each gap is easy to see.

## A simple example

The block below shows the lowest and highest January temperatures in three cities. Each row is one city, drawn from its low to its high, with the line fading from blue at the low to orange at the high. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.RangePlot(
    title="January temperatures",
    data=pd.DataFrame(
        {
            "City": ["Oslo", "Madrid", "Cairo"],
            "Low": [-6, 2, 9],
            "High": [0, 10, 19],
        }
    ),
    start_column="Low",
    end_column="High",
    base_color="#2a7fb8",
    base_color2="#e8743b",
    range_color="gradient",
)
chart.create()
```

The chart this code makes:

<iframe title="January temperatures" aria-label="Range Plot" id="datawrapper-chart-hLV2l" src="https://datawrapper.dwcdn.net/hLV2l/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example is based on [Datawrapper's own range plot example](https://www.datawrapper.de/docs/how-to-create-a-range-plot). It shows what women and men earn at each level of education in the United States. It fixes the ends of the axis, puts a grid line every 20,000 dollars, shortens the numbers (`0a` writes 20,000 as 20k), colors each line from the start color to the end color, labels both ends of every line, and adds a note placed by the row it belongs to.

<iframe title="The higher the degree, the higher the pay gap – up to a Master's" aria-label="Range Plot" id="datawrapper-chart-7v9F1" src="https://datawrapper.dwcdn.net/7v9F1/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Highest degree": [
            "Less Than 9th Grade",
            "9th to 12th (no degree)",
            "High School",
            "Some college, no degree",
            "Associate Degree",
            "Bachelor's Degree",
            "Master's Degree",
            "Doctorate Degree",
        ],
        "Women": [29100, 32950, 41760, 47550, 51320, 77940, 91090, 128700],
        "Men": [43350, 49470, 63070, 70920, 76050, 111800, 144400, 163500],
    }
)

chart = dw.RangePlot(
    title="The higher the degree, the higher the pay gap – up to a Master's",
    intro="Average earnings of US-Americans over 25, in US dollars, by highest degree, 2024.",
    source_name="US Census",
    source_url="https://www.census.gov/data/tables/2025/demo/cps/pinc-03.html",
    data=df,
    # Which columns hold the start and the end of each range
    start_column="Women",
    end_column="Men",
    # Dot colors, and a line that blends from one to the other
    base_color="#0094aa",
    base_color2="#09149b",
    range_color="gradient",
    # Show the value at both ends, written like 20k
    range_value_labels="both",
    value_label_format="0a",
    axis_label_format="0a",
    # Fix the ends of the axis and place the grid lines
    range_extent="custom",
    custom_range=[20000, 180000],
    custom_grid_lines=[
        20000,
        40000,
        60000,
        80000,
        100000,
        120000,
        140000,
        160000,
        180000,
    ],
    # A note, placed by the row it sits next to
    text_annotations=[
        dw.StoredConnectorArrowTextAnnotation(
            text="Women with a PhD earn less than men with a Master's.",
            x=132106,
            row_index=4,
            row_offset=6,
            size=13,
            width=20,
        )
    ],
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per range. Name the column the ranges start at with `start_column` and the column they end at with `end_column`; `label_column` names the column of row labels, and `groups_column` an optional column to group the rows by.

```python
import pandas as pd
import datawrapper as dw

chart = dw.RangePlot(
    title="Daily opening hours",
    data=pd.DataFrame(
        {
            "Shop": ["Bakery", "Library"],
            "Opens": [6, 9],
            "Closes": [14, 20],
        }
    ),
    start_column="Opens",
    end_column="Closes",
    label_column="Shop",
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `start_column`, `end_column` | The columns the ranges start and end at. | `None` |
| `range_color` | How the line between the dots is colored: `"fixed"`, `"gradient"`, `"highest"` or `"lowest"`. | `"fixed"` |
| `base_color`, `base_color2` | The colors of the start dots and the end dots. | `0`, Datawrapper's own |
| `fixed_range_color` | The line color when `range_color` is `"fixed"`. | `"#cccccc"` |
| `highlight_range` | Emphasize the range lines. | `False` |
| `show_range_ends`, `range_end_shape` | Draw a mark at each end, a `"circle"` or a `"line"`. | `True`, `"circle"` |
| `range_value_labels` | Which value labels to show: `"start"`, `"both"` or `"diff"`. | `"start"` |
| `value_label_format` | How the value labels are formatted, such as `"0a"`. | `"0,0.[00]"` |
| `value_label_format_percentage` | How the labels are formatted when `range_value_labels` is `"change"` and they show a percentage, such as `"0.000%"` for +50.000%. | `"0.[0]%"` |
| `sort_ranges`, `sort_by` | Sort the rows by `"start"`, `"end"` or `"diff"`. `reverse_order` flips the order. | `False`, `"start"` |
| `range_extent`, `custom_range` | Fit the axis to the data, or fix its ends as a pair such as `[0, 100]`. | `"nice"`, `["", ""]` |
| `custom_grid_lines`, `tick_position` | Where the grid lines go, and whether the axis labels sit at the `"top"` or `"bottom"`. | none, `"bottom"` |
| `show_color_key`, `color_category` | Show a color key, with colors for particular columns. | `False`, none |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.RangePlot
```
