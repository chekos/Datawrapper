"""Italians, Russians, and South Koreans all speak English with moderate proficiency

Arrows show how each country's English test score changed from 2020 to 2022, grouped by proficiency. In each group a shaded band marks a range of scores and a note explains the level.

Original: https://datawrapper.dwcdn.net/0tEbU/
Shows: grouping, highlighted ranges, notes, custom colors, value labels
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/arrow/english.csv",
    sep="\t",
)

high = "High or very high English proficiency"
moderate = "Moderate proficiency"
low = "Low or very low proficiency"

# Each note and shaded band belongs to one group of countries. Datawrapper hides a note
# in the second or third group if it also has a row_offset
note = partial(dw.ArrowTextAnnotation, size=13, mobile_fallback=True)
band = partial(dw.ArrowRangeAnnotation, opacity=11, stroke_width=1, is_valid=True)

chart = dw.ArrowChart(
    title="Italians, Russians, and South Koreans all speak English with moderate proficiency.",
    intro="Test results and EPI Proficiency Bands of Education First (EF), 2020 and 2022.",
    notes=(
        "The 2022 data is based on results from more than 2,100,000 test takers around the world "
        "who took the EF Standard English Test (EF SET) or one of the EF English placement tests "
        "in 2021; the 2020 data is based on results from 2019. The median age of the test takers was 25."
    ),
    data=df,
    # Each arrow starts at 2020, although 2022 comes first in the file
    transformations=dw.Transform(column_order=[0, 2, 1, 3]),
    groups_column="Proficiency",
    group_by_column=True,
    color_column="Proficiency",
    color_by_column=True,
    color_category={high: "#4c5bd7", moderate: "#00ad94", low: "#ffb033"},
    arrow_key=True,
    base_color="#2e2e2e",
    # Label each arrow with the change, not the scores
    range_value_labels="diff",
    value_label_format="0,0.[00]",
    text_annotations=[
        note(
            group=high,
            text="<b>Similar to a higher B2/lower C1 level.</b> On average, people can read a newspaper or give a presentation.",
            x="544.2264",
            row_index=0,
            row_offset=-5,
            width=39.067,
            align="tr",
            color="#4c5bd7",
        ),
        note(
            group=moderate,
            text="<b>Similar to a lower B2 level.</b> On average, people can write professional emails on familiar subjects.",
            x="555.9897",
            row_index=0,
            width=31.5,
            color="#00ad94",
        ),
        note(
            group=low,
            text="<b>Similar to the B1 level.</b> On average, people can do small talk and find their way as tourists.",
            x="503.7627",
            row_index=4,
            width=35.3,
            align="bl",
            color="#e77d01",
        ),
    ],
    range_annotations=[
        band(group=high, x0="550", x1="650", color="#4c5bd7"),
        band(group=moderate, x0="500", x1="550", color="#00ad94"),
        band(group=low, x0="400", x1="500", color="#ffb033"),
    ],
)

chart.create()
