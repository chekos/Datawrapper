"""15 years of US government spending, with a highlighted range

Stacked columns break US government spending down by category. A shaded range picks out 2000 and 2005, and a note with a curved arrow compares them.

Original: https://datawrapper.dwcdn.net/6WoXe/
Shows: notes, highlighted ranges, color key, custom colors, value labels
Differs: The pale bands that connect the columns are missing, because the library has no setting for them.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_column/government-spending-annotated.csv",
    sep="\t",
)

# The names in the file end in three non-breaking spaces
colors = {
    "Government Health Care": "#3c7993",
    "Government Pensions": "#59a4a7",
    "Government Education": "#7eb69f",
    "National Defense": "#95c99b",
    "Government Welfare": "#a7c565",
    "All Other Spending": "#cccccc",
}

chart = dw.StackedColumnChart(
    title="15 years of US government spending",
    intro="In trillion US-Dollars, from 2000 to 2015.",
    data=df,
    color_by_column=True,
    color_category={name + "\xa0" * 3: color for name, color in colors.items()},
    # Each category is named beside the last column
    show_color_key=True,
    label_space=25,
    show_value_labels="always",
    bar_padding=37,
    y_grid=True,
    y_grid_format="0,0.[00]",
    x_grid_format="YYYY",
    plot_height_fixed=443,
    text_annotations=[
        dw.TextAnnotation(
            text="The US spend $1.2 trillion more in 2005 than in 2000. ",
            x="2005/01/26",
            y=4.54,
            dx=-134,
            dy=-81,
            width=40,
            outline=False,
            mobile_fallback=True,
            connector_line=dw.ConnectorLine(type="curveRight"),
        ),
    ],
    # A shaded box behind the two years the note compares
    range_annotations=[
        dw.RangeAnnotation(x0="1998/06/04", x1="2007/07/08", color="#888", opacity=10),
    ],
)

chart.create()
