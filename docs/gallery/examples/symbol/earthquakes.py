"""Earthquakes of magnitude 2.5 or higher in 24 hours

Diamonds on a map centered on the Pacific mark earthquakes, sized and colored by magnitude. Text notes name continents and the ocean.

Original: https://datawrapper.dwcdn.net/Tuz2v/
Shows: symbols, color key, notes, tooltips
Differs: The original is updated all day. This is a saved copy, and its title and note say so.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/earthquakes.csv",
    dtype={"depth": "str", "mag": "str"},
)

# Gray names written on the map: text, longitude, latitude and width
names = [
    ("South America", -67.53, -2.79, 7.1),
    ("Africa", 0.9, 22.41, 7.1),
    ("Asia", 69.31, 53.34, 7.1),
    ("Pacific Ocean", -166.86, -1.87, 16.8),
]

chart = dw.SymbolMap(
    title="Earthquakes of magnitude 2.5 or higher in 24 hours",
    notes="Outside the US, the USGS mostly records larger quakes, so most non-US earthquakes start at magnitude 4. Data for the 24 hours up to Oct. 14, 2026.",
    source_name="U.S. Geological Survey",
    source_url="https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.csv",
    auto_dark_mode=True,
    data=df,
    basemap="world-pacific",
    latitude_column="latitude",
    longitude_column="longitude",
    # Magnitude sets both the size and the color
    size_column="mag",
    color_column="mag",
    address_column="place",
    symbol_shape="diamond",
    max_size=13,
    symbol_opacity=1.0,
    size_legend=dw.MapSizeLegend(enabled=False),
    symbol_stroke=dw.MapSymbolStroke(color="#c71e1d", opacity=1, mode="same"),
    color_scale=dw.MapColorScale(
        colors=[
            "#fbe6c5",
            "#f5ba98",
            "#ee8a82",
            "#dc7176",
            "#c8586c",
            "#9c3f5d",
            "#70284a",
        ],
        range_min=2.5,
    ),
    color_legend=dw.MapColorLegend(
        format="0,0.[00]", position="above", interactive=True
    ),
    text_annotations=[
        dw.TextAnnotation(
            text=name,
            x=x,
            y=y,
            width=width,
            size=12,
            color="#bcbcbc",
            italic=True,
            outline=False,
            show_mobile=False,
            mobile_fallback=True,
        )
        for name, x, y, width in names
    ],
    # Switched on, though nothing shows while the whole map is in view
    inset_map=dw.MapInset(kind="region", position="bottom-left", inner_borders=False),
    hide_region_borders=True,
    zoomable=True,
    map_padding=6.6,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title='<big><big><big>{{ FORMAT(mag, "0.0") }}</big></big></big>',
    tooltip_body='{{ FORMAT(time, "MMMM D, h:mm a") }}\n\n{{ place }}\n',
)

chart.create()
