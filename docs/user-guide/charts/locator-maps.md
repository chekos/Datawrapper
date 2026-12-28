# LocatorMap

A locator map shows places anywhere in the world, with your own markers on top of it.

## A simple example

The block below makes a gray map of Manhattan with two places marked and a scale bar. Each `PointMarker` is one place, `view` says where the map looks and how close, and `style` picks the look.

```python
import datawrapper as dw

chart = dw.LocatorMap(
    title="Around Central Park",
    source_name="OpenStreetMap",
    view=dw.MapView(longitude=-73.968, latitude=40.778, zoom=12),
    style="dw-white",
    scale=True,
    markers=[
        dw.PointMarker(title="Zoo", longitude=-73.972, latitude=40.768, icon="circle"),
        dw.PointMarker(title="Museum", longitude=-73.974, latitude=40.781, icon="pin"),
    ],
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

## Points

A `PointMarker` is a place with an icon, a label, or both. `longitude` and
`latitude` are required and `title` is the label.

```python
import datawrapper as dw

marker = dw.PointMarker(
    title="Start",
    longitude=-73.981,
    latitude=40.768,
    icon="square",
    color="#c71e1d",
    scale=1.2,
    anchor="middle-left",
    label_style="box",
    text=dw.MarkerText(bold=True, font_size=14),
    tooltip=dw.MarkerTooltip(enabled=True, text="<b>Where it began</b>"),
)
```

- `icon` is `"circle"`, `"square"`, `"triangle-up"`, `"triangle-down"`,
  `"diamond"`, `"pin"`, or a `MarkerIcon` with a `path` of your own.
  Datawrapper draws the path, not the name, so any other name needs a path.
  `dw.MarkerIcon(enabled=False)` draws only the label, which is how to put free
  text on a map.
- `marker_symbol` draws a letter or number inside the icon.
- `connector_line` is a `MarkerConnectorLine`, a line to a label placed away from its
  point with `offset_x` and `offset_y`.
- A `MarkerGroup` with an `id` groups markers that have it as their `group_id`.

Names and tooltips are drawn as HTML. Do not build them from text you do not trust
without escaping it.

To make one point per row of a table, name its columns:

```python
import datawrapper as dw
import pandas as pd

table = pd.DataFrame(
    {"lon": [-73.981, -73.958], "lat": [40.768, 40.800], "name": ["A", "B"]}
)
chart = dw.LocatorMap(title="Stops")
chart.markers += dw.PointMarker.from_dataframe(
    table, longitude="lon", latitude="lat", title="name", icon="circle"
)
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
