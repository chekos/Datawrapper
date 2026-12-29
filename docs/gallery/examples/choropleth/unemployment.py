"""Unemployment rate, March 2020

A map colors each U.S. state by its unemployment rate. Labels taken from the data give each state's name and rate, on two lines.

Original: https://datawrapper.dwcdn.net/9DbUV/
Shows: value labels, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/unemployment.csv",
    sep=";",
    # Keeps numbers as written, so 6 does not become 6.0
    dtype=str,
)

chart = dw.ChoroplethMap(
    title="Unemployment rate, March 2020",
    # The color legend's heading already says what the map shows
    hide_title=True,
    source_name="BLS",
    source_url="https://www.bls.gov/",
    data=df,
    basemap="us-states",
    basemap_key="NAME",
    key_column="state",
    value_column="unemployment March 2020",
    # Each label is a name and a rate split by <br>
    label_column="label+value",
    color_scale=dw.MapColorScale(
        mode="continuous",
        interpolation="equidistant",
        colors=[
            "#ffe89f",
            "#fec691",
            "#f9a485",
            "#f2817a",
            "#e65c71",
            "#d6336c",
            "#ba0071",
        ],
        range_min=2.2,
        range_max=6.9,
    ),
    color_legend=dw.MapColorLegend(
        title="Unemployment rate, March 2020",
        show_title=True,
        format="0.[0]%",
        position="inside-right-top",
        offset_x=10,
        size=129,
        interactive=False,
    ),
    tooltip_enabled=False,
    zoomable=True,
    hide_region_borders=True,
)

chart.create()
