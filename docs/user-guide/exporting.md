# Exporting charts

Every chart object can export itself as a PNG, SVG or PDF. The methods return the
file as bytes, so you decide where it goes. The chart needs an ID, so use one you
fetched with `get_chart()` or just made with `create()`. It does not have to be
published.

```python
from pathlib import Path

import datawrapper as dw

chart = dw.get_chart("abc12")

Path("chart.png").write_bytes(chart.export_png(width=800, height=600))
Path("chart.svg").write_bytes(chart.export_svg(width=800, height=600))
Path("chart.pdf").write_bytes(chart.export_pdf(width=800, height=600))
```

```{note}
The formats your account can export may depend on your Datawrapper plan. If SVG or PDF
exports fail with `401 Unauthorized`, your plan may not include them.
```

## Size

`width` and `height` set the size. Leave them out to use the chart's own size.

Some charts, such as bar charts, make themselves as tall as their data needs. For
those, pass `height="auto"` and Datawrapper decides. `chart.sizes_own_height` tells you
whether a chart works this way. It is `True` for `BarChart`, `BulletBarChart`, `ElectionDonutChart`, `GroupedBarChart`, `RangePlot`, `SplitBarChart`, `StackedBarChart`, `ArrowChart`, `DotPlot` and `TableChart`.

```python
height = "auto" if chart.sizes_own_height else 846
png = chart.export_png(width=930, height=height)
```

`zoom` multiplies the resolution without changing the layout. It is `2` by default,
so a PNG with `width=600` is 1,200 pixels wide. `unit` sets the unit of the size:
`"px"` (the default), `"mm"` or `"inch"`. It matters for PDF pages.

## Options

These work on all three methods unless noted.

| Option | What it does |
|---|---|
| `width`, `height` | The size of the export. `height` can be `"auto"`. |
| `unit` | `"px"` (the default), `"mm"` or `"inch"`. |
| `zoom` | Resolution multiplier. Default `2`. |
| `scale` | Size multiplier that changes the dimensions. Default `1`. |
| `plain` | `True` exports only the chart, without the header and footer. |
| `transparent` | `True` leaves the background transparent. |
| `border_width`, `border_color` | A margin around the chart, and its color. |
| `logo`, `logo_id` | `"auto"`, `"on"` or `"off"`, and which logo to use. |
| `theme` | Render with another theme, by its `id`. |
| `dark` | `True` exports the dark-mode version. |
| `ligatures` | `True` (the default) joins letter pairs such as "fi". |
| `full_vector` | `True` asks for a fully vector export. |
| `mode` | `"rgb"` or `"cmyk"`. PNG and PDF only, and it only changes the colors of a PDF. |
| `access_token` | A token to use instead of `DATAWRAPPER_ACCESS_TOKEN`. |
| `timeout` | Seconds to wait for Datawrapper. Default `30`. Raise it for very large charts. |

```python
# A PDF with CMYK colors and a 180 by 120 millimeter page
pdf = chart.export_pdf(width=180, height=120, unit="mm", mode="cmyk")

# An SVG with no background, rendered with another theme
client = dw.Datawrapper()
print([theme["id"] for theme in client.get_themes()["list"]])
svg = chart.export_svg(width=720, height="auto", transparent=True, theme="my-theme")
```

## Several sizes at once

`export_variants` makes one export for each `(width, height)` pair and returns a
dictionary of name to bytes. Other options, such as `theme` or `zoom`, apply to every
size. Pass `format="svg"` for SVGs; PDF is not available here.

```python
files = chart.export_variants(
    {"square": (1080, 1080), "portrait": (1080, 1350), "story": (1080, 1920)},
    theme="my-social-theme",
)

for name, data in files.items():
    Path(f"chart-{name}.png").write_bytes(data)
```

Charts that size their own height ignore the height you give, so every file comes out
the same height. To fit one into a fixed shape such as a square, export it with
`height="auto"` and add the space around it with an image library.

## The image of a published chart

Once a chart is published, Datawrapper keeps a picture of it. To point to that picture,
for example in a `<noscript>` tag, ask for its URL. Nothing is exported.

```python
png_url = chart.get_png_url()
html = f'<noscript><img src="{png_url}" alt="Chart" /></noscript>'
```
