# TableChart

A table shows the rows of your data as they are, so readers can search, sort and page through them to find what they care about.

## A simple example

The block below lists a few libraries and how many books each one lends. Setting `sort_by` puts the busiest library first, and `searchable` adds a search box.

```python
import pandas as pd
import datawrapper as dw

chart = dw.TableChart(
    title="Books lent last year",
    data=pd.DataFrame(
        {
            "Library": ["Harbor", "Central", "Hillside"],
            "Loans": [41200, 98700, 23500],
        }
    ),
    sort_by="Loans",
    searchable=True,
)
chart.create()
```

## The data

A table takes any set of columns. Each column of your data is a column of the table, and each row is a row, in the order you give them until the table is sorted. The column names become the header.

A table loaded with `get_chart()` keeps every row, blank ones too, and the text of every cell. A column is read as numbers only when they write back as the same text, so a column holding `Inf` or `20.50` is read as text, and a column of whole numbers with empty cells has pandas' `Int64` type.

`sort_by` must name a column of your data.

Set `first_row_is_header` when the first row of the data is a second row of column names.

## Key settings

| Setting | What it does |
| --- | --- |
| `pagination` | Splits a long table into pages. On by default. |
| `pagination_position` | Where the page buttons sit: `"top"` (default), `"bottom"` or `"both"`. |
| `per_page` | How many rows each page holds. 20 by default. |
| `searchable` | Adds a search box. |
| `sort_table` | Lets readers sort by clicking a column's name. |
| `sort_by` | The column the table is sorted by when it opens. Setting it turns on `sort_table`. |
| `sort_direction` | `"desc"` (largest first, default) or `"asc"`. |
| `show_rank` | Adds a column that numbers the rows. |
| `striped` | Shades every other row. |
| `compact_mode` | Fits more rows into less space. |
| `mobile_fallback` | Shows each row as a card on phones. |
| `markdown` | Reads the text in cells as Markdown. |
| `merge_empty_cells` | Joins a text cell with the empty cells to its right. |
| `first_column_is_sticky` | Keeps the first column in view when the table scrolls sideways. |
| `first_row_is_header` | Treats the first row of the data as a second header row. |
| `show_header` | Shows the row of column names. On by default. |
| `header` | The text style and borders of the header row, as a `TableHeader`. |

The header's text style is a `TableTextStyle`: `bold`, `italic`, `underline`, `color`, `background` and `font_size` (a multiple of the table's text size, so `1.1` is 110 percent). Settings you leave out keep Datawrapper's defaults for headers: bold, not italic, at 110 percent.

```python
chart = dw.TableChart(
    data=pd.DataFrame({"Library": ["Harbor"], "Loans": [41200]}),
    header=dw.TableHeader(
        style=dw.TableTextStyle(color="#ffffff", background="#333333"),
        border_bottom="1px",
    ),
)
```

Settings for single columns and rows, bars and mini charts in cells, heatmaps and legends do not have fields yet. A table loaded with `get_chart()` keeps all of them when you save it again.

A table sizes its own height from its rows, so export it with `height="auto"`. See [Exporting](../exporting.md).

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.TableChart
```
