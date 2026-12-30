# Preparing and formatting data

Every chart takes a pandas DataFrame in `data`. This page explains how to get it into the
right shape, and how to control the way dates and numbers are written. The description of
each chart type says which columns it needs.

## One column for each series

Most charts want one row for each date or category, and one column for each line, color or
group. Data often comes the other way, with one row for each number. Turn it around with
`pivot()`:

```python
import pandas as pd
import datawrapper as dw

long = pd.DataFrame(
    {
        "Year": ["2024", "2024", "2025", "2025"],
        "Transport": ["Bus", "Train", "Bus", "Train"],
        "Trips": [5, 7, 6, 9],
    }
)
wide = long.pivot(index="Year", columns="Transport", values="Trips").reset_index()

chart = dw.LineChart(title="Trips by bus and train", data=wide)
```

**Do not leave out `reset_index()`.** The library sends only the columns of a DataFrame,
never its index. After `pivot()`, `groupby()` or `set_index()`, the dates or names are in
the index, and the chart would lose them without a message.

## Clean values

- **Numbers must be numbers.** A bar chart of `"$1,200"` and `"$900"` comes out empty, and
  `"1,200"` can be read as 1.2. `chart.check()` tells you when a column has this problem. Take
  out currency signs, percent signs and thousands separators, and put them back with a
  format:

  ```python
  prices = pd.DataFrame({"Item": ["Desk", "Chair"], "Price": ["$1,200", "$900"]})
  prices["Price"] = pd.to_numeric(prices["Price"].str.replace(r"[$,]", "", regex=True))
  ```

- **Codes with leading zeros are text.** Read them with
  `pd.read_csv("file.csv", dtype={"fips": str})`, or `05001` becomes `5001` and no longer
  matches a map.
- **Leave missing values empty.** Use `None` or `NaN`, not `0` or `"n/a"`.

## Dates

Datawrapper recognizes dates such as `2026`, `2026-03` and `2026-03-15`. A pandas date
column works too. These are the safest choices, because `03/04/2026` can mean March or
April.

To change how dates are written on the chart, give a format. It does not change the data.

```python
jobs = pd.DataFrame(
    {
        "Month": pd.date_range("2026-01-01", periods=4, freq="MS"),
        "Rate": [3.4, 3.4, 3.3, 3.2],
    }
)

chart = dw.LineChart(
    title="Unemployment in Iowa",
    data=jobs,
    x_grid_format=dw.DateFormat.MONTH_ABBREVIATED_WITH_YEAR,  # Jan '26
)
```

Common formats, for March 15, 2026:

| `dw.DateFormat` | Text | Result |
|---|---|---|
| `YEAR_FULL` | `"YYYY"` | 2026 |
| `YEAR_ABBREVIATED` | `"'YY"` | '26 |
| `YEAR_QUARTER` | `"YYYY [Q]Q"` | 2026 Q1 |
| `MONTH_ABBREVIATED` | `"MMM"` | Mar |
| `MONTH_ABBREVIATED_WITH_YEAR` | `"MMM 'YY"` | Mar '26 |
| `YEAR_MONTH_MULTILINE` | `"YYYY\|MMM"` | The month, with the year on a second line where it changes |
| `MONTH_DAY_YEAR_FULL` | `"MMMM D, YYYY"` | March 15, 2026 |

## Numbers

You can use a name from `dw.NumberFormat` or write the format as text. Here is what each
one makes of the same number, 1234567.891:

| `dw.NumberFormat` | Text | Result |
|---|---|---|
| `THOUSANDS_WITH_OPTIONAL_DECIMALS` | `"0,0.[00]"` | 1,234,567.89 |
| `THOUSANDS_SEPARATOR` | `"0,0"` | 1,234,568 |
| `ONE_DECIMAL` | `"0.0"` | 1234567.9 |
| `ABBREVIATED` | `"0a"` | 1M |
| `ABBREVIATED_ONE_DECIMAL` | `"0.[0]a"` | 1.2M |
| `CURRENCY_ABBREVIATED` | `"$0.[00]a"` | $1.23M |
| `PLUS_SIGN` | `"+0"` | +1234568 |

