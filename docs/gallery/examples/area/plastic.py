"""Nearly half of all plastic ever manufactured has been made since 2000

Two areas split global plastic production at the year 2000. Text notes on the chart stand in for the title, the axis label and the color key.

Original: https://datawrapper.dwcdn.net/byHi2/
Shows: notes, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/area/plastic.csv",
    sep="\t",
)

# Plain text, without the white outline that would swamp white letters, wrapped only
# where a line break says so
note = partial(dw.StoredConnectorTextAnnotation, outline=False, width=None)
no_line = dw.StoredConnectorLine(enabled=False)
# The share since 2000, written inside its area
share = partial(note, x="2012M6", y=150, color="#ffffff")

chart = dw.AreaChart(
    title="Nearly half of all plastic ever manufactured has been made since 2000",
    # A note inside the chart serves as the headline instead
    hide_title=True,
    source_name="Roland Geyer, University of California, Santa Barbara",
    source_url="http://advances.sciencemag.org/content/3/7/e1700782.full",
    data=df,
    # The total is only there to be split in two, so it is not drawn
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="total", ignore=True, number_format="n1"),
            dw.ColumnFormat(column="Until 2000", number_format="n1"),
        ],
    ),
    # Each column covers its own years, so the areas sit side by side
    stack_areas=False,
    # Draw each year as a flat step
    interpolation="step-after",
    area_opacity=1.0,
    area_separator_color="background",
    color_category={"Since 2000": "#1d81a2", "Until 2000": "#c8cbcd"},
    show_color_key=False,
    plot_height_fixed=346,
    x_grid_format="YYYY",
    y_grid_format="0,0.[00]",
    y_grid="ticks",
    y_grid_labels="outside",
    y_grid_label_align="right",
    text_annotations=[
        share(text="44%<br/>", align="br", size=23, dx=3, connector_line=no_line),
        share(
            text="of all<br/>plastic ever<br/>manufactured",
            align="tr",
            size=12,
            bold=True,
        ),
        note(
            text="Nearly half of all plastic<br/>ever manufactured ",
            x="1950M01",
            y=300,
            align="bl",
            size=19,
            bold=True,
            color="#1d81a2",
        ),
        note(
            text="has been made<br/>since 2000",
            x="1950M01",
            y=300,
            size=18,
            color="#000000",
        ),
        note(
            text="Global plastic production",
            x="1950M01",
            y=113,
            align="bl",
            size=13,
            bold=True,
            color="#4a4a4a",
        ),
        note(
            text="in millions of tons",
            x="1950M01",
            y=113,
            size=13,
            italic=True,
            color="#5d5d5d",
        ),
    ],
)

chart.create()
