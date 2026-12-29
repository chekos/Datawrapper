# ChoroplethMap

A choropleth map colors the regions of a map, such as countries or states, by the values in your data.

## A simple example

The block below colors three New England states by a made-up score. `basemap` picks the map, and `basemap_key="NAME"` says the `State` column holds state names. `map_view="crop"` cuts the map down to the states in the data.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ChoroplethMap(
    title="Library visits per resident in northern New England",
    source_name="Made-up data for this example",
    data=pd.DataFrame(
        {
            "State": ["Maine", "New Hampshire", "Vermont"],
            "Visits": [4.8, 3.6, 5.3],
        }
    ),
    basemap="us-states",
    basemap_key="NAME",
    key_column="State",
    value_column="Visits",
    map_view="crop",
)
chart.create()
```

The map this code makes:

<iframe title="Library visits per resident in northern New England" aria-label="Map" id="datawrapper-chart-7xQnE" src="https://datawrapper.dwcdn.net/7xQnE/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="480" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This map shows where made-up library visits rose or fell in eleven western states. A text value column gives one color to each category, stripes mark the estimated figures, place labels name a few cities and a small map in the corner shows where the states are.

```python
libraries = pd.DataFrame(
    [
        ("Arizona", "Up", 4.2, "Counted"),
        ("California", "Down", 3.9, "Counted"),
        ("Colorado", "Up", 6.1, "Counted"),
        ("Idaho", "Up", 5.4, "Estimated"),
        ("Montana", "No change", 4.7, "Counted"),
        ("Nevada", "Down", 3.1, "Estimated"),
        ("New Mexico", "No change", 3.8, "Counted"),
        ("Oregon", "Down", 5.1, "Counted"),
        ("Utah", "Up", 5.8, "Counted"),
        ("Washington", "No change", 5.6, "Counted"),
        ("Wyoming", "Down", 4.5, "Estimated"),
    ],
    columns=["State", "Change", "Visits", "Figure"],
)

west = dw.ChoroplethMap(
    title="Where library visits rose in the West",
    intro="Change in visits per resident since last year",
    source_name="Made-up data for this example",
    data=libraries,
    basemap="us-states",
    basemap_key="NAME",
    key_column="State",
    value_column="Change",
    map_view="crop",
    hide_empty_regions=True,
    color_scale=dw.MapColorScale(
        category_colors={"Up": "#15607a", "No change": "#a8c5d1", "Down": "#e07a5f"},
        category_order=["Up", "No change", "Down"],
        category_labels={"Up": "More visits", "Down": "Fewer visits"},
    ),
    color_legend=dw.MapColorLegend(title="Since last year", position="above"),
    pattern_column="Figure",
    patterns=dw.MapPatterns(
        styles={
            "Estimated": dw.MapPattern(gap=4, label="Estimated figure"),
            "Counted": None,
        },
    ),
    pattern_legend=dw.MapPatternLegend(position="below"),
    place_labels=[
        dw.MapPlaceLabel(
            text="Denver", longitude=-104.99, latitude=39.74, kind="capital"
        ),
        dw.MapPlaceLabel(
            text="Phoenix", longitude=-112.07, latitude=33.45, kind="capital"
        ),
        dw.MapPlaceLabel(text="Los Angeles", longitude=-118.24, latitude=34.05),
        dw.MapPlaceLabel(text="Seattle", longitude=-122.33, latitude=47.61),
    ],
    inset_map=dw.MapInset(position="bottom-left", size=110),
    tooltip_title="{{ state }}",
    tooltip_body="{{ visits }} visits per resident",
)
west.create()
```

The map this code makes:

<iframe title="Where library visits rose in the West" aria-label="Map" id="datawrapper-chart-npXa3" src="https://datawrapper.dwcdn.net/npXa3/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="620" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## The data

A map needs one row for each region, with at least two columns:

- a **key**, which says which region the row is about. It might be a name, a postal code or a number code. Name this column with `key_column`.
- a **value**, which colors the region. Numbers give a scale of colors and text gives one color for each kind of text. Name this column with `value_column`. Numbers must be plain: a value with a symbol in it, such as `$17`, is not drawn as a number.

If the keys do not match the base map, Datawrapper draws a gray map and gives no error. [Check the regions](#checking-the-regions) before you create a map, and look at the picture afterwards.

On a new map the key column is sent as text, so codes with leading zeros, such as `01001`, are kept. Read such a column from your file as text too (for example `pd.read_csv(path, dtype={"fips": str})`), because a number cannot keep the zeros. To give the key column another format, list it in `transformations`.

When you load a map with `get_chart()`, its data is saved back as written. A column holding text such as `20.50` is read as text, so convert it (for example with `pd.to_numeric`) before doing arithmetic.

## Finding a base map and its keys

To find a base map's name, choose the map in Datawrapper's editor, or see the list its service gives at `https://api.datawrapper.de/v3/basemaps`. That list is large, about 3 MB. Then `https://api.datawrapper.de/v3/basemaps/us-states` shows the kinds of key one map has, under `meta.keys`, and `https://api.datawrapper.de/v3/basemaps/us-states/NAME` lists the keys of one kind.

