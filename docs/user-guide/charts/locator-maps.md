# LocatorMap

A locator map shows places anywhere in the world, with your own markers on top of it.

## A simple example

The block below makes a gray map of the middle of Manhattan with a scale bar. `view` says where the map looks and how close, and `style` picks the look.

```python
import datawrapper as dw

chart = dw.LocatorMap(
    title="Around Central Park",
    source_name="OpenStreetMap",
    view=dw.MapView(longitude=-73.968, latitude=40.778, zoom=12),
    style="dw-white",
    scale=True,
)
chart.create()
```

## The data

A locator map has no table. Its data is a list of markers, which the `markers` field
holds. Passing `data=` is an error.

Datawrapper saves every place as longitude first, then latitude, the reverse of how
people usually say it. The library names the two, so they are harder to swap.

Everything in the markers is public once the map is published: every coordinate, every
imported field and every hidden marker.

A map you load keeps its markers as they are, and saving it uploads them only when you
changed them:

```python
chart = dw.get_chart("abc12")
chart.title = "A new title"
chart.update()  # the markers are left alone
```

## Key settings

- `view` is a `MapView`: `longitude`, `latitude`, `zoom`, `pitch` (tilt), `bearing`
  (turn) and `height` (as a percentage of the width). A larger `zoom` is closer.
  Changing the middle or the zoom of a loaded map drops its `fit` setting, which
  would otherwise win over them. A new map with markers and no view gets one that
  shows them all. A map with neither shows the whole world.
- `style` is `"dw-light"`, `"dw-earth"`, `"dw-white"` (gray) or `"dw-white-invert"`
  (dark).
- `projection` is `"mercator"` (flat) or `"globe"`.
- `layers` is a `MapLayers` that turns `roads`, `water`, `green`, `urban`, `building`,
  `building3d`, `glaciers`, `mountains`, `boundary_country` and `boundary_state` on
  or off. Only the layers you set are saved.
- `map_labels`, `scale`, `scale_unit` and `compass` add place names, a scale bar and a
  north arrow.

The other fields, such as `search_place`, `import_markers` and `upload_max_size`, hold
settings Datawrapper's editor saves. They are there so that nothing is lost.

## Reference

See [LocatorMap](../api/chart-classes.rst) in the API reference.
