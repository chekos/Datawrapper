"""Land use in Germany

A pie chart shows how Germany's land is used, with the values listed in the color key.

Original: https://datawrapper.dwcdn.net/oMYwQ/7/
Shows: color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/pie/land-use-germany.csv",
    sep="\t",
)

chart = dw.PieChart(
    title="Land use in Germany",
    source_name="Umweltbundesamt",
    source_url="https://www.umweltbundesamt.de/daten/flaeche-boden-land-oekosysteme/flaeche/struktur-der-flaechennutzung#textpart-1",
    data=df,
    slices_column="square km",
    color_category={
        "Agriculture": "#97cb7c",
        "Forest": "#458556",
        "Housing & traffic": "#bf9988",
        "Other land": "#989898",
        "Water": "#62a0bd",
    },
    # Names and values go in a key, so small slices stay readable
    color_key_position="right",
    color_key_values=True,
    label_text_slices=False,
    # Despite its name, this sets how large the pie is drawn
    inside_labels_size=88,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(
                column="square km", number_append=" km²", number_format="n0"
            )
        ],
    ),
)

chart.create()
