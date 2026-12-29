"""The summer holidays in Berlin over time from 2004 to 2024

Each range runs from the first to the last day of one year's summer holidays.
The values are dates, and every line fades from the start color to the end color.

Original: https://datawrapper.dwcdn.net/RksHX/
Shows: value labels, custom axis, custom colors, color key, sorting
"""

import pandas as pd

import datawrapper as dw

# Every date is written in 2020, so that all the years share one summer
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/berlin-summer-holidays.csv",
    sep="\t",
)

chart = dw.RangePlot(
    title="The summer holidays in Berlin over time from 2004 to 2024",
    source_name="schulferien.org",
    source_url="https://www.schulferien.org/deutschland/ferien/sommerferien/berlin/",
    data=df,
    language="en-IE",
    start_column="Start",
    end_column="End",
    # Newest year on top
    reverse_order=True,
    base_color="#fa8c00",
    base_color2="#c71e1d",
    range_color="gradient",
    show_color_key=True,
    # Show the day and month, and leave out the year
    value_label_format="MMM DD",
    range_value_labels="both",
    range_extent="custom",
    custom_range=["06/01/2020", "10/01/2020"],
    custom_grid_lines=[f"{month:02}/01/2020" for month in range(6, 11)],
)

chart.create()
