"""Income inequality before and after taxes

Arrows show how far taxes move each country's Gini index. The countries are sorted by where they end up.

Original: https://datawrapper.dwcdn.net/cjX4C/
Shows: sorting, custom colors, value labels, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/arrow/inequality.csv",
    sep="\t",
)

chart = dw.ArrowChart(
    title="Many European countries bring income inequality down with taxes. The US and Mexico: Not so much.",
    intro=(
        "Income inequality (gini index) in selected OECD countries in 2014, before and after taxes. "
        "A gini index of 0 means that every household earns exactly the same income, while an index "
        "of 1 means that one household in the country makes all the income. <b>The lower the Gini "
        "index, the more equal the income is distributed in a country.</b>"
    ),
    source_name="OECD",
    source_url="http://www.oecd.org/social/income-distribution-database.htm",
    byline="Lisa Charlotte Rost, Datawrapper",
    data=df,
    # Each arrow runs from the value before taxes to the value after
    label_column="Country",
    start_column="Gini before taxes",
    end_column="Gini after taxes",
    arrow_key=True,
    label_alignment="right",
    # Three decimals in the tooltips; the labels on the chart show one
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Gini before taxes", number_format="n3"),
            dw.ColumnFormat(column="Gini after taxes", number_format="n3"),
        ],
    ),
    # Color only the two countries the headline names
    color_by_column=True,
    color_column="Country",
    base_color=9,
    color_category={"<b>Mexico</b>": "#c71e1d", "<b>United States</b>": "#c71e1d"},
    sort_ranges=True,
    sort_by="end",
    range_value_labels="both",
    value_label_format="0.[0]",
    # An axis that does not start at zero spreads the arrows out
    range_extent="custom",
    custom_range=[0.15, 0.6],
)

chart.create()
