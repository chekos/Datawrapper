"""US immigration by region

Stacked areas show two centuries of immigration to the United States. Text notes label the areas directly and shaded ranges mark the two world wars.

Original: https://datawrapper.dwcdn.net/HFvPh/
Shows: notes, highlighted ranges, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/area/migration.csv",
    sep="\t",
)

# Text placed on the areas stands in for a color key
label = partial(
    dw.StoredConnectorTextAnnotation,
    width=None,
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)


# Shades of one hue keep the countries of a continent together
colors = {
    "Austria-Hungary": "#1d81a2",
    "Germany": "#004765",
    "Ireland": "#3a96b8",
    "Italy": "#48adc0",
    "Russia": "#329a9b",
    "Norway and Sweden": "#2b8589",
    "United Kingdom": "#257085",
    "Rest of Europe": "#005d71",
    "China": "#b4241c",
    "India": "#cd3d2e",
    "Philippines": "#dc464b",
    "Rest of Asia": "#E65340",
    "Canada and Newfoundland": "#ffa126",
    "Mexico": "#ffca76",
    "Caribbean": "#ffe59c",
    "Rest of America": "#fffbb1",
    "Central America": "#ffdc6b",
    "South America": "#ffbb7f",
    "Africa": "#009a69",
    "Oceania": "#003f65",
    "Not Specified": "#181818",
}

chart = dw.AreaChart(
    title="Migration to the US by world region, 1820-2009",
    intro=(
        "The numbers are recorded by decade. For example, the numbers recorded "
        "for 1905 tell us the number of immigrants between 1900 and 1910."
    ),
    source_name="Department of Homeland Security",
    source_url="http://metrocosm.com/wp-content/uploads/2016/05/usa-immigration-data.xlsx",
    byline="Mirko Lorenz",
    data=df,
    # The file has one row per country; the chart needs one column per country
    transformations=dw.Transform(transpose=True),
    color_category=colors,
    area_opacity=1,
    area_separator_color="#181818",
    interpolation="natural",
    show_color_key=False,
    plot_height_fixed=388,
    x_grid_format="YYYY",
    y_grid_format="0.[00]a",
    y_grid_label_align="right",
    tooltip_x_format="YYYY",
    tooltip_number_format="0.00a",
    text_annotations=[
        label(
            text="E U R O P E",
            x="1896/07/27",
            y=1330000,
            color="#fefefe",
            size=20,
            bold=True,
            align="mc",
        ),
        label(
            text="A S I A ",
            x="2000M5",
            y=2500000,
            color="#121212",
            bold=True,
            align="mr",
        ),
        label(
            text="A M E -\nR I C A",
            x="1994/08/01",
            y=6134000,
            color="#222222",
            size=10,
            bold=True,
            align="mc",
            width=9.13,
        ),
        label(
            text="Germany",
            x="1851/01/04",
            y=440000,
            color="#d2d2d2",
            size=11,
            italic=True,
            align="ml",
        ),
        label(
            text="World <br/>War I",
            x="1914M07",
            y=8000000,
            color="#575757",
            size=11,
            italic=True,
            dx=3,
        ),
        label(
            text="World <br/>War II",
            x="1939M09",
            y=3000000,
            color="#575757",
            size=11,
            italic=True,
            dx=3,
        ),
    ],
    # Shade the two world wars, when immigration fell
    range_annotations=[
        dw.RangeAnnotation(x0="1914M07", x1="1918M11", color="#333333", opacity=14),
        dw.RangeAnnotation(x0="1939M09", x1="1945M09", color="#333333", opacity=10),
    ],
)

chart.create()
