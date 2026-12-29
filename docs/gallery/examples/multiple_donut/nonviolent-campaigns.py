"""Non-violent campaigns are more often successful than violent ones

Two donuts compare how non-violent and violent campaigns ended, with each donut's
total written in its hole.

Original: https://datawrapper.dwcdn.net/UNzca/
Shows: small multiples, color key, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/nonviolent-campaigns.csv",
)

# Longer, clearer names for the rows and the two donuts
df.columns = ["Result", "<b>Non-violent protests</b>", "<b>Violent protests</b>"]
df["Result"] = [
    "succeeded campaigns",
    "not fully succeeded",
    "failed",
    "ongoing",
    "not classified",
]

intro = (
    "<b>Non-violent</b>&nbsp;and&nbsp;<b>violent</b>&nbsp;civil resistance campaigns in "
    "the world (1900-2019) and their results. <br><br>\n\n\n"
    "According to the data source,&nbsp;<b>non-violent&nbsp;</b>campaigns&nbsp;are "
    "protests where “the majority of participants are&nbsp;unarmed”."
    "&nbsp;<b>Succeeded&nbsp;</b> campaigns&nbsp;“achieved&nbsp;100%&nbsp;of its "
    "stated goals within a year of the peak of activities”, and&nbsp;<b>not fully "
    "succeeded</b> campaigns “achieved&nbsp;some&nbsp;of its stated goals”.\n"
)

chart = dw.MultipleDonutChart(
    title="Non-violent campaigns are more often successful than violent ones",
    intro=intro,
    source_name="NAVCO Data Project",
    source_url="https://dataverse.harvard.edu/dataverse/navco",
    byline="Edurne Morillo",
    data=df,
    color_category={
        "succeeded campaigns": "#40916c",
        "not fully succeeded": "#74c69d",
        "failed": "#c8b9c1",
        "ongoing": "#e0e0e0",
        "not classified": "#f0f0f0",
    },
    donut_hole_size=45,
    slice_order="original",
    pie_size=81,
    # The file holds counts; label each slice with its share
    show_percent=True,
    # The hole shows the number of campaigns
    donut_center_label=True,
    donut_center_label_total_text="Total <br> campaigns",
)

chart.create()
