# Notes and highlights on charts

You can write notes on a chart, point an arrow from a note to the data, shade part of the
background and draw reference lines. Notes go in `text_annotations`. Shading and lines go
in `range_annotations`. Both take a list.

Pies, donuts, tables and locator maps have neither. A [locator map](charts/locator-maps.md)
has its own text markers instead.

## Write a note

`x` and `y` say which spot on the chart the note belongs to. They use the values in your
data, not pixels.

```python
import pandas as pd
import datawrapper as dw

jobs = pd.DataFrame(
    {
        "Month": ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"],
        "Iowa": [3.4, 3.4, 3.3, 3.2, 3.3, 3.5],
        "United States": [4.3, 4.4, 4.3, 4.2, 4.3, 4.4],
    }
)

chart = dw.LineChart(
    title="Unemployment in Iowa and the nation",
    data=jobs,
    text_annotations=[
        dw.TextAnnotation(text="Iowa's <b>low point</b>", x="2026-04", y=3.2),
    ],
)
```

The text can hold simple HTML, such as `<b>` for bold and `<br>` for a new line.

## Say where the note goes

What you give for the position depends on the chart.

| Chart | Position |
|---|---|
| Lines, areas, dual axis | `x` is a date or value from the x axis, `y` a value. |
| Scatter plots | `x` and `y` are values. |
| Columns and waterfalls | `y` is a value. `x` depends on the labels, as explained below. |
| Bars, dot plots, range plots, arrows | `x` is a value, and `row_index` is the row. |
| Choropleth and symbol maps | `x` is the longitude and `y` the latitude. |

### Columns

Usually `x` is a number: `1` is the middle of the first column or group of columns, `2` the
middle of the second and `1.5` halfway between them. The label itself does not work.

There is one exception. In a `ColumnChart` or `StackedColumnChart` whose labels are dates or
years, `x` is the label, such as `"2022"`, and a number does not work.

If you mix these up, the note is left out without a message.

```python
sales = pd.DataFrame(
    {"Quarter": ["Spring", "Summer", "Fall", "Winter"], "Sales": [10, 40, 30, 20]}
)

chart = dw.ColumnChart(
    title="Ice cream sales peak in summer",
    data=sales,
    text_annotations=[
        # Inside the top of the second column
        dw.TextAnnotation(
            text="Best", x=2, y=40, align="tc", color="#ffffff", outline=False
        ),
    ],
)
```

### Bars and other charts with rows

`row_index` counts from 0, in the order of your data. It stays with its row when the chart
is sorted. `row_offset` moves the note up or down from there, in pixels. A negative number
moves it up.

```python
counties = pd.DataFrame(
    {
        "County": ["Polk", "Linn", "Scott", "Johnson", "Black Hawk"],
        "Population": [516185, 231762, 175601, 160080, 132348],
    }
)

chart = dw.BarChart(
    title="Iowa's five largest counties",
    data=counties,
    sort_bars=True,
    text_annotations=[
        {
            "text": "Home of Des Moines",
            "x": 250000,
            "row_index": 0,
            "align": "ml",
            "color": "#ffffff",
            "outline": False,
        },
    ],
)
```

### Charts with several panels

| Chart | Extra setting |
|---|---|
| `MultipleLineChart`, `MultipleColumnChart` | `plot`: the column whose panel gets the note. `show_in_all_plots=True` repeats it in every panel. |
| `SplitBarChart` | `column`: the column whose bars the note belongs to. |
| `DualAxisChart` | `y_axis`: `"y"` or `"y2"`, the axis that `y` is measured on. |
| Bars and arrows with groups | `group`: the name of the group the row is in. |

### Use a dictionary if you are unsure of the class

The example above gives the note as a dictionary. The chart turns it into the right class,
so you do not need to look one up. The classes have the same settings and let your editor
suggest them:

| Class | Charts |
|---|---|
| `TextAnnotation` | Lines, areas, columns, waterfalls, scatter plots and maps |
| `RowTextAnnotation` | Bars, stacked bars, grouped bars and bullet bars |
| `ArrowTextAnnotation` | Arrow charts, dot plots and range plots |
| `SplitBarTextAnnotation` | Split bars |
| `MultipleColumnTextAnnotation` | Multiple lines and multiple columns |
| `DualAxisTextAnnotation` | Dual axis charts |

## Move the note off the data

Three settings place the text around its spot:

- `align` picks the part of the text that sits on the spot. The first letter is `t`, `m` or
  `b` for top, middle or bottom. The second is `l`, `c` or `r` for left, center or right.
  With `"tl"`, the default, the text's top left corner is on the spot, so the text runs to
  the right and down from it. With `"br"` it sits to the left and above.
- `dx` moves the text right, in pixels. A negative number moves it left.
- `dy` moves the text down, in pixels. A negative number moves it up.

`width` sets how wide the text may be before it wraps, as a percentage of the chart. The
default is 33.3.

## Point to the data

`connector_line` draws a line from the text back to its spot. Move the text away with `dx`
and `dy` first, so there is room for it.

```python
chart = dw.LineChart(
    title="Unemployment in Iowa and the nation",
    data=jobs,
    text_annotations=[
        dw.TextAnnotation(
            text="Iowa's low point",
            x="2026-04",
            y=3.2,
            dx=20,
            dy=-60,
            connector_line=dw.ConnectorLine(type="curveRight"),
        ),
    ],
)
```

`type` is `"straight"`, `"curveLeft"` or `"curveRight"`. `circle=True` draws a circle
around the spot, and `inherit_color=True` gives the line the color of the text.

## Shade an area or draw a line

There is a class for each direction. The `x` classes take positions on the x axis, and
the `y` classes take positions on the y axis.

| Class | What it draws | Position |
|---|---|---|
| `XRangeAnnotation` | A shaded band from one x position to another | `x0`, `x1` |
| `YRangeAnnotation` | A shaded band from one y position to another | `y0`, `y1` |
| `XLineAnnotation` | A vertical line | `x0` |
| `YLineAnnotation` | A horizontal line | `y0` |

```python
chart = dw.LineChart(
    title="Unemployment in Iowa and the nation",
    data=jobs,
    range_annotations=[
        dw.XRangeAnnotation(x0="2026-02", x1="2026-04", color="#cccccc"),
        dw.YLineAnnotation(y0=4, color="#c71e1d"),
    ],
)
```

`color` and `opacity` set the look. For a line, `stroke_width` and `stroke_type` set how
thick it is and whether it is dashed.

Positions follow the same rules as notes. On a column chart with words as labels, a band
from `1.5` to `2.5` surrounds the second column. On a bar chart the values run along the x
axis, so an average is an `XLineAnnotation`.

A shaded band has no text of its own. To label it, add a note at the same position.

## Phones

Notes that fit on a desktop can cover the data on a phone. You have two choices:

- `mobile_fallback=True` replaces the note on small screens with a number, and lists the
  text below the chart.
- `show_mobile=False` hides the note on phones, and `show_desktop=False` hides it
  everywhere else. Use the two together to give each screen its own version.

Look at a narrow picture before you publish:

```python
png = chart.export_png(width=360)
```

## Examples in the gallery

- [Lines with notes](../gallery/line/cigarettes.md)
- [Grouped columns with a note that points up](../gallery/grouped_column/ai-dealmaking.md)
- [Grouped bars with a note](../gallery/grouped_bar/nuclear-power.md)
- [Split bars with a curved line](../gallery/split_bar/nobel-gender.md)
- [Several panels, one of them with a note](../gallery/multiple_line/bike-sales.md)
- [A map with country names](../gallery/choropleth/internet-use.md)

If a note does not show up, see
[When something goes wrong](troubleshooting.md#a-note-is-missing).