Choose the base map with care and look at it before you publish. Borders and place names can be disputed, and this library passes Datawrapper's maps on as they are. Check that a map's borders, names and date suit your story rather than treating them as neutral.

## Drawing your own map

Give `custom_basemap` GeoJSON or TopoJSON, as a dictionary or the path of a file such as `"districts.geojson"`, and the map draws your shapes. Name the property that matches your key column with `basemap_key`.

```python
import datawrapper as dw

districts = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {"district": name},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[west, 40], [west + 1, 40], [west + 1, 41], [west, 41], [west, 40]]
                ],
            },
        }
        for name, west in [("North", -74), ("South", -73)]
    ],
}

chart = dw.ChoroplethMap(
    title="Turnout by district",
    custom_basemap=districts,
    basemap_key="district",
    key_column="district",
    value_column="turnout",
    data=[{"district": "North", "turnout": 61}, {"district": "South", "turnout": 48}],
)
chart.check_regions().unmatched_rows  # []
```

`create()` uploads the file once the map exists, and `update()` uploads it again only if you give a new one. If an upload fails, you get an error and the next `update()` tries again. A map you load from Datawrapper does not download its file, and saving it leaves the file alone.

The shapes must be polygons in longitude and latitude (WGS84). Shapefiles cannot be read, so convert one to GeoJSON first. They can run either way round: the library turns them the way Datawrapper needs. It sets `basemap` to `"custom_upload"` and `basemap_projection` to `"geoMercator"`, which you can change. `basemap_key` can be left out when your shapes have only one property. For TopoJSON with several layers, pick one with `dw.CustomBasemap("file.json", layer="districts")`. A file over 2 MB gets a warning, because Datawrapper's editor takes no more.

## Checking the regions

`check_regions()` compares your data with the base map and says what did not match:

<!-- skip-example: check_regions() needs the network -->
```python
chart = dw.ChoroplethMap(
    data=pd.DataFrame(
        {"State": ["ohio ", "Texas", "Texas", "Narnia"], "Visits": [1, 2, 3, 4]}
    ),
    basemap="us-states",
    basemap_key="NAME",
    key_column="State",
    value_column="Visits",
)
report = chart.check_regions()
report.unmatched_rows  # ['Narnia']
report.repeated_keys  # ['Texas']
report.empty_regions  # ['Alabama', 'Georgia', 'Iowa', ...]
```

With a `custom_basemap`, it compares your rows with your file and nothing uses the network. Otherwise it reads your map's own base map from Datawrapper, so it needs the network. It only does so when you call it. Creating, saving and loading a map never do. You do not need an access token for Datawrapper's own base maps.

A mismatch is not an error. Many maps have extra rows on purpose, such as a total beside the countries.

