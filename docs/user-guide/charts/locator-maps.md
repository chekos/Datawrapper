# LocatorMap

A locator map shows places anywhere in the world, with your own markers on top of it.

## A simple example

This map marks three landmarks in Des Moines. Each `PointMarker` is one place, `view` says where the map looks and how close, `style` picks the look and `scale` adds a scale bar.

```python
import datawrapper as dw

chart = dw.LocatorMap(
    title="Three landmarks in Des Moines",
    source_name="OpenStreetMap",
    view=dw.MapView(longitude=-93.605, latitude=41.597, zoom=11.5),
    style="dw-white",
    scale=True,
    markers=[
        dw.PointMarker(title="State Capitol", longitude=-93.6032, latitude=41.5910),
        dw.PointMarker(title="Drake University", longitude=-93.6553, latitude=41.6031),
        dw.PointMarker(title="State Fair", longitude=-93.5464, latitude=41.5954),
    ],
)
chart.create()
```

The map this code makes:

<iframe title="Three landmarks in Des Moines" aria-label="Locator map" id="datawrapper-chart-UMuXy" src="https://datawrapper.dwcdn.net/UMuXy/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">(function(){function e(){window.addEventListener(`message`,function(e){if(e.data[`datawrapper-height`]!==void 0){var t=document.querySelectorAll(`iframe`);for(var n in e.data[`datawrapper-height`])for(var r=0,i;i=t[r];r++)if(i.contentWindow===e.source){var a=e.data[`datawrapper-height`][n]+`px`;i.style.height=a}}})}e()})();</script>

## More examples

The gallery has more locator maps, each with its code.

```{gallery-strip} LocatorMap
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
- `icon_background` is a `MarkerIconBackground`, a colored `"circle"` or `"box-rounded"` drawn
  behind the icon, such as `dw.MarkerIconBackground(enabled=True, style="circle", color="#cbabc8")`.
- `icon_stroke` is a `MarkerIconStroke`, an outline around the icon with a `color`, an `opacity`
  and a `weight` of `"style0"`, `"style1"` and so on.
- On the icon itself, `use_default_colors` draws the icon in its own colors (listed in
  `default_colors`) instead of the point's `color`, and `text` is a `MarkerIconText` for text
  drawn on top of the icon.
- The gallery example "Visiting Helsinki with kids" uses icons on colored circles.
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

## Areas and lines

`AreaMarker` fills or outlines a shape and `LineMarker` draws a route. Give the
places as `coordinates`, each one longitude then latitude, or give GeoJSON.

```python
import datawrapper as dw

park = dw.AreaMarker(
    title="Central Park",
    coordinates=[
        (-73.981, 40.768),
        (-73.958, 40.800),
        (-73.949, 40.797),
        (-73.973, 40.764),
        (-73.981, 40.768),
    ],
    fill="#15607a",
    fill_opacity=0.2,
    stroke="#15607a",
    stroke_width=2,
)

route = dw.LineMarker.from_geojson(
    {"type": "LineString", "coordinates": [[-73.99, 40.76], [-73.95, 40.775]]},
    color="#c71e1d",
    width=3,
    dasharray="1,2",
)
```

- An area's ring ends where it starts. A list of rings makes holes: the first ring
  is the outside.
- `from_geojson` takes a geometry, a `Feature` or a `FeatureCollection`. The shape
  is kept in `feature`.
- An area has `fill`, `fill_opacity`, `stroke`, `stroke_width`, `stroke_opacity`,
  `stroke_dasharray`, `pattern` (with `pattern_line_width` and `pattern_line_gap`),
  and `show_fill` and `show_stroke`.
- A line has `color`, `width`, `opacity` and `dasharray`.
- Dashes are `"none"`, `"0.2,1"`, `"1,1"`, `"1,2"` or `"1,2.2"`. Datawrapper stops
  drawing shapes at any other value, so the library refuses it.

A large shape makes a large marker file. Datawrapper's editor stops at about 2 MB,
so simplify detailed boundaries first.

## Arrows

An `ArrowMarker` points from `tail` to `tip`, each longitude then latitude.

```python
import datawrapper as dw

