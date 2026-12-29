"""Belgium inside the Netherlands inside Belgium

A tilted, close-up map of a border with Dutch land inside Belgian land inside the Netherlands. A color key explains the shading.

Original: https://datawrapper.dwcdn.net/GuWz7/
Shows: color key, custom colors, place labels
Differs: The key squares are pink and grey. The saved entries name no kind and draw black.
"""

import requests

import datawrapper as dw

# The borders are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/belgium.markers",
    timeout=30,
).json()["markers"]

areas = [
    dw.AreaMarker.from_geojson(
        marker["feature"],
        title="Belgium",
        fill="#ffcbd3",
        fill_opacity=1,
        stroke="#222222",
        stroke_width=2,
        pattern="solid",
        # Marks an area that shades a region
        highlight=True,
    )
    for marker in saved
    if marker["type"] == "area"
]

# A point with no icon is a label of free text
pond = dw.PointMarker(
    title="A <b>Dutch</b> island  \nin a <b>Belgian</b> pond  ",
    longitude=4.93128,
    latitude=51.43910,
    icon=dw.MarkerIcon(enabled=False),
    anchor="middle-center",
    label_style="box",
    text=dw.MarkerText(color="#000000", font_size=12, halo="#f2f3f0"),
)
# A large ring around the building that the border cuts in two
ring = dw.PointMarker(
    title="Border passes <b>through</b> building",
    longitude=4.93219,
    latitude=51.44003,
    # An icon with a line around it and an empty middle
    icon=dw.MarkerIcon(
        id="circle-out-2",
        path="M1000 350a500 500 0 0 0-500-500 500 500 0 0 0-500 500 500 500 0 0 0 500 500 500 500 0 0 0 500-500z",
        width=1000,
        height=700,
        horiz_adv_x=1000,
        scale=3,
        outline=2,
    ),
    scale=0.8,
    color="#000000",
    anchor="bottom-center",
    label_style="box",
    text=dw.MarkerText(color="#000000", font_size=12, halo="#f2f3f0"),
    offset_x=-18,
)

square = dw.MarkerIcon(id="square", scale=0.75)
dot = dw.MarkerIcon(id="circle", scale=0.75)
key_entries = [
    (
        square,
        "#ffcbd3",
        "Everything pink is <b>Belgium</b>. Although you can't tell, it's an island of Belgium  isolated <b> inside of the Netherlands<b>",
    ),
    (
        square,
        "#f5f6f5",
        "And all the grey is the <b>Netherlands</b>. Yep, even those little squares <i>inside</i> of the pink!",
    ),
    (
        dot,
        "#000000",
        "Here we see a small Dutch enclave within the Belgian encave. Notice how the borders pass <b>through</b> one building!",
    ),
]

chart = dw.LocatorMap(
    view=dw.MapView(
        longitude=4.93163,
        latitude=51.43965,
        zoom=16.776,
        height=40,
        pitch=60,
        bearing=-60,
    ),
    style="dw-white",
    layers=dw.MapLayers(
        boundary_country=False,
        boundary_state=False,
        building=False,
        green=False,
        roads=False,
        urban=False,
        water=False,
        glaciers=False,
        mountains=False,
        # Buildings drawn standing up, as the map is tilted
        building3d=True,
    ),
    key=dw.LocatorKey(
        enabled=True,
        title="So what's going on here?",
        style="grid",
        position="bottom",
        column_width=200,
        items=[
            dw.LocatorKeyItem(type="point", icon=icon, color=color, text=text)
            for icon, color, text in key_entries
        ],
    ),
    map_labels=False,
    default_map_size=600,
    markers=[pond, ring] + areas,
)

chart.create()
