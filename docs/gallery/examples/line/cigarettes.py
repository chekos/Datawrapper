"""The rise and fall of cigarette consumption in developed countries

Lines follow cigarette sales per adult in selected countries. Three are colored and named with text notes, and the rest stay thin and grey.

Original: https://datawrapper.dwcdn.net/XskMo/
Shows: highlighting, notes, custom colors, custom lines
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/line/cigarettes.csv",
    sep="\t",
)

# The countries to pick out, with their line color and width
highlighted = {
    "United States": ("#c71e1d", dw.LineWidth.MEDIUM),
    "France": ("#18a1cd", dw.LineWidth.THIN),
    "Germany": ("#15607a", dw.LineWidth.THIN),
}
countries = df.columns[1:]
others = ("#cccccc", dw.LineWidth.THINNEST)

# Text in the line's color, in place of a color key
name = partial(dw.TextAnnotation, outline=False, bold=True, width=None)

chart = dw.LineChart(
    title="The rise and fall of cigarette consumption in developed countries",
    intro="Sales of cigarettes per adult per day, in selected countries. Figures include manufactured cigarettes, as well as an estimated number of hand-rolled cigarettes, per adult (ages 15+) per day.\n",
    source_name="National statistics, via Our World in Data",
    source_url="https://ourworldindata.org/smoking#the-rise-and-fall-of-smoking-in-rich-countries",
    data=df,
    # The first column holds the years, despite its name
    x_column="country",
    lines=[
        dw.Line(column=country, width=highlighted.get(country, others)[1])
        for country in countries
    ],
    color_category={
        country: highlighted.get(country, others)[0] for country in countries
    },
    plot_height_fixed=286,
    custom_range_y=[0, 11.5],
    x_grid="ticks",
    y_grid_labels="outside",
    x_grid_format="YYYY",
    y_grid_format="0,0.[00]",
    tooltip_x_format="YYYY",
    tooltip_number_format="0,0.[00]",
    text_annotations=[
        # The axis label, written inside the chart
        dw.TextAnnotation(
            text="sold cigarettes <br/>per day per adult",
            x="1873/01/09",
            y=9.9,
            dy=-8,
            size=12,
            width=None,
            color="#707070",
        ),
        name(
            text="United<br/>States",
            x="1926/12/15",
            y=4.1,
            dx=-9,
            dy=-4,
            align="br",
            color="#c02d24",
        ),
        name(text="France", x="1946M11", y=1.3, color="#008cb7"),
        name(text="Germany", x="1957/07/03", y=3.99, color="#15607a"),
    ],
)

chart.create()
