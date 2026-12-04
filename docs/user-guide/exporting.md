# Exporting charts

Every chart object can export itself as a PNG, an SVG or a PDF. The export methods
return the file as bytes, so you decide where it goes.

```python
from pathlib import Path

import datawrapper as dw

chart = dw.get_chart("abc12")

Path("chart.png").write_bytes(chart.export_png(width=800, height=600))
Path("chart.svg").write_bytes(chart.export_svg(width=800, height=600))
Path("chart.pdf").write_bytes(chart.export_pdf(width=800, height=600))
```

A chart needs an ID before it can be exported, so use a chart you fetched with
`get_chart()` or one you just created with `create()`. It does not have to be
published.

```{note}
Which formats your account can export may depend on your Datawrapper plan. PNG
exports worked on both accounts we tried. On one of them, SVG and PDF exports were
refused with `401 Unauthorized`, and the method raised an error.
```

## Size

`width` and `height` set the size of the export. Leave them out to use the chart's
own size.

```python
png = chart.export_png(width=930, height=600)
```

**Let Datawrapper pick the height.** Some charts, such as bar charts, make
themselves as tall as their data needs. Pass `height="auto"` and Datawrapper
decides. For a bar chart with three bars, `width=600, height="auto"` came back 136
pixels tall, however tall you might have asked for.

```python
png = chart.export_png(width=930, height="auto")
```

Check `chart.sizes_own_height` to find out whether a chart works this way:

```python
height = "auto" if chart.sizes_own_height else 846
png = chart.export_png(width=930, height=height)
```

It is `True` for `BarChart`, `BulletBarChart`, `GroupedBarChart`, `SplitBarChart`, `StackedBarChart`,
`ArrowChart` and `DotPlot`, and `False` for the other chart classes. Datawrapper's range plot
charts also size their own height but do not have a chart class yet, so their
`sizes_own_height` does not say so.

**Sharper images.** `zoom` multiplies the resolution without changing the layout.
It is `2` by default, so a PNG with `width=600` is 1,200 pixels wide. Use `zoom=1`
for the size you asked for, or a higher number for print. `scale` is a size
multiplier that changes the dimensions themselves.

**Other units.** `unit` sets the unit of `width`, `height` and the border: `"px"`
(the default), `"mm"` or `"inch"`. It matters for PDF, where a page exported with
`width=180, height=120, unit="mm"` is 180 by 120 millimeters. A PNG is measured in
pixels either way: the same numbers gave the same pixel size with `"mm"` and with
`"px"`.

## Options

These options work on all three methods unless the table says otherwise.

| Option | What it does |
|---|---|
| `width`, `height` | The size of the export. `height` can be `"auto"`. |
| `unit` | `"px"` (the default), `"mm"` or `"inch"`. Sets the page size of a PDF. |
| `zoom` | Resolution multiplier. Default `2`. |
| `scale` | Size multiplier that changes the dimensions. Default `1`. |
| `plain` | `True` exports only the chart, without the header and footer. |
| `transparent` | `True` leaves the background transparent. |
| `border_width`, `border_color` | A margin around the chart, and its color. |
| `logo`, `logo_id` | `"auto"`, `"on"` or `"off"` (anything else raises `ValueError`), and which logo to use. |
| `theme` | Render the export with another theme. See below. |
| `dark` | `True` exports the dark-mode version. |
| `ligatures` | `True` (the default) joins letter pairs such as "fi". |
| `full_vector` | `True` asks for a fully vector export. |
| `mode` | `"rgb"` or `"cmyk"`. PNG and PDF only. It changes the colors of a PDF. A PNG came back identical either way when we tried it. |
| `access_token` | A token to use instead of `DATAWRAPPER_ACCESS_TOKEN`. |
| `timeout` | Seconds to wait for Datawrapper. Default `30`. |

```python
# A PDF with CMYK colors and a 180 by 120 millimeter page
pdf = chart.export_pdf(width=180, height=120, unit="mm", mode="cmyk")

# An SVG with no background, for laying over video
svg = chart.export_svg(width=720, height="auto", transparent=True)
```

## Rendering with another theme

A theme controls how a chart looks: fonts, colors, the logo and more. Pass `theme`
to render one export with a different theme, without changing the chart:

```python
client = dw.Datawrapper()
print([theme["id"] for theme in client.get_themes()["list"]])

png = chart.export_png(width=930, height="auto", theme="my-newsletter-theme")
```

The value is the theme's `id` (its slug). It works the same for PNG, SVG and PDF.
On test charts, an export with a theme looked different from the default in all
three formats, and the chart's own theme was unchanged afterwards. That means
several people can export the same chart with different themes at the same time,
and nothing is copied or cleaned up.

## Several sizes at once

`export_variants` makes one export for each size you give it and returns a
dictionary of name to bytes. It uses the chart you already have, so it does not
fetch the chart again for each size.

```python
files = chart.export_variants(
    {
        "square": (1080, 1080),
        "portrait": (1080, 1350),
        "story": (1080, 1920),
    },
    theme="my-social-theme",
)

for name, data in files.items():
    Path(f"chart-{name}.png").write_bytes(data)
```

```{warning}
Different heights only make a difference for charts that do not size their own
height, such as line, column, area, scatter and multiple column charts. For a bar,
stacked bar or arrow chart, the example above gives three files of the same size,
because Datawrapper chooses the height each time. To fit one of those into a fixed
shape such as a square, export it with `height="auto"` and add the space around it
yourself, for example with an image library.
```

- Each size is a `(width, height)` pair. Charts that size their own height are
  exported with `height="auto"` automatically and ignore the height you give. A
  three-bar bar chart asked for 600 by 600 and 800 by 400 came back 600 by 136 and
  800 by 136.
- Any other option, such as `theme`, `zoom` or `transparent`, applies to every size.
  Passing `width` or `height` as an option raises a `ValueError`, because the sizes
  already set them.
- `format="svg"` returns SVGs instead of PNGs. PDF is not available here.

## An image of a published chart

Once a chart is published, Datawrapper keeps a picture of it. To point to that
picture, for example in a `<noscript>` tag, ask for its URL. Nothing is exported.

```python
png_url = chart.get_png_url()
html = f'<noscript><img src="{png_url}" alt="Chart" /></noscript>'
```

## If something goes wrong

- `ValueError: No chart_id set` means the chart has not been created or fetched
  yet.
- A `401` from Datawrapper on an SVG or PDF export may mean your account does not
  include that format. See the note at the top of this page.
- Very large charts can take longer than the default `timeout` of 30 seconds. Pass
  a larger one.
