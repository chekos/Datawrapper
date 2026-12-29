"""Since 2022, more Germans have been over 60 than under 30. For women, that's been true since 2011

Two panels each pick out one age group, with dashed lines for men and women repeated in both. A shaded range marks the projected years and text notes name the lines.

Original: https://datawrapper.dwcdn.net/pjW2Z/
Shows: small multiples, notes, highlighted ranges, custom lines, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/german-age-groups.csv",
    sep="\t",
)

# Datawrapper saves "<" in a column name as "&lt;" in the chart's settings
OVER_60 = "Share of >60-year-olds"
UNDER_30 = "Share of &lt;30-year-olds"
# Lines for men and women, which get no panels of their own
men = ["Share of >60-year-old men", "Share of &lt;30-year-old men"]
women = ["Share of >60-year-old women", "Share of &lt;30-year-old women"]

# The two panels' own lines, repeated thinly in the other panel ...
total = {"width": "style2", "repeat": {"enabled": True, "color": "#2e2e2e"}}
# ... and dashed lines for men and women, repeated in every panel
blue = {
    "dash": "style1",
    "repeat": {"enabled": True, "color": "#699ec6", "dash": "style2"},
}
orange = {"repeat": {"enabled": True, "color": 8, "dash": "style3"}}

# Names written beside the lines, in place of a color key
label = partial(
    dw.MultipleColumnTextAnnotation,
    size=10,
    outline=False,
    mobile_fallback=True,
    connector_line=dw.ConnectorLine(
        arrow_head=False, inherit_color=True, target_padding=0
    ),
)
women_label = partial(label, color="#d06a00", plot=OVER_60)
men_label = partial(label, color="#18a1cd", plot=UNDER_30)

chart = dw.MultipleLineChart(
    title="Since 2022, more Germans have been over 60 than under 30. For women, that's been true since 2011.",
    source_name="Destatis",
    source_url="https://service.destatis.de/bevoelkerungspyramide/#!y=2012&v=2",
    data=df,
    panels=[
        dw.MultipleColumnPanel(
            column=column, show_on_mobile=False, show_on_desktop=False
        )
        for column in men + women
    ],
    # Puts the older group's panel first
    panel_sort_indexes={OVER_60: 2, UNDER_30: 4},
    lines={OVER_60: total, UNDER_30: total}
    | dict.fromkeys(men, blue)
    | dict.fromkeys(women, orange),
    color_category={OVER_60: "#2e312d", UNDER_30: "#2c3230"} | dict.fromkeys(women, 8),
    color_panel_titles=True,
    grid_column=2,
    grid_column_mobile=1,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=0.83,
    custom_range_x=[1940, 2070],
    custom_range_y=[10, ""],
    custom_ticks_x=[1950, 2000, 2050],
    x_grid="ticks",
    x_grid_label_all=True,
    x_grid_format="auto",
    y_grid_format="0.[0]%",
    tooltip_x_format="YYYY",
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            plot=OVER_60,
            text="Projection",
            x="2027/01/15",
            y=11.26,
            align="bl",
            size=11,
            italic=True,
            width=26.9,
            outline=False,
            mobile_fallback=True,
            show_in_all_plots=True,
        ),
        women_label(
            text="Since 2011, there are more &gt;60-year-old than &lt;30-year-old women.",
            x="2010/07/02",
            y=29.05,
            dy=-125,
            size=12,
            width=33.9,
            # Circle the point where the two lines cross
            connector_line=dw.ConnectorLine(
                arrow_head=False,
                circle=True,
                circle_radius=8,
                inherit_color=True,
                target_padding=0,
            ),
        ),
        women_label(
            text="Women younger than 30 years",
            x="1956/04/03",
            y=40,
            dx=-20,
            dy=18.5,
            width=26.3,
        ),
        women_label(
            text="Women older than 60 years",
            x="1992/08/17",
            y=24.52,
            dx=1,
            dy=-17.5,
            align="br",
            width=27.7,
        ),
        men_label(
            text="Men younger than 30 years",
            x="1978/05/08",
            y=45.27,
            dx=27,
            dy=-18.5,
            width=24.1,
        ),
        men_label(
            text="Men older than 60 years",
            x="2002/11/29",
            y=21.52,
            dx=-2,
            dy=25.5,
            width=23.7,
        ),
    ],
    # Shade the years that are projections
    range_annotations=[
        dw.MultipleColumnRangeAnnotation(
            plot=OVER_60,
            x0="2022",
            x1="2070",
            y0="16.3",
            y1="16.7",
            color="#888",
            opacity=10,
        ),
    ],
    area_fill=dw.MultipleLineAreaFill(color=0, opacity=0.12),
)

chart.create()