| `RegionReport` field | What it holds |
| --- | --- |
| `unmatched_rows` | Keys in your data that are not on the map. |
| `empty_regions` | Regions with no row, or whose value is blank, `null` or `-`. |
| `repeated_keys` | Keys used by more than one row. Datawrapper draws the last one. |
| `unknown_key`, `available_keys` | Your `basemap_key`, if the map has no such key, and the keys it does have. Datawrapper uses the first of them, and so does the check. |
| `basemap_key` | The kind of key that was compared. |
| `cannot_check` | Why the keys could not be compared, or `None` when they were. |

Keys are compared as Datawrapper compares them. For most keys, capitals, spaces at either end, repeated spaces and the kind of dash make no difference. Some maps compare number codes as numbers, so `01001` matches `1001`.

Look at `cannot_check` before you trust an empty list. Datawrapper lists no keys for some maps, such as `us-counties-2018`, or for a map loaded from Datawrapper that draws an uploaded base map, whose file is not downloaded. Nothing is compared either when the chart swaps rows and columns (`transpose`), or does not read the first row as column names (the `horizontal-header` data setting is off).

Spaces are **not** ignored in the values of the pattern column or in category names: `"yes "` and `"yes"` are two different values.

## Key settings

Every setting here is left to Datawrapper unless you set it.

| Setting | What it does |
| --- | --- |
| `basemap` | Datawrapper's name for the map, such as `"us-states"` or `"world-2019"`. |
| `basemap_key` | The kind of key your key column holds, such as `"NAME"`. The names differ from one map to the next. Without it, Datawrapper uses the map's first kind of key. |
| `key_column`, `value_column` | The columns with each region's key and value. |
| `label_column` | The column with the text to label regions with. Giving it turns those labels on. |
| `pattern_column` | The column that says which regions get which pattern. See below. |
| `place_labels`, `inset_map` | Place names, and the small map in a corner. See below. |
| `tooltip_title`, `tooltip_body` | The text of the box shown over a region. Put a column name in double braces, in lower case with underscores for spaces: `"{{ state }}"` for a `State` column, `"{{ minimum_wage }}"` for `Minimum wage`. |
| `tooltip_enabled`, `tooltip_sticky` | Whether the box shows, and whether it stays open after a click. |
| `map_view`, `crop_padding` | `"crop"` cuts the map to the regions with data; `"full"` shows the whole map. `crop_padding` is the space around a cropped map. |
| `hide_empty_regions` | Leave out regions that have no value. Turning it on also crops the map, unless you set `map_view`. |
| `zoomable`, `zoom_button_position` | Whether readers can zoom, and which corner the buttons sit in (`"tl"`, `"tr"`, `"bl"` or `"br"`). |
| `max_map_height`, `map_padding`, `map_align` | The tallest the map may be, the space around it, and where it sits (`"left"`, `"center"` or `"right"`). |
| `hide_region_borders` | Hide the lines between regions. |
| `text_annotations` | Text placed on the map. `x` is the longitude and `y` is the latitude. |

For example, this note sits on the map near Portland:

```python
chart.text_annotations = [dw.TextAnnotation(text="Portland", x=-70.26, y=43.66)]
```

## Colors

Without `color_scale`, Datawrapper uses its own colors. Give a `MapColorScale` to choose them.

A smooth scale runs through your colors from the lowest value to the highest:

```python
chart.color_scale = dw.MapColorScale(colors=["#feebe2", "#f768a1", "#7a0177"])
```

A stepped scale gives each class one color. With your own boundaries, list only the numbers where one class ends and the next starts; the number of steps is worked out for you. These two boundaries make the classes "below 4", "4 to 5" and "5 and above":

```python
chart.color_scale = dw.MapColorScale(
    colors=["#feebe2", "#f768a1", "#7a0177"],
    custom_stops=[4, 5],
)
```

To let Datawrapper pick the boundaries, set `stops` to `"equidistant"`, `"quantiles"`, `"pretty"` or `"natural"`, and say how many steps with `stop_count`.

A value column of text gets one color for each category:

