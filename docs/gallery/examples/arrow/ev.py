"""Northern Europe and China are role models for EV adoption

Arrows show the share of new cars that were electric in 2013 and in 2023, grouped by continent. Four countries are picked out in color, with notes beside two of them.

Original: https://datawrapper.dwcdn.net/JahOj/
Shows: grouping, highlighting, notes, sorting, value labels
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/arrow/ev.csv",
    sep="\t",
)

# Pick four countries out with bold, colored names and arrows
highlight = "#c3389c"
bold = {
    name: f'<b style="color:{highlight}">{name}</b>'
    for name in ["Norway", "Netherlands", "China", "United States"]
}
df["Country"] = df["Country"].replace(bold)

note = partial(
    dw.ArrowTextAnnotation,
    size=13,
    color="#b44398",
    mobile_fallback=True,
)

chart = dw.ArrowChart(
    title="Northern Europe and China are role models for EV adoption",
    intro="Share of new cars sold that are electric (EV), 2013 and 2023. Electric cars include fully battery-electric and plug-in hybrids.",
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/electric-car-sales",
    data=df,
    groups_column="Continent",
    group_by_column=True,
    color_column="Country",
    color_by_column=True,
    base_color="#bcbcbc",
    color_category={label: highlight for label in bold.values()},
    thick_arrows=True,
    arrow_key=True,
    # Largest 2023 share first
    sort_ranges=True,
    sort_by="end",
    reverse_order=True,
    range_value_labels="end",
    value_label_format="0.[0]%",
    custom_range=[0, 100],
    text_annotations=[
        note(
            group="Europe",
            text="In 2013, the Netherlands had a higher EV share (5.5%) than most northern European countries, but <b>growth lagged behind</b>.",
            x="45",
            row_index=7,
            row_offset=-2,
            width=40.4,
        ),
        note(
            group="Asia",
            text="China's momentum is huge: \nEVs jumped from <b>6% of new cars in 2020</b> to 38% in just 3 years.",
            x="17.5",
            row_index=1,
            row_offset=-3,
            width=55.6,
        ),
    ],
)

chart.create()
