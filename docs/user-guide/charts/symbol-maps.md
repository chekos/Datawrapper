# SymbolMap

A symbol map puts a symbol, such as a circle, at each place in a table of latitudes and longitudes.

## A simple example

The block below puts a dot on three New England towns. `basemap` picks the map, and the two column settings say where each place's coordinates are. `map_view="crop"` cuts the map down to the area around the places. A crop can cut off symbols near its edge, so look at the result; `crop_padding=15` keeps them all in view here.

```python
import pandas as pd
import datawrapper as dw

chart = dw.SymbolMap(
    title="Three towns in northern New England",
    source_name="Made-up data for this example",
    data=pd.DataFrame(
        {
            "Town": ["Portland", "Concord", "Burlington"],
            "lat": [43.66, 43.21, 44.48],
            "lon": [-70.26, -71.54, -73.21],
        }
    ),
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    map_view="crop",
    crop_padding=15,
)
chart.create()
```

<iframe title="Three towns in northern New England" aria-label="Symbol map" id="datawrapper-chart-YKZEu" src="https://datawrapper.dwcdn.net/YKZEu/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">(function(){function e(){window.addEventListener(`message`,function(e){if(e.data[`datawrapper-height`]!==void 0){var t=document.querySelectorAll(`iframe`);for(var n in e.data[`datawrapper-height`])for(var r=0,i;i=t[r];r++)if(i.contentWindow===e.source){var a=e.data[`datawrapper-height`][n]+`px`;i.style.height=a}}})}e()})();</script>

## A detailed example

Stepped colors for the change and sizes for the population, with both legends,
an outline, a tooltip and a map cropped to the cities, with room around them:

```python
import pandas as pd

from datawrapper import (
    MapColorLegend,
    MapColorScale,
    MapSizeLegend,
    MapSymbolStroke,
    SymbolMap,
)

cities = pd.DataFrame(
    {
        "city": ["Boston", "Hartford", "Providence", "Portland", "Burlington"],
        "lat": [42.36, 41.76, 41.82, 43.66, 44.48],
        "lon": [-71.06, -72.68, -71.41, -70.26, -73.21],
        "population": [654, 121, 190, 68, 45],
        "change": [1.2, -0.4, 0.8, 2.5, 3.1],
    }
)

chart = SymbolMap(
    title="Cities of New England",
    data=cities,
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    size_column="population",
    color_column="change",
    max_size=40,
    symbol_opacity=0.9,
    symbol_stroke=MapSymbolStroke(color="#ffffff", opacity=1),
    color_scale=MapColorScale(colors=["#f0f9e8", "#254b8c"], custom_stops=[0, 1, 2]),
    color_legend=MapColorLegend(title="Change, in percent", position="above"),
    size_legend=MapSizeLegend(title="People, in thousands", position="above"),
    tooltip_title="{{ city }}",
    tooltip_body="{{ population }} thousand people",
    map_view="crop",
    crop_padding=15,
)
print(chart.check_points().unreadable_coordinates)
```

<iframe title="Cities of New England" aria-label="Symbol map" id="datawrapper-chart-mXJUR" src="https://datawrapper.dwcdn.net/mXJUR/2/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none;" height="400" data-external="1"></iframe><script type="text/javascript">(function(){function e(){window.addEventListener(`message`,function(e){if(e.data[`datawrapper-height`]!==void 0){var t=document.querySelectorAll(`iframe`);for(var n in e.data[`datawrapper-height`])for(var r=0,i;i=t[r];r++)if(i.contentWindow===e.source){var a=e.data[`datawrapper-height`][n]+`px`;i.style.height=a}}})}e()})();</script>

## The data

One row is one place. It needs a latitude and a longitude, as numbers in two columns. Any other columns can size or color the symbols, or fill in tooltips.

```{warning}
A row that cannot be placed is not drawn, and nothing says so. That happens to a row with a blank latitude or longitude, a place outside the base map, or latitude and longitude swapped round. It also happens to a row whose size is 0, blank or negative.

Publishing a map publishes its points and its data table, so check that the places are safe to share. Borders and place names can be disputed, so look at the base map you pick.
```

## Drawing your own map

Give `custom_basemap` GeoJSON or TopoJSON polygons, as a dictionary or the path of a file, and the symbols are placed on your shapes.