Square brackets mark decimals that appear only when they are needed. The
[full list](api/enums.rst) has a sample for each one, and Datawrapper's
[guide to number formats](https://www.datawrapper.de/docs/custom-number-formats-that-you-can-display-in-datawrapper)
explains how to write your own.

### Percentages

A percent format adds the sign and nothing else. It does not multiply by 100. With
`PERCENT_INTEGER`, 66 is shown as 66%, but 0.35 is shown as 0%. If your shares run from 0
to 1, multiply them first:

```python
shares = pd.DataFrame({"Answer": ["Yes", "No"], "Share": [0.35, 0.65]})
shares["Share"] = shares["Share"] * 100

chart = dw.BarChart(
    title="Most people said no",
    data=shares,
    value_label_format=dw.NumberFormat.PERCENT_INTEGER,
)
```

### Where the format goes

Each part of a chart has its own format, so the axis can be shorter than the labels.

| Setting | What it formats |
|---|---|
| `value_label_format` | The values on bars, dots, ranges, arrows, pies and donuts |
| `value_labels_format` | The values on lines and columns |
| `x_grid_format`, `y_grid_format` | The axes of lines, areas and columns |
| `axis_label_format` | The value axis of bars, dots, ranges and arrows |
| `x_format`, `y_format` | The axes of scatter plots |
| `date_label_format` | Dates used as row labels |
| `tooltip_x_format`, `tooltip_number_format` | The box that appears when a reader points at the chart |
| `format` in `dw.TableColumn` | One column of a table |

Not every chart has every setting. The reference on each chart's page lists its own.

## Change how Datawrapper reads the data

It is usually easiest to fix the data in pandas. `transformations` makes the same kind of
change inside Datawrapper instead. That helps when the chart reads a
[live file](chart-operations.md#live-data) you cannot edit.

### Format, hide or add text to a column

`column_format` takes one `dw.ColumnFormat` for each column you want to change.

```python
trips = pd.DataFrame(
    {
        "City": ["Ames", "Dubuque"],
        "Bus": [5200, 3100],
        "Train": [900, 1200],
        "Total": [6100, 4300],
    }
)

chart = dw.GroupedBarChart(
    title="Trips by bus and train",
    data=trips,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Bus", number_append=" trips"),
            dw.ColumnFormat(column="Train", number_append=" trips"),
            # Keep the totals out of the chart
            dw.ColumnFormat(column="Total", ignore=True),
        ]
    ),
)
```

- `number_prepend` and `number_append` put text before or after each number, such as `"$"`
  or `" GW"`.
- `number_divisor` scales the numbers. `dw.NumberDivisor.DIVIDE_BY_THOUSAND` turns 516185
  into 516.185, and `MULTIPLY_BY_HUNDRED` turns 0.35 into 35.
- `type="text"` stops Datawrapper from reading a column as numbers or dates.

### Swap rows and columns

`transpose=True` turns rows into columns. In a grouped bar chart with a row for each year
and a column for each kind of transport, it changes the groups from years to transport.

```python
chart = dw.GroupedBarChart(
    title="Trips by bus and train",
    data=wide,
    transformations=dw.Transform(transpose=True),
)
```

### Reorder columns and correct cells

`column_order` lists the columns' positions in the order you want, counting from 0.
`[0, 2, 1]` swaps the second and third.

`changes` replaces single cells. Rows and columns count from 0, and row 0 is the header,
so this renames the second column:

```python
chart = dw.BarChart(
    title="Shares",
    data=shares,
    transformations=dw.Transform(
        changes=[dw.DataChange(row=0, column=1, value="Share of answers")]
    ),
)
```

To add a column that Datawrapper works out from the others, see
[Computed columns](chart-operations.md#computed-columns).

## Check what will be sent

`chart.data` is the table and `chart.serialize_model()` returns the settings. Neither needs
a token or a network.

```python
print(chart.data.to_csv(index=False))
```

## Examples in the gallery

- [Hidden totals and dollar signs](../gallery/grouped_column/ai-dealmaking.md)
- [Rows and columns swapped](../gallery/grouped_bar/motorway-accidents.md)
- [A corrected cell and short numbers in a table](../gallery/table/art-museums.md)
