"""Population growth in %

A searchable table with one small column chart per country, covering 1960 to 2018. Columns below zero are drawn in a second color.

Original: https://datawrapper.dwcdn.net/66sZG/
Shows: mini charts, search box, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/population-growth.csv",
    sep="\t",
    # Read these years as text so their trailing zeros are kept
    dtype={"1985": "str", "1997": "str", "1999": "str"},
)

# Neighboring columns with the same mini chart are joined into one chart per row
growth = dw.MiniColumn(
    title="Population growth 1960-2018",
    height=25,
    color="#acbfcb",
    negative_color="#c71e1d",
    # Each row's scale reaches at least 9, so small changes are not stretched to full height
    range_max=9,
)
years = [
    dw.TableColumn(column=str(year), width=0.63, min_width=200, mini_chart=growth)
    for year in range(1960, 2019)
]

chart = dw.TableChart(
    title="Population growth in %",
    source_name="Worldbank",
    source_url="https://data.worldbank.org/indicator/SP.POP.GROW?view=chart",
    data=df,
    # Rename the first column's header from "Country Name"
    transformations=dw.Transform(
        changes=[dw.DataChange(row=0, column=0, value="Country")],
    ),
    searchable=True,
    per_page=7,
    columns=[
        dw.TableColumn(column="Country Name", style=dw.TableTextStyle(font_size=0.9)),
        *years,
    ],
    header=dw.TableHeader(style=dw.TableTextStyle(font_size=0.9)),
)

chart.create()
