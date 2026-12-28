"""Less commuting by train, more walking and cycling

Thin bars for the distance traveled during the pandemic sit inside wide bars for the year before. A color key names the two years.

Original: https://datawrapper.dwcdn.net/rLW9b/
Shows: color key, sorting, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bullet_bar/commute-by-travel-mode.csv"
)

# The color key shows the column names, so write them the way readers should see them
before = "<b>Before&nbsp;the&nbsp;pandemic</b> (2019—2020)"
during = "<b>During&nbsp;the&nbsp;pandemic</b> (2020—2021)"
df = df.rename(columns={"2019-2020": before, "2020-2021": during})
df = df.replace({"Train": "Public transport"})
# Order the rows by the thin bars. Sorting in the chart would use the wide ones.
df = df.sort_values(during, ascending=False)

chart = dw.BulletBarChart(
    title="Less commuting by train, more walking and cycling",
    byline="Simon Jockers",
    data=df,
    aria_description=(
        "This bar chart shows that before the pandemic, I primarily traveled by public transport. "
        "During the pandemic, I reduced travel by public transport by about 80%. During the "
        "pandemic, I also walked and biked slightly more than before."
    ),
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=before, number_append="km"),
            dw.ColumnFormat(column=during, number_append="km"),
        ],
    ),
    # The wide bars
    base_color="#d4cdcf",
    show_color_key=True,
    value_label_format="0,0",
    tick_position="bottom",
)

chart.create()
