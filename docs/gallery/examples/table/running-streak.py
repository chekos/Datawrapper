"""One year of consistent running

A calendar of daily runs, with a row for each month and a column for each day, colored in five steps by distance. Each month's total ends its row.

Original: https://datawrapper.dwcdn.net/gh6Qj/
Shows: heatmap, color key, custom colors, highlighting
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/running-streak.csv",
    sep=";",
    dtype="str",
)
# Every column between the month and the total is a day of the month
days = list(df.columns[1:-1])

chart = dw.TableChart(
    title="One year of consistent running",
    intro="To reach my goal of running 1000 km in 2023, I had to consistently run about 84 km per month.",
    source_name="Apple Health App",
    byline="Alexander Käßner, Datawrapper",
    data=df,
    transformations=dw.Transform(
        column_format=[
            # Without this, "Jan" is read as a date and shown with a year
            dw.ColumnFormat(column="Month", type="text"),
            *[
                dw.ColumnFormat(column=column, number_append=" km")
                for column in [*days, "Total"]
            ],
        ]
    ),
    compact_mode=True,
    first_column_is_sticky=True,
    show_header=False,
    columns=[
        dw.TableColumn(
            column="Month",
            style=dw.TableTextStyle(bold=True, background="#ffffff"),
        ),
        *[dw.TableColumn(column=day, format="0.[0]", heatmap=True) for day in days],
        dw.TableColumn(
            column="Total",
            style=dw.TableTextStyle(italic=True, color="#858585", font_size=0.9),
            alignment="left",
            format="0.0",
        ),
    ],
    # December is not over: a gray background shows the days still to come
    rows=[dw.TableRow(row=11, style=dw.TableTextStyle(background="#e0e0e0"))],
    heatmap=dw.TableHeatmap(
        colors=["#fff4f0", "#ffd1be", "#ffab8a", "#ff824f", "#ff4900"],
        # Four boundaries, in km, make the five steps
        custom_stops=[1, 4, 7, 10],
        value_tooltips=True,
    ),
    legend=dw.TableLegend(size=258, format="0", position="below"),
)

chart.create()
