"""Manufacturing construction has seen the highest growth

A small column chart for each kind of building shows spending over four years. One panel gets a darker color of its own. The introduction is copied from the original and says 2012 to 2023, but the data starts in 2020.

Original: https://datawrapper.dwcdn.net/Zb8AE/
Shows: small multiples, highlighting, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_column/jobs.csv",
    sep="\t",
)
# The first column has no name in the file
df = df.rename(columns={"Unnamed: 0": "X.1"})

chart = dw.MultipleColumnChart(
    title="Manufacturing construction has seen the highest growth",
    intro="Non-residential construction spending in the United States from 2012 to 2023, selected categories. ",
    source_name="census.gov via Statista",
    source_url="https://www.statista.com/statistics/559079/nonresidential-construction-spending-in-the-united-states-by-segment/",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=name, number_prepend="$")
            for name in [
                "Manufacturing",
                "Commercial",
                "Educational",
                "Office",
                "Health care",
            ]
        ],
    ),
    grid_column=3,
    grid_column_mobile=3,
    grid_row_height=122,
    # One color for every panel except the one the title is about
    base_color="#809cae",
    color_category={"Manufacturing": "#2d1780"},
    color_by_column=False,
    bar_padding=26,
    show_value_labels="hover",
    y_grid="off",
    y_grid_labels="off",
    y_grid_format="0.[0]a",
)

chart.create()
