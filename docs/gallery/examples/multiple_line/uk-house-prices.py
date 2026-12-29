"""House prices in the U.K. have risen fastest in the south

Twelve small charts compare house prices in each part of the U.K. with the U.K. average, which is repeated in every panel. The gap between the two lines is shaded, and a band marks the financial crisis.

Original: https://datawrapper.dwcdn.net/Cyn53/
Shows: small multiples, shaded range, highlighted ranges, notes, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/uk-house-prices.csv",
    sep="\t",
)

chart = dw.MultipleLineChart(
    title="House prices in the U.K. have risen fastest in the south",
    intro="Average prices of residential properties in Scotland, Wales, Northern Ireland, and the nine regions of England.",
    source_name="U.K. Government",
    source_url="https://www.gov.uk/government/collections/uk-house-price-index-reports",
    data=df,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="East Midlands", number_prepend="£")],
    ),
    # The averages for England and the U.K. get no panel of their own
    panels=[
        dw.MultipleColumnPanel(
            column=column, show_on_desktop=False, show_on_mobile=False
        )
        for column in ["England", "United Kingdom"]
    ],
    grid_column=6,
    grid_column_mobile=3,
    grid_row_height=154,
    # Panels run from the most to the least expensive
    sort=True,
    base_color=1,
    color_category={column: 2 for column in df.columns.drop("Date")}
    | {"United Kingdom": "#e77d01"},
    interpolation="monotone-x",
    # Repeat the U.K. line in every panel and add it to the color key
    lines={
        "United Kingdom": {
            "repeat": {
                "enabled": True,
                "color": "#e77d01",
                "dash": "style0",
                "width": "style3",
                "showInLegend": True,
            },
        },
    },
    # Shade the gap between each region and the U.K.
    area_fill=dw.MultipleLineAreaFill(
        enabled=True, to="United Kingdom", color="#c4c4c4", opacity=0.17
    ),
    x_grid_format="YYYY",
    y_grid_labels="outside",
    tooltip_x_format="MMM ’YY",
    tooltip_number_format="0a",
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            plot="South East",
            text="Financial crisis",
            x="2008/06/02",
            y=18000,
            align="bl",
            width=61.5,
            size=11,
            color="#5e5e5e",
            outline=False,
            mobile_fallback=True,
        ),
    ],
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            x0="2007", x1="2009", color="#888", opacity=10
        ),
    ],
)

chart.create()
