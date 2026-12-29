"""The distance between Liechtenstein and Trento

A route drawn as a line between two places, with a small globe that shows where in the world they are.

Original: https://datawrapper.dwcdn.net/uWA40/
Shows: symbols, inset map, custom lines, place labels
"""

import requests

import datawrapper as dw

# The route is too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/liechtenstein-to-trento.markers",
    timeout=30,
).json()["markers"]

circle = dw.MarkerIcon(id="circle", scale=1.1)
style = dw.MarkerText(bold=True, color="#333333", font_size=16, halo="#f2f3f0")

markers = [
    dw.PointMarker(
        title=title,
        longitude=longitude,
        latitude=latitude,
        icon=circle,
        scale=1.2,
        color="#1d81a2",
        anchor=anchor,
        label_style="plain",
        text=style,
    )
    for title, longitude, latitude, anchor in [
        ("Liechtenstein", 9.52464, 47.13269, "middle-right"),
        ("Trento", 11.14164, 46.05797, "middle-left"),
    ]
]
markers += [
    dw.LineMarker.from_geojson(marker["feature"], color="#1d81a2", width=4)
    for marker in saved
    if marker["type"] == "line"
]

chart = dw.LocatorMap(
    title="The distance between Liechtenstein and Trento",
    view=dw.MapView(longitude=10.13218, latitude=46.631, zoom=6.13, height=43),
    style="dw-white",
    layers=dw.MapLayers(
        boundary_country=True,
        building=True,
        roads=True,
        water=True,
        mountains=True,
        boundary_state=False,
        green=False,
        urban=False,
        building3d=False,
    ),
    inset=dw.LocatorInset(
        enabled=True, kind="globe", position="bottom-left", size=165, color="#ffffff"
    ),
    map_labels=False,
    default_map_size=674,
    markers=markers,
)

chart.create()
