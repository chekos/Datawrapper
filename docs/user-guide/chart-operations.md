# Working with chart objects

This guide tours the key operations available on all charts based on our object-oriented classes.

## Creating a new chart

```python
import pandas as pd
import datawrapper as dw

# Sample data
data = pd.DataFrame(
    {
        "Language": ["Python", "JavaScript", "TypeScript", "Java", "C#"],
        "Percentage": [49.3, 62.3, 38.5, 30.5, 27.1],
    }
)

# Configure the chart object
chart = dw.BarChart(
    title="Most Popular Programming Languages 2024",
    data=data,
    value_label_format=dw.NumberFormat.ONE_DECIMAL,
)

# Create it by sending to Datawrapper
chart.create()
```

### Footer and logo settings

Your team and theme decide whether a new chart shows the logo, the "Get the data"
link, the download buttons and the embed button. A chart you create from code
gets those defaults, the same as one made in the editor. Set a value to override
the default for that chart:

```python
chart = dw.BarChart(
    title="Most Popular Programming Languages 2024",
    data=data,
    get_the_data=False,  # no "Get the data" link
    embed=True,  # show the embed button
    logo=False,  # no logo
)
```

The settings are `logo` (and `logo_id`), `get_the_data`, `download_image`,
`download_pdf`, `download_svg` and `embed`. A chart fetched with `get_chart()`
keeps the settings it has.

## Getting an existing chart

You can retrieve an existing chart with the ID, which is found in its URL.

```python
# Retrieve an existing chart
existing_chart = dw.get_chart("abc123")

# The chart object now has all the configuration from Datawrapper
print(existing_chart.title)
print(existing_chart.chart_id)
```

### The data of an existing chart

The chart's data is in `existing_chart.data`, a pandas DataFrame. It keeps the text of
the cells as Datawrapper stores it, because `update()` uploads the same data again. A
code such as `05001` stays `05001`, and a column holding `NA` or padded values comes back
as text. A chart with no data yet comes back with an empty DataFrame.

See [Working with chart data](chart-data.md) for what to expect and how to convert
columns to numbers.

### Color and grouping settings

For bar, grouped bar, column, scatter, arrow, stacked bar and multiple column charts, Datawrapper
stores whether the colors come from a column of the data (`color-by-column`)
separately from the map of custom colors. Bar, grouped bar, arrow and stacked bar charts do the
same for grouping (`group-by-column`). A fetched chart keeps both as they were,
because turning them on changes how a chart is drawn. They are available as
`color_by_column` and `group_by_column`, and when you do not set them they follow the
color map and the grouping column, as they always did.

```python
chart = dw.get_chart("abc12")
chart.group_by_column  # False when grouping is switched off, even if a column is chosen
chart.group_by_column = True
chart.update()
```

## Updating an existing chart

```python
# Modify the chart properties
chart.title = "Programming Language Popularity - Updated"
chart.intro = "Based on 2024 developer survey data"

# Update the data
new_data = pd.DataFrame(
    {
        "Language": ["Python", "JavaScript", "TypeScript", "Java", "C#"],
        "Percentage": [30.5, 20.1, 16.8, 7.2, 6.5],
    }
)
chart.data = new_data

# This will send the updates to Datawrapper
chart.update()
```

### Removing a setting

To remove something, take it out of the chart object and call `update()`:

```python
chart = dw.get_chart("abc12")
del chart.color_category["Java"]  # one color
chart.custom_range_y = None  # back to the automatic range
chart.update()
```

This works for a chart you read with `get()` or saved with `create()` or `update()`.
Datawrapper keeps any setting a save leaves out, so a chart object that only has a
`chart_id` typed in does not know what is saved there and removes nothing. Settings
the library has no field for are left alone.

## Publishing a chart

Once your chart is ready, publish it to make it publicly accessible:

```python
chart.publish()

# Chain with other operations
chart.create().publish()
```

## Exporting a chart

Export a chart as a PNG, SVG or PDF. The methods return bytes, so you decide where
the file goes:

