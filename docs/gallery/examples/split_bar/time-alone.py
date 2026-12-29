"""People spent more time alone in 2020 than in 2019

Grouped panels compare the hours Americans spent alone and with others, by type of household. The colored words in the intro stand in for a color key.

Original: https://datawrapper.dwcdn.net/Aax9W/
Shows: grouping, custom colors, notes
Differs: The original fades the 2019 bars and sets 2020 in bold, which this library cannot yet do for split bars.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/time-alone.csv",
    sep="\t",
)
df = df.drop(columns="Information not collected")
# A word joiner (\u2060) keeps "non–household" from breaking across two lines
others = "With non\u2060–household members"
df = df.rename(columns={"With non household members": others})
df = df.replace(
    {"Living with children ": "Living with children under 18 years old"},
)

chart = dw.SplitBarChart(
    title="People spent more time alone in 2020 than in 2019",
    intro=(
        'Waking hours spent <b style="color:white; background-color:#15607a;">alone</b>, '
        '<b style="background-color:#ffca76;">with household members</b>, or '
        '<b style="background-color:#f6aac0;">with non\u2060–household members</b>. '
        "U.S. averages for May* to December, 2019 and 2020."
    ),
    notes=(
        "* Data for 2020 is only available between May 10th and December 31st due to "
        'COVID-19 pandemic.<br> Survey respondents were asked to answer the questions "Who '
        'was in the room with you?" or "Who accompanied you?" during their activities. '
        "Answers were not collected for certain activities (grooming, personal activities, "
        "and attending high school classes). <br>For an average of 0.7\u2060–0.9 hours in "
        "each category, information was not collected. "
    ),
    source_name="American Time Use Survey",
    source_url="https://www.bls.gov/news.release/atus.t12.htm",
    byline="Aya Tanikawa",
    data=df,
    groups_column="Household composition",
    group_by_column=True,
    transformations=dw.Transform(
        column_format=[
            # As text, the years label the bars instead of getting a panel of their own
            dw.ColumnFormat(column="Year", type="text"),
            *(
                dw.ColumnFormat(column=column, number_append="h")
                for column in ("Alone", "With household members", others)
            ),
        ],
    ),
    color_by_column=True,
    color_category={
        "Alone": "#15607a",
        "With household members": "#ffca76",
        others: "#f6aac0",
    },
    value_label_format="0.0",
    value_label_alignment="right",
    thick_bars=True,
)

chart.create()
