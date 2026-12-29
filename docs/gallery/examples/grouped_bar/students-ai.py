"""How students are using AI

Grouped bars compare what female and male students use AI for. A note with an arrow points to the gap in graded work.

Original: https://datawrapper.dwcdn.net/Nix5Q/
Shows: notes, color key, custom colors, sorting, value labels
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_bar/students-ai.csv",
    sep="\t",
)
# The column of uses has no name in the file
df = df.rename(columns={"Unnamed: 0": "Use"})

# Name the group inside the note in its bar color
female = (
    '<b style="background:#c56e53; padding:1px 4px; color:#ffffff; '
    'box-decoration-break: clone;">Female students</b>'
)

note = partial(
    dw.RowTextAnnotation,
    text=f"{female} are less likely to use AI tools in graded work.",
    row_index=0,
    align="br",
    size=13,
    color="#494949",
    outline=False,
    connector_line=dw.ConnectorLine(),
)

chart = dw.GroupedBarChart(
    title="How students are using AI",
    intro="How U.K. university students said they used generative AI in their schoolwork:",
    notes="Note: Among students who say they ever use AI for work or study towards their course.",
    source_name="YouGov",
    source_url="https://yougov.co.uk/society/articles/52855-how-are-uk-students-really-using-ai",
    byline="Elliot Bentley",
    aria_description="A bar chart showing what percentage of students said they used generative AI in their schoolwork, grouped by the student's gender. Female students are less likely to use AI tools in graded work such as essays, but use it for tasks such as summarising sources at the same rates as male students.",
    data=df,
    # Smallest share of male students first
    sort_bars=True,
    sort_by="Male",
    reverse_order=True,
    # Female first, then male
    transformations=dw.Transform(column_order=[0, 2, 1]),
    color_category={"Female": "#c56e53", "Male": "#b8e0eb"},
    show_color_key=True,
    value_label_alignment="right",
    value_label_format="0%",
    rules=True,
    # The note needs a different place on narrow screens, so there are two copies
    text_annotations=[
        note(x=10.78, width=47.58, dx=263, dy=23.5, row_offset=-14, show_mobile=False),
        note(x=14, width=59.7, dx=147, dy=34.5, row_offset=-11, show_desktop=False),
    ],
)

chart.create()
