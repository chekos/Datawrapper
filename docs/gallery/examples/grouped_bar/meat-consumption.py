"""High-income countries eat about ten times as much meat per person as low-income ones

Grouped bars compare how much poultry, beef and pork people eat in four groups of countries. Each kind of meat has its own color.

Original: https://datawrapper.dwcdn.net/D5SLh/
Shows: color key, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_bar/meat-consumption.csv",
    sep="\t",
)

# Keep the three largest kinds of meat, in the order the bars are drawn
meats = ["Poultry", "Beef & buffalo", "Pigmeat"]
df = df[["Income bracket", *meats]]
df["Income bracket"] += " countries"

chart = dw.GroupedBarChart(
    title="High-income countries eat about ten times as much meat per person as low-income ones",
    intro="Kilograms per year per capita",
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/grapher/per-capita-meat-consumption-by-type-kilograms-per-year?tab=table&tableFilter=incomeGroups",
    data=df,
    color_category={
        "Poultry": "#d68642",
        "Beef & buffalo": "#aa3337",
        "Pigmeat": "#6b3859",
    },
    show_color_key=True,
    category_labels={"Pigmeat": "Pork"},
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column=m, number_append=" kg") for m in meats],
    ),
    # Put each group of countries on its own line above its bars
    block_labels=True,
    value_label_alignment="right",
    thick_bars=True,
    rules=True,
)

chart.create()
