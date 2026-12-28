"""Working-hour losses in 2020

Working hours lost worldwide in each quarter of 2020. The last three columns are three
forecasts for the final quarter, picked out in a darker color.

Original: https://datawrapper.dwcdn.net/1kvHa/
Shows: highlighting, value labels
Differs: The original uses the International Labour Organization's own colors and fonts.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/column/working-hours.csv",
    sep="\t",
    # Skip the second column: a column chart draws the first one after the labels
    usecols=[0, 2],
)

chart = dw.ColumnChart(
    title="Figure 4. Nowcast estimates for 2020Q1-2020Q3 and projections for working-hour losses in 2020Q4, world (percentage)",
    notes="Note: See Technical Annex 2 for further details on the scenarios used to obtain these projections.",
    data=df,
    # Give each forecast its own label, without changing the data
    transformations=dw.Transform(
        changes=[
            dw.DataChange(row=4, column=0, value="Q4/2020 (Baseline)"),
            dw.DataChange(row=5, column=0, value="Q4/2020 (Optimistic)"),
            dw.DataChange(row=6, column=0, value="Q4/2020 (Pessimistic)"),
        ]
    ),
    # Make the forecasts stand out
    highlighted_series=[
        "Q4/2020 (Baseline)",
        "Q4/2020 (Optimistic)",
        "Q4/2020 (Pessimistic)",
    ],
    # Write the value on every column
    show_value_labels="always",
    y_grid_format="0.0",
    # Leave wide gaps between the columns
    bar_padding=60,
    plot_height_fixed=228,
)

chart.create()
