# RangePlot

A range plot draws one row for each item, with a dot at the start value, a dot at the end value and a bold line between them, so the size of each gap is easy to see.

## A simple example

This chart shows how cold a normal January day gets, and how warm, in five Iowa cities. Each row is one city, drawn from its average low to its average high, and `base_color2` makes the highs orange.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "City": ["Des Moines", "Cedar Rapids", "Dubuque", "Waterloo", "Sioux City"],
        "Low": [13.8, 11.3, 11.1, 10.7, 10.4],
        "High": [30.9, 27.9, 26.5, 28.2, 29.5],
    }
)

chart = dw.RangePlot(
    title="January highs average below freezing across Iowa",
    intro="Average daily low and high in January, in °F, 1991-2020",
    source_name="NOAA",
    data=df,
    start_column="Low",
    end_column="High",
    base_color2="#e8743b",
)
chart.create()
```

The chart this code makes:

<iframe title="January highs average below freezing across Iowa" aria-label="Range Plot" id="datawrapper-chart-hLV2l" src="https://datawrapper.dwcdn.net/hLV2l/3/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more range plots, each with its code.

```{gallery-strip} RangePlot
```

[See the full gallery](../../gallery/index.md).

## The data

One row per range. Name the column the ranges start at with `start_column` and the column they end at with `end_column`; `label_column` names the column of row labels, and `groups_column` an optional column to group the rows by.

In the example above, the ranges start at `Low` and end at `High`, and the first column, `City`, holds the labels.

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `start_column`, `end_column` | The columns the ranges start and end at. | `None` |
| `range_color` | How the line between the dots is colored: `"fixed"`, `"gradient"`, `"highest"` or `"lowest"`. | `"fixed"` |
| `base_color`, `base_color2` | The colors of the start dots and the end dots. | `0`, Datawrapper's own |
| `fixed_range_color` | The line color when `range_color` is `"fixed"`. | `"#cccccc"` |
| `highlight_range` | Meant to shade the space between the dots, but no effect was seen: range plots already shade it. | `False` |
| `show_range_ends`, `range_end_shape` | Draw a mark at each end, a `"circle"` or a `"line"`. | `True`, `"circle"` |
| `range_value_labels` | Which value labels to show: `"start"`, `"both"` or `"diff"`. | `"start"` |
| `value_label_format` | How the value labels are formatted, such as `"0a"`. | `"0,0.[00]"` |
| `value_label_format_percentage` | How the labels are formatted when `range_value_labels` is `"change"` and they show a percentage, such as `"0.000%"` for +50.000%. | `"0.[0]%"` |
| `sort_ranges`, `sort_by` | Sort the rows by `"start"`, `"end"`, `"diff"` (the difference) or `"change"` (the change in percent). `reverse_order` flips the order. | `False`, `"start"` |
| `range_extent`, `custom_range` | Fit the axis to the data, or fix its ends as a pair such as `[0, 100]`. | `"nice"`, `["", ""]` |
| `custom_grid_lines`, `tick_position` | Where the grid lines go, and whether the axis labels sit at the `"top"` or `"bottom"`. | none, `"bottom"` |
| `show_color_key`, `color_category` | Show a color key, with colors for particular columns. | `False`, none |
| `replace_flags` | Replace country names or codes in the labels with flags (`"4x3"`, `"1x1"` or `"circle"`). | `"off"` |
| `groups_column` | A column to group the rows by. `group_by_column` switches the grouping on or off. | `None` |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. Text notes are placed by `row_index` and `row_offset`. | none |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.RangePlot
```
