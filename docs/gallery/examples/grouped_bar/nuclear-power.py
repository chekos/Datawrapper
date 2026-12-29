"""The U.S. has the most nuclear power today, but won't for long

Grouped bars set each country's working reactors against those being built. A pale background behind the bars and a text note help make the point.

Original: https://datawrapper.dwcdn.net/wNjD0/
Shows: notes, color key, custom colors, sorting, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_bar/nuclear-power.csv",
    sep="\t",
)
# The country column has no name in the file
df = df.rename(columns={"Unnamed: 0": "Country"})

columns = ["Existing", "Under construction"]

chart = dw.GroupedBarChart(
    title="The U.S. has the most nuclear power today, but won't for long",
    intro="in 2025, nuclear reactors were in operation in over 30 countries. This chart shows a few of them.",
    source_name="IEA",
    source_url="https://www.iea.org/reports/global-energy-review-2026/technology-nuclear",
    data=df,
    # Most working capacity first
    sort_bars=True,
    sort_by="Existing",
    color_category={"Existing": "#d00058", "Under construction": "#770021"},
    show_color_key=True,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column=c, number_append=" GW") for c in columns],
    ),
    # Shade the full width behind each bar
    background=True,
    thick_bars=True,
    rules=True,
    text_annotations=[
        dw.RowTextAnnotation(
            text="In 2025, work started on ten new reactors, <b>nine of them in China and one in Russia</b>.",
            x=63.8,
            width=34.1,
            row_index=4,  # China, counting from 0 in the data's own order
            row_offset=-26,
            outline=False,
        ),
    ],
)

chart.create()
