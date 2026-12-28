# datawrapper

A lightweight Python wrapper for the Datawrapper API

## Features

* A class for each chart type (bar, bullet bar, dual axis, election donut, grouped bar, split bar, stacked bar, arrow, dot plot, range plot, stacked column, grouped column, column, line, area, multiple column, multiple line, scatter, pie, donut, multiple pie, multiple donut, waterfall, table, choropleth map and symbol map) that builds a chart from a `pandas.DataFrame`, then creates, updates, publishes and deletes it
* [Choropleth maps](https://datawrapper.readthedocs.io/en/latest/user-guide/charts/choropleth-maps.html) that color the regions of any Datawrapper base map, with a check for names in your data that do not match the map
* [Symbol maps](https://datawrapper.readthedocs.io/en/latest/user-guide/charts/symbol-maps.html) that put symbols, spikes or arrows at latitudes and longitudes, with a check for rows that will not be drawn
* [Symbol maps](https://datawrapper.readthedocs.io/en/latest/user-guide/charts/symbol-maps.html) that put symbols on a map from latitudes and longitudes
* Fetch an existing chart with `get_chart()`, change it and save it
* Export charts as PNG, SVG or PDF, with another theme if you like, and in several sizes at once
* Work with symbol maps, locator maps and newer chart types through `BaseChart` and the client methods
* Manage folders, workspaces and teams, and get and update users
* List your recently edited and published charts
* Get details about your account

## Installation

```bash
# With `uv` ...
uv add datawrapper

# or, if you prefer...
pip install datawrapper
```

## Quick Start

Create beautiful charts with type-safe, object-oriented Python:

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
See the [full documentation](https://datawrapper.readthedocs.io/) for guides on every chart type, exporting and working with chart data. [CHANGELOG.md](CHANGELOG.md) lists what is new and what could break existing code.

### Contributing

Clone the repository and install the locked development dependencies.

```bash
make bootstrap
```

Install pre-commit to run a battery of automatic quick fixes against your work.

```bash
uv run pre-commit install
```

Run the canonical local checks before opening a pull request.

```bash
make check
make test
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow. AI agents should also read [AGENTS.md](AGENTS.md) before changing files.

## 📈 Releases

You can see the list of available releases on the [GitHub Releases](https://github.com/chekos/datawrapper/releases) page.

We follow [Semantic Versions](https://semver.org/) specification. When you're ready to make a new release, visit the releases page and create a new entry. Set the tags and press publish. That will trigger a GitHub Action that automatically deploys the code to the Python Package Index.

## License

[![License](https://img.shields.io/github/license/chekos/datawrapper)](https://github.com/chekos/datawrapper/blob/master/LICENSE)

This project is licensed under the terms of the `MIT` license. See [LICENSE](https://github.com/chekos/datawrapper/blob/master/LICENSE) for more details.

## Citation

```
@misc{datawrapper,
  author = {chekos},
  title = {A light-weight python wrapper for the Datawrapper API (v3). While it is not developed by Datawrapper officially, you can use it with your API credentials from datawrapper.de},
  year = {2021},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/chekos/datawrapper}}
}
```
