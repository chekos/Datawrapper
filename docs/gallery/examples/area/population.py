"""Europe and Asia lose population share, Africa gains

Stacked areas show each part of the world's share of its population from 1950 to 2100. A shaded range darkens the projected years and text notes name the areas.

Original: https://datawrapper.dwcdn.net/cImRg/
Shows: notes, highlighted ranges, custom colors, color key
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/area/population.csv",
    sep="\t",
)
df = df.rename(columns={"Unnamed: 0": "X.1"})

# Text placed directly on the areas, wrapped only where a line break says so
label = partial(
    dw.StoredConnectorTextAnnotation,
    width=None,
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

chart = dw.AreaChart(
    title="Europe and Asia lose population share, Africa gains",
    intro="<strong>Share of the world population, of all continents</strong>, in 1950, 2017, 2030, 2050 and 2100, according to the UN World Population Prospect from 2017.",
    source_name="UN World Population Prospects, 2017",
    source_url="https://esa.un.org/unpd/wpp/Publications/Files/WPP2017_KeyFindings.pdf",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # Draw Asia and Oceania as one area
    computed_columns=[
        dw.ComputedColumn(name="Asia and Oceania", formula="asia + oceania")
    ],
    # The file has one row per region; the chart needs one column per region
    transformations=dw.Transform(
        transpose=True,
        # Hide the two that were added together
        column_format=[
            dw.ColumnFormat(column="Asia", ignore=True),
            dw.ColumnFormat(column="Oceania", ignore=True),
        ],
    ),
    color_category={
        "Africa": "#d62728",
        "Latin America and the Caribbean": "#dfd8c9",
        "Northern America": "#c9c2b3",
        "Europe": "#ffd500",
        "Asia and Oceania": "#ffbf57",
    },
    # Slightly see-through, so the shading behind shows the projected years
    area_opacity=0.95,
    area_separator_color="background",
    interpolation="monotone-x",
    plot_height_fixed=550,
    x_grid_format="YYYY",
    y_grid_format="0%",
    y_grid="ticks",
    tooltip_number_format="0,0.[00]",
    range_annotations=[
        dw.RangeAnnotation(x0=2016.9, x1=2100, color="#000000", opacity=100),
    ],
    text_annotations=[
        label(
            text="Share of world population <br/>that lives in Asia",
            x=1954.3,
            y=97.3,
            size=15,
            color="#525252",
        ),
        label(text="Projection<br/>", x=2021, y=97, size=13, color="#707070"),
        label(
            text="...in Europe",
            x=1954.3,
            y=31.3,
            align="bl",
            size=15,
            color="#777777",
        ),
        label(
            text="...in Africa",
            x=1954.5,
            y=3.6,
            dx=1,
            align="bl",
            size=16,
            bold=True,
            color="#ffffff",
        ),
        label(
            text="↑<br/>43%<br/>in 2100<br/>↓",
            x=2098.3,
            y=77.9,
            align="mr",
            size=12,
            color="#ffffc4",
        ),
        label(
            text="↑<br/>40%<br/>in 2100<br/>↓",
            x=2098.3,
            y=20,
            align="mr",
            size=13,
            color="#ff9e87",
        ),
    ],
)

chart.create()
