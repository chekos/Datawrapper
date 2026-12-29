"""FIFA's revenues: Where does the money go?

A pair of columns for each year compares revenue with net profit. A shaded band and a note with an arrow pick out one year.

Original: https://datawrapper.dwcdn.net/Vciwa/
Shows: notes, highlighted ranges, custom colors, color key
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_column/fifa-revenue.csv"
)

chart = dw.GroupedColumnChart(
    title="FIFA's revenues: Where does the money go?",
    source_name="FIFA",
    data=df,
    # One cluster for each year instead of one for each money column
    transformations=dw.Transform(transpose=True),
    # A number picks a color from the theme's palette
    color_category={"Revenue in mm. €": 2, "Net Profit in mm. €": "#75c7eb"},
    color_by_column=True,
    show_color_key=True,
    y_grid_format="0,0.[00]",
    value_labels_format="0,0.[00]",
    plot_height_fixed=341,
    # The shaded band behind 2007. x counts the clusters, starting at 0.
    range_annotations=[
        dw.RangeAnnotation(x0="4.56", x1="5.44", color="#888", opacity=10),
    ],
    text_annotations=[
        dw.TextAnnotation(
            text="Net profit in 2007 was €200m lower than in 2006.",
            x="5.19",
            y="135",
            dx=-51,
            dy=-209,
            width=21.2,
            size=13,
            outline=False,
            mobile_fallback=True,
            connector_line=dw.ConnectorLine(),
        ),
    ],
)

chart.create()
