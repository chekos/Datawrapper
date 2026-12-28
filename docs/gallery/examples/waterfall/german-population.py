"""Germany's population change

A waterfall adds births and immigration and takes away deaths and emigration to get from one year's total to the next.

Original: https://datawrapper.dwcdn.net/Nxpou/5/
Shows: totals, notes, highlighted ranges, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/german-population.csv",
    sep="\t",
)

note = partial(
    dw.StoredConnectorTextAnnotation,
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)
year = partial(note, bold=True, align="tc", width=6.25)
heading = partial(note, size=13, color="#2e2e2e")

chart = dw.WaterfallChart(
    title="Germany’s population is growing thanks to immigration",
    intro="Number of births, deaths, immigration, and emigration in Germany, 2024<br><br>",
    source_name="Destatis",
    source_url="https://www.destatis.de/EN/Themes/Society-Environment/Population/Migration/Tables/migration-year-01.html",
    data=df,
    # The file holds a starting total and then the changes to it
    data_format="differences",
    start_column_type="total",
    end_column_enabled=True,
    end_column_label=" ",
    sort_enabled=False,
    color_positive="#1f6d9c",
    color_negative="#fa8c00",
    color_total="#8F9595",
    connecting_lines="thick",
    bar_padding=25,
    plot_height_fixed=388,
    show_color_key=False,
    # The changes are small next to 83 million people, so zoom in on them
    zoom_to_differences_enabled=True,
    zoom_to_differences_total_style="point",
    custom_range_y=["", 85100000],
    y_grid="off",
    y_grid_labels="off",
    y_grid_format="0.[0]a",
    value_labels_show_on_columns="totals",
    value_label_colors=True,
    difference_labels_use_column_color=False,
    show_tooltips=True,
    difference_labels_enabled=True,
    difference_labels_placement="inside",
    text_annotations=[
        year(text="2023", x=1, y=83375201),
        year(text="2024", x=6, y=83480365),
        heading(
            text="<b>Natural population change</b>\n\nSince 1972, deaths have outnumbered births.",
            x=1.67,
            y=85015133,
            width=27.5,
        ),
        heading(text="<b>Net migration</b>", x=3.63, y=85008893, width=27.7),
    ],
    # A faint box behind each of the two groups
    range_annotations=[
        dw.RangeAnnotation(
            x0=1.43, x1=3.51, y0=83124853, y1=83187591, color="#888", opacity=6
        ),
        dw.RangeAnnotation(
            x0=3.49, x1=5.55, y0=82615985, y1=82811167, color="#888", opacity=15
        ),
    ],
)

chart.create()
