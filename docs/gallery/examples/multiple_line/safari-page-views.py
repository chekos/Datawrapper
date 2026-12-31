"""Share of mobile and desktop page views from Safari

Small line charts compare the Safari share of page views on mobile and on desktop.

Original: https://datawrapper.dwcdn.net/0ct9a/
Shows: small multiples, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/safari-page-views.csv"
)

chart = dw.MultipleLineChart(
    title="22% of mobile page views still come from Safari, but only 8% on desktop",
    intro="Monthly share of web page views by browser, from January 2009 to October 2026, for desktop computers and phones.",
    source_name="StatCounter",
    source_url="https://gs.statcounter.com/browser-market-share#monthly-200901-202610",
    data=df,
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="Edge",
            align="br",
            color="#858585",
            width=26.545454545454543,
            x="2026/09/14 16:11",
            y="16.3033",
            mobile_fallback=True,
            y_axis="y",
            plot="Desktop",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="Android\nbrowser",
            align="bl",
            color="#858585",
            width=26.545454545454543,
            x="2011/02/21 13:26",
            y="33.7441",
            mobile_fallback=True,
            y_axis="y",
            plot="Mobile",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="Firefox",
            align="bl",
            color="#858585",
            width=26.545454545454543,
            x="2009/01/01 00:00",
            y="34.1232",
            mobile_fallback=True,
            y_axis="y",
            plot="Desktop",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            size=12,
            text="Internet \nExplorer",
            align="bl",
            color="#858585",
            width=26.545454545454543,
            x="2010/03/03 07:19",
            y="58.0095",
            mobile_fallback=True,
            y_axis="y",
            plot="Desktop",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            bold=True,
            text="Safari",
            color="#3171b3",
            width=36.2962962962963,
            x="2021/10/22 13:26",
            y="19.7156",
            mobile_fallback=True,
            y_axis="y",
            plot="Mobile",
        ),
        dw.MultipleColumnTextAnnotation(
            outline=False,
            bold=True,
            text="Chrome",
            align="br",
            color="#c71e1d",
            width=37.03703703703704,
            x="2020/04/17 22:36",
            y="66.7299",
            mobile_fallback=True,
            y_axis="y",
            plot="Mobile",
        ),
    ],
    custom_ticks_x=["01/01/09", "10/01/26", "07/01/14"],
    custom_ticks_y=[0, 25, 50, 75, 100],
    custom_range_y=["", 80],
    x_grid_format="MMM ’YY",
    y_grid_format="0.[0]%",
    x_grid="ticks",
    grid_column_mobile=1,
    grid_row_height=225,
    independent_y_scales_extend_to_zero=False,
    sort=True,
    sort_column="Chrome",
    dataset_type="auto",
    x_grid_label_all=True,
    color_category={
        "Edge": "#aaaaaa80",
        "Nokia": "#aaaaaa80",
        "Opera": "#aaaaaa80",
        "Other": "#aaaaaa80",
        "Chrome": "#c71e1d",
        "Safari": "#0073b8",
        "Firefox": "#aaaaaa80",
        "BlackBerry": "#aaaaaa80",
        "UC Browser": "#aaaaaa80",
        "Android browser": "#aaaaaa80",
        "Samsung Internet": "#aaaaaa80",
        "Internet Explorer": "#aaaaaa80",
    },
    lines={
        "Edge": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Nokia": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Opera": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Other": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Chrome": {
            "symbols": {
                "on": "last",
                "size": 4.5,
                "enabled": True,
            },
            "colorKey": False,
        },
        "Safari": {
            "symbols": {
                "on": "last",
                "size": 4.5,
                "enabled": True,
            },
            "colorKey": False,
        },
        "Firefox": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "BlackBerry": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "UC Browser": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Android browser": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Samsung Internet": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
        "Internet Explorer": {
            "symbols": {
                "on": "last",
                "size": 5,
            },
            "colorKey": False,
        },
    },
    custom_area_fills=[
        dw.AreaFill(
            from_column="Chrome",
            to_column="Safari",
            color="#cccccc",
            color_negative="#F76454",
            interpolation="linear",
            use_mixed_colors=False,
        ),
    ],
)

chart.create()
