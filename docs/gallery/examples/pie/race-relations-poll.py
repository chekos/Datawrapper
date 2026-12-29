"""Most Americans say Trump's Election has led to worse race relations in the U.S.

A pie chart shows how people answered one poll question. Each answer has its own
color, with its name and share written on the slice and listed in a color key.

Original: https://datawrapper.dwcdn.net/oVHtQ/
Shows: custom colors, color key, value labels
"""

import pandas as pd

import datawrapper as dw

# The file has no header row, so name the columns here
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/pie/race-relations-poll.csv",
    names=["Answer", "Percent"],
)

chart = dw.PieChart(
    title="Most Americans say Trump's Election has led to worse race relations in the U.S.",
    intro="% who says Donald Trump's election has led to ___ race relations in the U.S, Nov. 2016",
    source_name="Pew Research Center, Nov. 2016",
    source_url="http://www.people-press.org/2017/12/19/most-americans-say-trumps-election-has-led-to-worse-race-relations-in-the-u-s/",
    data=df,
    # Keep the order of the file instead of sorting by size
    slice_order="original",
    show_percent=True,
    # How much of the space the pie fills, in percent
    inside_labels_size=93,
    color_key_position="left",
    color_by_column=True,
    color_category={
        "Worse": "#c96248",
        "Not made a difference": "#e4d7bb",
        "Don't know": "#dad1c6",
        "Better": "#b8b203",
    },
)

chart.create()
