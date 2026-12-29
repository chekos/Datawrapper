"""Mount Yotei

Labels in two languages name a mountain, a lake and a town, with a curved arrow from one label to its place.

Original: https://datawrapper.dwcdn.net/h3yJ1/
Shows: place labels, inset map
"""

import requests

import datawrapper as dw

# The mountain: a label moved away from its place, with a curved line to it
mountain = dw.PointMarker(
    title="<b>Mount Yōtei</b>\n羊蹄山",
    longitude=140.81333,
    latitude=42.81116,
    icon=dw.MarkerIcon(enabled=False),
    anchor="top-left",
    offset_x=-52,
    offset_y=105,
    label_style="plain",
    text=dw.MarkerText(color="#333333", font_size=18, halo="#f2f3f0"),
    connector_line=dw.MarkerConnectorLine(
        enabled=True,
        arrow_head="lines",
        type="curveLeft",
        target_padding=3,
        stroke=1,
        line_length=62.05,
    ),
)
town = dw.PointMarker(
    title="Toyoura\n豊浦町",
    longitude=140.71548,
    latitude=42.58003,
    # A smaller dot than the built-in circle, so its outline is given
    icon=dw.MarkerIcon(
        id="circle-sm",
        path="M1000 350a500 500 0 0 0-500-500 500 500 0 0 0-500 500 500 500 0 0 0 500 500 500 500 0 0 0 500-500z",
        width=1000,
        height=700,
        horiz_adv_x=1000,
        scale=0.42,
    ),
    color="#c71e1d",
    anchor="middle-left",
    label_style="plain",
    text=dw.MarkerText(color="#333333", font_size=14, halo="#f2f3f0"),
)
lake = dw.PointMarker(
    title="<b><i>Lake Tōya</i></b>\n洞爺湖",
    longitude=140.85273,
    latitude=42.60254,
    icon=dw.MarkerIcon(enabled=False),
    anchor="middle-center",
    label_style="plain",
    # Blue letters with a light blue glow, for water
    text=dw.MarkerText(color="#15607a", font_size=12, halo="#9fd1e1"),
)

# The shape of Japan, for the small map in the corner
region = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/mount-yotei.outline",
    timeout=30,
).json()

chart = dw.LocatorMap(
    title="Mount Yotei",
    hide_title=True,
    view=dw.MapView(
        longitude=140.59875,
        latitude=42.75509,
        zoom=9,
        height=92,
        fit={
            "top": [140.59875, 43.03293],
            "right": [141.01074, 42.75509],
            "bottom": [140.59875, 42.47600],
            "left": [140.18676, 42.75509],
        },
    ),
    style="dw-white-invert",
    layers=dw.MapLayers(
        boundary_country=True,
        building=True,
        green=True,
        roads=True,
        urban=True,
        water=True,
        mountains=True,
        boundary_state=False,
        glaciers=False,
        building3d=False,
    ),
    inset=dw.LocatorInset(
        outline=region,
        position="top-left",
        offset_x=8,
        offset_y=8,
        size=165,
        color="#ffffff",
    ),
    map_labels=False,
    scale=True,
    compass=True,
    default_map_size=604,
    markers=[mountain, town, lake],
)

chart.create()
