"""Half of all people in Japan are almost 50 or older

Dots compare the median age of women, men and everyone in each country, with flags beside the names. Two notes point out Japan and Latvia.

Original: https://datawrapper.dwcdn.net/7mArd/
Shows: flags, shaded range, notes, color key, custom axis
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dot/japan-age.csv"
)

note = partial(
    dw.StoredConnectorArrowTextAnnotation,
    size=13,
    mobile_fallback=True,
)

chart = dw.DotPlot(
    title="Half of all people in Japan are almost 50 or older",
    intro="Median age in the three countries with the oldest population and selected other countries, in years, as projected for 2025.",
    source_name="UN World Population Prospects 2024",
    source_url="https://population.un.org/wpp/",
    data=df,
    group_by_column=False,
    color_by_column=True,
    color_category={"Combined": "#4b4f54", "Female": "#fec66a", "Male": "#94c3d1"},
    show_color_key=True,
    highlight_range=True,
    # Turns codes such as :jp: into square flags
    replace_flags="1x1",
    value_label_format="0.[0]",
    label_alignment="right",
    custom_range=[35, 62],
    custom_grid_lines=[35, 40, 45, 50, 55, 60],
    tick_position="top",
    # A note sits at a value on the axis (x) and near a row of the data
    text_annotations=[
        note(
            text="In <b>Japan,</b> half of all women are >51 years old.",
            x="51.8854",
            row_index=2,
            row_offset=-7,
            y=8,
            width=31.1,
        ),
        note(
            text="In <b>Latvia,</b> the age difference of women and men is the greatest of all countries.",
            x="48.6176",
            row_index=9,
            row_offset=-3,
            y=8,
            width=34.9,
            align="ml",
        ),
    ],
)

chart.create()
