
```{include} ../../CONTRIBUTING.md
```

## The chart gallery

Each chart in the [gallery](../gallery/index.md) is one Python file,
`docs/gallery/examples/<folder>/<name>.py`, that recreates the sample of the same
name in `tests/samples/`. The file starts with a short docstring (title,
description, `Original:`, `Shows:` and, if needed, `Differs:`), reads its data from
the sample's CSV file and ends with `chart.create()`. Add a thumbnail 600 pixels
wide and under 120 KB to `docs/gallery/thumbnails/<folder>/<name>.png`, and an entry
in `docs/gallery/published.json`. If you change an example that is already
published, set its `out_of_date` to `true`; a maintainer republishes it later.
`uv run pytest tests/unit/test_gallery.py` says what is missing.
