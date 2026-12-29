# Quick start

This guide creates and publishes your first Datawrapper chart.

## Install

You need Python 3.11 or newer.

```bash
uv add datawrapper    # or: pip install datawrapper
```

## Get an API token

In your [Datawrapper](https://www.datawrapper.de/) account, go to Settings → API Tokens,
create a token, and set it as the environment variable `DATAWRAPPER_ACCESS_TOKEN`.

## Create a chart

```python
import pandas as pd
import datawrapper as dw

data = pd.DataFrame(
    {
        "Language": ["Python", "JavaScript", "TypeScript", "Java", "C#"],
        "Percentage": [49.3, 62.3, 38.5, 30.5, 27.1],
    }
)

chart = dw.BarChart(
    title="Most Popular Programming Languages 2024",
    intro="Based on Stack Overflow Developer Survey",
    data=data,
    value_label_format=dw.NumberFormat.ONE_DECIMAL,
    source_name="Stack Overflow",
    source_url="https://insights.stackoverflow.com/survey/2024",
)

chart.create()  # reads the token from DATAWRAPPER_ACCESS_TOKEN
chart.publish()
```

To pass the token yourself, use `chart.create(access_token="...")`.

## Change it later

```python
chart = dw.get_chart(chart_id)
chart.title = "Most Popular Programming Languages in 2024"
chart.update()
```

## Where to go next

- [Working with charts](chart-operations.md): fetch, update, publish, duplicate and delete.
- [Preparing and formatting data](data-and-formats.md): the shape of the table, dates and
  number formats.
- [Notes and highlights](annotations.md): notes, arrows, shaded areas and lines.
- [Exporting charts](exporting.md): save a PNG, SVG or PDF.
- [When something goes wrong](troubleshooting.md): what the errors mean, and what to check
  when a chart looks wrong.
- The chart pages, from [bar charts](charts/bar-charts.md) to
  [scatter plots](charts/scatter-plots.md), show the data each type expects and its key
  settings.
