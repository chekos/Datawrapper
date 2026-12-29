"""Territorial claims in Antarctica

A map colors each sector of Antarctica by the country that claims it, using one color per
name. The same column writes each claimant's name on its sector.

Original: https://datawrapper.dwcdn.net/Dgj6o/
Shows: custom colors, color key
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/antarctic-claims.csv",
    sep=";",
)

# The order here is the order of the color key
colors = {
    "UK": "#f25a48",
    "Chile": "#18a1cd",
    "France": "#ffcb76",
    "Norway": "#fed9e0",
    "Australia": "#aad1d2",
    "unclaimed": "#e0e0e0",
    "New Zealand": "#5db5a1",
    "Argentine - UK": "#de995c",
    "Chile - Argentina": "#90b5a5",
    "Argentine - Chile - UK": "#d8b090",
}

chart = dw.ChoroplethMap(
    title="Territorial claims in Antarctica",
    byline="Anna Thieme",
    data=df,
    basemap="antarctica",
    # The kind of name in the ID column, as this base map calls it
    basemap_key="sovereignt",
    key_column="ID",
    value_column="ID",
    label_column="ID",
    color_scale=dw.MapColorScale(category_colors=colors, category_order=list(colors)),
    color_legend=dw.MapColorLegend(
        title="Sectors claimed <br> by country",
        position="inside-left-bottom",
        orientation="vertical",
        size=178,
    ),
    tooltip_title="{{ id }}",
    tooltip_body="",
)

chart.create()
