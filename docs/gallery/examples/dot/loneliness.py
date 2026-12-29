"""Loneliness by age

Dots show a loneliness score for each age group, with its lower and upper limits, in 2017 and in April 2020. A shaded line joins the limits.

Original: https://datawrapper.dwcdn.net/4UP9X/
Shows: grouping, shaded range, custom colors, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dot/loneliness.csv",
    sep="\t",
)
# The first column name in the file starts with a space
df.columns = df.columns.str.strip()

chart = dw.DotPlot(
    title="Loneliness by age",
    intro="Loneliness-index based on three question, by age group. 21,682 people in Germany were surveyed in 2017, and 3,471 Germans in April 2020. 0 = not lonely at all, 12 = highest possible loneliness. ",
    source_name="German Socio-Economic Panel (SOEP) / DIW Berlin",
    source_url="https://www.diw.de/documents/publikationen/73/diw_01.c.791307.de/diw_sp1087.pdf",
    byline="Daniela Haake",
    language="en-IE",
    data=df,
    label_column="Alter",  # German for "age"
    # One block for each survey year
    groups_column="Erhebungsjahr",
    group_by_column=True,
    color_by_column=True,
    color_category={
        "Average": "#00846c",
        "Lower Limit": "#cecece",
        "Upper Limit": "#cecece",
    },
    highlight_range=True,
    value_label_visibility="always",
    tick_position="top",
    range_extent="custom",
    custom_range=[2, 8],
)

chart.create()
