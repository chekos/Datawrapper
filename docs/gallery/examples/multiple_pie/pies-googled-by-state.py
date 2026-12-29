"""Which pies Americans googled for in the last five years, in selected states

A grid of ten pies compares searches for five kinds of pie, one pie for each
place. A color key under the grid serves them all.

Original: https://datawrapper.dwcdn.net/Kl1eL/
Shows: small multiples, custom colors, color key, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_pie/pies-googled-by-state.csv",
    sep="\t",
)

chart = dw.MultiplePieChart(
    title="Which pies Americans googled for in the last five years, in selected states",
    source_name="Google Trends",
    source_url="https://trends.google.com/trends/explore?date=today%205-y&geo=US&q=apple%20pie,pumpkin%20pie,pecan%20pie,key%20lime%20pie,cherry%20pie",
    data=df,
    # Keep the same slice order in every pie
    slice_order="original",
    show_percent=True,
    pie_size=79,
    # A narrower minimum column lets more pies fit in each row
    min_col_grid_width=138,
    color_key_position="bottom",
    color_by_column=True,
    color_category={
        # A number picks a color from the theme's palette
        "Apple pie": 9,
        "Pumpkin pie": "#cf691a",
        "Pecan pie": "#760000",
        "Key lime pie": "#cdc650",
        "Cherry pie": "#9a0139",
    },
)

chart.create()
