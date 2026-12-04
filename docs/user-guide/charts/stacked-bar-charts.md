# StackedBarChart

A stacked bar chart splits each bar into segments, to show how a total is made up.

## A simple example

The block below shows how students in three grades pick their school lunch. Each row is one bar and each other column becomes a segment. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedBarChart(
    title="School lunch choices",
    data=pd.DataFrame(
        {
            "Grade": ["Grade 6", "Grade 7", "Grade 8"],
            "Hot lunch": [55, 48, 40],
            "Packed lunch": [35, 40, 47],
            "Skipped": [10, 12, 13],
        }
    ),
    stack_percentages=True,
    show_color_key=True,
)
chart.create()
```

The chart this code makes:

<iframe title="School lunch choices" aria-label="Stacked Bars" id="datawrapper-chart-t79iu" src="https://datawrapper.dwcdn.net/t79iu/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This example, drawn from [Datawrapper's official documentation](https://www.datawrapper.de/charts), demonstrates how to create a diverging stacked bar chart showing trust levels in media reporting across different topics. The chart displays percentages with a [custom color scheme](https://colorbrewer2.org/#type=diverging&scheme=PRGn&n=5) to differentiate between trust levels, sorted by low trust values. It also includes value formatting.

<iframe title="Trust in Media Reporting" aria-label="Stacked Bars" id="datawrapper-chart-VVR4V" src="https://datawrapper.dwcdn.net/VVR4V/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="339" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

# Load media trust data from GitHub
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_bar/media-trust.csv",
    sep=";",
)

chart = dw.StackedBarChart(
    # Chart title
    title="Trust in Media Reporting",
    # Introductory text explaining the context
    intro="Trust in Media Reporting regarding widely reported topics of 2015",
    # Data source attribution
    source_name="Infratest dimap",
    source_url="http://www.infratest-dimap.de/umfragen-analysen/bundesweit/umfragen/aktuell/wenig-vertrauen-in-medienberichterstattung/",
    # Data from pandas DataFrame
    data=df,
    # Enable percentage stacking
    stack_percentages=True,
    # Format value labels as percentages
    value_label_format="0%",
    # Use diverging mode for better visual separation
    value_label_mode="diverging",
    # Sort bars by the "Low trust" column in descending order
    sort_bars=True,
    sort_by="Low trust",
    reverse_order=True,
    # Enable the color legend
    show_color_key=True,
    # Use thick bars for better visibility
    thick_bars=True,
    # Use block labels for category names
    block_labels=True,
    # Custom color mapping for each trust level
    color_category={
        "Very high trust": "#15607a",
        "High trust": "#719aae",
        "No answer": "#e8e8e8",
        "Low trust": "#ff6954",
        "Very low trust": "#c71e1d",
    },
)

# Create the chart in Datawrapper
chart.create()
```

## The data

One row per bar, with one column for each segment: every column after the first becomes a segment of the stacked bar.

```python
import pandas as pd
import datawrapper as dw

chart = dw.StackedBarChart(
    title="Do you trust the media?",
    data=pd.DataFrame({"Group": ["A", "B"], "Yes": [40, 50], "No": [60, 50]}),
    stack_percentages=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `stack_percentages` | Show each bar as percentages of its total. | `False` |
| `sort_bars` | Sort the bars. `sort_by` picks the column to sort on. | `False` |
| `reverse_order` | Reverse the order of the segments. | `False` |
| `value_label_mode` | Where the labels over the bars go. | `"left"` |
| `negative_color` | A color for negative values, if you want one. | `None` |
| `totals_labels` | Show a total for each stack. `totals_labels_position` puts it `"before"` or `"after"` the stack. | `False` |
| `show_value_labels` | Show the value labels on the stacks. `value_label_visibility` can be `"always"` or `"hover"`. | `True` |
| `stack_show_absolute` | Show absolute values next to the percentages. Only matters when `stack_percentages` is on. | `False` |
| `custom_range` | Fix the ends of the axis as a pair, such as `[0, 100]`. | `["", ""]` |
| `force_grid` | Show the grid. `custom_grid_lines` sets where the lines go, as a list of numbers. | `False` |
| `tick_position` | Put the axis labels at the `"top"` or `"bottom"`. | `"top"` |
| `axis_label_format` | How the axis labels are formatted. | `""` |
| `label_alignment` | Align the bar labels to the `"left"` or `"right"`. | `"left"` |
| `swap_labels` | Swap the labels and the values. | `False` |
| `show_group_labels` | Show the group labels when the bars are grouped. | `True` |
| `rules` | Draw rules between the bars. | `False` |
| `stack_color_legend` | Stack the color key. | `False` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |
| `thick_bars` | Draw thicker bars. | `False` |
| `groups_column` | A column to group the bars by. `group_by_column` switches the grouping on or off. | `None` |
| `color_category` | Colors for particular segments, as a dictionary of name to color. | none |
| `category_labels` | Names to show in the color key instead of the column names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.StackedBarChart
