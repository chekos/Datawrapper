# Guide for AI tools

How to make Datawrapper charts with this library. It covers the version it is installed with.

## The short version

1. Pick a chart class from the list below.
2. Read its description for the shape of data it needs: `print(dw.LineChart.__doc__)`.
3. Build the chart and fix what `chart.check()` lists. It needs no token.
4. Call `create()`, look at a PNG, and fix what is wrong with `update()`.
5. Call `publish()` only when the person has asked for it. It puts the chart on the public web.

```python
import pandas as pd
import datawrapper as dw

chart = dw.LineChart(
    title="Iowa's unemployment rate stayed below the nation's",
    intro="Percent of the labor force, seasonally adjusted",
    source_name="U.S. Bureau of Labor Statistics",
    data=pd.DataFrame(
        {
            "Month": ["2026-01", "2026-02", "2026-03"],
            "Iowa": [3.4, 3.4, 3.3],
            "United States": [4.3, 4.4, 4.3],
        }
    ),
    color_category={"Iowa": "#c71e1d", "United States": "#999999"},
)
for problem in chart.check():  # likely mistakes, in plain language
    print(problem)
chart.create()
png = chart.export_png(width=600)  # bytes: save them and look at the picture
```

The library reads the token from the environment variable `DATAWRAPPER_ACCESS_TOKEN`.
Never write a token into code.

## Pick a chart

Each class's description says when to use it, when another class is better, and how to
lay out the data.

**Bars**

- `BarChart`: A bar chart: one number compared across categories, as horizontal bars.
- `SplitBarChart`: A split bar chart: one panel of bars for each data column, with the rows lined up.
- `StackedBarChart`: A stacked bar chart: how the total of each item splits into parts, as horizontal bars.
- `GroupedBarChart`: A grouped bar chart: one cluster of bars for each row of the data.
- `BulletBarChart`: A bullet bar chart: a thin bar drawn inside a wider bar for each row.

**Columns**

- `ColumnChart`: A column chart: one number compared across dates or categories, as vertical columns.
- `MultipleColumnChart`: A multiple column chart: one small column chart for each series, side by side.
- `StackedColumnChart`: A stacked column chart: how a total and its parts change, as vertical columns.
- `GroupedColumnChart`: A grouped column chart: clusters of columns side by side.
- `WaterfallChart`: A waterfall chart: how a starting value grows and shrinks, step by step.

**Lines and areas**

- `LineChart`: A line chart: how one or more numbers change over time.
- `MultipleLineChart`: A multiple line chart: one small line chart for each series, side by side.
- `AreaChart`: An area chart: how a total, or the parts that make it up, change over time.
- `DualAxisChart`: A dual axis chart: two measures with different units, on a left and a right axis.

**Dots and ranges**

- `ScatterPlot`: A scatter plot: how two numbers relate, with one dot for each row.
- `DotPlot`: A dot plot: several numbers for each item, as dots along one shared axis.
- `RangePlot`: A range plot: the gap between two numbers for each item, as a line between two dots.
- `ArrowChart`: An arrow chart: how a number moved from one value to another for each item.

**Pies and donuts**

- `PieChart`: A pie chart: how one whole divides into parts, as slices of a circle.
- `DonutChart`: A donut chart: how one whole divides into parts, as slices of a ring.
- `MultiplePieChart`: A multiple pie chart: how several wholes divide into the same parts, one small pie each.
- `MultipleDonutChart`: A multiple donut chart: how several wholes divide into the same parts, one donut each.
- `ElectionDonutChart`: An election donut: the seats each party won, as slices of a half ring.

**Tables**

- `TableChart`: A table: the rows of your data, which readers can search, sort and page through.

**Maps**

- `ChoroplethMap`: A choropleth map: regions, such as states or countries, colored by your data.
- `SymbolMap`: A symbol map: a symbol, such as a circle, at each place, sized or colored by your data.
- `LocatorMap`: A locator map: where something is, with your own markers on a street or world map.

## Find a setting

Do not guess a name. A setting that does not exist raises an error that suggests the
closest real one.

