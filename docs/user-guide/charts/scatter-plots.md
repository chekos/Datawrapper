# ScatterPlot

A scatter plot puts one dot for each row of data, positioned by two numbers, so you can see how two measures relate.

## A simple example

The block below plots hours of study against test score for five students, one dot each. The first column of numbers is the x axis and the second is the y axis. The detailed example and "Key settings" below show what else you can change.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ScatterPlot(
    title="Study time and test scores",
    data=pd.DataFrame(
        {
            "Student": ["Ana", "Ben", "Chi", "Dee", "Eli"],
            "Hours studied": [1, 3, 4, 6, 8],
            "Test score": [52, 61, 70, 78, 90],
        }
    ),
    label_column="Student",
)
chart.create()
```

The chart this code makes:

<iframe title="Study time and test scores" aria-label="Scatter Plot" id="datawrapper-chart-DRPtb" src="https://datawrapper.dwcdn.net/DRPtb/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## The data

One row per point. By default the first column of numbers is the x axis and the second the y axis. To use other columns, name them with `x_column` and `y_column`. Other columns can set the size (`size_column`), color (`color_column`), shape (`shape_column`) and label (`label_column`) of each point.

The examples on this page use data from Gapminder with one row for each country in each of two years, 1800 and 2015. It is tab separated:

| country | countries | health | gdp | population | continent | year |
|---|---|---|---|---|---|---|
| Malawi | all | 30.3 | 350 | 737000 | Africa | 1800 |
| Equatorial Guinea | all | 29.8 | 356 | 80377 | Africa | 1800 |

`gdp` is income per person, `health` is life expectancy in years and `population` sets the size of the circle. The `countries` column holds the text "all" for most countries and the name of the country for a few, which makes it a handy column to color by.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ScatterPlot(
    title="Life expectancy and income",
    data=pd.DataFrame(
        {"Country": ["A", "B", "C"], "Income": [1, 10, 100], "Life": [55, 70, 80]}
    ),
    x_column="Income",
    y_column="Life",
    x_log=True,
    regression=True,
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `x_column` | The column for the x axis. | `None` |
| `y_column` | The column for the y axis. | `None` |
| `size_column` | A column to size the points by. | `None` |
| `color_column` | A column to color the points by. | empty |
| `shape_column` | A column to choose the point shapes by. | `None` |
| `label_column` | The column to label the points with. | `None` |
| `x_log` | Put the x axis on a logarithmic scale. `y_log` does the same for y. | `False` |
| `regression` | Draw a regression line. `regression_method` picks the kind, and `"custom"` draws the line set by `custom_line`. | `False` |
| `custom_line` | The two end points of a custom trend line, as a `ScatterCustomLine`. Only used with `regression_method="custom"`. | `None` |
| `opacity` | How see-through the points are. | `1.0` |
| `fixed_size` | The size of every point, when they are not sized by a column. `max_size` limits the largest. | `5` |
| `auto_labels` | Label the points automatically. `add_labels` adds labels for particular values. | `True` |
| `size_legend_type` | How the size legend circles are drawn: `"stacked"` or `"nested"`. | `"stacked"` |
| `label_format` | How point labels are formatted when the label column holds numbers or dates. | `"auto"` |
| `symbol` | Which shape each category gets when the shape comes from a column. | `{}` |
| `stack_color_legend` | Stack the color key and size legend on top of one another. | `False` |
| `hover_highlight` | Hovering over the legend highlights the matching points. | `True` |
| `tooltip_enabled` | Show a tooltip when you hover over a point. | `True` |
| `category_labels` | Names to show in the color key instead of the category names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |
| `shape_size_version` | Which version of Datawrapper's point size scale to use. Leave it at Datawrapper's own value. | `1` |

## Worked examples

This example, drawn from [Datawrapper's official documentation](https://www.datawrapper.de/charts), shows life expectancy against income for countries in 1800 and 2015. The sections below build it up in steps: the data, the key settings, then short worked examples that you can run one at a time. The last example puts them together.

<iframe title="Every country has a higher life expectancy now than in 1800" aria-label="Scatter Plot" id="datawrapper-chart-O4zib" src="https://datawrapper.dwcdn.net/O4zib/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="731" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

Each example starts from the same data. Load it once:

```python
import pandas as pd
import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/life-expectancy.csv",
    sep="\t",
)
```

### Size and color the points

Name the column that sizes the circles, and color the countries you want to point out. Everything else gets `base_color`. A logarithmic x axis spreads out the poor countries, which would otherwise bunch up on the left.

```python
chart = dw.ScatterPlot(
    title="Every country has a higher life expectancy now than in 1800",
    data=df,
    x_column="gdp",
    y_column="health",
    size_column="population",
    color_column="countries",
    label_column="country",
    x_log=True,
    x_range=[200, ""],
    y_range=[0, 94],
    size="dynamic",
    max_size=71.09,
    opacity=0.97,
    base_color="#afafaf",
    color_category={
        "China": "#ae000b",
        "India": "#15607a",
        "Somalia": "#c86300",
        "United States": "#976f3a",
    },
    auto_labels=False,
)
```

### Draw a line between the two years

`custom_lines` takes one line per row of text, with options such as `@color` and `@opacity` after the coordinates. Rather than typing 190 lines, build them from the data: join each country's 1800 row to its 2015 row.

```python
by_year = df.pivot(index="country", columns="year", values=["gdp", "health"])
highlight = {
    "China": "#B10615",
    "India": "#1A637B",
    "Somalia": "#CA670D",
    "United States": "#9A7340",
}

