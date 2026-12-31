"""The first European countries in which renewables overtook fossil fuels

One small line chart per country, each comparing electricity from renewable and fossil sources.

Original: https://datawrapper.dwcdn.net/zYpNn/
Shows: small multiples, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/renewables-overtake-fossil.csv"
)

chart = dw.MultipleLineChart(
    title="The first European countries in which renewables overtook fossil fuels",
    intro="Share of electricity generated from <b>fossil fuels</b> (coal, gas and oil), <b>nuclear power</b> and <b>renewables</b> (hydropower, wind, solar and bioenergy). The year since which renewables have stayed ahead of fossil fuels for good is shown next to each country name.",
    source_name="Ember and Energy Institute (Statistical Review of World Energy), via Our World in Data",
    source_url="https://ourworldindata.org/electricity-mix",
    data=df,
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            color="#a7c86b",
            opacity=11,
            x0="2026",
            x1="2000/01/01 00:00",
            y0="82.6630",
            y1="89.5978",
            stroke_width=1,
            pattern=dw.RangePattern(
                width=1,
                gap=2,
            ),
            y_axis="y",
            show_desktop=True,
            show_mobile=True,
            show_in_all_plots=True,
        ),
    ],
    custom_ticks_y=[0, 100],
    custom_range_x=[2000, ""],
    custom_range_y=[0, 100],
    x_grid_format="’YY",
    y_grid_format="0.[0]%",
    y_grid="off",
    panels=[
        dw.MultipleColumnPanel(
            column='Estonia <span style="font-weight:normal">· 2024</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
        dw.MultipleColumnPanel(
            column='Hungary <span style="font-weight:normal">· 2024</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
        dw.MultipleColumnPanel(
            column='Bulgaria <span style="font-weight:normal">· 2024</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
        dw.MultipleColumnPanel(
            column='Italy <span style="font-weight:normal;color:#d6302f">· not yet</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
        dw.MultipleColumnPanel(
            column='Greece <span style="font-weight:normal;color:#d6302f">· not yet</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
        dw.MultipleColumnPanel(
            column='Ireland <span style="font-weight:normal;color:#d6302f">· not yet</span>',
            show_on_mobile=False,
            show_on_desktop=False,
        ),
    ],
    grid_layout="minimumWidth",
    grid_column=7,
    grid_column_width=110,
    grid_row_height=75,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=0.7,
    independent_y_scales_extend_to_zero=False,
    sort_reverse=True,
    sort_column="Fossil fuels",
    dataset_type="auto",
    y_grid_labels="outside",
    color_category={
        "Nuclear": "#aca7a3",
        "Renewables": "#008800",
        "Fossil fuels": "#a4acaa",
    },
    interpolation="monotone-x",
    lines={
        "Nuclear": {
            "dash": "style2",
            "width": "style3",
        },
        "Fossil fuels": {
            "width": "style3",
        },
    },
    custom_area_fills=[
        dw.AreaFill(
            from_column="Fossil fuels",
            to_column="Renewables",
            color="#41ac57",
            opacity=0.29,
            use_mixed_colors=True,
            color_negative="#bcbcbc",
            interpolation="monotone-x",
        ),
    ],
)

chart.create()
