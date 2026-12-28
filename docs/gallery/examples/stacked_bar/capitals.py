"""How many live in the capital?

Stacked bars split each country's population into the capital, other urban areas and rural areas. Country codes in the labels turn into flags.

Original: https://datawrapper.dwcdn.net/ev8d7/
Shows: flags, color key, custom colors, sorting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/stacked_bar/capitals.csv",
    sep="\t",
)

chart = dw.StackedBarChart(
    title="How many live in the capital?",
    intro="Share of population that lives in the capital, in urban areas and in rural areas, of selected countries, 2014.",
    notes=(
        '<a href="https://unstats.un.org/unsd/demographic/sconcerns/densurb/Defintion_of%20Urban.pdf">'
        'The UN defines "Urban" differently for each country.</a> To count as "urban", '
        "Japanese settlements need to have at least 50,000 inhabitants. In Iceland, 200 "
        "inhabitants are enough."
    ),
    source_name="UN Population Division",
    source_url="https://esa.un.org/unpd/wup/CD-ROM/",
    byline="Lisa Charlotte Muth",
    data=df,
    # Swaps codes such as :is: in the labels for flags
    replace_flags=dw.ReplaceFlagsType.FOUR_BY_THREE,
    value_label_format="0%",
    sort_bars=True,
    sort_by="share of people in capital",
    show_color_key=True,
    color_category={
        "share of people in capital": "#c71d1d",
        "urban and not capital": "#cdcdcd",
        "rural areas": "#e8e8e8",
    },
)

chart.create()
