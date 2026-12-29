"""Far fewer babies share the most popular names now than in 1950

Arrows run from the 1950 share of babies with the most popular names to the 2022 share. Girls' and boys' names are drawn as separate groups, each in its own color.

Original: https://datawrapper.dwcdn.net/B9EKi/
Shows: grouping, custom colors, value labels, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/arrow/babies.csv",
    sep="\t",
)

chart = dw.ArrowChart(
    title="Far fewer babies share the most popular names now than in 1950",
    intro="Share of newborn girls and boys who were given the year's most popular names in 2022 and 1950",
    source_name="Social Security Administration",
    source_url="https://www.ssa.gov/oact/babynames/numberUSbirths.html",
    byline="Lisa Charlotte Muth",
    data=df,
    # Each arrow starts at 1950, although 2022 comes first in the file
    start_column="1950",
    end_column="2022",
    transformations=dw.Transform(column_order=[0, 1, 3, 2, 4]),
    # One block of arrows, in one color, for girls and another for boys
    groups_column="Gender",
    group_by_column=True,
    color_column="Gender",
    color_by_column=True,
    color_category={"Girls' names": "#cc4717", "Boys' names": "#00807f"},
    thick_arrows=True,
    arrow_key=True,
    label_alignment="right",
    range_value_labels="both",
    value_label_format="0%",
    custom_range=[0, 100],
    custom_grid_lines=[0, 5, 10, 20, 30, 40, 50, 75, 100],
    tick_position="top",
)

chart.create()
