"""Which European cities have gotten warmer...and which ones have gotten hotter

Circles sized by population mark European cities and are colored by how much they have warmed. A note points to Minsk.

Original: https://datawrapper.dwcdn.net/RwEQC/
Shows: symbols, color key, notes, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/european-warming.csv",
    sep=";",
    # Only blank cells are missing values
    keep_default_na=False,
    na_values=[""],
    dtype={"regionalwarming": "str"},
)

chart = dw.SymbolMap(
    title="Which European cities have gotten warmer...and which ones have gotten hotter",
    intro="The map shows the regional warming since 1960, for selected European cities, as calculated by Berkeley Earth. The temperature change appears in °C / century: For all shown cities, Berkeley Earth doesn't compare the average temperature of only 1960 with the average temperature of only 2018, but the average temperatures calculated over a century. ",
    source_name="Berkely Earth",
    source_url="http://berkeleyearth.lbl.gov/city-list/",
    data=df,
    basemap="europe",
    latitude_column="Lat",
    longitude_column="Lon",
    size_column="population",
    color_column="regionalwarming",
    symbol_opacity=0.9,
    blend_multiply=True,
    max_size=30,
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    color_scale=dw.MapColorScale(
        colors=["#fcfcbe", "#fdc78d", "#fb8d67", "#e45563", "#ac337b"],
        # Without this the words under the key are not shown
        mode="continuous",
        interpolation="natural-9",
        range_min=1,
        range_max=3.5,
    ),
    color_legend=dw.MapColorLegend(
        title="Warming since 1960 in °C per century",
        show_title=True,
        size=159,
        labels="custom",
        label_min="1°C",
        # The scale has no middle value, which moves the top label out of view. Saying
        # it here as well draws it at the right end
        label_center="3.5°C",
        label_max="3.5°C",
        position="inside-right-top",
        interactive=True,
    ),
    size_legend=dw.MapSizeLegend(
        title="Population",
        show_title=True,
        title_position="above",
        position="inside-left-top",
        values=[500_000, 1_000_000, 2_500_000, 5_000_000],
        values_setting="custom",
        label_position="right",
    ),
    text_annotations=[
        dw.TextAnnotation(
            text="<b>Minsk</b> in Belarus saw one of the biggest temperature increases since 1960: <b>3.3°C/century.</b>",
            x=27.54,
            y=53.826,
            dx=7,
            dy=-146,
            size=12,
            width=22.5,
            outline=False,
            mobile_fallback=True,
            connector_line=dw.ConnectorLine(type="curveRight"),
        ),
    ],
    zoomable=True,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="{{ city }}, {{ country }}",
    tooltip_body="This city got <br><b><big><big>{{ regionalwarming }}°C warmer</b></big></big><br> since 1960, <br>plus or minus {{ confidence }}°C.",
)

chart.create()
