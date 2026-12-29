"""Private investment and acquisitions now dominate AI dealmaking

Clusters of columns compare AI deals of four kinds in 2020 and 2025, largest 2025 value first. Notes sit inside two of the columns.

Original: https://datawrapper.dwcdn.net/fi7vm/
Shows: notes, value labels, custom colors, color key, sorting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_column/ai-dealmaking.csv"
)

deal_types = [
    "Private investment",
    "Merger/acquisition",
    "Public offering",
    "Minority stake",
]

chart = dw.GroupedColumnChart(
    title="Private investment and acquisitions now dominate AI dealmaking",
    intro="Global external corporate deals involving AI companies, adjusted for inflation.",
    notes=(
        "Doesn't include internal corporate R&D, capital expenditure (CapEx), or "
        "public-sector funding. Publicly traded companies, including large tech firms, "
        "are excluded."
    ),
    data=df,
    transformations=dw.Transform(
        column_format=[
            # Leave the totals out of the chart
            dw.ColumnFormat(column="Total", ignore=True),
            *[dw.ColumnFormat(column=name, number_prepend="$") for name in deal_types],
        ],
    ),
    color_category={"2020": "#a2dfee", "2025": "#0073b8"},
    color_by_column=True,
    # Largest 2025 value first
    sort_values=True,
    sort_by="last",
    reverse_order=True,
    series_padding=35,
    show_value_labels="always",
    value_labels_prevent_overlap=True,
    value_labels_format="0.[0]a",
    rotate_labels="off",
    text_annotations=[
        dw.TextAnnotation(
            text="Highest in 2020; lowest in 2025.",
            x="3.79",
            y="85100000000",
            align="tc",
            width=8.4,
            size=13,
            color="#00344c",
            outline=False,
            show_mobile=False,
            mobile_fallback=True,
        ),
        # The text sits low in the column, with a line pointing up from it
        dw.TextAnnotation(
            text="Nearly quad-rupled \nin five years",
            x="1.2",
            y="274600000000",
            dx=1,
            dy=275,
            align="bc",
            width=9.9,
            size=13,
            color="#f7f9ff",
            outline=False,
            connector_line=dw.ConnectorLine(inherit_color=True),
            mobile_fallback=True,
        ),
    ],
)

chart.create()
