"""Who gets which slice of the pie?

Three donuts compare how wealth is shared in China, Denmark and the USA, with the
share of the bottom 50% written under each one.

Original: https://datawrapper.dwcdn.net/l1Q6p/
Shows: small multiples, color key, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/wealth-slices.csv",
)
# One donut per column, in this order
df = df[["Group", "China", "Denmark", "USA"]]

chart = dw.MultipleDonutChart(
    title="Who gets which slice of the pie?",
    intro="How much of the wealth of a country do the poorest 50% own? How much do the top 10% own?",
    notes="Data for 2024. Shares of net personal wealth among adults, with wealth split equally within couples.",
    source_name="World Inequality Database",
    source_url="https://wid.world/data/",
    data=df,
    color_category={
        "bottom 50%": "#c71e1d",
        "next 40%": "#f1e2c5",
        "top 10%": "#15607a",
    },
    donut_hole_size=40,
    slice_order="ascending",
    pie_size=97,
    min_column_width=115,
    value_label_format="0.[0]%",
    # Under each donut, write the first row (bottom 50%) rather than the total
    group_value_label=True,
    group_value_label_type="single",
    group_value_label_row=0,
)

chart.create()
