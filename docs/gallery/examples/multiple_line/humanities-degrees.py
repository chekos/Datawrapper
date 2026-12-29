"""Fewer students get a degree in the humanities

Four small line charts follow bachelor's degrees in selected humanities majors. Each panel has its own y axis, a shaded area, a dotted line and a note.

Original: https://datawrapper.dwcdn.net/05TMd/
Shows: small multiples, notes, highlighted ranges, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/humanities-degrees.csv"
)

shown = ["English Language & Literature", "History", "Religion", "Classical Studies"]
color = "#00807f"

note = partial(
    dw.MultipleColumnTextAnnotation,
    align="br",
    color="#006b6a",
    width=43.2,
    outline=False,
    mobile_fallback=True,
)
# A vertical dotted line, drawn in one panel only
marker = partial(
    dw.MultipleColumnRangeAnnotation,
    display="line",
    stroke_type="dotted",
    color="#00918f",
    opacity=100,
    show_in_all_plots=False,
)

chart = dw.MultipleLineChart(
    title="Fewer students get a degree in the humanities",
    intro="Number of bachelor's degrees in the humanities earned as a second major, in selected majors.",
    source_name="Humanities Indicators, 2021 | American Academy of Arts & Sciences",
    source_url="https://www.amacad.org/humanities-indicators/higher-education/humanities-bachelors-degrees-second-major",
    data=df,
    # The file has 16 majors; leave all but four out of the chart
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=major, ignore=True)
            for major in df.columns[1:]
            if major not in shown
        ],
        # Rename the "Classical Studies" header cell
        changes=[dw.DataChange(row=0, column=3, value="Classics")],
    ),
    panels=[
        # The line breaks add space below this panel title
        dw.MultipleColumnPanel(
            column="English Language & Literature",
            title="English Language &amp; Literature<br><br>",
        ),
    ],
    grid_column=2,
    grid_row_height=167,
    # Each panel reaches exactly to its own highest value
    independent_y_scales=True,
    independent_y_scales_rounded=False,
    sort=True,
    color_category={major: color for major in shown},
    lines={major: {"width": "style1"} for major in shown},
    area_fill=dw.MultipleLineAreaFill(enabled=True, color="#c4c4c4"),
    x_grid_format="YYYY",
    x_grid_label_all=True,
    y_grid_format="0.[00]a",
    y_grid_labels="outside",
    text_annotations=[
        note(
            plot="English Language & Literature",
            text="Peak: \n<b>54,169</b> students \ngot a degree in 1992",
            x="1994/08/02",
            y=4100,
            align="bl",
            width=54.8,
        ),
        note(
            plot="History",
            text="<b>35,235</b>\nstudents\nin 2012",
            x="2010/04/21",
            y=1980,
        ),
        note(
            plot="Religion",
            text="<b>4,918\n</b>students\nin 2011",
            x="2009/10/04",
            y=330,
        ),
        note(
            plot="Classical Studies",
            text="<b>1,579</b>\nstudents\nin 2010",
            x="2008/09/10",
            y=96,
        ),
        # A dot on the top of the Religion line
        note(
            plot="Religion",
            text="⬤",
            x="2010/12/22",
            y=4888,
            align="mc",
            color="#00918f",
            size=11,
            width=9,
        ),
    ],
    range_annotations=[
        marker(plot="English Language & Literature", x0="1992/09/18"),
        marker(plot="History", x0="2011/07/05"),
        marker(plot="Religion", x0="2011"),
        marker(plot="Classical Studies", x0="2010", color="#006c6b"),
    ],
)

chart.create()
