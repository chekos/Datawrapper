"""Where are all the streets named for trees in Berlin?

Colored lines trace Berlin's streets named for kinds of tree. Clickable circles mark quarters full of them, with tooltips.

Original: https://datawrapper.dwcdn.net/6qH7X/
Shows: custom lines, custom colors, tooltips, symbols
"""

import requests

import datawrapper as dw

# The streets and circles are too long to write here, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/berlin-street-trees.markers",
    timeout=30,
).json()["markers"]

markers = []
for marker in saved:
    if marker["type"] == "line":
        markers.append(
            dw.LineMarker.from_geojson(
                marker["feature"],
                title=marker["title"],
                color=marker["properties"]["stroke"],
                width=3,
            )
        )
    elif marker["type"] == "area":
        # The city, in white with a dashed border
        markers.append(
            dw.AreaMarker.from_geojson(
                marker["feature"],
                title="Berlin",
                fill="#ffffff",
                fill_opacity=1,
                stroke="#888888",
                stroke_width=2,
                stroke_dasharray="1,1",
                highlight=True,
            )
        )
    else:
        icon, text = marker["icon"], marker["text"]
        tooltip, line = marker["tooltip"], marker["connectorLine"]
        longitude, latitude = marker["coordinates"]
        markers.append(
            dw.PointMarker(
                title=marker["title"],
                longitude=longitude,
                latitude=latitude,
                # Some circles are see-through, only there to be pointed at
                icon=dw.MarkerIcon(
                    id=icon["id"],
                    path=icon["path"],
                    width=1000,
                    height=700,
                    horiz_adv_x=1000,
                    scale=icon["scale"],
                    outline=icon.get("outline"),
                    enabled=icon["enabled"],
                ),
                scale=marker["scale"],
                color=marker["markerColor"],
                anchor=marker["anchor"],
                offset_x=marker["offsetX"],
                offset_y=marker["offsetY"],
                label_style=marker["labelStyle"],
                text=dw.MarkerText(
                    color=text["color"], font_size=text["fontSize"], halo=text["halo"]
                ),
                tooltip=(
                    dw.MarkerTooltip(enabled=True, text=tooltip["text"])
                    if tooltip["enabled"]
                    else None
                ),
                connector_line=(
                    dw.MarkerConnectorLine(
                        enabled=True,
                        arrow_head=line["arrowHead"],
                        type=line["type"],
                        target_padding=line["targetPadding"],
                        stroke=line["stroke"],
                        line_length=line["lineLength"],
                    )
                    if line["enabled"]
                    else None
                ),
                visibility=dw.MarkerVisibility(
                    enabled=True, viewport=marker["visibility"]["viewport"]
                ),
            )
        )

chart = dw.LocatorMap(
    title='Where are all the s<b style="color:#879b89;">TREE</b>ts ??  in Berlin? ',
    hide_title=True,
    source_name="Geofabrik GmbH, OSM Mitwirkende | Data: ODbL 1.0",
    source_url="http://interactive.zeit.de/german-streetnames/",
    byline="Aya Tanikawa",
    language="en-GB",
    view=dw.MapView(
        longitude=13.42092,
        latitude=52.51811,
        zoom=9.289,
        height=84,
        fit={
            "top": [13.42092, 52.69022],
            "right": [13.75808, 52.51811],
            "bottom": [13.42092, 52.34532],
            "left": [13.08375, 52.51811],
        },
    ),
    style="dw-white",
    layers=dw.MapLayers(
        green=True,
        roads=True,
        boundary_country=False,
        boundary_state=False,
        building=False,
        urban=False,
        water=False,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    map_labels=False,
    scale=True,
    compass=True,
    default_map_size=766,
    markers=markers,
)

chart.create()
