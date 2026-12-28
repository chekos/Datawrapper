"""Population projection for Germany, 2025

Mirrored bars compare the number of men and women in each age group, forming a population pyramid.

Original: https://datawrapper.dwcdn.net/1vSJX/
Shows: custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/population-pyramid.csv"
)
# The column names become the headings above the two sides
df = df.rename(columns={"male": "Men", "female": "Women"})

chart = dw.SplitBarChart(
    title="Population projection for Germany, 2025",
    intro="Projection from 2025",
    source_name="Destatis",
    source_url="https://service.destatis.de/bevoelkerungspyramide/#!y=2020&v=2",
    data=df,
    # The two sides grow away from a shared middle
    mirror_bars=True,
    color_by_column=True,
    color_category={"Men": "#009a7b", "Women": "#815cd0"},
    # Shortens large numbers, such as 1400000 to 1.4M
    value_label_format="0.0a",
    background=True,
    space_between_cols=8,
)

chart.create()
