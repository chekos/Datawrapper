"""Land use in Germany, with the total in the middle

A donut chart shows how Germany's land is used. Names and shares appear on the
slices and in a color key, and the total area sits in the hole.

Original: https://datawrapper.dwcdn.net/6uVIn/
Shows: totals, value labels, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/donut/land-use-germany-labels.csv",
    sep="\t",
)

chart = dw.DonutChart(
    title="Land use in Germany",
    intro="How are the 357,580 km² used that cover the territory of Germany?",
    source_name="Umweltbundesamt",
    source_url="https://www.umweltbundesamt.de/daten/flaeche-boden-land-oekosysteme/flaeche/struktur-der-flaechennutzung#textpart-1",
    data=df,
    # The unit is added after every number, including the percentages
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(
                column="square km", number_append=" km&#178;", number_format="n0"
            )
        ],
    ),
    show_percent=True,
    # Add up all the slices and print the sum in the hole
    center_label=True,
    center_label_total_text="Total",
    donut_hole_size=45,
    size_with_inside_labels=85,
    color_key_position="right",
    color_key_values=True,
    color_by_column=True,
    color_category={
        "Agriculture": "#97cb7c",
        "Forest": "#468340",
        "Housing & traffic": "#bf9988",
        "Other land": "#989898",
        "Water": "#62a0bd",
    },
)

chart.create()
