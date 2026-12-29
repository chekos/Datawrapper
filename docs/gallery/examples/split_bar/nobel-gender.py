"""Nobel Prize winners by gender

Mirrored bars compare the number of men and women awarded each prize. A note with a curved arrow singles out one winner.

Original: https://datawrapper.dwcdn.net/mX3uV/
Shows: notes, sorting, grouping, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/nobel-gender.csv",
    sep="\t",
)
# Men and women only
df = df[["Category", "Men", "Women"]]

chart = dw.SplitBarChart(
    title="Nobel Prize winners by gender",
    notes="The Nobel Peace Prize isn't just given to individuals; it has also been awarded to 30 organizations over the years, with the most recent in 2024.",
    source_name="NobelPrize.org",
    source_url="https://www.nobelprize.org/prizes/lists/all-prizes-in-economic-sciences/",
    data=df,
    # The prizes that went to the most women first
    sort_bars=True,
    sort_by="Women",
    # The two sides grow away from a shared middle
    mirror_bars=True,
    space_between_cols=0,
    color_by_column=True,
    color_category={"Men": "#bfd1db", "Women": "#242fa1"},
    # Grouping by the label column puts each prize in its own group, and compact
    # group labels set its name on the same line as its bar
    groups_column="Category",
    group_by_column=True,
    compact_group_labels=True,
    block_labels=True,
    thick_bars=True,
    rules=True,
    text_annotations=[
        dw.SplitBarTextAnnotation(
            column="Women",
            plot="Women",
            x=23.8,
            # Economics, counting from 0 in the data's own order
            row_index=1,
            row_offset=1,
            dx=36,
            dy=-34,
            width=65.8,
            align="bl",
            connector_line=dw.ConnectorLine(type=dw.ConnectorLineType.CURVE_RIGHT),
            mobile_fallback=True,
            size=13,
            text="<b>Claudia Goldin</b> won the 2023 Nobel Prize in Economics for advancing the understanding of women's labor market outcomes.",
        ),
    ],
)

chart.create()