lines = []
for country, row in by_year.iterrows():
    coordinates = f"{row['gdp'][1800]},{row['health'][1800]},{row['gdp'][2015]},{row['health'][2015]}"
    if country in highlight:
        lines.append(f"{coordinates}@color:{highlight[country]} @width:2")
    else:
        lines.append(f"{coordinates}@color:grey @opacity:0.1")

chart.custom_lines = "\n".join(lines)
```

### Label the years and the countries

A `TextAnnotation` puts text at a spot on the chart. Its `x` and `y` are in the units of your axes, and `dx` and `dy` nudge it by a few pixels.

```python
chart.text_annotations = [
    dw.TextAnnotation(
        text="1800", x=156700, y=45, align="tr", dx=-14, dy=13, bold=True, size=22
    ),
    dw.TextAnnotation(
        text="2015", x=156700, y=92, align="tr", dx=-14, dy=13, bold=True, size=22
    ),
    dw.TextAnnotation(
        text="Somalia",
        x=620,
        y=55.5,
        align="tl",
        dx=10,
        dy=-1,
        color="#983c00",
        size=13,
    ),
]
```

### Change the tooltip

The tooltip is the box that appears when you hover over a point. Write it as HTML, and use `{{ column }}` to insert a value from the data.

```python
chart.tooltip_title = (
    "<big>{{ country }}</big> in <big>{{ FORMAT(year, 'YYYY') }}</big>"
)
chart.tooltip_body = (
    "Life expectancy: <b>{{ health }} years</b><br>Income: <b>{{ gdp }} dollars</b>"
)
```

Charts made before Datawrapper changed its tooltips also carry the old tooltip in `chart.tooltip_legacy` (a dictionary with `title`, `body` and a `fields` entry for each data column). The library does not use it and does not draw it. It only keeps it, so a chart you read and save again does not lose it. Leave it alone on new charts.

### Draw a custom trend line

To draw a straight trend line between two points you choose, turn the trend line on, set the method to `"custom"` and give the two end points as `[x, y]` pairs. Set `unlimited` to `True` to run the line on past the two points to the edges of the plot.

```python
chart.regression = True
chart.regression_method = "custom"
chart.custom_line = dw.ScatterCustomLine(pt_from=(300, 30), pt_to=(40000, 80))
```

A plain dictionary works too: `chart.custom_line = {"pt-from": [300, 30], "pt-to": [40000, 80], "unlimited": True}`.

### Create the chart

Once the settings are the way you want them, send the chart to Datawrapper:

```python
chart.create()
```

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.ScatterPlot
```
