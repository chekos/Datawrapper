"""Students in Germany: Where they live, how many they are

Hexagons mark German cities, sized by their number of students and colored by the share
of residents who study. It shows a continuous color scale and a size legend.

Original: https://datawrapper.dwcdn.net/zw1Ms/
Shows: symbols, color key, custom colors, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/german-students.csv",
    sep=";",
    dtype={"Lon": "str"},
)

chart = dw.SymbolMap(
    title="Students in Germany:Where they live, how many they are.",
    intro="There were 2.807.000 students in Germany in 2016. Where were they based, and which cities have the highest share of students? <b>The size of the circle represents the number of students in these cities. The darker the circle, the higher the share of students.</b>",
    source_name="Eurostat 2016",
    source_url="https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Statistics_on_European_cities/de#Bildung_und_Besch.C3.A4ftigung",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    basemap="germany-states",
    latitude_column="Lat",
    longitude_column="Lon",
    size_column="students",
    color_column="percent",
    symbol_shape="hexagon",
    max_size=48,
    symbol_opacity=0.9,
    # Darkens the places where symbols overlap
    blend_multiply=True,
    symbol_stroke=dw.MapSymbolStroke(color="#000000", opacity=1),
    color_scale=dw.MapColorScale(
        colors=[
            dw.ColorStop(color="#b9f59c", position=0),
            dw.ColorStop(color="#326A80", position=0.6),
            dw.ColorStop(color="#294154", position=0.997),
        ],
        range_min=0.1,
        range_max=44.8,
    ),
    color_legend=dw.MapColorLegend(
        title="Share of students",
        format="0%",
        position="inside-right-top",
        size=100,
    ),
    size_legend=dw.MapSizeLegend(
        title="students",
        position="inside-left-top",
        layout="stacked",
        # Hand-picked sizes to show in the legend
        values_setting="custom",
        values=[20000, 50000, 150000],
        label_position="below",
        title_position="below",
        title_width=215,
    ),
    tooltip_body='<table>\n  <tr>\n    <td>Population: &emsp; </td>\n    <td>Students:</td>\n  </tr>\n  <tr>\n    <td><b>{{ FORMAT(pop, "0,0") }}</b></td>\n  </b>\n    <td><b>{{ FORMAT(students, "0,0") }}</b></td></tr>\n</table>\n<hr>\n<big><b>{{ percent }}% of the population are students.</big></b>',
    tooltip_title="<big>{{ title }}</big>",
    tooltip_enabled=True,
    tooltip_sticky=True,
    zoomable=True,
    max_map_height=650,
)

chart.create()
