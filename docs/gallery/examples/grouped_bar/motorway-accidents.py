"""Severe accidents on German motorways

Grouped bars compare accident rates on motorways with and without speed limits. The colored words in the intro do the job of a color key.

Original: https://datawrapper.dwcdn.net/VJUot/
Shows: custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_bar/motorway-accidents.csv"
)


# A word on a background in the color of its bars
def key(label: str, background: str, color: str, margin: str) -> str:
    return (
        f'<b style="background:{background};display:inline-block;color:{color};'
        f'padding:2px 4px;margin: {margin} 0">{label}</b>'
    )


no_limit = key("no speed limits", "#c71e1d", "white", "2px")
limit = key("speed limits", "#e0e0e0", "black", "1px")

chart = dw.GroupedBarChart(
    title="Severe accidents on German motorways",
    intro=f"German motorways that have {no_limit} see greater numbers of severe accidents than those with {limit} in place.",
    notes="Number of accidents per billion kilometers traveled",
    source_name="Der Spiegel, based on data for 2017, reported by 12 federal states",
    source_url="https://www.spiegel.de/auto/aktuell/tempolimit-koennte-jaehrlich-bis-zu-140-todesfaelle-verhindern-a-1254504.html",
    byline="Simon Jockers",
    data=df,
    # The file has one row per kind of road. Swap rows and columns to get one group
    # of bars per kind of accident.
    transformations=dw.Transform(transpose=True),
    color_category={"No speed limit": "#c71e1d", "Speed limit": "#e0e0e0"},
    block_labels=True,
    rules=True,
)

chart.create()
