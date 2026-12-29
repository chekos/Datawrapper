# LineChart

A line chart shows how one or more numbers change over time.

## A simple example

This chart follows the unemployment rate in Iowa and in the whole country, month by month. The first column of the data holds the dates and each other column becomes a line.

```python
import pandas as pd
import datawrapper as dw

df = pd.DataFrame(
    {
        "Month": pd.date_range("2026-01", periods=11, freq="MS").strftime("%Y-%m"),
        "Iowa": [3.4, 3.4, 3.3, 3.3, 3.2, 3.2, 3.2, 3.2, 3.2, 3.3, 3.3],
        "United States": [4.3, 4.4, 4.3, 4.3, 4.3, 4.2, 4.1, 4.1, 4.2, 4.1, 4.0],
    }
)

chart = dw.LineChart(
    title="Iowa's unemployment rate stayed below the nation's in 2026",
    intro="Percent of the labor force, January to November, seasonally adjusted",
    source_name="U.S. Bureau of Labor Statistics",
    data=df,
)
chart.create()
```

The chart this code makes:

<iframe title="Iowa's unemployment rate stayed below the nation's in 2026" aria-label="Line chart" id="datawrapper-chart-ws4qC" src="https://datawrapper.dwcdn.net/ws4qC/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## More examples

The gallery has more line charts, each with its code.

```{gallery-strip} LineChart
```

[See the full gallery](../../gallery/index.md).

## The data

The first column is the x axis, for example dates or categories, and every other column becomes a line. To use a different column for the x axis, name it with `x_column`.

In the example above, `Month` is the x axis, and `Iowa` and `United States` are the two lines.

## Configuring individual lines

Use the `lines` argument when you need to style or hide individual data columns
in a line chart. Each `dw.Line` entry is tied to one column in your data through
`column=...`, then carries the line-specific settings for that series, such as
its color, width, interpolation, symbols, or value labels.

A practical workflow is:

1. Create one `dw.Line(column="...")` for each series you want to customize.
2. Keep chart-wide settings, such as titles, axes, tooltips, and shaded
   `area_fills`, on `dw.LineChart`.
3. Put per-series presentation choices on the matching `dw.Line`.
4. Keep any series that only support other features, such as confidence bands,
   in `lines` too, but hide them with `width=dw.LineWidth.INVISIBLE`.

To draw every line as a smooth curve or as steps, set `interpolation` on the chart. Lines and
shaded areas follow it unless you give them an `interpolation` of their own.

```python
chart = dw.LineChart(
    data=df,
    lines=[
        dw.Line(
            column="LandAverageTemperature",
            color="#1d81a2",
            width=dw.LineWidth.THIN,
            interpolation=dw.LineInterpolation.CURVED,
        ),
        dw.Line(column="lower", width=dw.LineWidth.INVISIBLE),
        dw.Line(column="upper", width=dw.LineWidth.INVISIBLE),
    ],
    area_fills=[dw.AreaFill(from_column="lower", to_column="upper", color="#cccccc")],
)
```

You can also keep colors in the legacy chart-level mapping when that better fits
existing code or shared category settings:

```python
chart = dw.LineChart(
    data=df,
    color_category={"LandAverageTemperature": "#1d81a2"},
    lines=[dw.Line(column="LandAverageTemperature", width=dw.LineWidth.THIN)],
)
```

`Line(color=...)` and `LineChart(color_category=...)` serialize to the same
Datawrapper `color-category` metadata. If both are provided for the same line,
the colors must match; conflicting values raise an error instead of silently
choosing one.

For new code, prefer `Line(color=...)` when the color belongs to one visible
series. Keep `LineChart(color_category=...)` when you are migrating older code,
sharing a color mapping across multiple chart settings, or matching metadata
that was already configured in Datawrapper. Migration can be incremental: move
one series at a time into `dw.Line(color=...)`, verify that the color matches the
existing `color_category` entry, and then remove the redundant chart-level entry
when no other setting depends on it.

Advanced line-only options are still configured on `dw.Line`, but can be broken
out into helper models when the setting is more structured:

```python
chart = dw.LineChart(
    data=df,
    lines=[
        dw.Line(
            column="LandAverageTemperature",
            symbol=dw.LineSymbol(),
            value_label=dw.LineValueLabel(),
        )
    ],
)
```

See the {doc}`extra models API reference <../api/models>` for the complete
parameter list for `dw.Line`, `dw.LineSymbol`, and `dw.LineValueLabel`.

## Stripes in a range annotation

Every range annotation can fill its range with stripes instead of a flat color. Give it a
`RangePattern` (or a dictionary with the same keys). `type` is `"diagonal-up"`,
`"diagonal-down"` or `"solid"`; `width` and `gap` run from 1 to 20. Datawrapper draws the
stripes only when the annotation's `display` is `"range"`.

```python
import pandas as pd
import datawrapper as dw

chart = dw.LineChart(
    title="Stripes",
    data=pd.DataFrame(
        {"Year": ["2000", "2001", "2002", "2003"], "Value": [3, 5, 4, 6]}
    ),
    range_annotations=[
        dw.RangeAnnotation(
            x0="2001",
            x1="2002",
            color="#d55c00",
            opacity=60,
            pattern=dw.RangePattern(type="diagonal-up", width=3, gap=3),
        )
    ],
)
```

## Key settings

These are the settings you are most likely to want. The reference below lists all of them.

| Setting | What it does | Default |
|---|---|---|
| `x_column` | The column for the x axis. | `None` |
| `interpolation` | How the lines are drawn between points, for example straight or smoothed. | `"linear"` |
| `lines` | Settings for individual lines, such as width, color and symbols. | none |
| `area_fills` | Fill the space between two lines, or between a line and the baseline. | none |
| `connector_lines` | Draw a line between each line and its label. | `True` |
| `label_colors` | Color the labels like their lines. | `False` |
| `value_labels_format` | How to write the value labels. | empty |
| `scale_y` | How the y axis is scaled. | `"linear"` |
| `y_grid_labels` | Where the labels of the y axis go. | `"auto"` |
| `show_tooltips` | Show a tooltip when you hover over the chart. | `True` |
| `plot_height_mode` | Whether the plot height is fixed or a ratio. | `"fixed"` |

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.LineChart
