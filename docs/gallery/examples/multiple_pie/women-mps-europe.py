"""Highest share of women MPs in Europe is in Scandinavia

A grid of pies shows the split between women and men in parliament, one pie for
each country. Some columns of the data are hidden, so only eight countries are drawn.

Original: https://datawrapper.dwcdn.net/8Uwrq/
Shows: small multiples, custom colors, color key, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_pie/women-mps-europe.csv"
)

# Countries that stay in the data but get no pie
hidden = ["Spain", "Iceland", "Lithuania", "Romania"]

chart = dw.MultiplePieChart(
    title="Highest share of women MPs in Europe is in Scandinavia",
    intro="Comparing highest and lowest percentage of women in the lower house of parliament across select European countries",
    notes="Situation as of 1.11.2018",
    source_name="Inter Parliamentary Union",
    source_url="http://archive.ipu.org/wmn-e/classif.htm",
    byline="Ivan Lokhov",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=country, ignore=True) for country in hidden
        ],
    ),
    # Smallest slice first, which puts women first in every pie
    slice_order="ascending",
    show_percent=True,
    pie_size=85,
    color_key_position="left",
    color_by_column=True,
    color_category={"Female": "#5e239d", "Male": "#6decaf"},
)

chart.create()