```python
chart.color_scale = dw.MapColorScale(
    category_colors={"yes": "#15607a", "no": "#c71e1d"},
    category_order=["yes", "no"],
    category_labels={"yes": "In favor", "no": "Against"},
)
```

| Setting | What it does |
| --- | --- |
| `colors` | At least two colors, such as `"#c71e1d"`, spread evenly from low to high. Use `dw.ColorStop(color=..., position=...)` to place each one, from 0 (low) to 1 (high). |
| `mode` | `"continuous"` (smooth) or `"discrete"` (steps). |
| `interpolation` | How a smooth scale spreads its colors over the numbers. |
| `stops`, `stop_count`, `custom_stops` | How a stepped scale picks its boundaries, how many steps it has, or your own boundaries. |
| `range_min`, `range_max` | The numbers at the two ends of the scale. They do nothing with your own boundaries. |
| `range_center` | The number that gets the middle color of a smooth scale. |
| `category_colors`, `category_order`, `category_labels` | The color, order and legend text of each category. |
| `category_palette` | Which of the theme's lists of category colors, counting from 0, colors the categories that `category_colors` leaves out. |

On a map you loaded, change one thing and the rest stays as it was:

```python
chart = dw.get_chart("abc12")
chart.color_scale.colors[0].color = "#ffffff"
del chart.color_scale.category_colors["no"]
chart.update()
```

To add or take away a color of the scale, assign the whole `colors` list.

Assigning a whole new `color_scale` (or `color_legend`) to a loaded map removes the settings the new object leaves out.

## Legend

Datawrapper shows a key to the colors on its own. Give a `MapColorLegend` to change it. Every setting is optional:

```python
chart.color_legend = dw.MapColorLegend(title="Percent", position="below", format="0.0")
```

On a stepped scale you can write your own labels, **one for each step**. With fewer, Datawrapper hides the whole legend without a word, so the library raises an error when you save. With your own labels, `hide_items` leaves steps out of the legend, counting from 0:

```python
chart.color_scale = dw.MapColorScale(
    colors=["#feebe2", "#f768a1", "#7a0177"],
    custom_stops=[4, 5],
)
chart.color_legend = dw.MapColorLegend(
    custom_labels=["Low", "Middle", "High"], hide_items=[0]
)
```

With `"pretty"`, `"natural"` or `"quantiles"` boundaries the number of steps drawn can depend on your data, so check the picture.

| Setting | What it does |
| --- | --- |
| `enabled` | `False` hides the legend. |
| `position` | `"above"`, `"below"`, or a corner of the map: `"inside-"` then `"left"`, `"center"` or `"right"`, then `"-top"` or `"-bottom"`, such as `"inside-left-top"`. |
| `orientation`, `size` | `"horizontal"` or `"vertical"`, and the size in pixels. |
| `title`, `show_title` | The heading. Without a `title`, a shown heading is the value column's name. |
| `labels` | `"ranges"`, `"ruler"` (stepped scales) or `"custom"`. |
| `custom_labels`, `hide_items` | Your own labels for a stepped scale, and the steps to leave out. |
| `label_min`, `label_center`, `label_max` | Your own labels for a smooth scale. `label_center` shows only when the scale has a `range_center`. |
| `format`, `reverse` | The number format of the labels, such as `"0.0"`, and whether to list high to low. |
| `offset_x`, `offset_y` | Move a legend that sits on the map in from that edge, as a percentage of the map. No effect above or below the map, and `offset_x` has none in the center. When the color and pattern legends share a position, these move both. |
| `interactive` | Lets readers point at the legend to pick out the matching regions. |

Categories take their legend text and order from the color scale's `category_labels` and `category_order`.

Older maps save their legend as `legend`. Loading one turns it into the current `legends` setting, as Datawrapper does when it draws it, and saving removes the old one. The same is done with the even older `map-key-position` (with its title and number format), with `gradient` and `categories`, and with a tooltip saved with `fields`. Otherwise Datawrapper would overwrite or ignore your changes each time it draws the map.

## Patterns

