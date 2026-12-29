"""Minimum wage as defined by the state

A map colors each U.S. state by its minimum wage and stripes the states where the wage depends on a condition. Place labels name large cities and a text note marks states without a law.

Original: https://datawrapper.dwcdn.net/hCywk/
Shows: patterns, place labels, notes, tooltips, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/minimum-wage.csv",
    sep="\t",
    # Keeps amounts as written, so the tooltip says $16.00 rather than $16.0
    dtype=str,
)

# Name, longitude, latitude, the side of the dot for the name, and the kind of dot
cities = [
    ("Seattle", -122.33, 47.60, "br", "point"),
    ("Washington\nD.C.", -77.04, 38.89, "bl", "capital"),
    ("Los Angeles", -118.25, 34.05, "tr", "point"),
    ("New York", -73.98, 40.73, "tl", "point"),
    ("Chicago", -87.63, 41.88, "tl", "point"),
    ("Houston", -95.37, 29.75, "tl", "point"),
    ("Denver", -104.99, 39.74, "br", "point"),
]
place_labels = [
    dw.MapPlaceLabel(text=name, longitude=lon, latitude=lat, align=align, kind=kind)
    for name, lon, lat, align, kind in cities
]

chart = dw.ChoroplethMap(
    title="Minimum wage as defined by the state",
    # The color legend's heading already says what the map shows
    hide_title=True,
    source_name="USA Facts",
    source_url="https://usafacts.org/articles/minimum-wage-america-how-many-people-are-earning-725-hour/",
    data=df,
    basemap="us-states",
    basemap_key="NAME",
    key_column="State",
    value_column="Minimum wage",
    color_scale=dw.MapColorScale(
        mode="continuous",
        interpolation="equidistant",
        colors=[
            "#f9ddda",
            "#f2b9c4",
            "#e597b9",
            "#ce78b3",
            "#ad5fad",
            "#834ba0",
            "#573b88",
        ],
    ),
    color_legend=dw.MapColorLegend(
        title="Minimum wage as defined by the state",
        show_title=True,
        format="$0",
        position="below",
        size=263,
        interactive=True,
        enabled=True,
    ),
    pattern_column="Conditions",
    patterns=dw.MapPatterns(
        opacity=41,
        styles={
            "Number of employees": dw.MapPattern(gap=4),
            "Revenue/sales of the employer": dw.MapPattern(
                direction="diagonal-down", width=3, label="Revenue/sales"
            ),
            "Other conditions": None,
        },
        order=["Number of employees", "Revenue/sales of the employer"],
    ),
    pattern_legend=dw.MapPatternLegend(
        title="Conditions", show_title=True, interactive=True, size=170
    ),
    place_labels=place_labels,
    # One note stands in for the gray states
    text_annotations=[
        dw.TextAnnotation(
            text="No state minimum wage law",
            x=-88.08,
            y=32.95,
            width=10,
            align="mc",
            size=12,
            color="#727272",
            outline=False,
            mobile_fallback=True,
        ),
    ],
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="{{ state }}",
    tooltip_body="<big><big>${{ minimum_wage }}</big></big> \n\nminimum wage {{ notes }}",
)

chart.create()
