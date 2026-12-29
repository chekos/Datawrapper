"""Germany is the third-oldest country in the world

Dots compare the median age of men, women and everyone in each country, with flags beside the names. The three oldest countries are numbered and set in bold.

Original: https://datawrapper.dwcdn.net/0Y37z/
Shows: flags, sorting, highlighting, color key, shaded range
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dot/germany-oldest.csv",
    sep="\t",
)
# Some column names in the file start with spaces
df.columns = df.columns.str.strip()
# Set the three oldest countries in bold
df.loc[:2, "Country"] = "<strong>" + df.loc[:2, "Country"] + "</strong>"

years = partial(dw.ColumnFormat, number_append=" years", number_format="n1")

chart = dw.DotPlot(
    title="Germany is the third-oldest country in the world",
    intro="Median age in the three countries with the oldest population and selected other countries, in years",
    source_name="Estimates by the CIA World Factbook, 2018",
    source_url="https://www.cia.gov/library/publications/resources/the-world-factbook/fields/343rank.html",
    data=df,
    transformations=dw.Transform(
        # Male, Combined, Female
        column_order=[0, 2, 1, 3],
        column_format=[years(column="Male"), years(column="Female")],
    ),
    color_by_column=True,
    base_color=6,
    start_column="Male",
    end_column="Female",
    color_category={"Male": "#94c4d1", "Combined": "#545a5d", "Female": "#ffca76"},
    show_color_key=True,
    highlight_range=True,
    # Turns codes such as :jp: into round flags
    replace_flags="circle",
    sort_bars=True,
    sort_by="Combined",
    value_label_format="0.[0]",
    value_label_visibility="show",
    label_alignment="right",
    tick_position="top",
    range_extent="custom",
    custom_range=[49, 55],
)

chart.create()