```python
import datawrapper as dw

park = {
    "type": "Feature",
    "properties": {"name": "Park"},
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[-74, 40], [-73, 40], [-73, 41], [-74, 41], [-74, 40]]],
    },
}

chart = dw.SymbolMap(
    title="Sightings in the park",
    custom_basemap=park,
    latitude_column="lat",
    longitude_column="lon",
    data=[{"lat": 40.5, "lon": -73.5}],
)
```

The shapes need at least one property, such as a name. `create()` uploads the file once, and `update()` only when you give a new one. See [ChoroplethMap](choropleth-maps.md#drawing-your-own-map) for what the file may hold.

## Key settings

| Setting | What it does |
| --- | --- |
| `basemap` | Datawrapper's name for the map to draw on, such as `"us-states"` or `"world-2019"`. |
| `latitude_column`, `longitude_column` | The columns with each place's coordinates. When not set, Datawrapper looks for columns named like `lat` and `lon`. |
| `size_column` | The column that sizes the symbols. |
| `color_column` | The column that colors the symbols. |
| `address_column` | A column of addresses, only used in the text read out by screen readers. It does not place anything. |
| `legacy_colors_column` | A column choice some older maps hold. Nothing reads it. |
| `tooltip_enabled`, `tooltip_title`, `tooltip_body` | The box of details that shows over a symbol, such as `"{{ Town }}"`. |
| `map_view`, `zoomable` | Whether to cut the map to the places, and whether readers can zoom. |

A setting left as `None` is not saved, so Datawrapper uses its own default. A new map made with this class may therefore look plainer than one made in Datawrapper's editor, which switches some things on for you. Settings the class has no field for are kept as they are when a map is loaded and saved.

## Shapes, colors and sizes

`symbol_shape` is `circle`, `square`, `hexagon`, `diamond`, `triangle_up`,
`triangle_down`, `marker`, `spike` or `arrow`. `symbol_color` is a color such as
`#c71e1d`, or a number from the theme's palette, and `symbol_opacity` runs from 0
to 1. `blend_multiply=True` darkens the places where symbols overlap.

```python
from datawrapper import MapSymbolStroke, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    size_column="population",
    symbol_shape="circle",
    symbol_color="#c71e1d",
    symbol_opacity=0.8,
    max_size=40,
    symbol_stroke=MapSymbolStroke(color="#ffffff", opacity=1),
)
```

Two settings size the symbols, and they work in opposite cases:

- With a `size_column`, `max_size` is the size of the symbol of the largest
  number, and `fixed_size` does nothing. A row whose size is 0, blank or negative
  is not drawn (arrows keep negative numbers).
- Without one, every symbol is `fixed_size`, and `max_size` does nothing.

`responsive_symbol_size=True` shrinks `max_size`, by at most half, on screens
narrower than 450 pixels. A `color_column` overrides `symbol_color`.

A new map saves no settings of its own until you set them, so it has no outline
and no size legend. Datawrapper finds latitude and longitude columns by their
names when none are chosen. A map with no saved outline has none. `MapSymbolStroke` shows one; its `mode` is
`same` (a shade of the symbol's color) or `fixed`, which giving a `color` chooses.
`enabled=False` turns the outline off.

## Coloring symbols by data

With a `color_column`, `color_scale` says how its values become colors and
`color_legend` sets up the key that explains them. They work as on
[choropleth maps](choropleth-maps.md): smooth or stepped colors for numbers, and
`category_colors`, `category_order`, `category_labels` and `exclude_from_key`
for text. Arrows use neither setting: they take only `symbol_color` and
`symbol_color_negative`.

```python
from datawrapper import MapColorLegend, MapColorScale, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    color_column="change",
    color_scale=MapColorScale(colors=["#f0f9e8", "#254b8c"]),
    color_legend=MapColorLegend(title="Change", format="0%"),
)
```

## The size legend

A map has no size legend until you give one. `MapSizeLegend` says where it sits
(`position`), whether its symbols are side by side or inside one another
(`layout="nested"`, for circles, squares and spikes), which numbers it shows
(`values`) and what it is called (`title`).

```python
from datawrapper import MapSizeLegend, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    size_column="population",
    size_legend=MapSizeLegend(
        title="People",
        position="inside-right-bottom",
        values=[500000, 2000000, 8000000],
        format="0a",
    ),
)
```

## Arrows

`symbol_shape="arrow"` draws one arrow for each row. The `size_column` gives its
length and direction: up for numbers above zero, in `symbol_color`, and down for
numbers below zero, in `symbol_color_negative`. A new arrow map needs a
`size_column`, because Datawrapper otherwise picks a column of numbers by itself.

```python
from datawrapper import MapArrowStyle, MapSizeLegend, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    size_column="swing",
    symbol_shape="arrow",
    symbol_color="#1d81a2",
    symbol_color_negative="#c71e1d",
    arrows=MapArrowStyle(angle_type="opposite", opposed_angle=25),
    size_legend=MapSizeLegend(positive_title="Gained", negative_title="Lost"),
)
```

Arrows ignore the color column, the color scale and legend, and clustering.

The newest Datawrapper maps draw an arrow size legend and no arrows unless the
legend holds both headings, so the library saves both, as empty text where you
give none.

## Clustering

Where many symbols sit close together, `MapClustering` gathers them into one.
`MapClusterTooltip` sets the text that shows over a cluster. Spikes and arrows
are not clustered, and clustering stops once a reader zooms all the way in.

```python
from datawrapper import MapClustering, MapClusterTooltip, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    zoomable=True,
    clustering=MapClustering(kind="noverlap", show_count=True),
    cluster_tooltip=MapClusterTooltip(body="{{ LENGTH(symbols) }} stations here"),
)
```

## Place names, inset map and search box

`place_labels` puts names such as cities on the map, and `inset_map` a small map
in a corner that shows where the map is. Both work as on
[choropleth maps](choropleth-maps.md); a flat inset needs a cropped or zoomable
map. `MapSearch` adds a box in which a reader looks for a place by a column of
text.

```python
from datawrapper import MapInset, MapPlaceLabel, MapSearch, SymbolMap

chart = SymbolMap(
    basemap="us-states",
    latitude_column="lat",
    longitude_column="lon",
    place_labels=[MapPlaceLabel(text="Chicago", longitude=-87.63, latitude=41.88)],
    inset_map=MapInset(kind="globe", position="top-right"),
    search=MapSearch(column="city", placeholder="Find a city"),
)
```

## Checking the points

Datawrapper leaves a row it cannot place off the map, without any message.
`check_points()` lists those rows, counted from 1: blank or unreadable
coordinates, a latitude or longitude that is not possible (often the two are
swapped), and a size that is blank, not a number, 0 or below zero (arrow maps
draw numbers below zero).

```python
from datawrapper import SymbolMap

chart = SymbolMap(
    data=[{"lat": 59.9, "lon": 10.7}, {"lat": None, "lon": 5.3}],
    basemap="norway",
    latitude_column="lat",
    longitude_column="lon",
)
print(chart.check_points().unreadable_coordinates)
```

What Datawrapper does with sizes depends on how it reads the whole column, and
this was seen in test drawings:

- In a column of numbers or percentages, a cell such as `n/a`, `$50` or `5 km`
  is not drawn, and neither is `0%`.
- A column written wholly with currency signs or units (`$100`, `100 km`) is read
  as text. Every row is then drawn at `fixed_size`, and `cannot_check_sizes` says
  so.
- How many odd cells turn a number column into a text column is not known. For
  a column that mixes many of both, treat `hidden_sizes` as a warning.

A comma in a coordinate is read as a decimal comma, so `59,9` is 59.9. A size
written `1,200` was drawn as 1.2, so write sizes without thousands separators.

`check_points(check_bounds=True)` also asks Datawrapper for the rectangle around
the base map and lists the rows outside it. That is a hint only: a map's
projection can leave out more places, and an uploaded base map's edges cannot be checked.

## Maps made by older versions of Datawrapper

A map saved long ago can still use settings Datawrapper has since renamed. It
converts them each time it draws the map, and while an old setting is saved it
wins over the current one. `get_chart` converts them the same way, so the map
looks as it did and your changes take effect. The next `update()` saves the
current settings and removes the old ones:

- `max-radius` and `fixed-radius` become `max-size` and `fixed-size`, twice as
  large (one and a half times for the `marker` shape).
- The old `cluster-...` settings become `clustering` and `clusterTooltip`.
- The old color key settings and tooltip format are converted as for
  [choropleth maps](choropleth-maps.md).

## Reference

See the [API reference](../api/chart-classes.rst) for every field.
