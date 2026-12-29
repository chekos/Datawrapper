"""The higher the degree, the higher the pay gap (2016 figures)

Each range compares the average earnings of women and men with the same level of
education. A shaded band and a note with a curved arrow point out one comparison.

Original: https://datawrapper.dwcdn.net/X385Y/
Shows: highlighted ranges, notes, value labels, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/pay-gap-highlighted.csv",
    sep="\t",
).rename(columns={"degree": "Education"})

chart = dw.RangePlot(
    title="The higher the degree, the higher the pay gap",
    intro="Average earnings of US-Americans older than 25 years, in US-Dollars by "
    "their highest degree, 2016. ",
    source_name="US Census",
    source_url="https://www.census.gov/data/tables/time-series/demo/income-poverty/cps-pinc/pinc-03.html#par_textimage_54",
    data=df,
    start_column="Women",
    end_column="Men",
    base_color="#cc5600",
    base_color2="#237266",
    range_color="gradient",
    range_end_color="#237266",
    highlight_range=True,
    show_color_key=True,
    sort_ranges=True,
    range_value_labels="both",
    value_label_format="0a",
    label_alignment="right",
    # Shade the stretch between the two numbers the note compares
    range_annotations=[
        dw.ArrowRangeAnnotation(x0=99900, x1=90800, color="#858585", opacity=14),
    ],
    text_annotations=[
        dw.StoredConnectorArrowTextAnnotation(
            text="Women with a PhD earn less than men with a Master's.",
            x=99550,
            align="bl",
            width=22.2,
            size=11,
            # Where the note sits: a row, then a nudge in pixels
            row_index=5,
            row_offset=6,
            dx=27,
            dy=-29,
            connector_line=dw.StoredConnectorLine(
                type="curveLeft",
                circle_radius=25,
                target_padding=0,
            ),
        ),
    ],
)

chart.create()
