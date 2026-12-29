# Working with chart data

A chart's data is a pandas DataFrame in `chart.data`. You set it when you build a
chart, and you can read it back from a chart that already exists.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Most popular programming languages",
    data=pd.DataFrame({"Language": ["Python", "Java"], "Share": [49.3, 30.5]}),
)
chart.create()

# Later: change the data and send it back
chart.data = pd.DataFrame({"Language": ["Python", "Java"], "Share": [51.0, 29.0]})
chart.update()
```

This page explains what you get back when you read the data of an existing chart,
and why.

## What Datawrapper stores

Datawrapper keeps the data as the text that was uploaded, in one of four formats:
cells separated by commas, semicolons, tabs or pipes (`|`). The editor stores data
that you paste from a spreadsheet as tab-separated text, and spreadsheets in many
countries export semicolon-separated files.

When you fetch a chart, the library works out which of the four was used and reads
the data, so all of them load the same way:

```python
chart = dw.get_chart("abc12")
chart.data
```

It looks at the first 1,000 lines to decide, so even very large data is quick to
read.

## The data keeps its text

When you call `get_chart()`, or `get()` on any chart class, the cells keep the text
Datawrapper has. This matters because `update()` uploads `chart.data` again. If
reading the data changed it, saving the chart would change it too.

Reading the data the usual pandas way used to damage these things:

- **Codes with leading zeros**, such as the county code `05001`, became the number
  `5001`.
- **Labels with spaces**, such as `"2025 "`, lost them. Chart settings that refer to
  the label, for example `highlighted-series`, then no longer matched.
- **Cells that read `NA` or `N/A`** were emptied.
- **Long decimals** lost their last digit.

Now they come back as they are. Only empty cells count as missing. A column becomes
numeric only if none of its cells has a leading or trailing space or a leading
zero:

```python
chart = dw.get_chart("abc12")

chart.data["fips"].tolist()
# ['05001', '05002']

chart.data["label"].tolist()
# ['2025 ', '2026 ']

