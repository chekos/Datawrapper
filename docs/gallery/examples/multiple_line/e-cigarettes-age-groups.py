"""E-cigarettes are replacing cigarettes, one age group at a time

One small line chart per age group, each comparing smoking and e-cigarette use.

Original: https://datawrapper.dwcdn.net/tNnMA/
Shows: small multiples, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/e-cigarettes-age-groups.csv"
)

chart = dw.MultipleLineChart(
    title="E-cigarettes are replacing cigarettes, one age group at a time",
    intro="Share of people in Great Britain who smoke cigarettes and who use e-cigarettes, by age group, 2015 to 2025. The shaded areas show the 95% confidence intervals.",
    source_name="Office for National Statistics (ONS)",
    source_url="https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/drugusealcoholandsmoking/datasets/adultsmokinghabitsingreatbritain",
    data=df,
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            size=12,
            text="not yet",
            align="br",
            color="#727272",
            width=42.72363150867823,
            x="2024/12/12 11:47",
            y="9.9296",
            mobile_fallback=True,
            y_axis="y",
            plot="Ages 60 and over",
        ),
        dw.MultipleColumnTextAnnotation(
            size=12,
            text="not yet",
            align="br",
            color="#727272",
            width=42.72363150867823,
            x="2024/11/18 02:31",
            y="18.5915",
            mobile_fallback=True,
            y_axis="y",
            plot="Ages 50 to 59",
        ),
        dw.MultipleColumnTextAnnotation(
            bold=True,
            size=12,
            text="2024",
            align="bc",
            color="#727272",
            width=42.72363150867823,
            x="2023/05/07 06:32",
            y="28.3099",
            mobile_fallback=True,
            y_axis="y",
            plot="Ages 35 to 49",
        ),
        dw.MultipleColumnTextAnnotation(
            bold=True,
            size=12,
            text="2024",
            align="bc",
            color="#727272",
            width=42.72363150867823,
            x="2023/01/05 07:14",
            y="28.5211",
            mobile_fallback=True,
            y_axis="y",
            plot="Ages 25 to 34",
        ),
        dw.MultipleColumnTextAnnotation(
            size=12,
            text="Vaping overtook in <b>2022</b>",
            align="bc",
            color="#727272",
            width=42.72363150867823,
            x="2021/04/11 07:28",
            y="22.8169",
            mobile_fallback=True,
            y_axis="y",
            plot="Ages 16 to 24",
        ),
    ],
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            color="#888",
            display="line",
            x0="2023/05/16 20:37",
            x1="2021/02/16 18:13",
            y0="19.2254",
            y1="19.4366",
            stroke_type="dotted",
            stroke_width=1,
            pattern=dw.RangePattern(),
            y_axis="y",
            show_desktop=True,
            show_mobile=True,
            plot="Ages 35 to 49",
            show_in_all_plots=False,
        ),
        dw.MultipleColumnRangeAnnotation(
            color="#888",
            display="line",
            x0="2023/01/19 22:23",
            x1="2021/02/16 18:13",
            y0="19.2254",
            y1="19.4366",
            stroke_type="dotted",
            stroke_width=1,
            pattern=dw.RangePattern(),
            y_axis="y",
            show_desktop=True,
            show_mobile=True,
            plot="Ages 25 to 34",
            show_in_all_plots=False,
        ),
        dw.MultipleColumnRangeAnnotation(
            color="#888",
            display="line",
            x0="2021/04/06 10:25",
            x1="2021/02/16 18:13",
            y0="19.2254",
            y1="19.4366",
            stroke_type="dotted",
            stroke_width=1,
            pattern=dw.RangePattern(),
            y_axis="y",
            show_desktop=True,
            show_mobile=True,
            plot="Ages 16 to 24",
            show_in_all_plots=False,
        ),
    ],
    custom_ticks_y=[5, 10, 20, 30],
    custom_range_y=["", 30],
    x_grid_format="auto",
    y_grid_format="0.[0]%",
    panels=[
        dw.MultipleColumnPanel(
            column="Ages 60 and over",
            show_on_mobile=False,
        ),
    ],
    grid_column=5,
    grid_row_height=142,
    independent_y_scales_extend_to_zero=False,
    dataset_type="auto",
    color_category={
        "Cigarettes": "#ee493a",
        "E-cigarettes": "#b746ec",
    },
    interpolation="monotone-x",
    lines={
        "Cigarettes low": {
            "width": "invisible",
        },
        "Cigarettes high": {
            "width": "invisible",
        },
        "E-cigarettes low": {
            "width": "invisible",
        },
        "E-cigarettes high": {
            "width": "invisible",
        },
    },
    custom_area_fills=[
        dw.AreaFill(
            from_column="Cigarettes low",
            to_column="Cigarettes high",
            color="#ee493a",
            opacity=0.2,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
        dw.AreaFill(
            from_column="E-cigarettes low",
            to_column="E-cigarettes high",
            color="#b746ec",
            opacity=0.15,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
    ],
)

chart.create()
