"""The largest cities in Asia

Circles sized by population mark large metropolitan areas. Country names are added as place labels, and a small inset map shows where the view is.

Original: https://datawrapper.dwcdn.net/OHuaf/
Shows: symbols, place labels, inset map, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/asian-cities.csv",
    sep="\t",
    dtype={"Metro Population (Millions)": "str"},
)

# Country names with the longitude and latitude where each one is written
countries = [
    ("Thailand", 100.8327, 14.8972),
    ("Indonesia", 117.8903, -2.4834),
    ("Philippines", 122.7312, 12.7503),
    ("Japan", 139.2394, 36.5748),
    ("South Korea", 127.6961, 36.6384),
    ("China", 104.9999, 35.0001),
    ("United\nKingdom", -3.2739, 54.6992),
    ("Mexico", -99.9976, 22.4923),
    ("Spain", -4.834, 39.3343),
    ("United\nStates\nof America", -100.437, 39.7917),
    ("Portugal", -7.8882, 40.0276),
    ("Colombia", -73.7842, 2.8992),
    ("Ethiopia", 38.6499, 10.2068),
    ("Belgium", 4.6582, 50.639),
    ("Germany", 10.415, 51.0828),
    ("India", 78.6621, 22.3501),
    ("France", 1.8896, 46.6042),
    ("Iran", 54.5581, 32.6394),
    ("Nigeria", 7.998, 9.6007),
    ("Egypt", 29.2676, 26.254),
    ("Turkey", 34.9146, 38.9594),
    ("Pakistan", 71.2573, 30.335),
]

chart = dw.SymbolMap(
    title="The largest cities in Asia",
    intro="Top 20 metropolitan areas by population size. The five largest cities in the world are all in Asia.",
    source_name="WorldAtlas",
    source_url="https://www.worldatlas.com/articles/the-largest-cities-in-asia.html",
    data=df,
    basemap="world-2019",
    latitude_column="LAT",
    longitude_column="LON",
    size_column="Population",
    address_column="City",
    symbol_color="#ff842d",
    symbol_opacity=0.9,
    blend_multiply=True,  # Darken the places where circles overlap
    max_size=50,
    responsive_symbol_size=True,
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    # Circles inside one another make a compact key
    size_legend=dw.MapSizeLegend(
        position="inside-left-bottom",
        layout="nested",
        label_position="right",
        offset_x=35,
        offset_y=4,
    ),
    place_labels=[
        dw.MapPlaceLabel(
            text=name, longitude=lon, latitude=lat, kind="country", align="mc"
        )
        for name, lon, lat in countries
    ],
    max_labels=39,
    inset_map=dw.MapInset(
        position="bottom-left", size=200, offset_x=0, offset_y=0, inner_borders=False
    ),
    map_view="crop",
    crop_padding=15,
    zoomable=True,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_body='<span style="font-size:14px;"> {{ city }}, {{ country }}</span>\n<hr>\n<span style="float:right;text-align:right;">\n<span style="font-size:10px;">Metro population:</span><span style="font-size:15px;"> {{ FORMAT(population, "0.[0]a") }}</span>\n</span>',
)

chart.create()
