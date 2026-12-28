"""European Parliament seats

A half donut shows how many seats each political group holds.

Original: https://datawrapper.dwcdn.net/RceFj/1/
Shows: custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/election_donut/european-parliament-seats.csv",
    sep="\t",
)

chart = dw.ElectionDonutChart(
    title="European Parliament MEPs",
    intro="Seats by political group, 2024-2029",
    source_name="European Parliament, 2026",
    source_url="https://results.elections.europa.eu/en/tools/widget-country/2024-2029/",
    data=df,
    # Keep the file's left-to-right political order instead of sorting by size
    sort_values=False,
    # Nine groups get their own slice; by default the smaller ones merge into "Other"
    group_after=9,
    color_category={
        "The Left": "#d23b33",
        "S&D": "#ea3323",
        "Greens/EFA": "#72bb66",
        "Renew": "#4397f7",
        "EPP": "#22549b",
        "ECR": "#1e76b4",
        "PfE": "#123262",
        "ESN": "#242f3b",
        "Non-attached": "#989898",
    },
)

chart.create()
