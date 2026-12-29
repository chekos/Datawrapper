"""Most US cities grew since 2020, but New York, Los Angeles and Chicago lost people

Circles sized by 2025 population are colored by how much each city grew or shrank. A note points to Chicago, and labels name a few large cities.

Original: https://datawrapper.dwcdn.net/twPGo/
Shows: symbols, color key, place labels, notes, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/city-growth.csv",
    dtype={"Latitude": "str", "Longitude": "str", "Change since 2020 (%)": "str"},
)

# Name, longitude, latitude and the side of the point the name sits on
cities = [
    ("Los Angeles", -118.2458, 34.0527, "tr"),
    ("New York", -73.9819, 40.7306, "tr"),
    ("Chicago", -87.627, 41.8777, "tl"),
    ("Houston", -95.3723, 29.7548, "bl"),
    ("Denver", -104.9853, 39.741, "tr"),
    ("Atlanta", -84.386, 33.7517, "tr"),
]

capital = dw.MapPlaceLabel(
    text="Washington\nD.C.",
    longitude=-77.0361,
    latitude=38.891,
    kind="capital",
    inverted=True,
)

chart = dw.SymbolMap(
    title="Most US cities grew since 2020, but New York, Los Angeles and Chicago lost people",
    intro="Population estimates of US cities in 2025, compared to 2020",
    source_name="U.S. Census Bureau, 2025 estimates",
    source_url="https://factfinder.census.gov/faces/tableservices/jsf/pages/productview.xhtml?src=bkmk",
    data=df,
    basemap="us-states",
    latitude_column="Latitude",
    longitude_column="Longitude",
    size_column="Population 2025",
    color_column="Change since 2020 (%)",
    symbol_opacity=0.9,
    blend_multiply=True,
    max_size=68,
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    # Red below zero, then deeper blues for faster growth
    color_scale=dw.MapColorScale(
        colors=[
            dw.ColorStop(color="#c71e1d", position=0),
            dw.ColorStop(color="#8cd3df", position=0.2501),
            dw.ColorStop(color="#005072", position=1),
        ],
        mode="discrete",
        stops="custom",
        custom_stops=[0, 5, 10, 20],
        range_min=-10,
        range_max=60,
        range_center=0,
    ),
    color_legend=dw.MapColorLegend(
        title="Change since 2020",
        show_title=True,
        size=279,
        labels="ruler",
        custom_labels=[
            "population shrank",
            "population increased by <5%",
            "5–10%",
            "10–20%",
            ">20%",
        ],
        format="%",
        position="above",
        interactive=True,
    ),
    size_legend=dw.MapSizeLegend(
        position="inside-right-top",
        values=[1_000_000, 2_000_000, 3_000_000],
        values_setting="custom",
        show_title=True,
        title_position="above",
        title_width=185,
        label_position="below",
        offset_x=12,
    ),
    place_labels=[capital]
    + [
        dw.MapPlaceLabel(
            text=name, longitude=lon, latitude=lat, align=align, inverted=True
        )
        for name, lon, lat, align in cities
    ],
    min_label_zoom=1.5,
    max_labels=21,
    # Switched on, though nothing shows while the whole map is in view
    inset_map=dw.MapInset(kind="region", position="top-right"),
    text_annotations=[
        dw.TextAnnotation(
            text="Chicago <b>shrank by 0.5%</b> between 2020 and 2025.",
            x=-88.418,
            y=43.135,
            dx=-195,
            dy=-105,
            size=13,
            width=22.7,
            outline=False,
            mobile_fallback=True,
            connector_line=dw.ConnectorLine(
                type="curveRight", arrow_head=False, target_padding=0
            ),
        ),
    ],
    zoomable=True,
    map_padding=2.6,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="{{ city }}, {{ state }}",
    tooltip_body="The population <b>{{ change_since_2020 >= 0 ? 'grew' : 'shrank' }} by {{ FORMAT(ABS(change_since_2020), '0.[0]') }}%</b> between 2020 and 2025, from {{ FORMAT(population_2020, '0,0') }} to {{ FORMAT(population_2025, '0,0') }} people,",
)

chart.create()