chart.data["population"].tolist()
# ['1200', 'NA']
```

### Turning a column into numbers

The price of keeping the text is that a column holding `NA`, `-`, padded values or
leading-zero codes is text, not numbers, so arithmetic on it raises an error. Convert
the column when you need numbers. This leaves `chart.data` untouched:

```python
population = pd.to_numeric(chart.data["population"], errors="coerce")
# 1200.0 and NaN
```

If you replace the column in `chart.data` and call `update()`, the converted values
are what get uploaded.

### Numbers can be written another way

A column that is all numbers is read as numbers, and they can come back written
another way when you update: `20.50` becomes `20.5`, and a whole number next to a
blank cell becomes `10.0`. We compared charts before and after on a live account and
the pictures were identical.

```{note}
This is how a chart object reads its data. The lower-level `Datawrapper.get()`
call on a data URL reads it the usual pandas way, with numbers where it can find
them, unless you give the client a reader that keeps text. The last section on this page
shows how.
```

## Columns worked out by Datawrapper

Datawrapper can add a column to your data by working out a formula. Every chart class
takes a list of them as `computed_columns`, and other settings can then use the new
column by its name:

```python
chart = dw.LineChart(
    title="Bikes sold in Germany",
    data=pd.DataFrame(
        {
            "Year": [2024, 2025],
            "Bike sales": [1_800_000, 1_850_000],
            "E-bike sales": [2_050_000, 1_990_000],
        }
    ),
    computed_columns=[
        dw.ComputedColumn(name="All bikes", formula="bike_sales + e_bike_sales"),
    ],
    color_category={"All bikes": "#fa8c00"},
)
```

You can often do the same in pandas, which is easier to check. A computed column is
handy when the data changes on its own, such as a chart that reads a live CSV file, or
when colleagues will edit the numbers in Datawrapper.

In a formula, write column names in lower case, with underscores for spaces and hyphens
and without other symbols:

| Column name     | In a formula    |
| --------------- | --------------- |
| `Bike sales`    | `bike_sales`    |
| `E-bike sales`  | `e_bike_sales`  |
| `% Change 2020` | `change_2020`   |
| `2020`          | `_2020`         |
| `Tête`          | `tte`           |

- `bike_sales__sum` is the sum of the whole column. `__min`, `__max`, `__mean` and
  `__median` work the same way.
- `ROWNUMBER` is the number of the row, starting at 0.
- One computed column can use another, in any order.
- An empty formula makes an empty column.

Datawrapper's guide to
[calculations in added columns](https://www.datawrapper.de/docs/calculations-in-added-columns-and-tooltips)
lists the functions you can use, such as `IF`, `CONCAT` and `ROUND`.

Datawrapper does the sums when it draws the chart, so the new column is not in
`chart.data`, and the library cannot check the formula. A mistake, such as a column
that does not exist, leaves the whole column empty without a message. Look at the chart
before you publish it.

Two computed columns whose names look the same in a formula, such as `Total` and
`total!`, raise an error when you save, because Datawrapper would draw only the last one.

Read the columns of a saved chart with `chart.computed_columns`. Change or remove
entries and call `update()`.

## Columns without a header

If a column has no header, Datawrapper names it `X.1`, `X.2` and so on, from left
to right. The chart's settings refer to the column by that name, and so does the
library:

```python
dw.get_chart("abc12").data.columns.tolist()
# ['X.1', '1950', '2017']
```

Older versions used pandas' `Unnamed: 0`. If your code picks a column by that name,
change it to `X.1`. A column that is really called `Unnamed: 3` keeps its name.

If a header is already taken by a blank column, Datawrapper adds a number to it:
`X.1,X.2,,X.3` reads as `X.1`, `X.2`, `X.3` and `X.31`.

## A chart with no data yet

A chart that was created without data comes back with an empty DataFrame:

```python
chart = dw.get_chart("abc12")
chart.data.empty  # True
```

Set `chart.data` to your data and call `update()` to add it. Calling `update()` on a
chart whose data is still empty leaves the data it has alone.

## Locator maps

A locator map has no table. Its data is a list of markers, which `get_chart()` gives
you as `chart.markers` (see [LocatorMap](charts/locator-maps.md)). Each is a `PointMarker`,
`AreaMarker`, `LineMarker`, `ArrowMarker` or `MarkerGroup`, or an `OtherMarker` for a
kind the library does not know. `update()` uploads
the markers only if you changed them. To remove all of them, set `chart.markers = []`. If a map's marker file cannot be read,
loading it warns and `markers` is empty. The file is left alone unless you set
`chart.markers = []`, which replaces it.

`BaseChart` also reads and saves a locator map. There `chart.data` is the text of the
marker file (JSON), exactly as Datawrapper has it, and a table is refused. A map with
no markers yet may load with empty text. The older `Datawrapper().get_data()` method
still tries to read some answers as a table, so do not use it for locator maps.

## Reading data yourself

The library does this with a small class, `ChartDataReader`. You can use it to read
a CSV you already have, with the same delimiter guessing and header naming.

```python
from datawrapper.chart_data import ChartDataReader

reader = ChartDataReader()

reader.guess_delimiter("Land;Anteil\nDE;1,5\n")
# ';'

reader.read("Land;Anteil\nDE;1,5\nFR;2,5\n").to_dict("list")
# {'Land': ['DE', 'FR'], 'Anteil': ['1,5', '2,5']}
```

Pass `keep_text=True` for the text-keeping reading described above, and
`sniff_lines` to change how many lines are used to guess the delimiter:

```python
keeping = ChartDataReader(keep_text=True)
keeping.read("code,n\n05001,3\n")["code"].tolist()
# ['05001']
```

To make the client read data this way, hand it a reader:

```python
client = dw.Datawrapper(data_reader=ChartDataReader(keep_text=True))
```

`BaseChart.get()` does this for you. See the
[API reference](api/chart-data.rst) for every option.
