"""Hiring can’t keep up with departures

A waterfall follows a department's headcount through hires and departures over two quarters, with a subtotal after each. Notes sum up each quarter and point to the largest drop.

Original: https://datawrapper.dwcdn.net/uYvOf/
Shows: totals, notes, sorting, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/hiring-departures.csv",
    sep="\t",
)

# The summary written across the empty space of each quarter
quarter = partial(
    dw.StoredConnectorTextAnnotation,
    size=17,
    align="bl",
    connector_line=dw.StoredConnectorLine(enabled=False),
)

chart = dw.WaterfallChart(
    title="Hiring can’t keep up with departures",
    intro="Exits vs. (re)hires of our department in Q1 and Q2 show that we should increase our hiring efforts.",
    source_name="Fictional data",
    data=df,
    # The file holds a starting total and then the changes to it
    data_format="differences",
    start_column_type="total",
    end_column_enabled=True,
    # A total after each quarter, and the changes within it from largest to smallest
    subtotals=True,
    sort_enabled=True,
    sort_by="descending",
    color_total="#bcbcbc",
    color_positive="#c4cf6f",
    color_negative="#ff7b68",
    bar_padding=19,
    plot_height_fixed=232,
    custom_range_y=["", 80],
    y_grid="off",
    y_grid_labels="off",
    y_grid_format="0.[0]a",
    show_color_key=False,
    value_label_colors=True,
    show_tooltips=True,
    difference_labels_enabled=True,
    difference_labels_placement="outside",
    difference_labels_use_column_color=True,
    tooltips_totals_show_on_columns="all",
    text_annotations=[
        quarter(
            text='<span style="color:#bcbcbc">Q1 2025</span>\n<b>14</b> joined, \n<b>16</b> departed',
            x=1.78,
            y=4.9,
            width=32.2,
        ),
        quarter(
            text='<span style="color:#bcbcbc">Q2 2025</span>\n<b>12</b> joined, \n<b>22</b> departed',
            x=6.85,
            y=5.3,
            width=36.25,
        ),
        dw.StoredConnectorTextAnnotation(
            text="This is a problem.",
            x=10.02,
            y=55.1,
            dx=-10,
            dy=-77,
            width=16.25,
            connector_line=dw.StoredConnectorLine(type="curveLeft"),
        ),
    ],
)

chart.create()
