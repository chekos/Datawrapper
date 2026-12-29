"""Berlin Christmas markets, 2019

A snowflake marks each Christmas market in Berlin, on a plain map of the city. Two of them are named.

Original: https://datawrapper.dwcdn.net/qfxhN/
Shows: symbols, custom colors, inset map
"""

import requests

import datawrapper as dw

# The places and the city border are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/berlin-christmas-markets.markers",
    timeout=30,
).json()["markers"]
points = [marker for marker in saved if marker["type"] == "point"]
drawing = points[0]["icon"]
snowflake = dw.MarkerIcon(
    id=drawing["id"],
    path=drawing["path"],
    width=drawing["width"],
    height=drawing["height"],
    horiz_adv_x=drawing["horiz-adv-x"],
)

markers = []
for point in points:
    longitude, latitude = point["coordinates"]
    line = point["connectorLine"]
    markers.append(
        dw.PointMarker(
            title=point["title"],
            longitude=longitude,
            latitude=latitude,
            icon=snowflake,
            scale=0.5,
            color="#15607a",
            anchor=point["anchor"],
            offset_x=point["offsetX"],
            offset_y=point["offsetY"],
            label_style="plain",
            # A text size of 0 hides the name. Only two markets have a larger one.
            text=dw.MarkerText(
                color="#333333",
                font_size=point["text"]["fontSize"],
                halo=point["text"]["halo"],
            ),
            # A straight line from the point to a name that was moved
            connector_line=(
                dw.MarkerConnectorLine(
                    enabled=True,
                    arrow_head=False,
                    type="straight",
                    target_padding=3,
                    stroke=1,
                    line_length=line["lineLength"],
                )
                if line["enabled"]
                else None
            ),
        )
    )

# The city, drawn twice in white to lift it out of the gray map
markers += [
    dw.AreaMarker.from_geojson(
        area["feature"],
        title=area["title"],
        fill="#ffffff",
        fill_opacity=area["properties"]["fill-opacity"],
        stroke="#888",
        stroke_width=1,
        stroke_opacity=0.25,
        highlight=area["highlight"],
    )
    for area in saved
    if area["type"] == "area"
]

# The shape of Germany, for the small map in the corner
region = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/berlin-christmas-markets.outline",
    timeout=30,
).json()

chart = dw.LocatorMap(
    title="Berlin Christmas markets, 2019",
    source_name="daten.berlin.de",
    source_url="https://daten.berlin.de/datensaetze/weihnachtsm%C3%A4rkte",
    view=dw.MapView(
        longitude=13.40574,
        latitude=52.50884,
        zoom=9.379,
        height=76,
        fit={
            "top": [13.40574, 52.65519],
            "right": [13.72258, 52.50884],
            "bottom": [13.40574, 52.36200],
            "left": [13.08890, 52.50884],
        },
    ),
    style="dw-white",
    layers=dw.MapLayers(
        building=True,
        roads=True,
        boundary_country=False,
        boundary_state=False,
        green=False,
        urban=False,
        water=False,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    inset=dw.LocatorInset(
        outline=region,
        position="top-right",
        offset_x=8,
        offset_y=8,
        size=160,
        label="Germany",
        color="#ffffff",
    ),
    map_labels=False,
    default_map_size=588,
    markers=markers,
)

chart.create()
