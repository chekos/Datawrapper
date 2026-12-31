"""Visiting Helsinki with kids

Places to visit in the center of Helsinki. Each icon sits on a colored circle, in purple for the sights and in green for the places that children will like.

Original: https://datawrapper.dwcdn.net/tjXDf/
Shows: symbols, custom colors, place labels
"""

import requests

import datawrapper as dw

# The icons are long, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/helsinki-with-kids.markers",
    timeout=30,
).json()["markers"]
saved = {marker["title"]: marker for marker in saved if marker["type"] == "point"}

kids = dw.MarkerGroup(id="kids", title="for kids")

# Title, longitude, latitude, where the label goes
sights = [
    ("Helsinki\nCathedral", 24.9522, 60.1704, "middle-right"),
    ("Uspenski\nCathedral", 24.95946632468508, 60.168336321765935, "middle-right"),
    ("Old Market \nHall", 24.9536, 60.1667, "middle-left"),
    ("Temppeliaukio\nChurch", 24.9253, 60.1729, "middle-right"),
    ("Central Station", 24.941973664140733, 60.171517212374425, "middle-right"),
    ("Ateneum", 24.9443, 60.1703, "middle-right"),
    ("Kiasma", 24.936640758864996, 60.17234246008681, "middle-right"),
    ("Esplanadi \nPark", 24.94686362224934, 60.16745155427577, "middle-left"),
]
for_kids = [
    ("Oodi \nCentral Library", 24.9381, 60.1737, "middle-right"),
    (
        "Children's Town\n(Lasten kaupunki)",
        24.953172765218255,
        60.168952917556595,
        "middle-left",
    ),
    ("SkyWheel", 24.9573, 60.1661, "middle-right"),
    (
        "Natural \nHistory Museum",
        24.931485617099497,
        60.171193002243854,
        "bottom-right",
    ),
    ("Korkeasaari\nZoo", 24.960816596111727, 60.1729319100464, "middle-left"),
]


def marker(place, color, circle, scale, group_id=None):
    """Make a point with the icon of the saved chart, on a colored circle."""
    title, longitude, latitude, anchor = place
    icon, text = saved[title]["icon"], saved[title]["text"]
    return dw.PointMarker(
        title=title,
        longitude=longitude,
        latitude=latitude,
        # Datawrapper draws an icon from its path, not its name. A path can be a list
        # of parts, one for each color of the icon.
        icon=dw.MarkerIcon(
            id=icon["id"],
            path=icon["path"],
            width=icon["width"],
            height=icon["height"],
            horiz_adv_x=icon["horiz-adv-x"],
            default_colors=icon.get("defaultColors"),
            use_default_colors=icon.get("useDefaultColors"),
            text=dw.MarkerIconText(**icon["text"]) if "text" in icon else None,
        ),
        # The circle behind the icon
        icon_background=dw.MarkerIconBackground(
            enabled=True, style="circle", color=circle
        ),
        # An outline that is switched off, as the original saves it
        icon_stroke=dw.MarkerIconStroke(
            enabled=False, opacity=1, weight="style1", color="#ffffff"
        ),
        scale=scale,
        color=color,
        anchor=anchor,
        offset_x=saved[title]["offsetX"],
        offset_y=saved[title]["offsetY"],
        group_id=group_id,
        text=dw.MarkerText(
            bold=text["bold"],
            color=text["color"],
            font_size=text["fontSize"],
            halo=text["halo"],
        ),
    )


markers = [marker(place, "#79237b", "#cbabc8", 1.2) for place in sights]
markers.append(kids)
markers += [marker(place, "#92278b", "#c7e171", 2, kids.id) for place in for_kids]
markers += [
    # A note about the ferry, with an arrow to the zoo
    dw.PointMarker(
        title="<b>2 km</b>\nby ferry or \non foot",
        longitude=24.964021411204158,
        latitude=60.17297322657231,
        icon=dw.MarkerIcon(enabled=False),
        icon_background=dw.MarkerIconBackground(enabled=False, style="circle"),
        icon_stroke=dw.MarkerIconStroke(enabled=False, opacity=1, weight="style0"),
        anchor="bottom-center",
        offset_x=-0.38,
        offset_y=-20.59,
        rotate=-29,
        group_id=kids.id,
        text=dw.MarkerText(color="#333333", font_size=13, halo="#9fd1e1"),
    ),
    dw.ArrowMarker(
        tail=[24.96111286862677, 60.172872965526324],
        tip=[24.965971224868497, 60.17428734966683],
        color="#863087",
        arrow_type="line",
        line_weight="style3",
        curve=dw.ArrowCurve(angle=0, offset=0.4972972973169657),
        group_id=kids.id,
    ),
]

chart = dw.LocatorMap(
    title="Visiting Helsinki with kids",
    view=dw.MapView(
        longitude=24.94512,
        latitude=60.17004,
        zoom=13.21,
        height=47.3,
        fit={
            "top": [24.94512, 60.17527],
            "right": [24.96734, 60.17004],
            "bottom": [24.94512, 60.16481],
            "left": [24.92290, 60.17004],
        },
    ),
    style="dw-white-invert",
    layers=dw.MapLayers(
        boundary_country=False,
        boundary_state=False,
        building=True,
        green=True,
        roads=True,
        urban=False,
        water=True,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    intro='<b style="background:#cce080; padding: 2px 4px">Especially kid-friendly activities</b> are marked in green.',
    inset=dw.LocatorInset(
        enabled=True,
        kind="globe",
        label="Helsinki",
        position="bottom-left",
        offset_x=2,
        offset_y=6,
        size=162,
    ),
    map_labels=False,
    scale=True,
    default_map_size=550,
    markers=markers,
)

chart.create()