```python
for name, field in dw.LineChart.model_fields.items():
    print(name, "-", field.description)
```

`dw.LineChart.model_json_schema(by_alias=False)` has the same descriptions with every allowed
value. It is long, so read only the settings you need. Without `by_alias=False` it uses
Datawrapper's own names, such as `value-label-format`, instead of the Python ones. Settings that take their own object, such as
`lines` and `text_annotations`, accept a class (`dw.Line`, `dw.TextAnnotation`) or a
dictionary with the same names.

```python
chart = dw.LineChart(
    title="Visitors",
    data=[{"Year": 2024, "Museum": 120}, {"Year": 2025, "Museum": 180}],
    lines=[dw.Line(column="Museum", width=dw.LineWidth.THICK)],
    text_annotations=[dw.TextAnnotation(text="New wing opens", x=2025, y=180)],
)
```

A name that works on one chart can fail on another, because the names follow what
Datawrapper calls them for each chart type. Check these, and read the field list of the chart
you are using:

| To do this | `BarChart` | `ColumnChart` |
|---|---|---|
| Format number labels | `value_label_format` | `value_labels_format` |
| Show number labels | `show_value_labels=True` | `show_value_labels="always"` |
| Set the axis range | `custom_range` | `custom_range_y` |

`lines` is a list on `LineChart`, as above, but a dictionary keyed by column name on
`MultipleLineChart` and `DualAxisChart`.

```python
chart = dw.MultipleLineChart(
    title="Visitors",
    data=[{"Year": 2024, "Museum": 120}, {"Year": 2025, "Museum": 180}],
    lines={"Museum": {"width": "thick"}},
)
```

## Change a chart that exists

`get_chart()` returns the right class for the chart. Settings you do not touch are kept.

```python
chart = dw.get_chart("abc12")
chart.title = "A better title"
chart.update()
```

- To find a chart's ID, use `dw.find_charts("words in the title")`.
- If the chart is already published, readers see the change after the next `publish()`.
- To work on a copy, use `chart.duplicate()`.

## Common mistakes

`chart.check()` finds many of these, but not a wrong shape or a bad choice of chart.

- **Data in the wrong shape.** Most charts want one column for each series. If the data has
  one row for each date and series, reshape it first with `DataFrame.pivot()`. Rows and
  columns swap roles in `StackedColumnChart` and `GroupedColumnChart`, so read their
  descriptions. The index of a DataFrame is not sent, so call `reset_index()` after `pivot()`.
- **Numbers sent as text.** Remove `$`, `%` and thousands separators from the data. Add
  them back with a format, such as `dw.NumberFormat.ONE_DECIMAL`.
- **Column names that do not match.** Names in settings such as `color_category` must
  match the data exactly. Most mismatches give no error, but `chart.check()` lists them.
- **Shares from 0 to 1 with a percent format.** The format adds the sign but does not
  multiply. Multiply by 100 first.
- **Notes in the wrong place.** What `x` and `y` mean depends on the chart type. Bars use
  `row_index`. Read the guide to notes below.
- **Creating a chart again to fix it.** Every `create()` makes a new chart. Use `update()`.
- **Trusting code that ran.** Datawrapper accepts charts that look wrong. Look at the PNG.
- **Using the old client.** Do not call `Datawrapper().create_chart()`. Use the classes above.

To see what would be sent, without a token or a network, call `chart.serialize_model()`.

## Read more

- Index of all the documentation as plain text: `https://datawrapper.readthedocs.io/llms.txt`
- [Working with charts](https://datawrapper.readthedocs.io/en/latest/user-guide/chart-operations.html):
  folders, live data, embed codes and deleting
- [Preparing and formatting data](https://datawrapper.readthedocs.io/en/latest/user-guide/data-and-formats.html)
- [Notes and highlights](https://datawrapper.readthedocs.io/en/latest/user-guide/annotations.html)
- [When something goes wrong](https://datawrapper.readthedocs.io/en/latest/user-guide/troubleshooting.html)
- [Gallery](https://datawrapper.readthedocs.io/en/latest/gallery/index.html): finished charts,
  each with its code
