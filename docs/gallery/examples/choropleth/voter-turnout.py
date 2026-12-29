"""Voter turnout at latest elections in Europe

A map colors European countries by turnout, from red through a pale middle color at 70% to green. Labels built with pandas give names and figures where there is room.

Original: https://datawrapper.dwcdn.net/wU0e3/
Shows: value labels, color key, custom colors, tooltips, notes
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/voter-turnout.csv",
    sep=";",
)

# A label for each country, with a few names shortened or left off
names = df["country"].replace(
    {"Czech Republic": "Czech Rep.", "United Kingdom": "U.K."}
)
df["map_label"] = names + "<br>" + df["turnout"].map("{:g}%".format)
df.loc[df["country"] == "Malta", "map_label"] = ""

# Each color and where it sits on the scale, from 0 (lowest) to 1 (highest)
colors = {
    "#c71e1d": 0,
    "#ff7f67": 0.221,
    "#ffc3a5": 0.387,
    "#faf6ea": 0.5,
    "#008c97": 0.799,
    "#006964": 1,
}

chart = dw.ChoroplethMap(
    title="Voter turnout at latest elections in Europe",
    intro="Countries with a <b>higher turnout (green) and a lower turnout (red) than the EU28 average (68%)</b> at their last national elections. In comparison, the turnout at the US election 2016 was 61.4%.",
    notes="The calculation of the EU average is by EUROSTAT from 2014 and based on parliamentary elections for all countries, except for Cyprus (only presidential elections), France, Portugal and Romania (both parliamentary and presidential elections). We colored these countries accordingly.",
    source_name="parties-and-elections.eu",
    source_url="http://www.parties-and-elections.eu/",
    byline="Lisa Charlotte Rost, Datawrapper",
    data=df,
    basemap="europe",
    basemap_key="ADMIN",
    key_column="country",
    value_column="turnout",
    label_column="map_label",
    color_scale=dw.MapColorScale(
        mode="continuous",
        colors=[dw.ColorStop(color=c, position=p) for c, p in colors.items()],
        interpolation="quantiles-3",
        range_min=40,
        range_center=70,
        range_max=90,
    ),
    color_legend=dw.MapColorLegend(
        format="%",
        position="inside-right-top",
        orientation="vertical",
        size=132,
        interactive=False,
    ),
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="{{ country }}",
    tooltip_body='had a turnout of <b>{{ turnout }}%</b> at their last national election, which happened in <b>{{ FORMAT(year_of_last_election, "YYYY") }}</b>.',
    zoomable=True,
)

chart.create()
