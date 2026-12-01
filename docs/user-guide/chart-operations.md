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

The chart's data is in `existing_chart.data`, a pandas DataFrame. It keeps the
text of the cells as Datawrapper stores it, because `update()` uploads the same
data again and your chart's settings can refer to it. A code such as `05001`
stays `05001`, and a label such as `2025 ` keeps its trailing space.

That means a column is numeric only when it holds clean numbers. A column with
`NA`, `-`, padded values or codes with leading zeros comes back as text. Convert
it when you need numbers:

```python
import pandas as pd

population = pd.to_numeric(existing_chart.data["Population"], errors="coerce")
```

Only empty cells are missing values. A number can come back written another way
when you update (`20.50` becomes `20.5`), and the chart is drawn the same.

A chart that has no data yet comes back with an empty DataFrame
(`existing_chart.data.empty` is `True`). Set `existing_chart.data` to your data
and call `update()` to add it. Saving a chart whose data is still empty leaves
the data it has alone.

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

## Publishing a chart

Once your chart is ready, publish it to make it publicly accessible:

```python
chart.publish()

# Chain with other operations
chart.create().publish()
```

## Exporting a chart

```python
# Export as PNG (default)
chart.export(filepath="chart.png")

# Export with custom dimensions
chart.export(filepath="chart.png", unit="px", width=800, height=600)
```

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

## Exporting a chart in multiple formats

You can export charts in various formats such as PNG, PDF, and SVG using the chart object's export methods:

```python
# Get the data in bytes
png_data = chart.export_png(width=800, height=600)
pdf_data = chart.export_pdf(mode="cmyk")
svg_data = chart.export_svg(plain=True)

# Save to disk
Path("chart.png").write_bytes(png_data)
Path("chart.pdf").write_bytes(pdf_data)
Path("chart.svg").write_bytes(svg_data)
```

To render an export with a different theme, pass the theme's slug. The chart itself is not changed:

```python
png_data = chart.export_png(theme="my-other-theme")
```

Charts such as bar charts size their own height from their data. Pass `height="auto"` to let Datawrapper decide, and use `unit` (`"px"`, `"mm"` or `"inch"`) on any format. PNG and PDF exports also accept `mode` (`"rgb"` or `"cmyk"`):

```python
png_data = chart.export_png(width=930, height="auto")
png_cmyk = chart.export_png(unit="mm", mode="cmyk")
svg_data = chart.export_svg(width=720, height="auto")
```

Some chart types, such as bar charts, stacked bar charts and arrow plots, size their own height from their data. Check the `sizes_own_height` attribute to decide whether to export with `height="auto"`:

```python
height = "auto" if chart.sizes_own_height else 846
png_data = chart.export_png(width=930, height=height)
```

To make several sizes at once, use `export_variants`. It takes a name for each `(width, height)` pair and returns a dictionary of name to bytes. Charts that size their own height are exported with `height="auto"` automatically. Extra options such as `theme` apply to every export, and `format="svg"` switches the output:

```python
files = chart.export_variants(
    {"square": (1080, 1080), "tall": (1080, 1920)},
    theme="my-other-theme",
)
Path("square.png").write_bytes(files["square"])
```

## Compatibility for maps, tables and newer Datawrapper types

The object-oriented API is the preferred path for chart types that have dedicated
classes, such as `BarChart`, `LineChart`, `ColumnChart` and `ScatterPlot`. The
older `Datawrapper.create_chart()`, `Datawrapper.update_chart()`,
`Datawrapper.add_data()` and `Datawrapper.publish_chart()` methods are deprecated
for those supported chart classes, but they are not scheduled for removal for
maps, tables or other Datawrapper visualization types until equivalent
object-oriented classes exist.

For unsupported types, use one of these compatible migration paths:

```python
import pandas as pd
import datawrapper as dw

# Forward-compatible object-oriented shim. This works for any non-empty
# Datawrapper visualization type, including maps that do not yet have a
# dedicated Python class.
chart = dw.BaseChart(
    chart_type="d3-maps-choropleth",
    title="Population by region",
    data=pd.DataFrame({"region": ["CA", "NY"], "value": [39.0, 19.6]}),
)
chart.create()
chart.publish()
```

You can also keep using the legacy client methods for unsupported types when you
need to pass raw Datawrapper metadata:

```python
client = dw.Datawrapper()
chart = client.create_chart(
    title="Population by region",
    chart_type="d3-maps-choropleth",
)
client.update_chart(
    chart["id"],
    metadata={"visualize": {"basemap": "usa-states"}},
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
- Legacy client methods remain available for unsupported maps, tables and new
  visualization types until a dedicated replacement exists.
- After a dedicated class lands for a type, the corresponding legacy-method use
  for that type should go through at least one minor release with clear warnings
  and migration examples before removal is considered in a future major release.
