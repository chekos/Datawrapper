"""Germany’s electricity generation grew by 8.2 TWh in 2025, but renewables accounted for barely any of it

A waterfall shows how much each energy source added to or took from one year's total to make the next. A dotted line splits the renewable sources from the others.

Original: https://datawrapper.dwcdn.net/L6KND/
Shows: totals, notes, custom lines, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/waterfall/german-electricity.csv",
    sep="\t",
)

# The two headings on either side of the dotted line
heading = partial(
    dw.StoredConnectorTextAnnotation,
    y=406.64,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

chart = dw.WaterfallChart(
    title="Germany’s electricity generation grew by 8.2 TWh in 2025, but renewables accounted for barely any of it",
    intro="Change in public net electricity generation by source, Germany, 2024 vs 2025, in TWh",
    source_name="Fraunhofer (PDF)",
    source_url="https://www.energy-charts.info/downloads/electricity_generation_germany_2025.pdf",
    data=df,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="generation", number_append=" TWh")],
    ),
    # The file holds a starting total and then the changes to it
    data_format="differences",
    start_column_type="total",
    start_column_label="Total<br>2024",
    end_column_enabled=True,
    end_column_label="Total<br>2025",
    # The changes are small next to the totals, so zoom in on them
    zoom_to_differences_enabled=True,
    zoom_to_differences_total_style="column",
    color_total="#454a4a",
    color_positive="#3ca5a8",
    color_negative="#f76d4c",
    bar_padding=30,
    plot_height_fixed=300,
    show_color_key=False,
    value_label_colors=True,
    show_tooltips=True,
    difference_labels_enabled=True,
    difference_labels_placement="outside",
    difference_labels_use_column_color=True,
    tooltips_totals_show_on_columns="all",
    text_annotations=[
        heading(text="<b>→\nNon-renewable\nenergy </b>\n+7.3TWh", x=5.65, width=18.2),
        heading(
            text="<b>← \nRenewable \nenergy</b>\n+0.9 TWh",
            x=5.33,
            align="tr",
            width=35.9,
        ),
        # Too wide for phones, so it moves below the chart there
        dw.StoredConnectorTextAnnotation(
            text="Fossil gas alone contributed +8.3 TWh",
            x=8.03,
            y=400.41,
            dx=23,
            dy=101,
            size=13,
            align="tr",
            width=14.4,
            outline=False,
            show_mobile=False,
            mobile_fallback=True,
            connector_line=dw.StoredConnectorLine(
                circle=True,
                arrow_head=False,
                inherit_color=True,
                target_padding=0,
            ),
        ),
    ],
    # The line that splits the sources is a very narrow highlighted range
    range_annotations=[
        dw.RangeAnnotation(
            x0=5.5,
            x1=5.56,
            display="line",
            stroke_type="dotted",
            color="#888",
            opacity=100,
        ),
    ],
)

chart.create()
