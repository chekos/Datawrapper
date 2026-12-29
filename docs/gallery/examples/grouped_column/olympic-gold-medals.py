"""The USA and China tied for the most gold medals at the 2024 Olympics

A cluster of columns for each country compares gold medals at three Olympic Games. A striped band and two notes point out parts of the comparison.

Original: https://datawrapper.dwcdn.net/jM3ep/
Shows: notes, highlighted ranges, value labels, custom colors, color key
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_column/olympic-gold-medals.csv"
)

chart = dw.GroupedColumnChart(
    title="The USA and China tied for the most gold medals at the 2024 Olympics",
    intro="Selected countries and their gold medal count at three selected Olympics",
    source_name="Statista",
    source_url="https://www.statista.com/chart/32838/countries-with-the-most-gold-medals-at-summer-olympics/",
    data=df,
    # Put Japan before Italy and Germany
    transformations=dw.Transform(column_order=[0, 1, 2, 4, 3, 5]),
    color_category={
        "Los Angeles 1984": "#e4c1af",
        "Athens 2004": "#bd9f97",
        "Paris 2024": "#15607a",
    },
    color_by_column=True,
    show_color_key=True,
    series_padding=40,
    show_value_labels="always",
    value_labels_prevent_overlap=True,
    value_labels_placement="inside",
    value_labels_format="0,0.[00]",
    rotate_labels="off",
    # The striped band behind the USA and China
    range_annotations=[
        dw.RangeAnnotation(
            x0="2.41",
            x1="0.6",
            color="#888",
            opacity=12,
            pattern=dw.RangePattern(type="diagonal-up"),
        ),
    ],
    text_annotations=[
        dw.TextAnnotation(
            text="Italy and Germany tied as well, sharing ninth place.",
            x="3.61",
            y="19.1",
            align="bl",
            width=36.7,
        ),
        dw.TextAnnotation(
            text=(
                "At the <b>1984 Los \nAngeles Olympics</b>, \nthe USA won more \n"
                "than five times as \nmany gold medals \nas China."
            ),
            x="0.88",
            y="80",
            dx=13,
            width=46.2,
        ),
    ],
)

chart.create()
