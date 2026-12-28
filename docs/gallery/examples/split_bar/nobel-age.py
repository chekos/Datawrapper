"""Economists get their Nobel Prizes later, physicists earlier

Side-by-side bars count prize winners in each age group for three of the prizes. Text notes point out the unusual ages.

Original: https://datawrapper.dwcdn.net/v9jvW/
Shows: small multiples, notes, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/nobel-age.csv",
    sep="\t",
)
# Keep the age groups, which have no heading, and three of the six prizes
df = df.rename(columns={"Unnamed: 0": "Age"})
df = df[["Age", "Economics", "Physics", "Peace"]]

# Each note sits in one panel, named twice: by its column and by its plot
note = partial(
    dw.SplitBarTextAnnotation,
    size=13,
    outline=False,
    mobile_fallback=True,
)

chart = dw.SplitBarChart(
    title="Economists get their Nobel Prizes later, physicists earlier",
    intro="Age of Nobel Prize laureates when awarded. Organizations are excluded from Nobel Peace Prize winners.",
    source_name="nobelprize.org",
    source_url="https://www.nobelprize.org/prizes/",
    data=df,
    independent_scales=True,
    color_by_column=True,
    color_category={"Economics": "#aa7342", "Physics": "#6d0000", "Peace": "#ba4129"},
    background=True,
    thick_bars=True,
    value_label_format="0",
    space_between_cols=11,
    text_annotations=[
        note(
            column="Economics",
            plot="Economics",
            x=9.6,
            row_index=3,
            row_offset=-3,
            width=65.9,
            align="bl",
            text="So far, all but one Nobel Prize-winning economist have been <b>older than 50</b>.",
        ),
        note(
            column="Peace",
            plot="Peace",
            x=6,
            row_index=0,
            row_offset=0,
            dx=26,
            dy=-5,
            width=60.1,
            connector_line=dw.ConnectorLine(),
            text="Activist <b>Malala Yousafzai</b> won the Nobel Peace Prize at the age of 17.",
        ),
    ],
)

chart.create()
