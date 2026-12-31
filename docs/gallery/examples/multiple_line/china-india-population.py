"""China's population already peaked, India's will soon

Small line charts compare the populations of China and India, with several lines in each panel.

Original: https://datawrapper.dwcdn.net/BqEPI/
Shows: small multiples, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/china-india-population.csv"
)

chart = dw.MultipleLineChart(
    title="China's population already peaked, India's will soon",
    intro="Population projections for selected countries (starting 2024), with 80% and 95% prediction intervals.",
    source_name="UN DESA, World Population Prospects 2024",
    source_url="https://population.un.org/wpp/",
    data=df,
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="Projection",
            align="bl",
            color="#ae7a5a",
            width=50.27932960893855,
            italic=True,
            x="2029/01/18 14:44",
            y="111663200.2907",
            y_axis="y",
            plot="China",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="95% likely",
            align="br",
            color="#c28f4f",
            width=50.0,
            x="2094/08/13 07:27",
            y="2080996005.4185",
            mobile_fallback=True,
            y_axis="y",
            plot="India",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=8,
            text="⬤",
            align="bc",
            width=19.672131147540984,
            x="2064/12/31 05:59",
            y="365443200.9515",
            mobile_fallback=True,
            y_axis="y",
            plot="Nigeria",
        ),
        dw.MultipleColumnTextAnnotation(
            dx=20,
            dy=-51,
            size=12,
            text="Will pass the US around 2056",
            align="br",
            width=43.57541899441341,
            x="2065",
            y="416199201.0837",
            connector_line=dw.ConnectorLine(
                arrow_head=False,
                target_padding=0,
            ),
            mobile_fallback=True,
            y_axis="y",
            plot="Nigeria",
        ),
        dw.MultipleColumnTextAnnotation(
            size=12,
            text="Grows slowly, mostly through immigration",
            align="br",
            width=73.84615384615385,
            x="2098/06/18 02:50",
            y="786718002.0485",
            show_mobile=False,
            show_desktop=False,
            mobile_fallback=True,
            y_axis="y",
            plot="United States",
        ),
        dw.MultipleColumnTextAnnotation(
            dx=-11,
            dy=-22,
            size=12,
            text="Peaked already at 1.43 billion in 2020",
            align="bl",
            width=64.24581005586593,
            x="2019/10/01 00:00",
            y="1421168003.7004",
            connector_line=dw.ConnectorLine(
                arrow_head=False,
                target_padding=0,
            ),
            mobile_fallback=True,
            y_axis="y",
            plot="China",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=8,
            text="⬤",
            align="bc",
            width=19.672131147540984,
            x="2020/01/01 00:00",
            y="1370412003.5683",
            mobile_fallback=True,
            y_axis="y",
            plot="China",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=8,
            text="⬤",
            align="bc",
            width=19.672131147540984,
            x="2060/08/27 13:11",
            y="1654645604.3084",
            mobile_fallback=True,
            y_axis="y",
            plot="India",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            dx=-39,
            dy=95,
            size=12,
            text="Will peak at around 1.7 billion in the early 2060s",
            width=54.18994413407822,
            x="2060/03/25 06:55",
            y="1715552804.4670",
            connector_line=dw.ConnectorLine(
                arrow_head=False,
                target_padding=0,
            ),
            mobile_fallback=True,
            y_axis="y",
            plot="India",
        ),
    ],
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            color="#ffca76",
            opacity=10,
            x0="2024",
            x1="2100/01/01 00:00",
            y0="1329807203.4626",
            y1="1299353603.3833",
            stroke_width=1,
            pattern=dw.RangePattern(),
            y_axis="y",
            show_desktop=True,
            show_mobile=True,
            plot="China",
        ),
    ],
    custom_range_x=[2000, ""],
    x_grid_format="auto",
    y_grid_format="0.[00]a",
    x_grid="ticks",
    grid_row_height=227,
    grid_row_height_ratio=0.64,
    independent_y_scales_extend_to_zero=False,
    sort=True,
    sort_by="start",
    sort_column="Population",
    dataset_type="auto",
    x_grid_label_all=True,
    color_category={
        "Population": "#2e3436",
    },
    interpolation="monotone-x",
    lines={
        "80% low": {
            "width": "invisible",
            "colorKey": False,
        },
        "95% low": {
            "width": "invisible",
            "colorKey": False,
        },
        "80% high": {
            "width": "invisible",
            "colorKey": False,
        },
        "95% high": {
            "width": "invisible",
            "colorKey": False,
        },
        "Population": {
            "width": "style1",
            "symbols": {
                "size": 4,
            },
            "colorKey": False,
        },
    },
    custom_area_fills=[
        dw.AreaFill(
            from_column="80% low",
            to_column="80% high",
            color="#fa8c00",
            opacity=0.47,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
        dw.AreaFill(
            from_column="95% low",
            to_column="95% high",
            color="#fa8c00",
            opacity=0.21,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
    ],
)

chart.create()