```python
from pathlib import Path

Path("chart.png").write_bytes(chart.export_png(width=800, height=600))
Path("chart.pdf").write_bytes(chart.export_pdf(width=800, height=600))
```

See [Exporting charts](exporting.md) for sizes, themes and several sizes at once.

## Duplicating a chart

```python
duplicate_chart = chart.duplicate()

# The duplicate is a new chart with a different ID
print(f"Original: {chart.chart_id}")
print(f"Duplicate: {duplicate_chart.chart_id}")

# You can now modify the duplicate independently
duplicate_chart.title = "Copy of Programming Languages"
duplicate_chart.update()
```

## Forking a chart

Fork a chart to create an editable copy. Like `duplicate()`, it returns a new chart
object with its own ID:

```python
forked_chart = chart.fork()
print(forked_chart.chart_id)
```

## Deleting a chart

```python
success = chart.delete()

if success:
    print("Chart deleted successfully")
```

## Getting editor URL

Get the Datawrapper URL to continue editing your chart:

```python
chart.get_editor_url()
```

## Getting the public and display URLs

The public URL of a chart follows from its ID. It only works once the chart is
published:

```python
chart.get_public_url()
# 'https://datawrapper.dwcdn.net/abc12/'
```

For the links Datawrapper itself offers for a published chart, such as the one for
sharing, ask for its display URLs:

```python
chart.get_display_urls()
# [{'id': 'standalone', 'url': 'https://www.datawrapper.de/_/abc12/', 'name': 'For sharing'}]
```

## Getting iframe code

Get the HTML iframe embed code for your chart:

```python
# Get standard iframe code
iframe_code = chart.get_iframe_code()

# Get responsive iframe code
responsive_iframe = chart.get_iframe_code(responsive=True)
```

## Getting png URL

Get the fallback image URL for use in noscript tags:

```python
png_url = chart.get_png_url()

html = f'<noscript><img src="{png_url}" alt="Chart" /></noscript>'
```

## Compatibility for maps and newer Datawrapper types

The object-oriented API is the preferred path for chart types that have dedicated
classes, such as `BarChart`, `LineChart`, `ScatterPlot`, `TableChart`, `ChoroplethMap`, `SymbolMap` and `LocatorMap`. The
older `Datawrapper.create_chart()`, `Datawrapper.update_chart()`,
`Datawrapper.add_data()` and `Datawrapper.publish_chart()` methods are deprecated
for those supported chart classes, but they are not scheduled for removal for
maps or other Datawrapper visualization types until equivalent
object-oriented classes exist.

For unsupported types, use one of these compatible migration paths:

```python
import datawrapper as dw

# Forward-compatible object-oriented shim. This works for any non-empty
# Datawrapper visualization type, including maps that do not yet have a
# dedicated Python class. "new-chart-type" is a placeholder: put the name
# Datawrapper gives the type you want in its place.
chart = dw.BaseChart(
    chart_type="new-chart-type",
    title="A new kind of chart",
)
chart.create()
chart.publish()
```

You can also keep using the legacy client methods for unsupported types when you
need to pass raw Datawrapper metadata:

```python
client = dw.Datawrapper()
# "new-chart-type" is a placeholder here too.
chart = client.create_chart(
    title="A new kind of chart",
    chart_type="new-chart-type",
)
client.update_chart(
    chart["id"],
    metadata={"visualize": {"style": "dw-light"}},
)
client.publish_chart(chart["id"])
```

`dw.get_chart(chart_id)` returns a dedicated chart class when one is available.
When the Datawrapper API reports a type that is not yet modeled by this package,
it now returns `BaseChart` with a warning instead of failing as unsupported. This
keeps existing maps and newly released Datawrapper visualization types usable
while making it clear that chart-specific convenience fields are not available
until a dedicated class is added.

### Deprecation timeline

- Dedicated chart classes are the future-facing API for supported types.
- Legacy client methods remain available for unsupported maps and new
  visualization types until a dedicated replacement exists.
- After a dedicated class lands for a type, the corresponding legacy-method use
  for that type should go through at least one minor release with clear warnings
  and migration examples before removal is considered in a future major release.
