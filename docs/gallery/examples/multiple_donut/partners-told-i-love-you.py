"""How many partners have you told "I love you"?

A donut for each age group shows how many partners people have told they love, with
the share for one partner written in each hole.

Original: https://datawrapper.dwcdn.net/jGfKb/
Shows: small multiples, highlighting, color key, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/partners-told-i-love-you.csv",
    sep="\t",
)

chart = dw.MultipleDonutChart(
    title='How many partners have you told "I love you"?',
    intro="Survey of 986 adults in June 2015.",
    source_name="YouGov",
    source_url="https://d25d2506sfb94s.cloudfront.net/cumulus_uploads/document/5uh6ag8xii/tabs_OPI_exes_20150608.pdf",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # Numbers pick colors from the Datawrapper theme's palette
    color_category={
        "none": 2,
        "1 partner": 7,
        "2 partners": 9,
        "3 partners": "#ffefa4",
        "4 partners": "#eef4c4",
        "5 partners": "#e9f8d1",
        "6 partners": "#d1f1d0",
        "7 partners": "#c2f1da",
        "8 partners": "#b5efdd",
        "9 partners": "#99e9eb",
        "10+ partners": "#7cc9d0",
    },
    # Fade every slice but these two
    highlighted_series=["1 partner", "none"],
    donut_hole_size=46,
    slice_order="original",
    pie_size=94,
    # Wide cells put two donuts on each line
    min_column_width=220,
    # Show all eleven rows instead of grouping the later ones into "Other"
    group_num_slices=12,
    show_percent=True,
    color_key_position="left",
    # Write one row, "1 partner" (counting from 0), in each hole
    donut_center_label=True,
    donut_center_label_type="single",
    donut_center_label_row=1,
)

chart.create()