arrow = dw.ArrowMarker(
    tail=(-73.99, 40.79),
    tip=(-73.95, 40.765),
    color="#c71e1d",
    arrow_type="line",
    head="triangle",
    line_weight="style2",
    curve=dw.ArrowCurve(angle=-90, offset=0.3),
)
```

- `arrow_type` is `"line"` or `"flow"`. A line arrow takes `line_weight`
  (`"style0"` to `"style3"`) and `head` (`"lines"` or `"triangle"`). A flow arrow
  takes `flow_weight` and `taper`, an `ArrowTaper`.
- `gradient`, `bidirectional`, `opacity` and `curve` work on both.

## The map key

A `LocatorKey` explains the symbols. Each `LocatorKeyItem` has a `type`
(`"point"`, `"line"`, `"area"`, `"arrow"` or `"none"`), a `text` and a `color`.

```python
import datawrapper as dw

key = dw.LocatorKey(
    enabled=True,
    title="Legend",
    items=[
        dw.LocatorKeyItem(type="line", text="Route", color="#c71e1d"),
        dw.LocatorKeyItem(type="area", text="Park", color="#15607a", fill_opacity=0.2),
        dw.LocatorKeyItem(type="point", text="Stop", color="#333333"),
    ],
)
chart = dw.LocatorMap(title="The march", key=key)
```

A point entry with no `icon` gets a circle, and an arrow entry with no `icon_name` a
thin arrow. `custom_icons` lists `CustomIcon`
shapes of your own for the editor to offer.

## The inset map

A `LocatorInset` puts a small map in a corner to show where the main one is.

```python
import datawrapper as dw

chart = dw.LocatorMap(
    title="Where the march went",
    inset=dw.LocatorInset(enabled=True, kind="globe", position="top-right", size=150),
)
```

To outline a region instead, give its shape as `outline`: GeoJSON or TopoJSON
polygons in longitude and latitude, as a dictionary or the path of a file.

```python
import datawrapper as dw

region = {
    "type": "Polygon",
    "coordinates": [[[-80, 37], [-72, 37], [-72, 45], [-80, 45], [-80, 37]]],
}

chart = dw.LocatorMap(
    title="Where the march went",
    inset=dw.LocatorInset(outline=region, position="top-right", size=150),
)
```

This sets `kind="boundary"`, turns the inset on and works out `bounds`, the
rectangle around the shape. `create()` uploads the file, and `update()` only when you
give a new one. The outline shows once the map is published. Each polygon keeps its
own border, so to outline a region made of several, such as a country's states, pass
a file in which they are already merged into one. Without `outline`, a
`"boundary"` inset draws only for a region chosen in Datawrapper's editor, so the
library warns you if a new one has no shape. A map you
load keeps the `kind` and `bounds` it has, and its outline file is left alone.
`kind="custom"` is for a shape imported in the editor, which the library cannot upload.

## Key settings

- `view` is a `MapView`: `longitude`, `latitude`, `zoom`, `pitch` (tilt), `bearing`
  (turn) and `height` (as a percentage of the width). A larger `zoom` is closer.
  Changing the middle or the zoom of a loaded map drops its `fit` setting, which
  would otherwise win over them. A new map with markers and no view gets one that
  shows them all. A map with neither shows the whole world.
- `style` is `"dw-light"`, `"dw-earth"`, `"dw-white"` (gray), `"dw-white-invert"`
  (dark), or the name of a style in your own theme.
- `projection` is `"mercator"` (flat) or `"globe"`.
- `layers` is a `MapLayers` that turns `roads`, `water`, `green`, `urban`, `building`,
  `building3d`, `glaciers`, `mountains`, `boundary_country` and `boundary_state` on
  or off. Only the layers you set are saved.
- `map_labels`, `scale`, `scale_unit` and `compass` add place names, a scale bar and a
  north arrow.

The other fields, such as `search_place`, `import_markers` and `upload_max_size`, hold
settings Datawrapper's editor saves. They are there so that nothing is lost.

## Reference

Every setting, with the kind of value it takes under its name. The [enums page](../api/enums.rst) lists the choices for names such as `NumberFormat`.

```{eval-rst}
.. parameter-table:: datawrapper.charts.LocatorMap
```
