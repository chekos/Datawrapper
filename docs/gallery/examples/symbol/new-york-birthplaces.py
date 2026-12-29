"""An unusually shaped map of New York

Circles on a world map show how many New Yorkers were born in each country, colored by
whether that country is over- or underrepresented. It shows a two-way color scale.

Original: https://datawrapper.dwcdn.net/o9ZEU/
Shows: symbols, color key, custom colors, notes, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/new-york-birthplaces.csv",
    sep=";",
    keep_default_na=False,
    na_values=[""],
    dtype="str",
)

colors = [
    "#8c510a",
    "#d8b365",
    "#f6e8c3",
    "#e0e2d4",
    "#c7eae5",
    "#5ab4ac",
    "#01665e",
]

chart = dw.SymbolMap(
    title="An unusually shaped map of New York",
    intro="How many migrants each country sends to New York City — and who's punching above their weight. Based on 2019 Census Bureau estimates.",
    notes="A country's relative representation is its proportion of the migrant population in NYC divided by its proportion of the world population, on a logarithmic scale.",
    source_name="US Census Bureau",
    source_url="https://data.census.gov/cedsci/table?q=ACSDT1Y2019.B05006&g=312M500US356203651000&tid=ACSDT1Y2019.B05006&hidePreview=true&moe=false",
    byline="Rose Mintzer-Sweeney",
    data=df,
    basemap="world-2019",
    latitude_column="Lat",
    longitude_column="Lon",
    size_column="nyc_resident_population",
    color_column="overrepresentation_log_ratio",
    max_size=30,
    size_legend=dw.MapSizeLegend(enabled=False),
    symbol_opacity=1.0,
    blend_multiply=True,
    symbol_stroke=dw.MapSymbolStroke(color="#000000", opacity=0.25),
    # Evenly spaced colors, with the middle one at zero
    color_scale=dw.MapColorScale(
        # Without this the words under the key are not shown
        mode="continuous",
        colors=[dw.ColorStop(color=c, position=i / 6) for i, c in enumerate(colors)],
        range_min=-6,
        range_max=6,
        range_center=0,
    ),
    # Words under the ends of the key instead of numbers
    color_legend=dw.MapColorLegend(
        labels="custom",
        interactive=True,
        label_min="Under-<br>represented",
        label_center="",  # No word in the middle
        label_max="Over-<br>represented",
        position="above",
        size=272,
    ),
    text_annotations=[
        dw.StoredConnectorTextAnnotation(
            text="""No dot doesn't mean no people! Some countries are pooled into "Other Africa," "Other Asia."  And, like all surveys, this one is more likely to miss recent or undocumented immigrants""",
            x=-124.08,
            y=-5.95,
            dx=-69,
            dy=94,
            width=20,
            align="bl",
            size=10,
            color="#5e5e5e",
            outline=False,
            mobile_fallback=True,
            connector_line=dw.StoredConnectorLine(enabled=False),
        ),
    ],
    tooltip_body='<div style="font-weight:bold;font-size:14px">{{ country }}</div>\nBirthplace of <b>{{ FORMAT(nyc_resident_population, "0,0.[00]") }}</b> New Yorkers<hr>\n<table>\n  <tr>\n    <td><div style="width:{{ 1.75* pct_migrant_pop }}px; height:19px; background-color:{{ color_fill }}; color:white; padding:0px 0px 0px 0px; vertical-align:bottom; font-weight:bold; display:inline-block;"></div><div style="width:{{ 175-(1.75*pct_migrant_pop) }}px; height:15px; background-color:#F2F2F2; color:{{ color_text }}; vertical-align:bottom; padding:4px 4px 0px 4px; display:inline-block;"><b>{{ FORMAT(pct_migrant_pop, "0.00%") }}</b> of NYC immigrants </div></td>\n  </tr>\n  <tr>\n    <td><div style="width:{{ 1.75*home_pct_world }}px; height:19px; background-color:#bfbfbf; color:white; vertical-align:bottom; padding:0px 0px 0px 0px; font-weight:bold; display:inline-block;"></div><div style="width:{{ 175-(1.75*home_pct_world) }}px; height:15px; background-color:#F2F2F2; color:#595959; vertical-align:bottom; padding:4px 4px 0px 4px; display:inline-block;"><b>{{home_pct_world < 0.005 ? FORMAT(home_pct_world, "0.000%") : FORMAT(home_pct_world, "0.00%")}}</b> of world population</div></td>\n  </tr>\n</table>',
    tooltip_enabled=True,
    tooltip_sticky=True,
    zoomable=True,
    max_map_height=1089,
    map_padding=0,
    outlines=False,
)

chart.create()
