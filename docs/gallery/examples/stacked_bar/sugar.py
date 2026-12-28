"""Six kinds of sugar in thirty kinds of food

Stacked bars break down the sugar in each food by type, measured against an axis that runs to 100 grams.

Original: https://datawrapper.dwcdn.net/B1Lem/
Shows: color key, custom colors, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_bar/sugar.csv"
)

chart = dw.StackedBarChart(
    title="Six kinds of sugar in thirty kinds of food",
    intro=(
        "Gram of sugar in selected types of food, <b>per 100g</b>. The "
        '<a href="https://www.nhs.uk/Livewell/Goodfood/Pages/reference-intakes-RI-guideline-daily-amounts-GDA.aspx">'
        "National Health Service</a> in the UK recommends eating not more than 90g of sugar "
        "per day, including the sugar in fruits and milk."
    ),
    source_name="United States Department of Agriculture Food Composition Databases",
    source_url="https://ndb.nal.usda.gov/ndb/search/list",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # Add "g" for grams after the numbers. As in the original, sucrose goes without it.
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=sugar, number_append="g")
            for sugar in (
                "Glucose (Dextrose)",
                "Fructose",
                "Lactose",
                "Maltose or Galactose",
            )
        ],
    ),
    value_label_format="0.[0]",
    # Show the axis, and end it at 100 grams
    force_grid=True,
    custom_range=["", 100],
    show_color_key=True,
    color_category={
        "Sucrose (Fructose+Glucose)": "#670000",
        "Glucose (Dextrose)": "#FF6954",
        "Fructose": "#FFE59C",
        "Lactose": "#B8E0E3",
        "Maltose or Galactose": "#DADADA",
    },
    label_alignment="right",
)

chart.create()
