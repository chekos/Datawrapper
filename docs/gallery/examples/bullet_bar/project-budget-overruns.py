"""How projects overshot their budgets

Thin bars for what four building and technology projects cost sit inside wide bars for what was planned. A note points to one of them.

Original: https://datawrapper.dwcdn.net/Dig4F/
Shows: notes, sorting, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bullet_bar/project-budget-overruns.csv",
    sep="\t",
)
# Smallest planned budget first. Where two match, the bigger overrun goes first.
df = df.sort_values(["Planned costs", "Actual costs"], ascending=[True, False])

chart = dw.BulletBarChart(
    title="How projects overshot their budgets",
    intro="Comparison of the original budget vs. actual costs, billions of Euros",
    source_name="SPIEGEL",
    source_url="http://www.spiegel.de/wirtschaft/grafik-wie-die-kosten-bei-grossprojekten-explodieren-a-877965.html#",
    byline="Florian Stalph",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(
                column="Planned costs", number_append="b", number_format="n1"
            ),
            dw.ColumnFormat(
                column="Actual costs", number_append="b", number_format="n0"
            ),
        ],
    ),
    # The wide bars
    base_color="#a1c4d7",
    show_color_key=True,
    value_label_format="0",
    thick_bars=True,
    rules=True,
    text_annotations=[
        dw.RowTextAnnotation(
            text="Time Magazine placed Hamburg's Elbphilharmonie on its \"World's 100 Greatest Places of 2018\" list",
            # Beside the first bar, moved so the arrow points back at it
            x=0.729,
            row_index=0,
            row_offset=-1,
            dx=27,
            dy=36,
            align="bl",
            width=61.3,
            size=12,
            connector_line=dw.ConnectorLine(),
            mobile_fallback=True,
        ),
    ],
)

chart.create()
