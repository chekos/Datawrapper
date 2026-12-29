"""Unemployment rate in Thuringia, April 2021

A map colors each district of the German state of Thuringia by its unemployment rate. A symbol from the data labels each district to show how the rate compares with a year earlier.

Original: https://datawrapper.dwcdn.net/Of1q6/
Shows: symbols, color key, custom colors, notes
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/thuringia-unemployment.csv",
    sep=";",
    # Keeps numbers as written, so 8 does not become 8.0
    dtype=str,
)

chart = dw.ChoroplethMap(
    title="Unemployment rate in Thuringia, April 2021",
    # The color legend's heading already says what the map shows
    hide_title=True,
    notes="▲ = higher unemployment rate than in April 2020. ▼ = lower unmeployment rate. ■ = same.",
    source_name="Bundesagentur für Arbeit",
    source_url="https://statistik.arbeitsagentur.de/SiteGlobals/Forms/Suche/Einzelheftsuche_Formular.html;jsessionid=93A4DD33574A8E10C457B9038D041CEF?nn=1610104&topic_f=gemeinde-arbeitslose-quoten",
    data=df,
    basemap="germany-thuringa-kreise-2020",
    basemap_key="ags_num",
    key_column="Kreis",
    value_column="April 2021",
    # The column of ▲, ▼ and ■ symbols
    label_column="label",
    # Draw every symbol, even where two come close
    avoid_label_overlap=False,
    color_scale=dw.MapColorScale(
        mode="continuous",
        interpolation="equidistant",
        colors=["#feede3", "#fccaca", "#f99cb4", "#f35f8f", "#eb428f"],
    ),
    color_legend=dw.MapColorLegend(
        title="Unemployment rate in Thuringia, Germany, April 2021",
        show_title=True,
        format="0.[0]%",
        position="inside-right-top",
        size=170,
        interactive=True,
    ),
    tooltip_enabled=False,
)

chart.create()
