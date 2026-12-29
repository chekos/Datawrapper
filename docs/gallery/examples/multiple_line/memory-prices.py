"""Memory prices rise as demand soars

Four small line charts show daily prices of computer memory, in blue for short-term and dark grey for long-term storage. Each panel has its own y axis and a large note with the percentage rise.

Original: https://datawrapper.dwcdn.net/3FUZl/
Shows: small multiples, notes, custom colors, symbols
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/memory-prices.csv",
    sep="\t",
)

blue, grey = "#234c9c", "#2e2e2e"

# The big percentage in the lower right of each panel
rise = partial(
    dw.MultipleColumnTextAnnotation,
    size=20,
    bold=True,
    align="br",
    width=34,
    outline=False,
    mobile_fallback=True,
)

chart = dw.MultipleLineChart(
    title="Memory prices rise as demand soars",
    # The colored words in the intro work as the color key
    intro=(
        f'Average consumer prices for <b style="background:{blue}; color:white; padding:1px 4px">short-term RAM</b> '
        f'and <b style="background:{grey}; color:white; padding:1px 4px">long-term storage</b> memory'
    ),
    source_name="Pangoly",
    source_url="https://pangoly.com/en/price-trends",
    byline="Elliot Bentley",
    data=df,
    transformations=dw.Transform(
        # The first column is the x axis, so move the dates (the last one) to the front
        column_order=[4, 0, 1, 2, 3],
        column_format=[
            dw.ColumnFormat(column=column, number_prepend="$")
            for column in df.columns.drop("date_clean")
        ],
    ),
    panels=[
        dw.MultipleColumnPanel(column=column, title=title)
        for column, title in {
            "16GB DDR4": "16GB RAM (DDR4)",
            "32GB DDR5": "32GB RAM (DDR5)",
            "1TB_hdd": "1TB hard disk drive",
            "500GB_ssd": "500GB solid state drive (SATA 6 Gb/s)",
        }.items()
    ],
    grid_column=2,
    grid_column_mobile=1,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=0.8,
    independent_y_scales=True,
    color_panel_titles=True,
    base_color=blue,
    color_category={"1TB_hdd": grey, "500GB_ssd": grey},
    symbols=dw.MultipleLineSymbols(enabled=True, size=4),
    area_fill=dw.MultipleLineAreaFill(enabled=True, color=0, use_line_color=True),
    custom_range_x=[2025, ""],
    custom_ticks_x=["01/2025", "01/2026"],
    x_grid="on",
    x_grid_label_all=True,
    y_grid_label_align="right",
    tooltip_x_format="MMMM D, YYYY",
    tooltip_number_format="0.[0]",
    text_annotations=[
        rise(plot="16GB DDR4", text="+217%", color=blue, x="2026/07/15", y=14.3),
        rise(plot="32GB DDR5", text="+372%", color=blue, x="2026/07/25", y=40.4),
        rise(plot="1TB_hdd", text="+94%", color=grey, x="2026/07/22", y=9.3),
        rise(plot="500GB_ssd", text="+189%", color=grey, x="2026/07/23", y=15),
    ],
)

chart.create()
