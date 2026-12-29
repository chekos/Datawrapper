# ScatterPlot

A scatter plot puts one dot for each row of data, positioned by two numbers, so you can see how two measures relate.

## A simple example

This chart plots births against deaths in all 99 of Iowa's counties, one dot each. Each row of the data is one dot.

```python
import pandas as pd
import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/data/iowa-counties.csv"
)

chart = dw.ScatterPlot(
    title="Deaths outnumber births in most Iowa counties",
    intro="Births and deaths per 1,000 people in each county, 2024",
    source_name="U.S. Census Bureau",
    data=df,
    x_column="Births per 1,000",
    y_column="Deaths per 1,000",
    label_column="County",
)
chart.create()
```

The chart this code makes:

<iframe title="Deaths outnumber births in most Iowa counties" aria-label="Scatter Plot" id="datawrapper-chart-DRPtb" src="https://datawrapper.dwcdn.net/DRPtb/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more scatter plots, each with its code.

```{gallery-strip} ScatterPlot
```

[See the full gallery](../../gallery/index.md).

## The data

One row per point. By default the first column of numbers is the x axis and the second the y axis. To use other columns, name them with `x_column` and `y_column`. Other columns can set the size (`size_column`), color (`color_column`), shape (`shape_column`) and label (`label_column`) of each point.

In the example above, each row is a county. `Births per 1,000` sets how far right its dot is, and `Deaths per 1,000` sets how high.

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
| `custom_line` | The two end points of a custom trend line, such as `dw.ScatterCustomLine(pt_from=(9, 9), pt_to=(16, 16))`. Set its `unlimited` to `True` to run the line to the edges of the plot. Only used with `regression_method="custom"`. | `None` |
| `custom_lines` | Other lines to draw, one per row of text: `x1,y1,x2,y2`, then options such as `@color:grey @width:2 @opacity:0.1`. | empty |
| `opacity` | How see-through the points are. | `1.0` |
| `fixed_size` | The size of every point, when they are not sized by a column. `max_size` limits the largest. | `5` |
| `auto_labels` | Label the points automatically. `add_labels` adds labels for particular values. | `True` |
| `size_legend_type` | How the size legend circles are drawn: `"stacked"` or `"nested"`. | `"stacked"` |
| `label_format` | How point labels are formatted when the label column holds numbers or dates. | `"auto"` |
| `symbol` | Which shape each category gets when the shape comes from a column. | `{}` |
| `stack_color_legend` | Stack the color key and size legend on top of one another. | `False` |
| `hover_highlight` | Hovering over the legend highlights the matching points. | `True` |
| `tooltip_enabled` | Show a tooltip when you hover over a point. | `True` |
| `tooltip_title`, `tooltip_body` | The text of the tooltip, as HTML. Write `{{ column }}` to insert a value from the data. | empty |
| `category_labels` | Names to show in the color key instead of the category names, as a dictionary of name to label. | none |
| `category_order` | The order of the categories in the color key, as a list of names. | none |
| `shape_size_version` | Which version of Datawrapper's point size scale to use. Leave it at Datawrapper's own value. | `1` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.ScatterPlot
```
