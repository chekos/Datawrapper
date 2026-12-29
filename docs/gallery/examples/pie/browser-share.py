"""More than every second web user uses Chrome

A pie chart shows the market share of web browsers. One blue slice stands out from
the gray ones, and every slice is named by a label outside the pie.

Original: https://datawrapper.dwcdn.net/xCtSP/
Shows: highlighting, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/pie/browser-share.csv",
    sep="\t",
)
# Give the last row a tidier name
df = df.replace({"misc": "Misc."})

chart = dw.PieChart(
    title="More than every second web user uses Chrome",
    intro="Web browser market share, October 2020. This report was generated on 10/31/2020 based on the past month's traffic to all websites that use W3Counter's free web stats.",
    source_name="W3Counter",
    source_url="https://www.w3counter.com/globalstats.php?year=2018&month=11",
    data=df,
    # Keep the order of the file instead of sorting by size
    slice_order="original",
    # Draw all six rows; by default the smaller ones merge into "Other"
    group_num_slices=7,
    show_percent=True,
    # Name the slices outside the pie, so no color key is needed
    show_inside_labels=False,
    show_outside_labels=True,
    outside_labels_size=60,
    show_color_key=False,
    # Shades of gray keep the eye on Chrome. Slices not listed get the base color
    color_by_column=True,
    base_color="#f0f0f0",
    color_category={
        "Chrome": "#338fb1",
        "Safari": "#bcbcbc",
        "Internet Explorer & Edge": "#cecece",
        "Firefox": "#e0e0e0",
        "Misc.": "#eeeeee",
    },
)

chart.create()
