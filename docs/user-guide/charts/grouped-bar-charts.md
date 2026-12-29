# GroupedBarChart

A grouped bar chart draws a cluster of bars for each item, so you can compare several numbers side by side.

## A simple example

The block below compares how many pets two shelters took in and sent to new homes. Each row is one cluster, and each other column becomes a bar in it. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.GroupedBarChart(
    title="Pets at two shelters, 2024",
    data=pd.DataFrame(
        {
            "Shelter": ["Harbor", "Valley"],
            "Taken in": [410, 280],
            "Adopted": [350, 240],
        }
    ),
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Pets at two shelters, 2024" aria-label="Grouped Bars" id="datawrapper-chart-v5Wco" src="https://datawrapper.dwcdn.net/v5Wco/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

A grouped bar chart draws one cluster of bars for each row of the data, one bar per column, side by side. This example, drawn from [Datawrapper's grouped bar chart examples](https://www.datawrapper.de/academy/grouped-bar-charts-examples), compares how much of each kind of meat people eat in countries with different incomes. It uses custom colors for three kinds of meat, a friendlier name in the color key for "Pigmeat", thick bars and rules between the clusters.

<iframe title="High-income countries eat about ten times as much meat per person as low-income ones" aria-label="Grouped Bars" id="datawrapper-chart-D5SLh" src="https://datawrapper.dwcdn.net/D5SLh/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Kilograms of meat eaten per person per year, by kind of meat
df = pd.DataFrame(
    {
        "Income bracket": [
            "High-income",
            "Upper-middle-income",
            "Lower-middle-income",
            "Low-income",
        ],
        "Poultry": [37.1, 23.2, 5.6, 2.6],
        "Pigmeat": [31.7, 25.3, 0.9, 1.7],
        "Beef & buffalo": [20.9, 10.7, 4.4, 2.3],
    }
)

chart = dw.GroupedBarChart(
    # Chart title
    title="High-income countries eat about ten times as much meat per person as low-income ones",
    # Introductory text
    intro="Kilograms per year per capita",
    # Data source attribution
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/grapher/per-capita-meat-consumption-by-type-kilograms-per-year",
    # Data from pandas DataFrame
    data=df,
    # One color for each series (each column after the first)
    color_category={
        "Poultry": "#d68642",
        "Pigmeat": "#6b3859",
        "Beef & buffalo": "#aa3337",
    },
    # Show "Pork" in the color key instead of "Pigmeat"
    category_labels={"Pigmeat": "Pork"},
    # Draw thicker bars with rules between the clusters
    thick_bars=True,
    rules=True,
    # Put each row label on its own line above its bars
    block_labels=True,
    # Align the value labels to the right
    value_label_alignment="right",
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per cluster, with one column for each bar in the cluster: the first column holds the labels, and every column after it becomes a series, drawn in the same order in each cluster.

```python
import pandas as pd
import datawrapper as dw

chart = dw.GroupedBarChart(
    title="Students using AI tools",
    data=pd.DataFrame(
        {
            "Group": ["Women", "Men"],
            "Graded work": [24, 31],
            "Ungraded work": [48, 55],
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
| `show_color_key` | Show the color key. | `False` |
| `sort_bars` | Sort the clusters. `sort_by` names the column to sort by, and nothing is sorted without it. `reverse_order` flips the order. | `False` |
| `highlighted_series` | Rows to highlight, as a list of row labels. The others are faded. | none |
| `show_value_labels` | Show the value labels. `value_label_visibility` can be `"always"` or `"hover"`. | `True` |
| `value_label_format` | How the value labels are formatted, such as `"0%"`. | `"0,0.[00]"` |
| `value_label_alignment` | Align the value labels to the `"left"` or `"right"`. | `"left"` |
| `thick_bars` | Draw thicker bars. | `False` |
| `rules` | Draw rules between the clusters. | `False` |
| `background` | Fill the space each bar could reach with a light color. | `False` |
| `block_labels` | Put each row label on its own line above its bars. | `False` |
| `label_alignment` | Align the row labels to the `"left"` or `"right"`. | `"left"` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `force_grid` | Show the grid. `custom_grid_lines` sets where the lines go, as a list of numbers. | `False` |
| `axis_label_format` | The number format of the grid labels, such as `"0,0.0"`, `"$0,0"` or `"0.0a"`. Only shows when the grid is on. | `None` (automatic) |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the clusters by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.GroupedBarChart
```
