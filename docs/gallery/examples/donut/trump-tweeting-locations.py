"""Where does @realDonaldTrump do his tweeting?

A donut chart shows which devices and apps were used to publish tweets. Labels
sit outside in the color of their slice, and custom text fills the hole.

Original: https://datawrapper.dwcdn.net/s2ThD/
Shows: totals, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/donut/trump-tweeting-locations.csv"
)

blue = "rgb(29, 161, 242)"
gray = "rgb(101, 119, 134)"

chart = dw.DonutChart(
    # Titles and labels can be styled with HTML
    title=f'<span style="font-weight:lighter;color:{blue}">Where does @realDonaldTrump do his tweeting?</span>',
    intro=f"<span style='color:{gray}'>Device or platform used to publish tweets</span>",
    source_name="Trump Twitter Archive",
    source_url="http://www.trumptwitterarchive.com/",
    data=df,
    # Labels around the donut instead of on it, colored like their slices
    inside_labels=False,
    outside_labels=True,
    outside_labels_color=True,
    # Despite its name, this is needed to size the donut even with outside labels
    size_with_inside_labels=50,
    # Write our own text in the hole
    center_label=True,
    center_label_type="custom",
    center_label_custom_text=f'<span style="font-size:12px;color:{gray}">Total:</span><br><b style="font-size:16px;color:{blue}">23,946 </b>',
    show_color_key=False,
    # Slices not listed here get the base color
    color_by_column=True,
    base_color="#657786",
    color_category={"iPhone": "#1da1f2", "Media Studio": "#59c4ff"},
)

chart.create()
