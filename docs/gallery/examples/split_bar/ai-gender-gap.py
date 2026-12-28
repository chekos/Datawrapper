"""AI use by gender among UK students

Mirrored bars compare how often female and male students use AI. Text notes read out the main finding.

Original: https://datawrapper.dwcdn.net/cnbJ1/1/
Shows: notes, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/ai-gender-gap.csv",
    sep="\t",
)


# Name each group inside the note, in its bar color, instead of adding a key
def group(name: str, background: str, color: str) -> str:
    return (
        f'<b style="background:{background}; padding:1px 4px; color:{color}; '
        f'box-decoration-break: clone;">{name}</b>'
    )


note = partial(
    dw.SplitBarTextAnnotation,
    row_index=0,
    row_offset=-14,
    size=12,
    color="#494949",
    outline=False,
    mobile_fallback=True,
)

female = group("female students", "#c56e53", "#ffffff")
male = group("male students", "#b8e0eb", "#494949")

chart = dw.SplitBarChart(
    title="The AI gender imbalance",
    intro="How often U.K. university students said they use AI programs or features when studying:",
    source_name="YouGov",
    source_url="https://yougov.co.uk/society/articles/52855-how-are-uk-students-really-using-ai",
    byline="Elliot Bentley",
    aria_description=(
        "A bar chart showing that fewer female students have used AI for their studies than male "
        "students, and even those that have used them tend to use them more often. Only 27% of "
        "female students use AI at least once a week compared to 43% of male students."
    ),
    data=df,
    # Female first, then male
    transformations=dw.Transform(column_order=[0, 2, 1]),
    # The two sides grow away from a shared middle
    mirror_bars=True,
    thick_bars=True,
    custom_range=["", 35],
    color_by_column=True,
    color_category={"Female": "#c56e53", "Male": "#b8e0eb"},
    label_alignment="right",
    value_label_alignment="right",
    value_label_format="0%",
    text_annotations=[
        note(
            column="Female",
            x=28.7767,
            width=48.371,
            text=f"Only <b>27%</b> of {female} use AI at least once a week...",
        ),
        note(
            column="Male",
            x=31.822,
            width=43.892,
            align="tr",
            text=f"...compared to <b>43%</b> of {male}.",
        ),
    ],
)

chart.create()