Patterns are stripes drawn over some regions, to show a second fact, such as which figures are estimates. Name the column that says which regions get them with `pattern_column`, and give a `MapPattern` for each of its values in `patterns`. Name every value: give `None` to the ones that get no stripes. Blank cells need no entry. Datawrapper draws nothing and gives no error when a value or the column is missing, so the library raises an error when you save.

```python
chart.data["Figure"] = ["Counted", "Estimated", "Counted"]
chart.pattern_column = "Figure"
chart.patterns = dw.MapPatterns(
    styles={
        "Estimated": dw.MapPattern(direction="vertical", gap=4, label="Estimate"),
        "Counted": None,
    },
    opacity=60,
)
chart.pattern_legend = dw.MapPatternLegend(position="below", title="Figures")
```

When the chart swaps rows and columns (`transpose`) or does not read the first row as column names, the pattern column is not checked against the data.

On a map you loaded, change one pattern or take one out, and save. The other settings stay as they were. While a loaded map keeps its own patterns and pattern column, they are not checked against its data:

```python
chart = dw.get_chart("abc12")
chart.patterns.styles["Estimated"].gap = 6
del chart.patterns.styles["Disputed"]
chart.update()
```

`chart.patterns.enabled = False` hides the stripes and keeps their settings.

| `MapPatterns` setting | What it does |
| --- | --- |
| `styles` | A `MapPattern`, or `None`, for each value of the pattern column. |
| `enabled` | `False` hides the stripes. It is `True` when you make a `MapPatterns`. |
| `opacity` | From 10 to 100 percent. Datawrapper's own is 50. |
| `color` | `"auto-contrast"` (the default), `"greyscale-1"` (white), `"greyscale-2"` (grey), `"greyscale-3"` (black) or `"background"`. |
| `order` | The values in the order the pattern legend lists them. |

| `MapPattern` setting | What it does |
| --- | --- |
| `direction` | `"diagonal-up"` (the default), `"diagonal-down"`, `"vertical"` or `"horizontal"`. |
| `width`, `gap` | The width of the lines and the space between them, from 1 to 10 pixels. |
| `label` | The text in the pattern legend, in place of the value. |

| `MapPatternLegend` setting | What it does |
| --- | --- |
| `enabled` | `False` hides the pattern legend. |
| `position`, `follow_color_legend` | The same places as the color legend. Datawrapper keeps the two legends together and ignores `position` until `follow_color_legend` is `False`, so giving `position` sets that. |
| `orientation`, `size` | `"horizontal"` or `"vertical"`, and the width in pixels of a legend in a corner. |
| `title`, `show_title` | The heading. Without a `title`, a shown heading is the pattern column's name. |
| `offset_x`, `offset_y` | As on the color legend. They only work when the two legends are apart. |
| `interactive` | Lets readers point at the legend to pick out the matching regions. |

When both legends are in the same position, `ChoroplethMap(combined_legend_orientation=...)` puts them side by side (`"horizontal"`, what Datawrapper does on its own) or one above the other (`"vertical"`).

## Labels

Datawrapper draws one kind of label on a map: text taken from a column, or place names you choose. Asking for both raises an error.

To label regions from your data, name the column:

```python
chart.label_column = "State"
```

To name places, give a `MapPlaceLabel` for each one, with its longitude and latitude:

```python
chart.label_column = None
chart.place_labels = [
    dw.MapPlaceLabel(
        text="Montpelier", longitude=-72.58, latitude=44.26, kind="capital"
    ),
    dw.MapPlaceLabel(text="Portland", longitude=-70.26, latitude=43.66, align="tr"),
]
```

| Setting | What it does |
| --- | --- |
| `text`, `longitude`, `latitude` | The name and where it goes. All three are required. |
| `kind` | `"point"` (the default), `"capital"`, `"country"` or `"region"`. It sets the symbol and the style of the text. |
| `align` | Where the text sits: `"t"`, `"m"` or `"b"` (top, middle, bottom) then `"l"`, `"c"` or `"r"` (left, center, right). The default is `"br"`, below and to the right. |
| `visible` | `False` keeps the label but does not show it. |
| `inverted` | Use light text, for a dark background. |
| `custom` | Whether you added the label yourself. Datawrapper's editor appears to save `False` for places its slider picks. No visible effect; leave it alone unless you are copying a map exactly. |

