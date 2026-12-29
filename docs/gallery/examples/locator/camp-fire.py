"""In less than 12 hours, the Camp Fire in California has burned nearly 55,000 acres

Shaded areas show how far a wildfire spread in a day, with notes on the map, a scale bar and a north arrow.

Original: https://datawrapper.dwcdn.net/LNHJM/
Shows: custom colors, place labels, inset map
"""

import requests

import datawrapper as dw

# The fire's outlines are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/camp-fire.markers",
    timeout=30,
).json()["markers"]

# A blank icon keeps a small gap between the place and its label
blank = dw.MarkerIcon(
    id="none", path="M0,0", width=1000, height=700, horiz_adv_x=1000, scale=1
)
# Text, place, size of the icon, size of the letters and side of the point
labels = [
    (
        "<b>Around 8 a.m.</b>, the fire\nreaches Paradise, Calif.\na town of about \n26,000 people",
        -121.53687,
        39.72780,
        1.2,
        14,
        "middle-right",
    ),
    ("Paradise", -121.61013, 39.75268, 1, 15, "middle-center"),
    (
        "Extent of fire\n<b>at 6 p.m.</b>",
        -121.67562,
        39.66356,
        1,
        14,
        "middle-right",
    ),
]
markers = [
    dw.PointMarker(
        title=title,
        longitude=longitude,
        latitude=latitude,
        icon=blank,
        scale=scale,
        anchor=anchor,
        label_style="plain",
        text=dw.MarkerText(color="#000000", font_size=size, halo="#f2f3f0"),
    )
    for title, longitude, latitude, scale, size, anchor in labels
]
# A ring where the fire began
markers.append(
    dw.PointMarker(
        title="Fire starts\non <b>Nov. 8, at 6.30 a.m.</b>",
        longitude=-121.43106,
        latitude=39.81303,
        icon=dw.MarkerIcon(
            id="circle-out-2",
            path="M1000 350a500 500 0 0 0-500-500 500 500 0 0 0-500 500 500 500 0 0 0 500 500 500 500 0 0 0 500-500z",
            width=1000,
            height=700,
            horiz_adv_x=1000,
            scale=3,
            outline=2,
        ),
        scale=0.3,
        color="#c71e1d",
        anchor="top-center",
        label_style="plain",
        text=dw.MarkerText(color="#000000", font_size=14, halo="#f2f3f0"),
    )
)

# Each area keeps its own colors and outline
for marker in saved:
    if marker["type"] != "area":
        continue
    look = marker["properties"]
    markers.append(
        dw.AreaMarker.from_geojson(
            marker["feature"],
            title=marker["title"],
            show_fill=marker["fill"],
            show_stroke=marker["stroke"],
            highlight=marker["highlight"],
            fill=look["fill"],
            fill_opacity=look["fill-opacity"],
            stroke=look["stroke"],
            stroke_width=look["stroke-width"],
            # The saved chart writes a solid line as "100000"
            stroke_dasharray="1,1" if look["stroke-dasharray"] == "1,1" else None,
        )
    )

# The shape of California, for the small map in the corner
region = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/camp-fire.outline",
    timeout=30,
).json()

chart = dw.LocatorMap(
    title="In less than 12 hours, the Camp Fire in California has burned nearly 55,000 acres",
    source_name="USGS Wildfire Hazards",
    source_url="https://rmgsc.cr.usgs.gov/outgoing/GeoMAC/current_year_fire_data/California/Camp/",
    view=dw.MapView(
        longitude=-121.53256,
        latitude=39.72714,
        zoom=10,
        height=97,
        # Turn the map so the fire fits
        bearing=50,
        fit={
            "top": [-121.37946, 39.82587],
            "right": [-121.40015, 39.60566],
            "bottom": [-121.68567, 39.62826],
            "left": [-121.66497, 39.84839],
        },
    ),
    style="dw-light",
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
        position="top-right",
        offset_x=8,
        offset_y=8,
        size=215,
        label="\n  California  ",
        color="#ffffff",
    ),
    map_labels=False,
    scale=True,
    compass=True,
    default_map_size=672,
    markers=markers,
)

chart.create()
