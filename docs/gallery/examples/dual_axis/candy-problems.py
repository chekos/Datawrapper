"""Only three sticky situations cause most of our candy problems

A Pareto chart: columns count each kind of defect and a line adds up their share of all cases. A shaded range and two notes separate the three biggest problems from the rest.

Original: https://datawrapper.dwcdn.net/zl2YC/
Shows: notes, highlighted ranges, value labels, symbols, color key
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/candy-problems.csv",
    sep="\t",
)

# The published chart swaps these two names
df.loc[[1, 3], "Defect Type"] = ["Melted candy", "Missing wrapper"]

note = partial(
    dw.DualAxisTextAnnotation,
    outline=False,
)

chart = dw.DualAxisChart(
    title="Only three sticky situations cause most of our candy problems",
    source_name="Fictional data",
    data=df,
    # The counts are columns on the left axis, the running share a line on the right
    lines={
        "Cumulative": {
            "symbols": {"enabled": True, "on": "every", "size": 6, "style": "hollow"},
            "valueLabels": {
                "enabled": True,
                "showCircles": False,
                "maxInnerLabels": 18,
            },
        },
    },
    base_color="#7261d4",
    show_color_key=True,
    legend_split="combined",
    legend_side_keys=False,
    value_labels=dw.DualAxisValueLabels(enabled=True, prevent_overlap=False),
    value_label_colors_y2=False,
    # The room above 100% keeps the top of the line inside the chart
    custom_range_y=["", 404],
    custom_range_y2=["", 102],
    proportional_y_domains=True,
    # With values written on the chart, the grid and axis labels can go
    y_grid="off",
    y_grid_labels="off",
    y2_grid="off",
    y2_grid_labels="off",
    y2_grid_format="0%",
    plot_height_fixed=340,
    text_annotations=[
        note(
            text="<b>Let’s ignore those three defects for now.</b> They only account for 17% of bad candy. ",
            x=6.34,
            y=69,
            align="br",
            width=22.7,
        ),
        note(
            text="<b>Let’s tackle these problems first.</b> Fixing these three defects would eliminate 83% of bad candy.",
            x=0.674,
            y=385,
            width=25.5,
        ),
    ],
    # Columns are numbered from 0.5, so this covers the first three
    range_annotations=[
        dw.RangeAnnotation(x0=3.51, x1=0.5, color="#888", opacity=10),
    ],
)

chart.create()