On a map you loaded, change the list and save. A label you take out is gone, and `chart.place_labels = []` removes them all:

```python
del chart.place_labels[0]
chart.update()
```

To keep the labels but draw none of them, set `chart.show_labels = False`. It works for labels from a column too. If you load a map whose labels are off, adding a label turns them on, unless you set `show_labels` yourself.

## Inset map

An inset is a small map in a corner that shows where your map is.

```python
chart.zoomable = True
chart.inset_map = dw.MapInset(position="top-right", size=100)
```

A flat inset (`kind="region"`, the default) is drawn only on a map that is cropped (`map_view="crop"`) or that readers can zoom (`zoomable=True`), so the library raises an error without one of these. If the map can only be zoomed, the inset appears once a reader zooms in.

A globe (`kind="globe"`) follows another rule. On a map of a small area, such as one country in Europe, it is always drawn. On a map of a large area, such as the world or the whole United States, it needs cropping or zoom like a flat inset. The library cannot tell which kind of area your base map covers, so check the picture.

| Setting | What it does |
| --- | --- |
| `enabled` | `False` hides the inset. It is `True` when you make a `MapInset`. |
| `kind` | `"region"` or `"globe"`. |
| `position` | `"top-left"`, `"top-right"`, `"bottom-left"` or `"bottom-right"`. |
| `size` | Its width in pixels. |
| `offset_x`, `offset_y` | How far it sits in from the corner, as a percentage of the map. |
| `inner_borders` | Draw region borders inside a flat inset. |

## Other settings

Datawrapper's maps also save the settings below. They have fields so that you can read, change and remove them. A loaded map keeps each one as it was saved until you change it. "No effect is known" means that reading Datawrapper's drawing code and drawing maps on a computer showed none. It does not mean that there is none.

### Labels taken from a column

| Setting | What it does |
| --- | --- |
| `avoid_label_overlap` | On its own, Datawrapper leaves out column labels that would cover one another. `False` draws them all. No effect on place labels was seen. |
| `label_format` | The number format of labels from a column of numbers, such as `"0.0"`. |
| `min_label_zoom` | On a map that readers can zoom, column labels show only from this zoom level. 1 is the map as it opens. No effect on place labels was seen. |
| `max_labels` | No effect is known. |

### Uploaded base maps

| Setting | What it does |
| --- | --- |
| `uploaded_inner_borders` | The layer of your uploaded file to draw as borders inside the map. This rests on reading the drawing code; uploaded maps cannot be drawn on a computer. |
| `uploaded_extent_padding` | No effect is known. |
| `basemap_projection` | The map projection, such as `"geoMercator"`. An uploaded map needs one, or Datawrapper cannot export it. |
| `basemap_regions` | The name of the layer in your file that holds the shapes. Set for you by `custom_basemap`. |
| `basemap_filename`, `basemap_show_extra_options` | No effect is known. |

### Editor notes and older settings

| Setting | What it does |
| --- | --- |
| `map_key_stops` | An older setting: one `value,name` on each line. When the lines name every value of a column of numbers, Datawrapper draws the map by category, using those names. In one test on a computer, the map came out blank unless the color scale already had an `interpolation`, category labels and a category order. For a new map, use a text column and `category_labels` instead. |
| `map_key_title`, `map_key_format`, `map_key_auto` | Parts of an older form of the legend. No effect is known for them on their own. A map that also saves `map-key-position` has the title and format moved into `color_legend` when loaded. Use `color_legend` instead. |
| `max_height` | Not `max_map_height`, which sets the tallest the map may be. No effect is known. |
| `chart_type_set`, `map_type_set` | No effect is known. |
| `tooltip_migrated` | No effect is known. |
| `x_grid` | No effect is known. |

## Reference

See the [API reference](../api/chart-classes.rst) for every field.
