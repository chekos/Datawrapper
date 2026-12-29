"""The transition from the Late Pleistocene to the Holocene

A timeline drawn as a range plot: each line spans one cold period. Shaded bands
and notes mark the two epochs, and a dashed line marks year zero.

Original: https://datawrapper.dwcdn.net/7zT0z/
Shows: highlighted ranges, notes, custom lines, custom axis, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/pleistocene-to-holocene.csv",
    sep="\t",
)

epoch = partial(
    dw.StoredConnectorArrowTextAnnotation,
    outline=False,
    bold=True,
    italic=True,
    color="#727272",
    align="bl",
    connector_line=dw.StoredConnectorLine(enabled=False),
    mobile_fallback=True,
    row_index=2,
    row_offset=2,
)
band = partial(dw.ArrowRangeAnnotation, show_in_all_plots=True)

chart = dw.RangePlot(
    title="The transition from the Late Pleistocene to the Holocene",
    intro="The three geological periods named after <i>Dryas</i> occurred in the late "
    "Pleistocene epoch (20,000–12,000 years ago), with temperatures ~5–10°C cooler "
    "than at the start of the Holocene.",
    notes='In years before "present" (~1950).',
    source_name="Britannica",
    source_url="https://www.britannica.com/science/Younger-Dryas-climate-interval",
    byline="Eleni Tsagkaropoulou",
    data=df,
    label_column="Event",
    start_column="Start Year BP",
    end_column="End Year BP",
    base_color="#416661",
    base_color2="#416661",
    fixed_range_color="#00525e",
    range_end_shape="line",
    sort_ranges=True,
    # Put each name beside its line, in place of a column of labels
    label_alignment="direct",
    show_value_labels=False,
    # The axis takes its " years" from this column
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="Start Year BP", number_append=" years")],
    ),
    axis_label_format="0,0.[00]",
    range_extent="custom",
    custom_range=[-25000, 0],
    custom_grid_lines=[-20000, -10000, 0],
    range_annotations=[
        band(x0=-11000, x1=-25000, color="#ecf3dc", opacity=90),
        band(x0=-11000, x1=0, color="#999897", opacity=20),
        band(
            x0=0,
            x1=0,
            display="line",
            stroke_type="dashed",
            color="#2e2e2e",
            opacity=100,
        ),
    ],
    text_annotations=[
        epoch(text="Late Pleistocene", x=-24650, width=21.9),
        epoch(text="Holocene", x=-10630, width=22.3),
    ],
)

chart.create()
