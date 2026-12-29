"""Lung cancer deaths dropped as smoking declined

A solid line of cigarette sales is set against dotted lines of lung cancer death rates on a second axis. A vertical line and a note mark 1970.

Original: https://datawrapper.dwcdn.net/OsIiP/
Shows: notes, highlighted ranges, custom lines, value labels, color key
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/lung-cancer-smoking.csv"
)

sales = "Cigarettes sold per adult per day"
men = "Rate of lung cancer deaths per 100,000 men"
women = "Rate of lung cancer deaths per 100,000 women"

# Both death rates are thick dotted lines
death_line = {
    "dash": "style1",
    "width": "style2",
    "interpolation": "monotone-x",
    "valueLabels": {"enabled": True, "maxInnerLabels": 1},
}

chart = dw.DualAxisChart(
    title="Lung cancer deaths dropped as smoking declined",
    intro="Cigarette sales and lung cancer mortality in the US",
    # The sources need links, so they are written in the notes
    notes='<span style="font-style:normal; font-size:11px">Source: <a href="https://gco.iarc.who.int/overtime/en/dataviz/trends?populations=840&sexes=1_2&types=1&multiple_populations=0&mode=cancer&multiple_cancers=1">WHO Cancer Mortality Database (IARC)</a> | <a href="https://ourworldindata.org/grapher/sales-of-cigarettes-per-adult-per-day?tab=line&country=~USA">Our World in Data</a>. Inspired by <a href="https://ourworldindata.org/smoking-big-problem-in-brief">a chart by Our World in Data</a>.',
    source_url="https://ourworldindata.org/smoking-big-problem-in-brief",
    data=df,
    # Sales are on the left axis and death rates on the right
    other_mark_type="line",
    lines={
        sales: {
            "width": "style2",
            "interpolation": "monotone-x",
            "valueLabels": {
                "enabled": True,
                "first": False,
                "showCircles": False,
                "maxInnerLabels": 2,
            },
        },
        men: death_line,
        women: death_line,
    },
    color_category={sales: "#3b3e43", men: "#c71e1d", women: "#fda54b"},
    category_labels={
        men: "Lung cancer deaths per 100,000 <b>men</b>",
        women: "...per 100,000 <b>women</b>",
    },
    show_color_key=True,
    stack_color_legend=True,
    custom_range_y=["", 11.5],
    custom_range_y2=["", 60],
    proportional_y_domains=True,
    custom_ticks_x=[1900, 1951, 1970, 2014, 2022],
    x_grid="ticks",
    # With values written on the lines, the grid and axis labels can go
    y_grid="off",
    y_grid_labels="off",
    y2_grid="off",
    y2_grid_labels="off",
    y2_grid_format="0.[0]",
    plot_height_mode="ratio",
    plot_height_ratio=0.548,
    text_annotations=[
        dw.DualAxisTextAnnotation(
            text="1970: the US bans cigarette ads on radio and television",
            x="1971/02/17",
            y=7.15,
            width=12,
            size=12,
            color="#5e5e5e",
            mobile_fallback=True,
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(
            x0="1970",
            x1="1966/08/19",
            display="line",
            color="#888",
            stroke_width=1,
        ),
    ],
)

chart.create()
