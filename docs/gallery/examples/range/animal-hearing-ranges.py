"""Can we hear the same sounds animals do?

Each range runs from the lowest to the highest frequency that humans and three
animals can hear or voice. The rows are grouped, with one group for each animal.

Original: https://datawrapper.dwcdn.net/C8ofU/
Shows: grouping, value labels, custom colors, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/animal-hearing-ranges.csv",
    sep="\t",
)

# Elephants and dolphins "vocalize" where humans and dogs "voice"
df.loc[
    df["Animal"].isin(["Elephant", "Dolphin"]) & (df["Species"] == "Voicing"),
    "Species",
] = "Vocalizing"

chart = dw.RangePlot(
    title="Can we hear the same sounds animals do?",
    intro="Full range of frequencies that different animals can hear and produce.",
    byline="Livnah, Datawrapper",
    data=df,
    # Despite its name, the "Species" column says whether a row is hearing or voice
    label_column="Species",
    groups_column="Animal",
    group_by_column=True,
    start_column="Minimum",
    end_column="Maximum",
    # The dots share one color, and the lines between them get another
    base_color="#15607a",
    base_color2="#15607a",
    fixed_range_color="#eb5057",
    # Names the two ends above the first range
    show_color_key=True,
    range_value_labels="both",
    value_label_format="0a",
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=column, number_append="\xa0Hz")
            for column in ("Minimum", "Maximum")
        ],
    ),
    # Fit the axis to the data, with only two grid lines
    range_extent="data",
    custom_grid_lines=[0, 150000],
)

chart.create()
