"""Pinterest & Tumblr used the least, Facebook the most

Side by side panels show how often US high school graduates used each social network. Darker reds mean more frequent use.

Original: https://datawrapper.dwcdn.net/S5J4A/
Shows: custom colors, sorting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/social-networks.csv",
    sep="\t",
)

chart = dw.SplitBarChart(
    title="Pinterest & Tumblr used the least, Facebook the most",
    intro="Social network sites used by US High School graduates, by frequency, 2014",
    source_name="eMarketer",
    source_url="http://www.emarketer.com/Article/How-Elusive-Generation-Z-After-All/1011466",
    data=df,
    color_by_column=True,
    color_category={
        "I don't use it": "#E5A186",
        "Occasionally": "#dd7c64",
        "A few times a week": "#CD5947",
        "Once a day": "#B6382E",
        "A few times a day": "#99161A",
    },
    value_label_format="0%",
    # Every panel runs to 100%
    custom_range=["", 100],
    sort_bars=True,
    background=True,
    thick_bars=True,
    rules=True,
    block_labels=True,
    space_between_cols=8,
)

chart.create()
