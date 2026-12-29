"""Unemployment fell across most of the US, but rose across much of the South

Arrows on US metropolitan areas point up where the unemployment rate rose and down
where it fell. A colored headline stands in for a key, and two notes mark places.

Original: https://datawrapper.dwcdn.net/C7fmY/
Shows: symbols, notes, custom colors, tooltips
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/us-unemployment.csv",
    dtype={
        "Change": "str",
        "July 2025": "str",
        "July 2026": "str",
        "LAT": "str",
        "LON": "str",
    },
)

# Both notes share a curved arrow and are hidden on phones
note = partial(
    dw.StoredConnectorTextAnnotation,
    size=12,
    width=15.3125,
    outline=False,
    show_mobile=False,
    connector_line=dw.StoredConnectorLine(type="curveLeft"),
)

chart = dw.SymbolMap(
    # The underlines in the headline explain the arrow colors, so there is no key
    title='Unemployment <b style="border-bottom: 3px solid #005ada">fell across most of the US</b>, but <b style="border-bottom: 3px solid #c18372">rose across much of the South</b>',
    intro="Unemployment Rates for Metropolitan Areas, change between July 2025 and 2026",
    source_name="U.S. Bureau of Labor Statistics",
    source_url="https://www.bls.gov/web/metro/laummtch.htm",
    data=df,
    basemap="us-states",
    latitude_column="LAT",
    longitude_column="LON",
    address_column="city",
    size_column="Change",
    symbol_shape="arrow",
    symbol_color="#c66c57",
    symbol_color_negative="#005ada",
    symbol_opacity=0.85,
    max_size=28,
    size_legend=dw.MapSizeLegend(enabled=False),
    symbol_stroke=dw.MapSymbolStroke(color="#000000", opacity=0.5),
    # Straight up for a rise and straight down for a fall
    arrows=dw.MapArrowStyle(angle_type="opposite", opposed_angle=0),
    text_annotations=[
        note(
            text="Yuma in Arizona saw the biggest increase (2.1%).",
            x=-115.645,
            y=35.352,
            dx=-30,
            dy=-93,
        ),
        note(
            text="Unemployment rose in every Connecticut city",
            x=-73.96,
            y=42.897,
            dx=-7,
            dy=-38,
            align="br",
        ),
    ],
    tooltip_title='{{ city }}:<br><big><big>{{ FORMAT(change, "+0.[0]") }}%</big></big>',
    tooltip_body="July 2025: <b>{{ july_2025 }}%</b>\n\nJuly 2026: <b>{{ july_2026 }}%</b>\n",
    tooltip_enabled=True,
    tooltip_sticky=True,
    zoomable=True,
    max_map_height=650,
    map_padding=0,
)

chart.create()
