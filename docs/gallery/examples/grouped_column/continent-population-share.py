"""Asia loses population share, Africa gains

Pairs of columns compare Asia's and Africa's shares of the world population in five years. The colored words in the title work as a second color key.

Original: https://datawrapper.dwcdn.net/Qs9Fl/
Shows: value labels, custom colors, color key
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_column/continent-population-share.csv",
    sep="\t",
)

chart = dw.GroupedColumnChart(
    # Each continent is highlighted in the color of its columns
    title=(
        '<b style="background:#FFC13E; color:#000; padding:1px 4px">Asia</b> '
        "loses population share, "
        '<b style="background:#30738e; color:#fff; padding:1px 4px">Africa</b> gains'
    ),
    intro=(
        "<strong>Share of the world population in Asia and Africa</strong>, in 1950, "
        "2017, 2030, 2050 and 2100, according to the UN World Population Prospect "
        "from 2017. "
    ),
    source_name="UN World Population Prospects, 2017",
    source_url="https://esa.un.org/unpd/wpp/Publications/Files/WPP2017_KeyFindings.pdf",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=year, number_append="%") for year in df.columns[1:]
        ],
    ),
    color_category={"Asia": "#ffca76", "Africa": "#30738e"},
    color_by_column=True,
    show_color_key=True,
    series_padding=20,
    show_value_labels="always",
    value_labels_prevent_overlap=True,
    value_labels_format="0,0.[00]",
    rotate_labels="off",
    plot_height_fixed=246,
)

chart.create()
