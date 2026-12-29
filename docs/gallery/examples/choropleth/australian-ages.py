"""Most of Australia's oldest communities are in the southeast

A map shades each local government area by the share of its people aged 75 or older.
Place labels name towns and cities, stripes pick out one territory and notes compare it
with another state.

Original: https://datawrapper.dwcdn.net/zCcmU/
Shows: place labels, patterns, notes, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/australian-ages.csv",
)

# Name, longitude, latitude and where the name sits next to its dot. Names that would
# cover one another stay hidden until a reader zooms in.
places = [
    ("Sydney", 151.2164539, -33.8548157, "tr"),
    ("Uluru / Ayers Rock", 131.0369615, -25.3455545, "br"),
    ("Canberra", 149.100952, -35.297193, "tr"),
    ("Melbourne", 144.961853, -37.814123, "br"),
    ("Perth", 115.861816, -31.952162, "tl"),
    ("Darwin", 130.841674, -12.460714, "tr"),
    ("Townsville", 146.824035, -19.256701, "br"),
    ("Alice\nSprings", 133.882141, -23.697349, "tr"),
    ("Brisbane", 153.023071, -27.469287, "bl"),
    ("Adelaide", 138.600769, -34.928726, "br"),
    ("Newcastle", 151.781616, -32.928012, "tr"),
    ("Hobart", 147.329406, -42.882002, "bl"),
    ("Karratha", 116.847839, -20.738134, "tr"),
    ("Cairns", 145.772094, -16.920194, "tl"),
    ("Mount\nIsa", 139.493408, -20.727859, "tl"),
    ("Geraldton", 114.614868, -28.770066, "tl"),
    ("Kalgoorlie", 121.473083, -30.746556, "tr"),
    ("Rockhampton", 150.512695, -23.377556, "bl"),
    ("Armidale", 151.666259, -30.514949, "bl"),
    ("Gold\nCoast", 153.415832, -28.001676, "br"),
    ("Mandurah", 115.72174, -32.530605, "br"),
    ("Albany", 117.8833, -35.025498, "tr"),
    ("Bendigo", 144.283447, -36.75869, "bl"),
    ("Broken\nHill", 141.451721, -31.966143, "tl"),
    ("Whyalla", 137.584533, -33.0386, "tl"),
    ("Griffith", 146.054992, -34.286722, "bl"),
    ("Dubbo", 148.60382, -32.247651, "bl"),
    ("Wangaratta", 146.324157, -36.357163, "tr"),
    ("Orange", 149.098205, -33.282323, "tr"),
]

# Only the Northern Territory gets stripes. Every other value has to be named too.
other_states = [
    "Australian Capital Territory",
    "New South Wales",
    "Other Territories",
    "Queensland",
    "South Australia",
    "Tasmania",
    "Victoria",
    "Western Australia",
]

chart = dw.ChoroplethMap(
    title="Most of Australia's oldest communities are in the southeast",
    intro="Share of the population aged 75 or older, by local government areas, 2019 estimates.",
    source_name="Australian Bureau of Statistics",
    source_url="https://www.abs.gov.au/statistics/people/population/regional-population-age-and-sex/latest-release",
    data=df,
    basemap="australia-lga-2018",
    basemap_key="LGA_NAME18",
    key_column="LGA name",
    value_column="75 or older",
    color_scale=dw.MapColorScale(
        colors=[
            "#fbe6c5",
            "#f5ba98",
            "#ee8a82",
            "#dc7176",
            "#c8586c",
            "#9c3f5d",
            "#70284a",
        ],
        # Spreads the colors by where the values cluster
        interpolation="natural-9",
    ),
    color_legend=dw.MapColorLegend(
        title="Share of the population aged 75 or older",
        format="0.[0]%",
        position="inside-left-bottom",
        interactive=True,
    ),
    place_labels=[
        dw.MapPlaceLabel(
            text=name,
            longitude=lon,
            latitude=lat,
            align=align,
            kind="capital" if name == "Canberra" else "point",
        )
        for name, lon, lat, align in places
    ],
    pattern_column="States",
    patterns=dw.MapPatterns(
        opacity=19,
        color="greyscale-3",
        styles={
            "Northern Territory": dw.MapPattern(gap=5),
            **dict.fromkeys(other_states),
        },
    ),
    pattern_legend=dw.MapPatternLegend(position="inside-left-top"),
    # On a map, x is the longitude and y is the latitude
    text_annotations=[
        dw.TextAnnotation(
            text="Only <b>2.4%</b> of the population in the Northern Territory is 75 years or older...",
            x=129.849,
            y=-16.324,
            width=19.0625,
            outline=False,
            show_mobile=False,
            mobile_fallback=True,
        ),
        dw.TextAnnotation(
            text="...but <b>6.9%</b> of the population in Victoria.",
            x=142.54,
            y=-38.12,
            dx=-31,
            dy=67,
            width=25.833,
            align="br",
            outline=False,
            show_mobile=False,
            mobile_fallback=True,
            # A circle marks the spot the second note is about
            connector_line=dw.ConnectorLine(
                circle=True, arrow_head=False, target_padding=0
            ),
        ),
    ],
    inset_map=dw.MapInset(position="top-right", size=91, offset_x=0, offset_y=0),
    tooltip_title="{{ lga_name }}<br>{{ states }}",
    tooltip_body='<big><big><big>{{ FORMAT(_75_or_older, "0.[0]%") }}</big></big></big> of the population<br>is 75 years old or older.',
    zoomable=True,
    max_map_height=2000,
)

chart.create()
