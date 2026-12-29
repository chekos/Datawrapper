"""Temperature change around the world (1820—2020)

A heatmap with a row for each of seven cities and a column for every year. The data is turned on its side, numbers are hidden and only the colors show.

Original: https://datawrapper.dwcdn.net/y55xW/
Shows: heatmap, flags, tooltips, custom colors
"""

import pandas as pd

import datawrapper as dw

# One row per year and one column per city
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/temperature-change.csv",
    sep="\t",
)

# After the swap below, every year is a column of its own
years = [
    dw.TableColumn(column=str(year), format="+0.00", heatmap=True)
    for year in range(1820, 2021)
]

chart = dw.TableChart(
    title='Temperature change around the world <span style="font-weight: normal">(1820—2020)</span>',
    notes="Temperatures in Celsius, reported as anomalies relative to the Jan 1951—Dec 1980 average.",
    source_name="Berkley Earth",
    source_url="http://berkeleyearth.lbl.gov/country-list/",
    byline="Simon Jockers",
    data=df,
    # Swap rows and columns, so cities run down the side and years run across
    transformations=dw.Transform(transpose=True),
    show_header=False,
    compact_mode=True,
    striped=True,
    # City names are written in Markdown, with a flag code such as :ru:
    markdown=True,
    columns=[
        # The city names keep the old column name, "Year"
        dw.TableColumn(column="Year", width=0.1, min_width=105, flag_style="circle"),
        *years,
    ],
    # Gray lines above the first city and below the last
    rows=[
        dw.TableRow(row=0, border_top="1px", border_top_color="#e0e0e0"),
        dw.TableRow(row=6, border_bottom="1px", border_bottom_color="#e0e0e0"),
    ],
    heatmap=dw.TableHeatmap(
        colors=["#226bab", "#8fbeda", "#f3f7f2", "#f1a78c", "#99011d"],
        interpolation="natural-9",
        # The middle color means no change from the average
        range_center=0,
        hide_values=True,
        value_tooltips=True,
    ),
)

chart.create()
