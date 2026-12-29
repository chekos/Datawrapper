"""Monthly expenses: New York versus Vienna

Two pies side by side compare how spending is split in two cities. Rent is picked
out in red and the other costs in shades of blue, with one color key for both.

Original: https://datawrapper.dwcdn.net/ZGU4O/
Shows: small multiples, custom colors, color key, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_pie/monthly-expenses-new-york-vienna.csv",
    sep="\t",
)

chart = dw.MultiplePieChart(
    title="Monthly expenses: New York versus Vienna",
    intro="A side-by-side comparison shows that the proportion of income needed for rent is much higher in New York City than in Vienna.",
    notes="Based on crowdsourced data from 526 contributors for New York and 444 contributors for Vienna over the past 12 months. Last update: May 2023.",
    source_name="Numbeo",
    source_url="https://www.numbeo.com/cost-of-living/in/New-York",
    byline="Mirko Lorenz",
    aria_description="A comparison of the distribution of expenses for the cities of New York and Vienna, Austria. While rent is 48% of expenses in New York it is only 27% in Vienna. ",
    data=df,
    # Draw all seven costs; by default the smaller ones merge into "Other"
    group_num_slices=7,
    # Whole percentages
    value_label_format="0",
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=city, number_append="%")
            for city in ["New York", "Vienna"]
        ],
    ),
    pie_size=100,
    min_col_grid_width=158,
    color_key_position="left",
    color_by_column=True,
    color_category={
        "Rent": "#ce4027",
        "Groceries": "#282e38",
        "Restaurants": "#3b4a63",
        "Transportation": "#657798",
        "Sports and Leisure": "#869cbc",
        "Utilities": "#adbed8",
        "Clothing and Shoes": "#d5e2ee",
    },
)

chart.create()
