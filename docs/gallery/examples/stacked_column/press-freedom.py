"""Very serious situation of press freedom doubles in 10 years

Stacked columns stretched to 100% show the share of countries in each press freedom category, year by year. The title marks the worst category in its color.

Original: https://datawrapper.dwcdn.net/wopGK/
Shows: color key, custom colors
Differs: The pale bands that connect the columns are missing and the category names are black instead of colored, because the library has no settings for them.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_column/press-freedom.csv",
    sep="\t",
)

chart = dw.StackedColumnChart(
    # The words "Very serious" are boxed in the color of that category
    title='<b style="background:#c71e1d; color:white; padding:1px 6px">Very serious</b>&nbsp;situation of press freedom doubles in 10 years',
    intro="Percentage of countries in each category, based on their overall Press Freedom Index score",
    notes="Categories assigned by score: Good = 85-100 points, satisfactory = 70-85 points, problematic = 55-70 points, difficult = 40-55 points, very serious = 0-40 points.",
    source_name="Reporters Without Borders",
    source_url="https://rsf.org/en/rsf-world-press-freedom-index-2025-economic-fragility-leading-threat-press-freedom?year=2025&data_type=general",
    byline="Veronika Halamková",
    data=df,
    # Every column adds up to 100%
    normalize=True,
    # Put the last row, "Very serious", at the bottom of each column
    reverse_order=True,
    color_by_column=True,
    color_category={
        "Good": "#2b685b",
        "Satisfactory": "#ffd451",
        "Problematic": "#eb7839",
        "Difficult": "#d43908",
        "Very serious": "#a10001",
    },
    label_space=15,
    bar_padding=60,
    plot_height_mode="ratio",
    y_grid=True,
    # Shows one decimal place on the axis, as in "50.0"
    y_grid_format="auto",
)

chart.create()
