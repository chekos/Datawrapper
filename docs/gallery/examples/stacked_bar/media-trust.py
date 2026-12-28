"""Trust in media reporting

Diverging stacked bars center each topic on the split between low and high trust.

Original: https://datawrapper.dwcdn.net/yAViP/
Shows: sorting, color key, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_bar/media-trust.csv",
    sep=";",
)

answers = {
    "Very high trust": "#15607a",
    "High trust": "#719aae",
    "No answer": "#e8e8e8",
    "Low trust": "#ff6954",
    "Very low trust": "#c71e1d",
}

chart = dw.StackedBarChart(
    title="Trust in Media Reporting",
    intro="Trust in Media Reporting regarding widely reported topics of 2015",
    source_name="Infratest dimap",
    source_url="http://www.infratest-dimap.de/umfragen-analysen/bundesweit/umfragen/aktuell/wenig-vertrauen-in-medienberichterstattung/",
    data=df,
    color_category=answers,
    reverse_order=True,
    # The file holds shares such as 0.45; a divisor of -2 multiplies them by 100
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=answer, number_divisor="-2") for answer in answers
        ],
    ),
    stack_percentages=True,
    value_label_mode="diverging",
    value_label_format="0%",
    sort_bars=True,
    sort_by="Low trust",
    thick_bars=True,
    rules=True,
    block_labels=True,
    show_color_key=True,
)

chart.create()
