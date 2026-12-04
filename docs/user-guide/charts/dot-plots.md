# DotPlot

A dot plot puts one dot for each value on a row, so you can compare several numbers for the same item along one shared axis. It is like a bar chart that does not have to start at zero.

## A simple example

The block below shows the median age of men and women in three countries. Each row is one country with a dot for each column, `highlight_range` shades the gap between the dots, and `show_color_key` adds a key. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.DotPlot(
    title="Median age of men and women",
    data=pd.DataFrame(
        {
            "Country": ["Japan", "Italy", "Brazil"],
            "Men": [46.0, 44.4, 31.9],
            "Women": [48.7, 46.5, 34.4],
        }
    ),
    highlight_range=True,
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Median age of men and women" aria-label="Dot Plot" id="datawrapper-chart-Y1xWK" src="https://datawrapper.dwcdn.net/Y1xWK/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example comes from <a href="https://www.datawrapper.de/academy/examples-of-datawrapper-dot-charts">the Datawrapper Academy</a>. It shows the median age in countries with the oldest populations, with flags in place of country codes, custom colors, a shaded range, a custom axis range and a text annotation. The data is written out here so the code runs as it is.

<iframe title="Half of all people in Japan are almost 50 or older" aria-label="Dot Plot" id="datawrapper-chart-7mArd" src="https://datawrapper.dwcdn.net/7mArd/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px;" height="560" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Country": [
            "Holy See :va:",
            "Monaco :mc:",
            "<b>Japan</b> :jp:",
            "Italy :it:",
            "Hong Kong :hk:",
            "Greece :gr:",
            "South Korea :kr:",
            "Germany :de:",
            "Latvia :lv:",
            "France :fr:",
        ],
        "Combined": [57.4, 53.6, 49.8, 48.2, 47.4, 46.8, 45.6, 45.5, 43.6, 42.3],
        "Female": [60.4, 54.5, 51.1, 49.7, 47.5, 48.6, 47.2, 47.2, 47.4, 43.9],
        "Male": [54.3, 52.6, 48.4, 46.7, 47.1, 44.9, 44.2, 43.9, 40.0, 40.5],
    }
)

chart = dw.DotPlot(
    title="Half of all people in Japan are almost 50 or older",
    intro="Median age in the three countries with the oldest population and selected other countries, in years, as projected for 2025.",
    source_name="UN World Population Prospects 2024",
    source_url="https://population.un.org/wpp/",
    data=df,
    # Shade the range between the lowest and highest dot in each row
    highlight_range=True,
    # Replace country codes such as :jp: with round flags
    replace_flags="1x1",
    # One color for each column of dots
    color_category={"Male": "#94c3d1", "Female": "#fec66a", "Combined": "#4b4f54"},
    show_color_key=True,
    # Show the value of each dot with one decimal place
    value_label_format="0.[0]",
    label_alignment="right",
    # Start the axis at 35 instead of letting Datawrapper choose
    range_extent="custom",
    custom_range=[35, 62],
    # Place a note next to the ninth row
    text_annotations=[
        dw.StoredConnectorArrowTextAnnotation(
            text="In <b>Latvia,</b> the age difference of women and men is the greatest of all countries.",
            x="48.6176",
            y=8,
            y_axis="y",
            row_index=8,
            row_offset=-3,
            align="ml",
            width=34.9,
            size=13,
        )
    ],
)

chart.create()
```

## The data

One row per item. The first column holds the labels, and every column after it is a set of dots. To use other columns for the labels or the groups, name them with `label_column` and `groups_column`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.DotPlot(
    title="Median age by region",
    data=pd.DataFrame(
        {
            "Region": ["Europe", "Europe", "Asia", "Asia"],
            "Country": ["Italy", "Greece", "Japan", "India"],
            "Men": [44.4, 44.9, 48.4, 27.6],
            "Women": [46.5, 48.6, 51.1, 29.5],
        }
    ),
    label_column="Country",
    groups_column="Region",
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `highlight_range` | Shade the range between the lowest and highest dot in each row. | `False` |
| `color_category` | Colors for each column of dots, as a dictionary of column name to color. | none |
| `base_color` | The color for dots that have no color of their own. | `0` |
| `show_color_key` | Show a color key. | `False` |
| `replace_flags` | Replace country codes such as `:jp:` with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `label_column` | The column with the labels. | `None` |
| `groups_column` | A column to group the rows by. | `None` |
| `start_column`, `end_column` | The columns that bound the shaded range. | `None` |
| `sort_bars`, `sort_by` | Sort the rows, by the column named in `sort_by`. | not set |
| `reverse_order` | Reverse the order of the rows. | `False` |
| `range_extent` | How the axis range is chosen. | `"nice"` |
| `custom_range` | Set the minimum and maximum of the axis. | none |
| `axis_label_format` | How the axis labels are formatted. | not set |
| `custom_grid_lines` | Where to draw grid lines, as a list of numbers. | none |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"bottom"` |
| `value_label_format` | How the value labels are formatted. | `"0,0.[00]"` |
| `show_value_labels` | Show the values next to the dots. | `True` |
| `value_label_visibility` | Show value labels always or only on hover. | not set |
| `show_group_labels` | Show the group labels when the rows are grouped. | `True` |
| `label_alignment` | Align the labels to the `"left"` or `"right"`. | `"left"` |
| `date_label_format` | How dates in the labels are written. | `"YYYY"` |
| `text_annotations`, `range_annotations` | Notes on the chart. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.DotPlot
```
