"""India is by far the biggest destination for Hong Kong's microchips

Arrows fan out from Hong Kong, thicker where more chips go. Labels give each sum and shading marks the places.

Original: https://datawrapper.dwcdn.net/tkWU2/
Shows: symbols, custom colors, place labels
Differs: One arrow ends at longitude 180, not just past it, off the right edge of the map.
"""

import requests

import datawrapper as dw

# The arrows, labels and borders are many and long, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/hong-kong-money.markers",
    timeout=30,
).json()["markers"]

markers = []
for marker in saved:
    if (
        marker.get("visibility", {}).get("enabled") is False
        or marker["type"] == "group"
    ):
        continue
    if marker["type"] == "arrow":
        shape = {}
        if marker["arrowType"] == "flow":
            # A band that is as wide as the sum it stands for
            shape["flow_weight"] = marker["flowWeight"]
            taper = marker["taper"]
            shape["taper"] = dw.ArrowTaper(
                direction=taper["direction"],
                head_strength=taper["headStrength"],
                tail_strength=taper["tailStrength"],
            )
        else:
            shape["line_weight"] = marker["lineWeight"]
            shape["head"] = marker["head"]
        # One arrow ends past 180 degrees east, off the map, which the library
        # does not take. Stop it there.
        tip_longitude, tip_latitude = marker["coordinates"]["tip"]
        markers.append(
            dw.ArrowMarker(
                tail=marker["coordinates"]["tail"],
                tip=(min(tip_longitude, 180), tip_latitude),
                color=marker["color"],
                opacity=marker["opacity"],
                arrow_type=marker["arrowType"],
                curve=dw.ArrowCurve(**marker["curve"]),
                **shape,
            )
        )
    elif marker["type"] == "point":
        longitude, latitude = marker["coordinates"]
        text = marker["text"]
        # Only Hong Kong has an icon: a white circle behind a picture of its flag
        icon = (
            dw.MarkerIcon(id="circle", scale=1.1)
            if marker["icon"]["enabled"]
            else dw.MarkerIcon(enabled=False)
        )
        markers.append(
            dw.PointMarker(
                title=marker["title"],
                longitude=longitude,
                latitude=latitude,
                icon=icon,
                scale=marker["scale"],
                color=marker["markerColor"],
                anchor=marker["anchor"],
                offset_x=marker["offsetX"],
                offset_y=marker["offsetY"],
                # Turned to follow the arrow beside it
                rotate=marker["rotate"],
                label_style="plain",
                text=dw.MarkerText(color=text["color"], font_size=14, halo="#ffffff00"),
            )
        )
    else:
        markers.append(
            dw.AreaMarker.from_geojson(
                marker["feature"],
                show_stroke=False,
                fill="#d2baa9",
                fill_opacity=0.22,
                highlight=marker["highlight"],
            )
        )

chart = dw.LocatorMap(
    title="India is by far the biggest destination for Hong Kong's microchips",
    intro="Hong Kong's exports of electronic integrated circuits in 2025, broken down by selected destinations, in US dollars",
    source_name="ITC TradeMap",
    source_url="https://beta.trademap.org/en/goods/trade-indicators/exports/c/344/c/000/p/8542/byPartner/direct/table",
    view=dw.MapView(
        longitude=113.34900,
        latitude=19.79936,
        zoom=2.142,
        height=68.5,
        fit={
            "top": [113.34900, 46.71754],
            "right": [161.14128, 19.79936],
            "bottom": [113.34900, -12.45500],
            "left": [65.55671, 19.79936],
        },
    ),
    style="dw-white",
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
    map_labels=False,
    default_map_size=550,
    markers=markers,
)

chart.create()
