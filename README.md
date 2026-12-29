# datawrapper

A Python library for building, publishing and managing [Datawrapper](https://www.datawrapper.de/) charts.

Build a chart from a `pandas.DataFrame` with a class for its type, then create, publish, update, export and delete it through the Datawrapper API. There is a class for each chart type, from bar, line and scatter charts to tables and maps. You can also fetch a chart you already made, change it and save it.

<a href="https://datawrapper.readthedocs.io/en/latest/gallery/area/plastic.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/area/plastic.png" width="32%" alt="An area chart of plastic production"></a>
<a href="https://datawrapper.readthedocs.io/en/latest/gallery/choropleth/unemployment.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/choropleth/unemployment.png" width="32%" alt="A map of unemployment by state"></a>
<a href="https://datawrapper.readthedocs.io/en/latest/gallery/dual_axis/nyc-summer-cooling.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/dual_axis/nyc-summer-cooling.png" width="32%" alt="Columns and a line comparing energy use with temperature"></a>
<a href="https://datawrapper.readthedocs.io/en/latest/gallery/range/vaccine-development.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/range/vaccine-development.png" width="32%" alt="A range plot of how long vaccines took to develop"></a>
<a href="https://datawrapper.readthedocs.io/en/latest/gallery/table/running-streak.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/table/running-streak.png" width="32%" alt="A table colored as a heatmap of daily runs"></a>
<a href="https://datawrapper.readthedocs.io/en/latest/gallery/grouped_column/ai-dealmaking.html"><img src="https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/gallery/thumbnails/grouped_column/ai-dealmaking.png" width="32%" alt="Grouped columns of AI investment"></a>

Every chart above was made with this library. Pick one to see its code, or browse [the whole gallery](https://datawrapper.readthedocs.io/en/latest/gallery/index.html).

## Installation

Requires Python 3.11 or newer.

```bash
# With `uv` ...
uv add datawrapper

# or, if you prefer...
pip install datawrapper
```

## Quick start

You need a Datawrapper API token. [The quick start guide](https://datawrapper.readthedocs.io/en/latest/user-guide/quickstart.html) shows how to get one.

```python
import pandas as pd
import datawrapper as dw

# Configure a bar chart
chart = dw.BarChart(
    title="Top Programming Languages 2024",
    data=pd.DataFrame(
        {"Language": ["Python", "JavaScript", "Java"], "Users": [45.3, 38.2, 30.5]}
    ),
    axis_label_format=dw.NumberFormat.ONE_DECIMAL,
)

# Create and publish (uses DATAWRAPPER_ACCESS_TOKEN environment variable)
chart.create()
chart.publish()
```

## Documentation

Everything else is in the [documentation](https://datawrapper.readthedocs.io/).

- [Gallery](https://datawrapper.readthedocs.io/en/latest/gallery/index.html): published Datawrapper charts remade with this library, each with its code
- [Chart type guides](https://datawrapper.readthedocs.io/en/latest/): one page for every chart type, with the data it expects and its main settings
- [Working with charts](https://datawrapper.readthedocs.io/en/latest/user-guide/chart-operations.html): fetch, update, publish, duplicate and delete charts
- [Preparing and formatting data](https://datawrapper.readthedocs.io/en/latest/user-guide/data-and-formats.html): table shape, dates and number formats
- [Notes and highlights](https://datawrapper.readthedocs.io/en/latest/user-guide/annotations.html): notes, arrows, shaded areas and lines
- [Exporting charts](https://datawrapper.readthedocs.io/en/latest/user-guide/exporting.html): save PNG, SVG and PDF files
- [Account, folders and themes](https://datawrapper.readthedocs.io/en/latest/user-guide/account-and-organization.html)
- [When something goes wrong](https://datawrapper.readthedocs.io/en/latest/user-guide/troubleshooting.html): what the errors mean, and what to check when a chart looks wrong
- [API reference](https://datawrapper.readthedocs.io/en/latest/user-guide/api/chart-classes.html)
- [Using AI tools](https://datawrapper.readthedocs.io/en/latest/user-guide/ai-tools.html): a guide for AI assistants, also in the installed package as `datawrapper/AI_GUIDE.md`
- [Upgrading](https://datawrapper.readthedocs.io/en/latest/user-guide/upgrading.html) and the [changelog](https://github.com/chekos/Datawrapper/blob/main/CHANGELOG.md): what is new and what could break existing code

## Contributing

See [CONTRIBUTING.md](https://github.com/chekos/Datawrapper/blob/main/CONTRIBUTING.md) for how to set up and check your work. AI agents should also read [AGENTS.md](https://github.com/chekos/Datawrapper/blob/main/AGENTS.md) before changing files.

## License

[MIT](https://github.com/chekos/Datawrapper/blob/main/LICENSE)
