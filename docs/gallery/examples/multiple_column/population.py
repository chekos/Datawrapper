"""Population of the largest cities

One small column chart per city, sorted and annotated, with projections to 2035.

Original: https://datawrapper.dwcdn.net/ZEBmw/
Shows: small multiples, sorting, notes, highlighted ranges, custom colors
Differs: Each city gets its own scale instead of one shared scale, which also pushes the Paris note out of view.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_column/population.csv",
    sep="\t",
)

countries = {
    "Delhi": ("Delhi", "India"),
    "Dhaka": ("Dhaka", "Bangladesh"),
    "Lagos": ("Lagos", "Nigeria"),
    "Paris": ("Paris", "France"),
    "Tokyo": ("Tokyo", "Japan"),
    "Beijing": ("Beijing", "China"),
    "Mumbai (Bombay)": ("Mumbai", "India"),
    "New York-Newark": ("New York/Newark", "U.S."),
}


note = partial(
    dw.MultipleColumnTextAnnotation, size=13, color="#494949", mobile_fallback=True
)

chart = dw.MultipleColumnChart(
    title="Population of the world's largest cities, 1950 to 2035",
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/urbanization",
    data=df,
    # One small chart per city, with the city in bold and the country in gray
    panels=[
        dw.MultipleColumnPanel(
            column=column,
            title=f'{city}, <span style="color:gray; font-weight: normal;">{country}</span>',
        )
        for column, (city, country) in countries.items()
    ],
    sort=True,
    # Ask for one shared scale, so the cities can be compared
    independent_y_scales=False,
    # Pick out one year in every panel
    color_by_column=True,
    base_color="#c9a291",
    color_category={"2025": "#c71e1d"},
    y_grid="off",
    y_grid_format="0.[0]a",
    # A note belongs to one panel, named by `plot`
    text_annotations=[
        note(
            plot="Delhi",
            text='<b style="color:#b73229">2025 population:</b>\n34.7M',
            x="2023/07/14",
            y=33128000,
            align="tr",
            dx=-21,
            dy=-29,
            width=66,
            connector_line=dw.ConnectorLine(arrow_head=False, target_padding=0),
        ),
        note(
            plot="Delhi",
            text="Paris 2035",
            x="1947/07/03",
            y=16409000,
            color="#858585",
            width=37,
            outline=False,
        ),
        note(
            plot="Mumbai (Bombay)",
            text="Projection",
            x="2018/04/30",
            y=36224000,
            color="#858585",
            align="tr",
            dx=-21,
            dy=-8,
            width=37,
            outline=False,
        ),
        note(
            plot="Paris",
            text="Paris grew the most between 1851 to 1856 (by over 20%).",
            x="1947/10/03",
            y=43097000,
            width=66,
        ),
    ],
    range_annotations=[
        # Shade the projected years
        dw.MultipleColumnRangeAnnotation(
            plot="Mumbai (Bombay)",
            color="#888",
            opacity=18,
            x0="2018/01/01",
            x1="2037/07/02",
            y0=26626000,
            y1=27245000,
        ),
        # A dotted line at the level Paris is projected to reach in 2035
        dw.MultipleColumnRangeAnnotation(
            plot="Paris",
            type="y",
            display="line",
            stroke_type="dotted",
            color="#888",
            opacity=76,
            x0="2009/01/23",
            x1="2009/01/23",
            y0=11765000,
            y1=13623000,
        ),
    ],
)

chart.create()
