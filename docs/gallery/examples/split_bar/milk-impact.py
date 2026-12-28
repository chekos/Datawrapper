"""Milk has higher environmental impact than vegan substitutes

Side-by-side bars compare the carbon emissions, land use and water use of five kinds of milk, sorted by emissions.

Original: https://datawrapper.dwcdn.net/bNcFM/
Shows: small multiples, custom colors, sorting
Differs: the original highlights cow's milk and fades the other rows.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/milk-impact.csv",
    sep="\t",
    decimal=",",
)
carbon = "Carbon Emissions (kg CO2eq)"
df = df.rename(columns={"GHG Emissions (kg CO2eq)": carbon})
df["food"] = df["food"].replace({"Soymilk": "Soy milk", "Milk": "Cow´s milk"})

# One panel per column, in this order. Sorted here, as the chart has no setting for
# which column to sort by.
df = df[["food", carbon, "Land Use (m2)", "Water Use (L)"]]
df = df.sort_values(carbon, ascending=False)

chart = dw.SplitBarChart(
    title="Milk has higher environmental impact than vegan substitutes",
    source_name="Poore & Nemecek (2018) Science; additional calculations for plant milks, milk chocolate, and pasta",
    source_url="https://science.sciencemag.org/content/360/6392/987/",
    byline="Daniela Haake",
    data=df,
    # The three measures have different units, so each panel gets its own scale
    independent_scales=True,
    color_by_column=True,
    color_category={
        carbon: "#244f5d",
        "Land Use (m2)": "#3e7f4c",
        "Water Use (L)": "#388089",
    },
    background=True,
    thick_bars=True,
    rules=True,
    space_between_cols=12,
)

chart.create()
