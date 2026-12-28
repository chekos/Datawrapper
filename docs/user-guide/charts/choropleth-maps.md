# ChoroplethMap

A choropleth map colors the regions of a map, such as countries or states, by the values in your data.

## A simple example

The block below colors four US states by a made-up score. `basemap` picks the map, and `basemap_key="NAME"` says the `State` column holds state names.

```python
import pandas as pd
import datawrapper as dw

chart = dw.ChoroplethMap(
    title="Library visits per resident",
    data=pd.DataFrame(
        {
            "State": ["Texas", "Ohio", "Maine", "Oregon"],
            "Visits": [2.6, 5.9, 4.8, 5.1],
        }
    ),
    basemap="us-states",
    basemap_key="NAME",
    key_column="State",
    value_column="Visits",
)
chart.create()
```

## The data

A map needs one row for each region, with at least two columns:

- a **key**, which says which region the row is about. It might be a name, a postal code or a number code. Name this column with `key_column`.
- a **value**, which colors the region. Numbers give a scale of colors and text gives one color for each kind of text. Name this column with `value_column`. Numbers must be plain: a value with a symbol in it, such as `$17`, is not drawn as a number.

If the keys do not match the base map, Datawrapper draws a gray map and gives no error. Check the picture after you create a map.

On a new map the key column is sent as text, so codes with leading zeros, such as `01001`, are kept. Read such a column from your file as text too (for example `pd.read_csv(path, dtype={"fips": str})`), because a number cannot keep the zeros. To give the key column another format, list it in `transformations`.

When you load a map with `get_chart()`, its data is saved back as written. A column holding text such as `20.50` is read as text, so convert it (for example with `pd.to_numeric`) before doing arithmetic.

## Key settings

Every setting here is left to Datawrapper unless you set it.

| Setting | What it does |
| --- | --- |
| `basemap` | Datawrapper's name for the map, such as `"us-states"` or `"world-2019"`. |
| `basemap_key` | The kind of key your key column holds, such as `"NAME"`. The names differ from one map to the next. Without it, Datawrapper uses the map's first kind of key. |
| `key_column`, `value_column` | The columns with each region's key and value. |
| `label_column`, `pattern_column` | The columns for labels and patterns. They only name the columns: the settings that turn labels and patterns on have no fields yet. |
| `tooltip_title`, `tooltip_body` | The text of the box shown over a region. Put a column name in double braces, in lower case with underscores for spaces: `"{{ state }}"` for a `State` column, `"{{ minimum_wage }}"` for `Minimum wage`. |
| `tooltip_enabled`, `tooltip_sticky` | Whether the box shows, and whether it stays open after a click. |
| `map_view`, `crop_padding` | `"crop"` cuts the map to the regions with data; `"full"` shows the whole map. `crop_padding` is the space around a cropped map. |
| `hide_empty_regions` | Leave out regions that have no value. Turning it on also crops the map, unless you set `map_view`. |
| `zoomable`, `zoom_button_position` | Whether readers can zoom, and which corner the buttons sit in (`"tl"`, `"tr"`, `"bl"` or `"br"`). |
| `max_map_height`, `map_padding`, `map_align` | The tallest the map may be, the space around it, and where it sits (`"left"`, `"center"` or `"right"`). |
| `hide_region_borders` | Hide the lines between regions. |
| `text_annotations` | Text placed on the map. `x` is the longitude and `y` is the latitude. |

For example, this note sits on the map near Austin:

```python
chart.text_annotations = [dw.TextAnnotation(text="Austin", x=-97.7, y=30.3)]
```

### Settings without a field yet

Colors, legends, place labels, the small inset map and pattern styles have no fields yet. A map you load with `get_chart()` keeps them as they were when you save it, including maps drawn on a base map you uploaded yourself. You can change them through `raw_metadata`.

## Reference

See the [API reference](../api/chart-classes.rst) for every field.
