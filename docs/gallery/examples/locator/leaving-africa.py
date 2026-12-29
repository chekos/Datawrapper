"""Leaving Africa

Flow arrows on a globe show where modern humans went after leaving Africa. Numbered dots date each stage.

Original: https://datawrapper.dwcdn.net/Z6As1/
Shows: symbols, place labels
"""

import datawrapper as dw

# The names of the continents, as text with no icon
continent = dw.MarkerText(
    italic=True,
    uppercase=True,
    space=True,
    color="#bcbcbc",
    font_size=12,
    halo="#f2f3f0",
)
markers = [
    dw.PointMarker(
        title=title,
        longitude=longitude,
        latitude=latitude,
        icon=dw.MarkerIcon(enabled=False),
        anchor="middle-center",
        text=continent,
    )
    for title, longitude, latitude in [
        ("Asia", 77.57045, 38.45694),
        ("Africa", 20.08413, 20.66145),
    ]
]

# The dots, numbered in the order things happened
for number, years, longitude, latitude, offset_x, offset_y in [
    ("3", "45,000-35,000", 11.85349, 45.83909, -31, -37),
    ("2", "70,000-50,000", 47.82533, 24.29612, -24, 33),
    ("1", "200,000", 27.11989, 7.76062, -8, 23),
]:
    markers.append(
        dw.PointMarker(
            title=f'<b style="font-size:16px">{years}</b>\nyears ago',
            longitude=longitude,
            latitude=latitude,
            icon=dw.MarkerIcon(id="circle", scale=1.1),
            color="#c71e1d",
            marker_symbol=number,
            anchor="middle-right",
            offset_x=offset_x,
            offset_y=offset_y,
            label_style="plain",
            text=dw.MarkerText(color="#333333", font_size=12, halo="#f2f3f0"),
        )
    )

# Where each arrow starts and ends, and the direction and size of its bend
for tail, tip, angle, offset in [
    ((48.82256, 25.57559), (80.56667, 22.88910), -108.755, 0.5057),
    ((48.49774, 23.83398), (-7.09665, 42.83835), 97.656, 0.4734),
    ((27.07230, 7.31716), (44.31268, 21.70138), 145.686, 0.4147),
    ((25.09165, 7.16550), (-1.76466, 16.28325), -145.705, 0.4982),
    ((25.25771, 5.68049), (24.15966, -22.90110), -131.082, 0.4326),
]:
    markers.append(
        dw.ArrowMarker(
            tail=tail,
            tip=tip,
            color="#1d81a2",
            gradient=True,
            # A flow arrow is a band that narrows toward one end
            arrow_type="flow",
            flow_weight=11,
            taper=dw.ArrowTaper(direction="head", head_strength=1.7, tail_strength=0.9),
            curve=dw.ArrowCurve(angle=angle, offset=offset),
        )
    )

chart = dw.LocatorMap(
    title="Leaving Africa",
    intro="Around 60,000 years ago, groups of modern humans started leaving Africa. Here's where they went.",
    source_name="National Geographic",
    source_url="https://education.nationalgeographic.org/resource/global-human-journey/",
    view=dw.MapView(
        longitude=37.11118,
        latitude=19.98226,
        zoom=2.258,
        height=102.5,
        fit={
            "top": [-142.88882, 87.30328],
            "right": [110.80938, 5.82782],
            "bottom": [37.11118, -52.73220],
            "left": [-36.58702, 5.82782],
        },
    ),
    style="dw-light",
    projection="globe",
    layers=dw.MapLayers(
        building=True,
        green=True,
        roads=True,
        urban=True,
        water=True,
        boundary_country=False,
        boundary_state=False,
        glaciers=False,
        mountains=False,
        building3d=False,
    ),
    map_labels=False,
    default_map_size=550,
    markers=markers,
)

chart.create()
