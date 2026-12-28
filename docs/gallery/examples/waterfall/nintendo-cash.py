"""Nintendo's cash reserve peaked in 2021 and has shrunk since

A waterfall built from yearly cash balances shows each year's rise or fall between the first balance and the last. Notes and a shaded range pick out the years of growth. One note is copied from the original with a small error: the data shows a rise of 80%, not 81%.

Original: https://datawrapper.dwcdn.net/JarIs/
Shows: totals, notes, highlighted ranges, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/nintendo-cash.csv",
    sep="\t",
)

note = partial(dw.StoredConnectorTextAnnotation, outline=False)
# A plain line from the note to its column, starting at a dashed circle
pointer = partial(
    dw.StoredConnectorLine,
    arrow_head=False,
    circle_style="dashed",
    target_padding=0,
)

chart = dw.WaterfallChart(
    title="Nintendo's cash reserve peaked in 2021 and has shrunk since",
    intro="Nintendo annual cash on hand between 2016 and 2025",
    source_name="Macrotrends",
    source_url="https://www.macrotrends.net/stocks/charts/NTDOY/nintendo/cash-on-hand",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Nintendo annual cash on hand", number_prepend="$"),
        ],
    ),
    # The file holds each year's balance, not the change from the year before
    data_format="runningTotals",
    start_column_type="total",
    end_column_enabled=True,
    end_column_label="2026",
    connecting_lines="invisible",
    zoom_to_differences_enabled=True,
    zoom_to_differences_total_style="column",
    # No labels on the yearly changes
    difference_labels_enabled=False,
    color_total="#c4c4c4",
    color_positive="#30b8e2",
    color_negative="#e6735d",
    bar_padding=11,
    plot_height_fixed=361,
    x_grid="ticks",
    y_grid_format="0.[0]a",
    rotate_labels="off",
    show_color_key=False,
    value_label_colors=True,
    show_tooltips=True,
    tooltips_totals_show_on_columns="all",
    text_annotations=[
        note(
            text="The <b>Nintendo Switch</b> was released in March 2017",
            x=1.97,
            y=7_620_000_000,
            dx=-5,
            dy=16,
            width=26,
            connector_line=pointer(),
        ),
        note(
            text="<b>2021 sales</b> were driven by COVID-19 lockdowns, <i>Animal Crossing</i>’s success, and peak Nintendo Switch sales",
            x=5.54,
            y=15_430_000_000,
            dx=-19,
            dy=-34,
            align="tr",
            width=33.6,
            connector_line=pointer(),
        ),
        note(
            text="Nintendo started 2026 with $13.6B in cash, <b>up 81% from 2016</b>.",
            x=10.54,
            y=1_128_000_000,
            dx=-18,
            dy=10,
            align="br",
            width=25.5,
            connector_line=dw.StoredConnectorLine(arrow_head=False, target_padding=0),
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(x0=6.49, x1=0.5, color="#94c3de", opacity=10),
    ],
)

chart.create()
