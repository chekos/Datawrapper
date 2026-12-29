"""Exxon lost more than half its value in the 2020 crash

A line shows the share price on the left axis over a stepped area of trading volume on the right. A shaded band marks a price range and a note reads it out.

Original: https://datawrapper.dwcdn.net/xtWdl/
Shows: notes, highlighted ranges, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/exxon-crash.csv",
    sep="\t",
)
# The file repeats the date next to the volume
df = df.drop(columns="Date.1")

chart = dw.DualAxisChart(
    title="Exxon lost more than half its value in the 2020 crash",
    source_name="Google Finance",
    source_url="https://www.google.com/finance/quote/XOM:NYSE?hl=en&window=MAX",
    data=df,
    y_columns=["Close"],
    y2_columns=["Volume"],
    other_mark_type="area",
    other_mark_axis="y2",
    # Volume changes once a day, so it is drawn as steps
    interpolation_y2="step",
    lines={"Close": {"width": "style1"}},
    base_color=7,
    color_category={"Volume": "#a9b8d7"},
    category_labels={"Close": "Price"},
    show_color_key=True,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="Close", number_prepend="$")],
    ),
    custom_range_x=["", "2020/08/01"],
    custom_ticks_y=[0, 10, 20, 30, 40, 50, 60, 70],
    dual_y_ticks_aligned=True,
    proportional_y_domains=True,
    x_grid="on",
    x_grid_format="YYYY|MMM",
    y2_grid="on",
    y2_grid_format="0.[0]a",
    tooltip_x_format="MMMM D, YYYY",
    plot_height_fixed=259,
    text_annotations=[
        dw.DualAxisTextAnnotation(
            text='<b style="color:#c71e1d">The stock price</b> recovered only partway and stayed flat \nthrough the summer',
            x="2020/07/25",
            y=37.8,
            align="tr",
            width=39,
            size=13,
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(type="y", y0=48.1, y1=41.4, color="#888", opacity=10),
    ],
)

chart.create()
