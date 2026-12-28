"""Pay gap by education

Each range compares the average earnings of men and women with the same degree, on an axis with hand-picked grid lines.

Original: https://datawrapper.dwcdn.net/gnL2p/3/
Shows: custom axis, value labels, notes, highlighted ranges
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/pay-gap-custom-axis.csv",
)

chart = dw.RangePlot(
    title="The higher the degree, the higher the pay gap – up to a Master's",
    intro="Average earnings of US-Americans >25 years, in US-Dollars by their highest degree, 2024.",
    source_name="US Census",
    source_url="https://www.census.gov/data/tables/2025/demo/cps/pinc-03.html",
    data=df,
    base_color="#0094aa",
    base_color2="#09149b",
    range_color="gradient",
    range_value_labels="both",
    value_label_format="0a",
    # A hand-picked axis: its ends and every grid line
    range_extent="custom",
    custom_range=[20000, 180000],
    custom_grid_lines=list(range(20000, 200000, 20000)),
    axis_label_format="0a",
    # The "$" set on this column is also used on the axis
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="Women", number_prepend="$")],
    ),
    text_annotations=[
        dw.StoredConnectorArrowTextAnnotation(
            text="Women with a PhD earn less than men with a Master's.",
            x=132106,
            y="Some college, no degree",
            align="bl",
            width=20.4,
            size=13,
            outline=False,
            connector_line=dw.StoredConnectorLine(enabled=False),
            row_index=4,
            row_offset=6,
        ),
    ],
    # Shade the stretch between the two numbers the note compares
    range_annotations=[
        dw.ArrowRangeAnnotation(
            x0=128700,
            x1=144400,
            y0="Less Than 9th Grade",
            y1="Doctorate Degree",
            color="#cccccc",
            opacity=30,
        ),
    ],
)

chart.create()
