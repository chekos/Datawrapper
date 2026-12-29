"""Food prices peaked in mid-2023

Small multiples show price changes for eight kinds of goods, sorted by how widely they swung. Each panel repeats the line for all items in grey, for comparison.

Original: https://datawrapper.dwcdn.net/vx22F/
Shows: small multiples, sorting, notes, highlighting
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/food-prices.csv",
    sep="\t",
)

# Columns in the file that get no panel of their own
hidden = [
    "fresh fruit",
    "Seasonal food",
    "Consumer durables",
    "Food and catering",
    "Travel and leisure",
    "Personal expenditure",
    "unprocessed potatoes",
    "other fresh vegetables",
    "Food excluding seasonal",
    "All items excluding housing",
]
# Shorter names for some panels and lines
titles = {
    "Sugar and preserves": "Sugar",
    "Sweets and chocolates": "Sweets",
    "Housing and household expenditure": "Housing",
}
off = {"show_on_mobile": False, "show_on_desktop": False}

# Each line is named after its column, unless a shorter title is given
lines = {column: {} for column in df.columns[1:]}
lines |= {column: {"title": title} for column, title in titles.items()}
lines["Vegetables"] = {"width": "style1"}
# Draw "All Items" again in every panel, thin and grey
lines["All Items"] = {
    "title": "All items",
    "repeat": {
        "enabled": True,
        "color": "#bfbfbf",
        "width": "style3",
        "dash": "style0",
        "showInLegend": False,
    },
}

note = partial(
    dw.MultipleColumnTextAnnotation,
    size=12,
    connector_line=dw.ConnectorLine(arrow_head=False, inherit_color=True),
    mobile_fallback=True,
)

chart = dw.MultipleLineChart(
    title="Food prices peaked in mid-2023",
    source_name="ONS",
    source_url="https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/consumerpriceindices",
    data=df,
    panels=[
        dw.MultipleColumnPanel(column="All Items", title="All items", **off),
        *[dw.MultipleColumnPanel(column=column, **off) for column in hidden],
        *[dw.MultipleColumnPanel(column=c, title=t) for c, t in titles.items()],
    ],
    lines=lines,
    # Grey for everything but the panel to notice
    color_category=dict.fromkeys(df.columns[1:], "#5e5e5e") | {"Vegetables": "#d73129"},
    color_panel_titles=True,
    area_fill=dw.MultipleLineAreaFill(enabled=True, color="#aebfc8"),
    # The panels that swung the most come first
    sort=True,
    sort_by="range",
    grid_column_width=250,
    grid_row_height_ratio=2.13,
    custom_range_y=[-10, ""],
    custom_ticks_x=[2024, 2019],
    custom_ticks_y=[0, 10, 20, 30, -10],
    x_grid_format="YYYY|MMM",
    y_grid_format="0.[0]%",
    y_grid_labels="outside",
    text_annotations=[
        note(
            plot="Vegetables",
            text="April 23: <b>20%</b>\nmore expensive\nthan in Oct. '21",
            x="2023/04/07",
            y=21,
            dx=-120,
            dy=-31,
            width=61.6,
            color="#c71e1d",
        ),
        note(
            plot="Alcohol and tobacco",
            text="Increase of all food prices",
            x="2022/04/18",
            y=10.36,
            dx=5,
            dy=-20,
            width=54,
            align="br",
            color="#858585",
        ),
    ],
)

chart.create()
