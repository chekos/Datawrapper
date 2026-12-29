"""Unemployment rate in selected countries

A heatmap table of monthly unemployment rates, sorted by January. The rows for the US and Canada are in bold.

Original: https://datawrapper.dwcdn.net/uFSM1/
Shows: heatmap, highlighting, sorting, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/unemployment-rate.csv",
    sep="\t",
)

# Every column after the country is a month, and all of them are alike
months = [
    dw.TableColumn(
        column=month,
        style=dw.TableTextStyle(font_size=0.9),
        alignment="center",
        format="0.0%",
        heatmap=True,
    )
    for month in df.columns[1:]
]

# Rows are numbered from 0 in the order of the data
bold_rows = [
    dw.TableRow(row=row, style=dw.TableTextStyle(bold=True))
    for row in df.index[df["country"].isin(["US", "Canada"])]
]

chart = dw.TableChart(
    title="Unemployment rate in selected countries",
    intro="January-August 2020, sorted by the unemployment rate in January.",
    source_name="OECD",
    source_url="https://data.oecd.org/unemp/unemployment-rate.htm",
    data=df,
    sort_by="Jan",
    sort_direction="asc",
    columns=months,
    rows=bold_rows,
    # One color scale runs across all the month columns
    heatmap=dw.TableHeatmap(
        colors=["#feebe2", "#fcc5c0", "#fa9fb5", "#f768a1", "#c51b8a", "#7a0177"],
    ),
    header=dw.TableHeader(style=dw.TableTextStyle(bold=False, font_size=0.9)),
)

chart.create()
