"""Wait time for new seasons since 1960

Three small charts show the share of TV seasons by how long they took to arrive, drawn as filled step lines. Circled notes point at the latest values, and dotted lines make a shared grid.

Original: https://datawrapper.dwcdn.net/MzDlU/
Shows: small multiples, notes, highlighted ranges, custom axis
"""

from functools import partial

import pandas as pd

import datawrapper as dw

# Keep the "NA" cells as written, the way the original chart has them
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/tv-season-wait-times.csv",
    keep_default_na=False,
    na_values=[""],
)

hidden = [
    "sum",
    "invert",
    "a year or less",
    "more than a year",
    "more than two years",
    "more than three years",
    "median_dayswaited",
]

circle = dw.ConnectorLine(
    circle=True,
    arrow_head=False,
    circle_radius=11,
    inherit_color=True,
    target_padding=0,
)
note = partial(
    dw.MultipleColumnTextAnnotation,
    size=12,
    color="#d3373a",
    align="br",
    outline=False,
    connector_line=circle,
    mobile_fallback=True,
)

# Draw the grid by hand, as faint dotted lines that show in every panel
grid_line = partial(
    dw.MultipleColumnRangeAnnotation,
    display="line",
    stroke_type="dotted",
    stroke_width=1,
    color="#c40000",
    opacity=27,
)

chart = dw.MultipleLineChart(
    title="Wait time for new seasons since 1960",
    hide_title=True,
    notes="Wait time is defined as the time between the end of a season and the start of a new season.",
    source_name="TVMaze API",
    source_url="https://www.tvmaze.com/api",
    byline="Lisa Charlotte Muth",
    data=df,
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="row", ignore=True)],
    ),
    panels=[
        *[
            dw.MultipleColumnPanel(
                column=column, show_on_desktop=False, show_on_mobile=False
            )
            for column in hidden
        ],
        dw.MultipleColumnPanel(
            column="share_ayearorless",
            title="Wait time for the current season of a year or less",
        ),
        dw.MultipleColumnPanel(
            column="share_morethanayear", title="Wait time of up to two years"
        ),
        dw.MultipleColumnPanel(
            column="share_morethantwoyears", title="Wait time of more than two years"
        ),
        # A fourth panel that only phones show
        dw.MultipleColumnPanel(
            column="shar_morethanthreeyears",
            title="Wait time of more than two years",
            show_on_desktop=False,
        ),
    ],
    grid_column=3,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=1.22,
    # The line itself is see-through, so only the fill shows
    base_color="#3b353400",
    interpolation="step",
    area_fill=dw.MultipleLineAreaFill(enabled=True, color="#ff6b6a", opacity=0.97),
    custom_range_x=[1960, ""],
    custom_range_y=["", 100],
    custom_ticks_y=[25, 50, 75],
    x_grid_format="YYYY",
    x_grid_label_all=True,
    y_grid_format="0.[0]%",
    sync_multiple_tooltips=False,
    text_annotations=[
        note(
            plot="share_morethanayear",
            text="30% of all seasons in 2024 aired after a wait of more than a year",
            x="2022/12/01",
            y=31,
            dx=-27,
            dy=-23,
            width=69,
        ),
        note(
            plot="share_morethantwoyears",
            text="10% aired after a wait of more than two years",
            x="2023/04/01",
            y=11.4,
            dx=-44,
            dy=-47,
            width=65.4,
        ),
    ],
    range_annotations=[
        # A pale background behind the whole plot
        dw.MultipleColumnRangeAnnotation(
            x0="1960/01/01", x1="2023/09/18", color="#e8afa3", opacity=9
        ),
        *[grid_line(x0=year) for year in ["1960/03", "1980", "2000", "2023/09"]],
        *[grid_line(type="y", y0=value) for value in [25, 50, 75, 100]],
    ],
)

chart.create()
