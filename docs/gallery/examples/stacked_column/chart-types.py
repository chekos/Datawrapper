"""Chart types: The rise of maps & tables

Stacked columns stretched to 100% show each chart type's share of published charts, year by year. Every type is named beside the last column.

Original: https://datawrapper.dwcdn.net/UjGL0/
Shows: color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_column/chart-types.csv",
    sep="\t",
)

colors = {
    "column charts": "#15607a",
    "grouped columns": "#1d81a2",
    "stacked columns": "#18a1cd",
    "pie/donut/election": "#c5d8e3",
    "maps": "#ff8900",
    "new types: arrow, dot, range, scatter, area": "#c71e1d",
    "tables": "#ff483a",
    "line charts": "#c5ded7",
    "bullet bars": "#56f8b4",
    "split bars": "#00dca6",
    "stacked bars": "#09bb9f",
    "bar charts": "#009076",
}

chart = dw.StackedColumnChart(
    title="Chart types: The rise of maps &amp; tables",
    intro="Usage of Datawrapper chart types of all published charts, 2012-2017",
    source_name="Datawrapper's internal analytics",
    data=df,
    # Every column adds up to 100%
    normalize=True,
    color_by_column=True,
    color_category=colors,
    # Room for the names beside the last column
    label_space=27,
    bar_padding=6,
    plot_height_fixed=757,
    x_grid_format="YYYY",
    y_grid=False,
    y_grid_format="0,0.[00]",
)

chart.create()
