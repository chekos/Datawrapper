"""Bounty & Snickers are the two most controversial candy bars in Celebrations

Bars stacked to 100% show how much people like each chocolate. Bold labels pick out the two that divide opinion most.

Original: https://datawrapper.dwcdn.net/j1qJy/
Shows: color key, custom colors, sorting, highlighting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_bar/candy.csv"
)
# Labels can hold HTML, so bold the two chocolates named in the title
df = df.replace({"Bounty": "<b>Bounty</b>", "Snickers": "<b>Snickers</b>"})

chart = dw.StackedBarChart(
    title="Bounty & Snickers are the two most controversial candy bars in Celebrations",
    intro=(
        'Replies to the question <i>"Which one, if any, of the following best describes how\n'
        'much you like or dislike each of the following chocolates?"</i>, asked to 1855 '
        "people from Great Britain who have eaten Celebrations selection chocolates before."
    ),
    notes=(
        'The names refer to the UK version of candy bars. The European "Mars" is sold as '
        '"Milky Way" in the US, while the European "Milky Way" resembles the 3 Musketeers '
        'experience. "Galaxy" and "Galaxy Caramel" are sold as "Dove" and "Dove Caramel" '
        "in many countries, including Continental Europe.   "
    ),
    source_name="YouGov, November 2017",
    source_url="https://yougov.co.uk/news/2017/12/13/ranked-best-christmas-chocolates/",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # The data holds counts of people. This turns each row into shares of 100%.
    stack_percentages=True,
    value_label_format="0%",
    sort_bars=True,
    sort_by="I like them a lot",
    show_color_key=True,
    color_category={
        "I like them a lot": "#b03210",
        "I like them": "#f47851",
        "Neutrals and Don't know": "#dadada",
        "I dislike them": "#5d9cb8",
        "I dislike them a lot": "#15607a",
    },
    thick_bars=True,
    rules=True,
    label_alignment="right",
)

chart.create()
