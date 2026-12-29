"""Population increase and decrease in Texas, 2020-2023

An arrow in each Texas county shows how its population changed: up and to the right for
growth, up and to the left for decline. It adds city names and an inset globe.

Original: https://datawrapper.dwcdn.net/8gJDx/
Shows: symbols, place labels, inset map, notes, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/texas-population.csv",
    dtype={"Difference": "str", "X.1": "str", "X.2": "str"},
)

# City name, longitude, latitude and where the text sits, such as "tl" for top left
cities = [
    ("Houston", -95.368194, 29.7584166, "tl"),
    ("Dallas", -96.796417, 32.7757287, "br"),
    ("San\nAntonio", -98.495178, 29.4240488, "br"),
    ("Fort\nWorth", -97.333374, 32.7526325, "bl"),
    ("Amarillo", -101.83364, 35.2074775, "tr"),
    ("El Paso", -106.46438, 31.7748776, "tl"),
]

chart = dw.SymbolMap(
    title="Population increase and decrease in Texas, 2020-2023",
    intro="Numbers are estimates.",
    source_name="U.S. Department of Agriculture",
    source_url="https://www.ers.usda.gov/data-products/county-level-data-sets/county-level-data-sets-download-data/",
    data=df,
    basemap="texas-counties",
    # The data's latitude and longitude columns are named X.1 and X.2
    latitude_column="X.1",
    longitude_column="X.2",
    address_column="FIPS",
    # The size column gives each arrow its length and direction
    size_column="Difference",
    symbol_shape="arrow",
    symbol_color="#007cff",
    symbol_color_negative="#ff307a",
    # Solid arrows. The default is slightly see-through
    symbol_opacity=1.0,
    max_size=40,
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    # Shorter arrows on narrow screens
    responsive_symbol_size=True,
    arrows=dw.MapArrowStyle(angle_type="symmetric", symmetric_angle=40),
    size_legend=dw.MapSizeLegend(
        title="Population",
        positive_title="Increase",
        negative_title="Decrease",
        position="inside-left-top",
        layout="stacked",
        title_position="above",
        title_width=180,
        format="+0%",
    ),
    place_labels=[
        dw.MapPlaceLabel(
            text=name, longitude=lon, latitude=lat, align=align, inverted=True
        )
        for name, lon, lat, align in cities
    ],
    inset_map=dw.MapInset(kind="globe", position="bottom-left"),
    text_annotations=[
        dw.StoredConnectorTextAnnotation(
            text="The counties around Dallas saw the biggest population increase",
            x=-96.527,
            y=32.729,
            dx=-64,
            dy=-144,
            width=23.75,
            outline=False,
            mobile_fallback=True,
            # A curved line ending in a circle around the area
            connector_line=dw.StoredConnectorLine(
                type="curveRight",
                circle=True,
                circle_radius=33,
                target_padding=0,
                arrow_head=False,
            ),
        ),
    ],
    tooltip_title='{{ county }}<br><big>{{ FORMAT(difference, "+0.[0]%") }}</big>',
    tooltip_body='2020: <b>{{ FORMAT(population_2020, "0,0") }}</b>\n\n2023: <b>{{ FORMAT(population_2023, "0,0") }}</b>',
    tooltip_enabled=True,
    tooltip_sticky=True,
    zoomable=True,
    max_map_height=650,
    map_padding=0,
)

chart.create()
