"""There are as many people living in the greater Los Angeles metro area as in these US states:

Nine US states are shaded and named to compare their people with those of one metro area, marked by a dot.

Original: https://datawrapper.dwcdn.net/bjzQW/
Shows: symbols, custom colors, place labels
"""

import requests

import datawrapper as dw

# The state borders are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/los-angeles-population.markers",
    timeout=30,
).json()["markers"]

state_name = dw.MarkerText(color="#b72213", font_size=13, halo="#f7c6ae")
markers = [
    dw.PointMarker(
        title=title,
        longitude=longitude,
        latitude=latitude,
        icon=dw.MarkerIcon(
            id="none", path="M0,0", width=1000, height=700, horiz_adv_x=1000
        ),
        anchor="middle-center",
        label_style="plain",
        text=state_name,
        # Too crowded for a phone
        visibility=dw.MarkerVisibility(mobile=False, desktop=True),
    )
    for title, longitude, latitude in [
        ("Idaho", -113.91829, 43.41675),
        ("North Dakota", -100.34306, 47.48864),
        ("South Dakota", -100.20798, 44.48641),
        ("New\nMexico", -105.99301, 34.57082),
        ("Kansas", -98.45198, 38.57783),
        ("Nevada", -116.82245, 39.57400),
        ("Utah", -111.82460, 39.57400),
        ("Montana", -109.12306, 47.16820),
        ("Wyoming", -107.56968, 43.12169),
    ]
]
markers.append(
    dw.PointMarker(
        title="Los Angeles",
        longitude=-118.24277,
        latitude=34.05369,
        icon=dw.MarkerIcon(id="circle", scale=1.1),
        scale=0.6,
        color="#1d81a2",
        anchor="middle-right",
        offset_x=4,
        label_style="plain",
        text=dw.MarkerText(color="#1d81a2", font_size=14, halo="#f2f3f0"),
    )
)
markers += [
    dw.AreaMarker.from_geojson(
        marker["feature"],
        title=marker["title"],
        fill="#ff854e",
        fill_opacity=0.41,
        stroke="#ec4d3d",
        stroke_width=1,
        pattern="solid",
    )
    for marker in saved
    if marker["type"] == "area"
]

chart = dw.LocatorMap(
    title="There are as many people living in the greater Los Angeles metro area as in these US states:",
    byline="Lisa Charlotte Rost, Datawrapper",
    view=dw.MapView(longitude=-109.34686, latitude=40.23819, zoom=3.2, height=64),
    style="dw-light",
    layers=dw.MapLayers(
        boundary_country=True,
        boundary_state=True,
        building=False,
        green=False,
        roads=False,
        urban=False,
        water=False,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    map_labels=False,
    default_map_size=600,
    markers=markers,
)

chart.create()
