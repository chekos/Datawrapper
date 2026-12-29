"""Finland has more than five nurses for every doctor

Pairs of columns compare doctors and nurses in four places. Notes replace the color key and the vertical axis, and a striped band sets one pair apart.

Original: https://datawrapper.dwcdn.net/hfDPZ/
Shows: notes, highlighted ranges, value labels, custom colors, sorting
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_column/nurses-and-doctors.csv",
    sep="\t",
)
# The first column has no name in the file
df = df.rename(columns={"Unnamed: 0": "X.1"})


# Notes without the usual outline around their letters
note = partial(dw.TextAnnotation, outline=False, mobile_fallback=True)
# The words inside two columns stand in for a color key
label = partial(note, align="tc", color="#ffffff", width=9.5, show_mobile=False)


# Nurses per doctor, written above each doctors column
ratios = [
    note(
        text=f"<b>{ratio}</b>\nnurses \nfor every \ndoctor",
        x=x,
        y=y,
        align="bl",
        width=9,
        show_mobile=False,
    )
    for ratio, x, y in [
        ("5.25", "0.6", "4.1"),
        ("4.18", "1.6", "4.66"),
        ("3.52", "2.61", "5.61"),
        ("2.49", "3.61", "4.22"),
    ]
]

chart = dw.GroupedColumnChart(
    title=(
        "Finland has more than five "
        '<b style="background:#4C86EC; color:#fff; padding:1px 4px">nurses</b> '
        "for every "
        '<b style="background:#102E93; color:#fff; padding:1px 4px">doctor</b>'
    ),
    intro="Practicing doctors and nurses per 1 000 population, 2021 (or nearest year)<br><br>",
    source_name="OECD",
    source_url="https://www.oecd.org/en/publications/society-at-a-glance-2024_918d8db3-en/full-report/component-33.html",
    data=df,
    # One cluster for each place
    transformations=dw.Transform(transpose=True),
    color_category={"Nurses": "#3488f4", "Doctors": "#002f99"},
    color_by_column=True,
    color_key=False,
    # Most nurses first
    sort_values=True,
    sort_by="last",
    reverse_order=True,
    series_padding=43,
    show_value_labels="always",
    value_labels_prevent_overlap=True,
    value_labels_placement="inside",
    value_labels_format="0.[0]",
    rotate_labels="off",
    # The labels on the columns make the grid unnecessary
    y_grid=False,
    y_grid_labels="off",
    text_annotations=[
        label(text="doctors", x="0.8", y="2.2"),
        label(text="nurses", x="1.2", y="17.5"),
        *ratios,
        dw.TextAnnotation(
            text="For \ncomparison",
            x="3.63",
            y="17.96",
            color="#728898",
            width=15.3,
            outline=False,
        ),
    ],
    # The striped band behind the last pair
    range_annotations=[
        dw.RangeAnnotation(
            x0="3.54",
            x1="4.47",
            color="#b8d8d9",
            opacity=36,
            pattern=dw.RangePattern(type="diagonal-down"),
        ),
    ],
)

chart.create()
