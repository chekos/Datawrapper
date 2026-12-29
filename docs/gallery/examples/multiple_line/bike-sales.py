"""Bike and e-bike sales in Germany

Four small line charts tell a story in numbered steps: bike sales, e-bike sales, their total and their value.

Original: https://datawrapper.dwcdn.net/1yhSd/1/
Shows: small multiples, notes, highlighted ranges, custom colors, symbols
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/bike-sales.csv",
    sep="\t",
)


# A numbered circle that tells readers which panel to read next
def step(number: int, background: str) -> str:
    return (
        '<b style="display: inline-flex; align-items: center; justify-content: center; '
        "vertical-align: middle; width: 17px; height: 17px; border-radius: 50%; "
        f'background: {background}; color: #fff; font-size: 12px; font-weight: bold">{number}</b>'
    )


note = partial(
    dw.MultipleColumnTextAnnotation, size=13, align="bl", mobile_fallback=True
)
# 3.8 million bikes were sold in both 2017 and 2025
highlight = partial(
    note,
    plot="Bike and E-bike sales",
    text="3.8M",
    y=4242767,
    width=13.3,
    size=12,
    color="#e77d01",
    show_mobile=False,
)

line = {"width": "style1"}

chart = dw.MultipleLineChart(
    title="Number of all bikes sold in 2025 matched low 2017 levels, but revenue doubled thanks to pricey e-bikes",
    intro="Regular bikes and e-bikes sold vs. revenue from their sale, Germany, 2014–2025.",
    source_name="ZIV",
    source_url="https://www.ziv-zweirad.de/wp-content/uploads/2026/03/Market-Data-Bicycle-Industry-2025.pdf",
    byline="Lisa Charlotte Muth",
    data=df,
    # The total is not in the file, so let Datawrapper add it up
    computed_columns=[
        dw.ComputedColumn(
            name="Bike and E-bike sales", formula="bike_sales+e_bike_sales"
        )
    ],
    # Sets the order of the panels
    transformations=dw.Transform(
        column_order=[0, 4, 3, 1, 2],
        column_format=[
            dw.ColumnFormat(column="Bike sales", number_append=" units"),
            dw.ColumnFormat(column="E-bike sales", number_append=" units"),
            dw.ColumnFormat(column="Bike and E-bike sales", number_append=" units"),
            dw.ColumnFormat(column="Sales value bikes and e-bikes", number_prepend="€"),
        ],
    ),
    panels=[
        dw.MultipleColumnPanel(column="Bike sales", title="Regular bikes sold"),
        dw.MultipleColumnPanel(column="E-bike sales", title="E-bikes sold"),
        dw.MultipleColumnPanel(
            column="Bike and E-bike sales", title="Bikes and e-bikes sold, combined"
        ),
    ],
    # Two charts side by side, or one on phones
    grid_column=2,
    grid_column_mobile=1,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=0.57,
    # Euros and bikes need their own scales
    independent_y_scales=True,
    color_panel_titles=True,
    color_category={
        "Bike sales": "#f86c4d",
        "E-bike sales": "#b64f74",
        "Bike and E-bike sales": "#fa8c00",
        "Sales value bikes and e-bikes": "#023054",
    },
    lines={
        "Bike sales": line,
        "E-bike sales": line,
        "Bike and E-bike sales": line,
        "Sales value bikes and e-bikes": line
        | {"symbols": {"enabled": True, "on": "every", "size": 5.5}},
    },
    symbols=dw.MultipleLineSymbols(enabled=True, on="every", size=4),
    area_fill=dw.MultipleLineAreaFill(
        enabled=True, color="#e0e0e0", opacity=0.14, use_line_color=True
    ),
    x_grid="on",
    x_grid_label_all=True,
    custom_ticks_x=[2014, 2017, 2020, 2025],
    y_grid_format="0.[0]a",
    text_annotations=[
        note(
            plot="Bike and E-bike sales",
            x="2014/07/12",
            y=349501,
            width=51.9,
            outline=False,
            text=step(1, "#eb9235")
            + " The number of <b>total bikes sold</b> hasn't changed much over the years...",
        ),
        note(
            plot="Sales value bikes and e-bikes",
            x="2020/01/23",
            y=461445530,
            width=32.7,
            outline=False,
            text=step(2, "#112f51") + " ...but <b>revenue</b> went up. ",
        ),
        note(
            plot="Bike sales",
            x="2014/09/14",
            y=319162,
            width=49.6,
            outline=False,
            text=step(3, "#e77557")
            + "  That's because fewer inexpensive <b>regular bikes</b> have been sold...",
        ),
        note(
            plot="E-bike sales",
            x="2019/11/20",
            y=152705,
            width=36.3,
            outline=False,
            text=step(4, "#a95674") + " ...but more expensive <b>e-bikes</b>.",
        ),
        highlight(x="2016/12/18", align="bc"),
        highlight(x="2025/02/18", align="br"),
        note(
            plot="Bike and E-bike sales",
            text="Covid-19",
            x="2020/11/23",
            y=3528406,
            width=20.7,
            size=12,
            align="tc",
            color="#727272",
            italic=True,
            outline=False,
        ),
    ],
    # Shade the pandemic years
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            plot="Bike and E-bike sales",
            color="#888",
            opacity=10,
            x0="2019/06/29",
            x1="2022/05/22",
            y0=4278485,
            y1=4278485,
        ),
    ],
)

chart.create()
