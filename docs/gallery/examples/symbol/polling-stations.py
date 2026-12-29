"""Polling stations in New York City, 2018

Each dot is a polling station, colored by borough. Nearby stations are gathered into
larger circles that count them, which shows how clustering works.

Original: https://datawrapper.dwcdn.net/dxv2q/
Shows: clusters, color key, custom colors, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/polling-stations.csv",
    sep=";",
    keep_default_na=False,
    na_values=[""],
)

chart = dw.SymbolMap(
    title="Polling stations in New York City, 2018",
    notes="Some polling stations were omitted due to incomplete data (n=1106).",
    source_name="NYC Open Data",
    source_url="https://data.cityofnewyork.us/City-Government/Voting-Poll-Sites/mifw-tguq",
    data=df,
    basemap="us-nyc-boros",
    latitude_column="Lat",
    longitude_column="Lon",
    color_column="Borough",
    color_scale=dw.MapColorScale(
        category_colors={
            "Bronx": "#c71e1d",
            "Queens": "#9ba503",
            "Brooklyn": "#1d81a2",
            "Manhattan": "#43b8d3",
            "Staten Island": "#fcb001",
        },
        # The order and names used in the color key
        category_order=["Bronx", "Manhattan", "Brooklyn", "Queens", "Staten Island"],
        category_labels={"Bronx": "The Bronx"},
    ),
    color_legend=dw.MapColorLegend(
        position="inside-left-top",
        orientation="vertical",
        interactive=True,
    ),
    fixed_size=8,
    symbol_opacity=0.9,
    blend_multiply=True,
    symbol_stroke=dw.MapSymbolStroke(mode="same", opacity=1),
    # Circles that do not overlap, each taking the color of its first station
    clustering=dw.MapClustering(
        kind="noverlap",
        color_aggregation="first",
        size=32,
        iterations=5,
        show_count=True,
    ),
    cluster_tooltip=dw.MapClusterTooltip(
        sticky=True,
        body="In this part of <b>{{ first.borough }}</b>, one could find <b>{{ LENGTH(symbols) }}</b> polling stations.",
    ),
    tooltip_enabled=True,
    tooltip_body="<b>{{ site_name }}</b><br>{{ borough }}",
    tooltip_sticky=True,
    zoomable=True,
    max_map_height=714,
    map_padding=4.9,
    outlines=False,
)

chart.create()
