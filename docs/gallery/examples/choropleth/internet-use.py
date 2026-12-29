"""Share of people using the internet

A map where each country is a square, colored in five steps by the share of its people who
use the internet. Text notes name four of the countries.

Original: https://datawrapper.dwcdn.net/TNscZ/
Shows: notes, custom colors, color key, tooltips
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/internet-use.csv",
    sep=";",
)

# Bold names that sit on the three biggest squares, with no line to them
name_on_square = partial(
    dw.TextAnnotation,
    bold=True,
    size=13,
    align="mc",
    outline=False,
)

chart = dw.ChoroplethMap(
    title="Share of people using the internet",
    intro='2015 survey estimating the share of the populations who has used the Internet in "the last 3 months" (via a computer, mobile phone, personal digital assistant, games machine, digital TV etc.). The bigger the square, the bigger the population of a country.',
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/internet",
    byline="Lisa Charlotte Rost, Datawrapper",
    data=df,
    # Every country is a square sized by its population
    basemap="worldmap-square",
    basemap_key="id",
    key_column="code",
    value_column="internet usage",
    color_scale=dw.MapColorScale(
        colors=["#c13e2e", "#fb8171", "#e9e0c8", "#7cb5c0", "#00768d"],
        mode="discrete",
        stops="pretty",
        stop_count=5,
    ),
    color_legend=dw.MapColorLegend(
        labels="ruler", format="0%", size=290, position="above", interactive=True
    ),
    # On a map, x is the longitude and y is the latitude
    text_annotations=[
        dw.TextAnnotation(
            text="Brazil",
            x=-60.65,
            y=-28.75,
            width=5.28,
            mobile_fallback=True,
            dx=42,
            dy=-49,
            outline=False,
            connector_line=dw.ConnectorLine(type="curveRight"),
        ),
        name_on_square(text="U.S.", x=-68.50, y=18.35, width=9.74),
        name_on_square(text="India", x=45.05, y=-11.80, width=20.52),
        name_on_square(text="China", x=60.13, y=26.69, width=20.87),
    ],
    tooltip_title="{{ country }}",
    tooltip_body="<big><b>{{ internet_usage }}%</b></big><br> \nof individuals used<br>\nthe internet in 2015.",
    zoomable=True,
    zoom_button_position="bl",
    max_map_height=424,
    map_align="right",
)

chart.create()
