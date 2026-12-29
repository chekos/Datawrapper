"""YouTube, Facebook, LinkedIn, and WhatsApp are more popular among 30-49 year olds than younger users

A small column chart for each social network compares four age groups. The two youngest groups are highlighted in every panel.

Original: https://datawrapper.dwcdn.net/tjoCO/
Shows: small multiples, highlighting, value labels, custom colors, sorting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_column/social-media.csv",
    sep="\t",
)

chart = dw.MultipleColumnChart(
    title="YouTube, Facebook, LinkedIn, and WhatsApp are more popular among 30-49 year olds than younger users",
    intro='U.S. adults who say they "ever use" selected social networks, by age group.',
    notes="Survey of U.S. adults conducted Feb. 1-June 10, 2024.",
    source_name="Pew Research",
    source_url="https://www.pewresearch.org/internet/fact-sheet/social-media/",
    data=df,
    color_category={
        "Reddit": "#f86c45",
        "TikTok": "#00ada5",
        "YouTube": "#b81909",
        "Facebook": "#002490",
        "LinkedIn": "#2c63bc",
        "WhatsApp": "#2d9d18",
        "Instagram": "#e83364",
        "X (formerly Twitter)": "#494949",
    },
    color_by_column=False,
    # Order the panels by their first value, the youngest group
    sort=True,
    sort_by="start",
    # Highlighting these two ages fades the other columns
    highlights=[
        {"element": {"key": age}, "settings": {"showValue": True}}
        for age in ["30-49", "18-29"]
    ],
    bar_padding=10,
    show_value_labels="always",
    value_labels_placement="inside",
    custom_range_y=["", 100],
    y_grid_format="0.[0]%",
)

chart.create()
