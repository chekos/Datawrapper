"""US government spending, 2000-2015

Stacked columns break US government spending down by category.

Original: https://datawrapper.dwcdn.net/ltX1J/1/
Shows: color key, custom colors, value labels
Differs: The pale bands that connect the columns are missing, because the library has no setting for them.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_column/government-spending.csv",
    sep="\t",
)

# The names in the file end in three non-breaking spaces
colors = {
    "Government Health Care": "#3c7993",
    "Government Pensions": "#59a4a7",
    "Government Education": "#7eb69f",
    "National Defense": "#95c99b",
    "Government Welfare": "#a7c565",
    "All Other Spending": "#cccccc",
}

chart = dw.StackedColumnChart(
    title="15 years of US government spending",
    intro="In trillion US-Dollars, from 2000 to 2015.",
    data=df,
    color_by_column=True,
    color_category={name + "\xa0" * 3: color for name, color in colors.items()},
    # Each category is named beside the last column
    show_color_key=True,
    label_space=25,
    show_value_labels="always",
    bar_padding=37,
    y_grid=True,
    y_grid_format="0,0.[00]",
    x_grid_format="YYYY",
    plot_height_fixed=443,
)

chart.create()
