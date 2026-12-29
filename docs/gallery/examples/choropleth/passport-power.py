"""Passports, power, and mobility

A world map colors each country by a count of the destinations open to holders of its passport. Stripes mark the Schengen Area, curved lines point to two countries and the tooltip draws small bars.

Original: https://datawrapper.dwcdn.net/4h3Yh/
Shows: patterns, notes, tooltips, custom colors
Differs: The original colors the map by visa-free travel alone, although its key, intro and notes count visas on arrival and e-visas too. This one is colored by the number they describe.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/passport-power.csv"
)


# One bar in the tooltip. The count moves outside bars too short to hold it.
def tooltip_bar(label: str, count: str, share: str, color: str = "#01665e") -> str:

    def number(text_color: str) -> str:
        return (
            f"CONCAT(\"<span style='color:{text_color}; font-weight:bold; font-size:10px; "
            f"margin:0px 5px;'>\", FORMAT({count}, '0'), \"</span>\")"
        )

    return f"""
    <div style='margin-top:5px; margin-bottom:2px;'>{label}</div>
    <div style='background:#F2F2F2; width:150px; height:12px; display:flex; align-items:center;'>
        <div style='display:flex; align-items:center; background:{color}; height:100%; width:{{{{ FORMAT({share}, "0%") }}}}'>
            {{{{ {count} >= 22 ? {number("white")} : "" }}}}
        </div>
        {{{{ {count} < 22 ? {number("black")} : "" }}}}
    </div>"""


tooltip = "".join(
    [
        "<u><big>Citizens of <b>{{ UPPER(country_full_name) }}</b></u></big>\n<div>",
        tooltip_bar(
            "Can travel <b>visa free</b>",
            "visa_free_plus_days",
            "visa_free_plus_days_percent",
        ),
        tooltip_bar(
            "Can travel with <b>visa on arrival</b>",
            "visa_on_arrival",
            "visa_on_arrival_percent",
        ),
        tooltip_bar("Can travel with <b>e-visa</b>", "e_visa", "e_visa_percent"),
        tooltip_bar(
            "<b>Visa required</b>",
            "visa_required",
            "visa_required_percent",
            color="#8c510a",
        ),
        "\n</div>",
    ]
)

# The two notes share a style: a circle around the country and a curved line to it
note = partial(
    dw.TextAnnotation, size=12, align="mc", outline=False, mobile_fallback=True
)
line = partial(
    dw.ConnectorLine,
    circle=True,
    arrow_head=False,
    inherit_color=True,
    target_padding=0,
)

chart = dw.ChoroplethMap(
    title="Passports, power, and mobility",
    intro="Number of foreign countries that holders of each country's passport can travel to <b>visa-free,</b> with <b>visa on arrival,</b> or with <b>e-visa</b>.",
    notes="<b>Visa on arrival</b> and <b>e-visas</b> (electronic travel authorizations or visa waivers) are combined with visa-free travel for their relative simplicity compared to formal visa application processes. Data as of August 3, 2024.",
    source_name="Passport Index, via Ilya Ilyankou",
    source_url="https://github.com/ilyankou/passport-index-dataset/blob/master/README.md",
    byline="Ceren Dolma",
    language="en-GB",
    data=df,
    basemap="world-2019",
    basemap_key="DW_STATE_CODE",
    key_column="Country",
    value_column="All But Visa Required",
    color_scale=dw.MapColorScale(
        mode="continuous",
        interpolation="equidistant",
        # Halfway from 71 to 181. The colors stay the same, and naming the middle keeps
        # the last legend label at the end of the color bar.
        range_center=126,
        colors=[
            "#8c510a",
            "#d8b365",
            "#f6e8c3",
            "#f5f7ea",
            "#c7eae5",
            "#5ab4ac",
            "#01665e",
        ],
    ),
    color_legend=dw.MapColorLegend(
        enabled=True,
        labels="custom",
        label_min="71",
        # Left blank, or the word "medium" is printed under the middle of the bar
        label_center="",
        label_max="181 destinations",
        position="above",
        size=300,
        interactive=True,
    ),
    pattern_column="Schengen Area",
    patterns=dw.MapPatterns(
        styles={"Yes": dw.MapPattern(), "Schengen Area": dw.MapPattern(), "No": None}
    ),
    pattern_legend=dw.MapPatternLegend(interactive=True),
    text_annotations=[
        note(
            text="<b>United Arab \nEmirates</b> \nMost visa-free \ndestinations",
            x=54.31,
            y=23.71,
            dx=63,
            dy=81,
            width=12.9,
            color="#01665e",
            connector_line=line(type="curveLeft", circle_radius=8),
        ),
        note(
            text="<b> Syria</b> \nFewest visa-free \ndestinations",
            x=38.35,
            y=35.13,
            dx=-104,
            dy=110,
            width=12.4,
            color="#531f01",
            connector_line=line(type="curveRight", circle_radius=10),
        ),
    ],
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="",
    tooltip_body=tooltip,
    zoomable=True,
    crop_padding=0,
)

chart.create()
