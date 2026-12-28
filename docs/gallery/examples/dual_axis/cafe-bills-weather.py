"""Warmer months, smaller bills in LeCafè

Columns count customers on one axis while a line shows their average spend on the other. Shaded ranges and two notes pick out the summer.

Original: https://datawrapper.dwcdn.net/7Jmp2/
Shows: notes, highlighted ranges, custom colors, color key, value labels
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/cafe-bills-weather.csv"
)

# Datawrapper takes a bare "Jan" to mean January of the current year. The notes below sit
# at fixed dates, so give the months a fixed year too
df["Month"] = pd.to_datetime(df["Month"] + " 2026", format="%b %Y")

# The published chart shows these amounts, typed over the ones in the file
# fmt: off
df["Avg spend (€)"] = [9.6, 9.6, 8.8, 8.8, 8.5, 8.3, 8.2, 8.5, 8.7, 9.2, 9.6, 9.7]
# fmt: on

# Customers are split into three columns, so that the warm months can be colored
summer = "Summer Customers (Jun Aug)"
shoulder = "Shoulder Customers (May Sep)"

note = partial(
    dw.DualAxisTextAnnotation,
    outline=False,
    width=50,
)

# Two shades, one on top of the other, make June to August darker
shade = partial(
    dw.RangeAnnotation,
    color="#f9da8e",
)

chart = dw.DualAxisChart(
    title="Warmer months, smaller bills in LeCafè",
    intro="Foot traffic peaks in July, but average spend hits its lowest point; suggesting summer visitors order less, not more.",
    source_name="Fictional data",
    byline="Guillermina Sutter Schneider",
    data=df,
    transformations=dw.Transform(
        column_order=[0, 2, 1, 3, 4, 5],
        column_format=[dw.ColumnFormat(column="Avg spend (€)", number_prepend="€")],
    ),
    y_columns=["Customers", summer, shoulder],
    y2_columns=["Avg spend (€)"],
    lines={
        "Avg spend (€)": {
            "width": "style2",
            "symbols": {"enabled": True, "on": "every", "size": 5.5},
            "valueLabels": {"enabled": True, "first": False, "maxInnerLabels": 2},
        },
    },
    bar_padding=9,
    color_category={
        "Customers": "#e1e1d3",
        "Avg spend (€)": "#900084",
        summer: "#ffd882",
        shoulder: "#ede0b3",
    },
    show_color_key=True,
    exclude_from_color_key=[summer, shoulder],
    custom_range_y=[0, 2500],
    custom_range_y2=[0, ""],
    dual_y_ticks_aligned=True,
    x_grid_format="MMM",
    y_grid="ticks",
    y_grid_format="0",
    y2_grid="on",
    value_labels_format_y2="0.0",
    show_tooltips=False,
    plot_height_fixed=403,
    text_annotations=[
        note(
            text="The <b>smallest orders</b>\nhappen in the \nsummer months...",
            x="2026/06/29",
            y=8.93,
            y_axis="y2",
            use_axis_color=True,
            align="bc",
            color="#841880",
        ),
        note(
            text='<span style="background:#f9da8e">...although\nwe see <b>more\ncustomers</b>\ncoming in.',
            x="2026/06/30",
            y=1800,
            align="tc",
            color="#b85700",
        ),
    ],
    range_annotations=[
        shade(x0="2026/05/15", x1="2026/08/17", opacity=23),
        shade(x0="2026/04/16", x1="2026/09/16", opacity=10),
    ],
)

chart.create()
