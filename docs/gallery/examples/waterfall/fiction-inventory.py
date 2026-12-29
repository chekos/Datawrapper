"""Inventory of our fiction section, Q1 2026

A waterfall follows a book stock from its opening count, through deliveries, sales and returns, to its closing count. Notes sit on and beside the columns, and a shaded range groups the two kinds of sales.

Original: https://datawrapper.dwcdn.net/gcVl8/
Shows: totals, notes, highlighted ranges, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/fiction-inventory.csv",
    # Read as text so the empty cells stay empty
    dtype={"is total": "str"},
)

# The white labels inside the two sales columns
share = partial(
    dw.StoredConnectorTextAnnotation,
    align="tc",
    color="#ffffff",
    width=9.4,
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)
# A note joined to its column by a plain line
remark = partial(
    dw.StoredConnectorTextAnnotation,
    size=13,
    connector_line=dw.StoredConnectorLine(arrow_head=False, target_padding=0),
)

chart = dw.WaterfallChart(
    title="Inventory of our fiction section, Q1 2026",
    intro="Unit counts across all fiction titles in our bookshop, January to March",
    source_name="As fictional as the books in the data",
    data=df,
    # The file holds a starting total and then the changes to it
    data_format="differences",
    start_column_type="total",
    start_column_label="Beginning of Jan.",
    end_column_enabled=True,
    end_column_label="End of March",
    color_total="#e8dfd4",
    color_positive="#5e99a2",
    color_negative="#cd0076",
    bar_padding=40,
    plot_height_fixed=388,
    rotate_labels="off",
    show_color_key=False,
    value_label_colors=True,
    difference_labels_enabled=True,
    difference_labels_placement="outside",
    difference_labels_use_column_color=True,
    show_tooltips=True,
    # Without this, Datawrapper leaves extra room above the columns
    tooltips_totals_show_on_columns="totals",
    text_annotations=[
        share(text="<b>43%</b>\nof \nsales", x=3, y=507),
        share(text="<b>57%</b>\nof \nsales", x=4, y=398),
        remark(
            text="Webshop traffic has been increasing since the redesign",
            x=3.38,
            y=507,
            dx=22,
            dy=-8,
            width=33.7,
        ),
        remark(
            text="17 books were returned in January (gift returns)",
            x=5.03,
            y=297,
            dx=26,
            dy=32,
            width=25.5,
            align="tr",
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(x0=2.5, x1=4.5, color="#c4c4c4", opacity=10),
    ],
)

chart.create()
