"""Hydrogen makes up more than 90 percent of all atoms and three quarters of the mass of the universe

Two donuts compare the elements in humans with those in the universe, with hydrogen's
share written in each hole and the rarer elements grouped as "Other".

Original: https://datawrapper.dwcdn.net/zvskQ/
Shows: small multiples, grouping, color key, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/hydrogen-atoms.csv",
    sep="\t",
)

# Each column header becomes the title under its donut
df.columns = ["Name", "in <b>Humans</b>", "in the <b>Universe</b>"]

chart = dw.MultipleDonutChart(
    title="Hydrogen makes up more than 90 percent of all atoms and three quarters of the mass of the universe",
    intro="Share of chemical elements in humans vs in the universe",
    source_name="periodictable.com",
    source_url="http://periodictable.com",
    data=df,
    # Palette color 6, a gray, is left for the "Other" slice
    base_color=6,
    color_category={
        "Oxygen": 2,
        "Carbon": "#008495",
        "Hydrogen": "#5ea47b",
        "Nitrogen": "#c2ca9f",
        "Helium": "#e6b583",
    },
    donut_hole_size=46,
    pie_size=92,
    color_key_position="left",
    show_percent=True,
    # Write one row, Hydrogen (row 0), in each hole instead of the total
    donut_center_label=True,
    donut_center_label_type="single",
    donut_center_label_row=0,
)

chart.create()
