"""European countries with lowest & highest voter turnout

Bars rank election turnout, with the three lowest and three highest picked out in color and bold among countries shown for comparison. A color key names the three groups.

Original: https://datawrapper.dwcdn.net/FdWeD/
Shows: sorting, highlighting, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bar/european-turnout.csv",
    sep="\t",
)

lowest = ["Romania (2020)", "Bulgaria (2024)", "Albania (2021)"]
highest = ["Malta (2022)", "Turkey (2023)", "Belgium (2024)"]
comparison = [
    "United Kingdom (2024)",
    "Germany (2021)",
    "Sweden (2022)",
    "Spain (2023)",
    "France (2024)",
]

# Each group of countries shares a color and a name in the color key
groups = [
    (
        lowest,
        "#c71e1d",
        "European countries with the lowest turnout in their last national elections",
    ),
    (highest, "#267c87", "…..with the highest turnout"),
    (comparison, "#c4c4c4", "for comparison"),
]

chart = dw.BarChart(
    title="European countries with lowest & highest voter turnout",
    notes="Voting is compulsory in Belgium.",
    source_name="Parties & Elections, 2024",
    source_url="http://www.parties-and-elections.eu/",
    data=df,
    color_by_column=True,
    color_category={
        country: color for countries, color, _ in groups for country in countries
    },
    category_labels={
        country: label for countries, _, label in groups for country in countries
    },
    show_color_key=True,
    # The color key lists the groups in this order
    category_order=lowest + highest + comparison,
    # Puts these names in bold
    highlighted_series=lowest + highest,
    # Lowest turnout first
    sort_bars=True,
    reverse_order=True,
    value_label_format="0.[0]%",
    # A gray track up to 100% shows how many people stayed home
    custom_range=["", 100],
    background=True,
    rules=True,
)

chart.create()
