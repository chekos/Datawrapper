"""There are more global M&A deals than ever, but the money moves in cycles

A stepped area counts deals on the left axis and a smooth line shows their total value on the right. A vertical line and a note mark one year.

Original: https://datawrapper.dwcdn.net/Pfp1Z/
Shows: notes, highlighted ranges, color key, value labels, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/global-deals.csv",
    sep="\t",
)

chart = dw.DualAxisChart(
    title="There are more global M&amp;A deals than ever, but the money moves in cycles",
    source_name="Institute for Mergers, Acquisitions & Alliances",
    source_url="https://www.imaa-institute.org/mergers-and-acquisitions-statistics/",
    data=df,
    # The file counts trillions of dollars. A divisor of -12 multiplies by 10^12.
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Total value of deals", number_divisor=-12)
        ],
    ),
    other_mark_type="area",
    interpolation="step",
    lines={
        "Total value of deals": {
            "width": "style2",
            "interpolation": "monotone-x",
            "symbols": {"enabled": True, "size": 5.5},
            # Label two points inside the line, but not its two ends
            "valueLabels": {
                "enabled": True,
                "first": False,
                "last": False,
                "showCircles": False,
                "maxInnerLabels": 2,
            },
        },
    },
    base_color="#8ec6ce",
    color_category={
        "Number of deals": "#82c7d9",
        "Total value of deals": "#2c5daa",
    },
    show_color_key=True,
    custom_range_y2=["", 5_000_000_000_000],
    dual_y_ticks_aligned=True,
    proportional_y_domains=True,
    custom_ticks_x=[1985, 1999, 2007, 2015, 2021, 2025],
    x_grid="on",
    y_grid_format="0,0.[00]",
    y2_grid="on",
    y2_grid_format="$0.[0]a",
    value_labels_format="0.[0]a",
    hover_highlight=True,
    plot_height_fixed=405,
    text_annotations=[
        dw.DualAxisTextAnnotation(
            text="▸\nBoth deal \nvalue and \nnumber hit \na record in \n<b>2021</b>",
            x="2020/10/01",
            y=568_800_000_000,
            y_axis="y2",
            use_axis_color=True,
            dx=-8,
            align="br",
            width=39.2,
            outline=False,
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(
            x0="2021",
            x1="2020/12/23",
            y_axis="y2",
            display="line",
            color="#385ca4",
            opacity=64,
        ),
    ],
)

chart.create()
