"""Since 2023, I have been reading around the world

A world map colors each country by the reading status of a book from it, and stripes mark
a second fact: which countries were already covered before 2023. Hovering over a country
opens a tooltip about the book.

Original: https://datawrapper.dwcdn.net/xbtc4/
Shows: custom colors, color key, patterns, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/books-read.csv",
    # "NA" is Namibia's country code, not a missing value
    keep_default_na=False,
    na_values=[""],
    # Keep "true" and "false" as text, so the patterns below can name them
    dtype={"read": "str", "beforeResolution": "str"},
)

# The left border of the book title takes the color of its status
tooltip = """<i style="font-size:16px;border-left:6px solid {{ status == 'Read' ? '#4AA3C9' : '' }}{{ status == 'Reading at the moment' ? '#2C4B6E' : '' }}{{ status == 'On reading list' ? '#FBEA9E' : '' }}{{ status == 'Unfinished' ? '#BDE9EA' : '' }}">&nbsp;{{ book }}</i>
<br>
<span style="font-size:13px;">by {{ writer }}, {{ name }}</span>
<br>
<hr style="border-color: #bebebe;"/>
{{ description }}
<br>
<a href="{{ goodreadslink }}" style="line-height:1.8em;">📚 Read more on Goodreads</a>"""

chart = dw.ChoroplethMap(
    title="Since 2023, I have been reading around the world",
    intro="Hover over each country to learn which book I read.\nFor countries from which I've read multiple books, I highlighted a book that I remember especially fondly. ",
    notes="* That is, as far as I can remember. I might have stumbled upon the occasional author from a different country when devouring the local library as a kid —  but that is definitely where the majority came from.",
    byline="Erle Monfils",
    data=df,
    basemap="world-2019",
    basemap_key="ISO_2",
    key_column="code",
    value_column="status",
    color_scale=dw.MapColorScale(
        category_colors={
            "Reading at the moment": "#204c71",
            "Read": "#08a5cd",
            "Unfinished": "#b1ebeb",
            "On reading list": "#ffe993",
        },
        category_order=[
            "Reading at the moment",
            "Read",
            "Unfinished",
            "On reading list",
        ],
        category_labels={
            "Read": "Finished reading",
            "Unfinished": "Did not finish",
            "On reading list": "Planning to read",
        },
    ),
    color_legend=dw.MapColorLegend(
        position="inside-left-bottom", orientation="vertical"
    ),
    # Stripes show a second fact on top of the colors
    pattern_column="beforeResolution",
    patterns=dw.MapPatterns(
        opacity=100,
        color="greyscale-1",
        styles={
            "true": dw.MapPattern(label="Countries I'd covered before 2023*"),
            "false": None,
        },
    ),
    # Wide enough to keep the stripes' label on one line
    pattern_legend=dw.MapPatternLegend(size=300),
    # Puts the stripes' key under the color key
    combined_legend_orientation="vertical",
    tooltip_title="",
    tooltip_body=tooltip,
    zoomable=True,
)

chart.create()
