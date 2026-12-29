"""Amsterdam Sightseeing

Four sights in Amsterdam, each with its own icon and a label in a box. Point at two of them to see a photo.

Original: https://datawrapper.dwcdn.net/Nrrfx/
Shows: symbols, tooltips, place labels
"""

import requests

import datawrapper as dw

# The icons and photo tooltips are long, so read them from the saved chart
saved = requests.get(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/locator/amsterdam-sights.markers",
    timeout=30,
).json()["markers"]
saved = {marker["title"]: marker for marker in saved}

sights = [
    ("Vondelpark", 4.87301, 52.35959, "middle-left", 1.4),
    ("Rijksmuseum", 4.88506, 52.35988, "middle-right", 1),
    ("Anne Frank House", 4.88408, 52.37516, "middle-right", 1.4),
    ("Artis Royal Zoo", 4.91329, 52.36681, "middle-left", 1.4),
]

markers = []
for title, longitude, latitude, anchor, scale in sights:
    icon = saved[title]["icon"]
    tooltip = saved[title]["tooltip"]
    markers.append(
        dw.PointMarker(
            title=title,
            longitude=longitude,
            latitude=latitude,
            # Datawrapper draws an icon from its path, not its name
            icon=dw.MarkerIcon(
                id=icon["id"],
                path=icon["path"],
                width=icon["width"],
                height=icon["height"],
                horiz_adv_x=icon["horiz-adv-x"],
            ),
            scale=scale,
            color="#c71e1d",
            anchor=anchor,
            label_style="box",
            text=dw.MarkerText(color="#000000", font_size=14, halo="#f2f3f0"),
            tooltip=(
                dw.MarkerTooltip(enabled=True, text=tooltip["text"])
                if tooltip["enabled"]
                else None
            ),
        )
    )

chart = dw.LocatorMap(
    title="Amsterdam Sightseeing",
    view=dw.MapView(
        longitude=4.89049,
        latitude=52.36714,
        zoom=12.76,
        height=64,
        # The places the map has to show, whatever its width
        fit={
            "top": [4.89049, 52.37903],
            "right": [4.92090, 52.36714],
            "bottom": [4.89049, 52.35525],
            "left": [4.86009, 52.36714],
        },
    ),
    style="dw-white-invert",
    layers=dw.MapLayers(
        boundary_country=True,
        boundary_state=False,
        building=True,
        green=True,
        roads=True,
        urban=True,
        water=True,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    map_labels=True,
    default_map_size=756,
    markers=markers,
)

chart.create()
