# WaterfallChart

A waterfall chart shows how a starting value grows and shrinks, one step at a time.

```{note}
`WaterfallChart` was built from six published example charts only. Its defaults match Datawrapper's own definition of the type, and a live check (`scripts/live_check_defaults.py WaterfallChart`) drew a chart with nothing saved and one with the library defaults, and both came out the same. The type has a fixed height, because its definition has `supportsFitHeight`, so exports keep the height you ask for. Datawrapper serves the definition from `GET /v3/workspaces/{slug}/visualizations/waterfall`, not from the older `GET /v3/visualizations`. This class leaves most settings unset until you set them, and lets Datawrapper choose.
```

## A simple example

The block below follows a bookshop's stock of one kind of book. The first row is the opening stock and is marked as a total; each row after it is a step up or down. Datawrapper draws the total columns in grey, the steps up in teal and the steps down in red, and adds a final "Total" column with the result (340 + 180 − 222 + 24 = 322). The detailed example and "Key settings" below show what else you can change.

<iframe title="Fiction stock in the bookshop, Q1" aria-label="Waterfall chart" id="datawrapper-chart-3H3aD" src="https://datawrapper.dwcdn.net/3H3aD/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

chart = dw.WaterfallChart(
    title="Fiction stock in the bookshop, Q1",
    data=pd.DataFrame(
        {
            "label": ["Opening stock", "New deliveries", "Sales", "Returns"],
            "value": [340, 180, -222, 24],
            "is total": ["true", "", "", ""],
        }
    ),
    data_format="differences",
)
chart.create()
```

## A detailed example

This example follows the layout of the "German population" sample, a chart Datawrapper published (published chart `Nxpou`, [datawrapper.dwcdn.net/Nxpou/5/](https://datawrapper.dwcdn.net/Nxpou/5/)). Each row after the first is a change, and the first row (2023) is the starting value. The chart draws the changes as steps, in custom colors with a custom padding between the columns, and fixes the top of the y axis.

<iframe title="Germany's population is growing thanks to immigration" aria-label="Waterfall chart" id="datawrapper-chart-SPEj4" src="https://datawrapper.dwcdn.net/SPEj4/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "what": ["2023", "Births", "Deaths", "Arrivals", "Departures"],
        "value": [83446248, 677117, -1007758, 1694192, -1264009],
    }
)

chart = dw.WaterfallChart(
    title="Germany's population is growing thanks to immigration",
    data=df,
    # The table holds changes, not running totals
    data_format="differences",
    # Colors for the total, up and down columns
    color_total="#8F9595",
    color_positive="#1f6d9c",
    color_negative="#fa8c00",
    # Space between the columns
    bar_padding=25,
    # Fix the top of the y axis
    custom_range_y=["", 85100000],
    # Hide the grid
    y_grid="off",
)
chart.create()
```

## The data

One row for each step. The first column holds the labels and the second the numbers. The samples show these table layouts:

- A starting row followed by changes (the "German population" and "hiring and departures" samples). `data_format="differences"` means the numbers are changes.
- A third column that names a category for each row (`category` in the electricity and hiring samples), or marks total rows (`is total`, with `true` in the total rows, in the bookshop sample).
- Running totals instead of changes: the Nintendo sample holds yearly cash balances and saves `data_format="runningTotals"`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.WaterfallChart(
    title="Hiring and departures",
    data=pd.DataFrame(
        {
            "what": ["Start", "Hires", "Departures"],
            "value": [60, 12, -10],
        }
    ),
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them. Every setting below is left unset, and Datawrapper decides, unless noted.

| Setting | What it does | Default |
|---|---|---|
| `data_format` | `"differences"` if the numbers are changes, `"runningTotals"` if they are running totals. | not set |
| `subtotals` | Draw subtotal columns. | not set |
| `sort_enabled`, `sort_by` | Sort the steps, `"ascending"` or `"descending"`. | not set |
| `color_total`, `color_positive`, `color_negative` | Colors of the total columns, the columns that go up and the columns that go down. | not set |
| `bar_padding` | The padding between columns. | not set |
| `plot_height_mode`, `plot_height_fixed`, `plot_height_ratio` | How tall the plot is: `"fixed"` with a height, or a ratio. | not set |
| `rotate_labels` | Turn the labels under the columns to fit (`"auto"`), always turn them (`"on"`) or keep them flat (`"off"`). | not set |
| `x_grid`, `y_grid` | Grid lines. | `"off"` and `"on"` |
| `y_grid_labels`, `y_grid_label_align`, `y_grid_subdivide` | The labels and subdivision of the y grid. | not set |
| `x_grid_format`, `y_grid_format` | How the grid labels are formatted, such as `"0.[0]a"`. | not set |
| `custom_range_x`, `custom_range_y` | Fix the ends of an axis as a pair, such as `["", 80]`. | not set |
| `custom_ticks_x`, `custom_ticks_y` | Where the ticks go. | not set |
| `show_color_key`, `stack_color_legend` | Show the color key, and stack it. | not set |
| `category_order`, `category_labels`, `exclude_from_color_key` | The order of the categories in the color key, the names shown for them, and the ones left out. The samples with a `category` column use `["total", "decrease", "increase"]` and leave `total` out of the key. | not set |
| `groups_column` | The column that groups the rows into categories (the German population sample uses `category`). | not set |
| `start_column_enabled`, `start_column_label`, `start_column_type` | The start column: whether it is drawn, its label, and its type (`"total"` in the samples). | not set |
| `end_column_enabled`, `end_column_label` | The end column: whether it is drawn and its label. | not set |
| `connecting_lines` | How the lines between columns look: `"regular"`, `"thick"` or `"invisible"` in the samples. | not set |
| `value_labels_enabled`, `value_labels_show_on_columns`, `value_labels_prevent_overlap` | Value labels on the columns (`"totals"` in the samples). | not set |
| `difference_labels_enabled`, `difference_labels_type`, `difference_labels_placement`, `difference_labels_use_column_color`, `difference_labels_format_percentage` | Labels on the changes: `"absolute"` in the samples, placed `"outside"` or `"inside"`. | not set |
| `value_label_colors`, `show_tooltips` | Value label colors, and tooltips. | not set |
| `tooltips_totals_enabled`, `tooltips_totals_show_on_columns`, `tooltips_differences_enabled` | Tooltips on the totals (`"totals"` or `"all"` in the samples) and on the changes. | not set |
| `zoom_to_differences_enabled`, `zoom_to_differences_total_style` | Zoom the axis in on the changes, with totals drawn as a `"column"` or a `"point"` in the samples. | not set |
| `text_annotations`, `range_annotations` | Notes and highlighted ranges on the chart. | none |

`x_grid` and `y_grid` are the only settings the class writes for every chart. Their defaults come from the grid settings the other chart classes share, and every sample saves both. They match Datawrapper's definition of this type.

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.WaterfallChart
```
