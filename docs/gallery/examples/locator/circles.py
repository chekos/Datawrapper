"""Three circle areas in Berlin

Three round areas show the looks an area can have: see-through fill, stripes, and a dashed outline.

Original: https://datawrapper.dwcdn.net/ILayA/
Shows: custom colors, patterns, inset map
"""

import requests

import datawrapper as dw

# The circles are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/circles.markers",
    timeout=30,
).json()["markers"]
# One look for each area, in the order of the saved chart
looks = [
    dict(
        fill="#15607a",
        fill_opacity=0.59,
        stroke="#15607a",
        stroke_width=5,
        pattern="solid",
    ),
    dict(
        show_stroke=False,
        fill="#15607a",
        fill_opacity=0.49,
        pattern="diagonal-up",
        pattern_line_width=6,
        pattern_line_gap=4,
    ),
    dict(show_fill=False, stroke="#15607a", stroke_width=3, stroke_dasharray="1,1"),
]
# The saved chart counts these longitudes once around the world, as -346 for 14
for marker in saved:
    for ring in marker["feature"]["geometry"]["coordinates"]:
        for place in ring:
            place[0] = (place[0] + 180) % 360 - 180

areas = [
    dw.AreaMarker.from_geojson(marker["feature"], title=marker["title"], **look)
    for marker, look in zip(saved, looks)
]

# The shape of Berlin, for the small map in the corner
region = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/circles.outline",
    timeout=30,
).json()

chart = dw.LocatorMap(
    title="[ Insert title here ]",
    hide_title=True,
    view=dw.MapView(longitude=13.41982, latitude=52.51209, zoom=14.23, height=54),
    style="dw-white",
    layers=dw.MapLayers(
        boundary_country=True,
        building=True,
        green=True,
        roads=True,
        urban=True,
        water=True,
        boundary_state=False,
        mountains=False,
        building3d=False,
    ),
    inset=dw.LocatorInset(
        outline=region,
        position="bottom-right",
        offset_x=8,
        offset_y=17,
        size=165,
    ),
    map_labels=False,
    scale=True,
    compass=True,
    default_map_size=576,
    markers=areas,
)

chart.create()
