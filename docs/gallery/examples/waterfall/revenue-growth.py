"""Growth was driven almost entirely by new customers (+$520K) and upsell (+$274K)

A waterfall shows the gains and losses between one year's revenue and the next, sorted from the biggest loss to the biggest gain. Two notes compare columns with the year before.

Original: https://datawrapper.dwcdn.net/hTweq/
Shows: totals, notes, sorting, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/revenue-growth.csv",
    sep="\t",
)

chart = dw.WaterfallChart(
    title="Growth was driven almost entirely by new customers (+$520K) and upsell (+$274K)",
    data=df,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="value", number_prepend="$")],
    ),
    # The file holds a starting total and then the changes to it
    data_format="differences",
    start_column_type="total",
    end_column_enabled=True,
    end_column_label="ARR 2025",
    sort_enabled=True,
    sort_by="ascending",
    # The changes are small next to the totals, so zoom in on them
    zoom_to_differences_enabled=True,
    zoom_to_differences_total_style="column",
    color_total="#c4c4c4",
    color_positive="#376c98",
    color_negative="#fa8c00",
    bar_padding=41,
    plot_height_fixed=320,
    y_grid_format="0.[0]a",
    show_color_key=False,
    value_label_colors=True,
    show_tooltips=True,
    difference_labels_enabled=True,
    difference_labels_placement="outside",
    difference_labels_use_column_color=True,
    tooltips_totals_show_on_columns="all",
    text_annotations=[
        dw.StoredConnectorTextAnnotation(
            text="$54k less \nthan last year",
            x=2.11,
            y=1_806_000,
            dx=-10,
            dy=-91,
            width=30.9,
            connector_line=dw.StoredConnectorLine(
                type="curveRight", inherit_color=True
            ),
        ),
        dw.StoredConnectorTextAnnotation(
            text="We got 48 new \ncustomers, \n14 more than\nlast year",
            x=5.61,
            y=2_523_000,
            dx=-13,
            align="tr",
            width=37.1,
            connector_line=dw.StoredConnectorLine(enabled=False),
        ),
    ],
)

chart.create()
