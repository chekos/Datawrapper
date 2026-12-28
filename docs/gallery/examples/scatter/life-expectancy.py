"""Life expectancy and income, 1800 and 2015

Circles sized by population compare 1800 with 2015 on a log scale. Custom lines link each country's two points.

Original: https://datawrapper.dwcdn.net/lsM4n/
Shows: log scale, custom lines, notes, tooltips, custom colors, symbols
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/life-expectancy.csv",
    sep="\t",
)

# One line per country, from where it was in 1800 to where it was in 2015
highlights = {
    "China": "#B10615",
    "India": "#1A637B",
    "Somalia": "#CA670D",
    "United States": "#9A7340",
}
years = df.pivot_table(
    index="country", columns="year", values=["gdp", "health"], sort=False
).dropna()
links = [
    f"{row['gdp', 2015]:g},{row['health', 2015]:g},{row['gdp', 1800]:g},{row['health', 1800]:g}"
    + (
        f"@color:{highlights[country]} @width:2"
        if country in highlights
        else "@color:grey @opacity:0.1"
    )
    for country, row in years.iterrows()
]
# Two shaded boxes behind the points, one for each year's cluster
boxes = [
    "220,1.5,220,45,1000000,45,1000000,1.5 @color:grey @opacity:0.1",
    "220,46,220,92,1000000,92,1000000,46 @color:grey @opacity:0.1",
]


label = partial(
    dw.StoredConnectorTextAnnotation,
    size=13,
    color="#efefef",
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

tooltip = """<table>
  <tr><td>Life expectancy: &emsp; </td><td>GDP per capita:</td></tr>
  <tr><td><b>{{ health }} years</b></td><td><b>{{ gdp }} Dollar</b></td></tr>
</table>"""

chart = dw.ScatterPlot(
    title="Every country has a higher life expectancy now than in 1800",
    intro=(
        "Gross domestic product per person adjusted for differences in purchasing power (in "
        "international 2011 dollars) vs life expectacy of newborns, for selected countries in 1800 "
        "and 2015. The size of the circle shows the population of the countries."
    ),
    source_name="Gapminder",
    source_url="https://www.gapminder.org/data/",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # Edit two header cells so the axes get readable titles
    transformations=dw.Transform(
        changes=[
            dw.DataChange(row=0, column=2, value="Life expectancy in years"),
            dw.DataChange(row=0, column=3, value="Income (GDP per capita)"),
        ],
    ),
    x_column="gdp",
    y_column="health",
    # Incomes span a huge range, so use a log scale
    x_log=True,
    x_range=[200, ""],
    y_range=[0, 94],
    x_format="0a",
    y_format="0a",
    size="dynamic",
    size_column="population",
    size_legend_title="population",
    max_size=71,
    opacity=0.97,
    color_by_column=True,
    color_column="countries",
    base_color="#afafaf",
    color_category={
        "China": "#ae000b",
        "India": "#15607a",
        "Somalia": "#c86300",
        "United States": "#976f3a",
    },
    custom_lines="\n".join(boxes + links),
    auto_labels=False,
    label_column="country",
    plot_height_fixed=581,
    text_annotations=[
        label(
            text="1800",
            x=156700,
            y=45,
            color="#000000",
            size=22,
            bold=True,
            align="tr",
            dx=-14,
            dy=13,
        ),
        label(
            text="2015",
            x=156700,
            y=92,
            color="#000000",
            size=22,
            bold=True,
            align="tr",
            dx=-14,
            dy=13,
        ),
        label(text="China", x=13399, y=76.13, align="mc"),
        label(text="India", x=5997, y=67.2, align="mc"),
        label(text="US", x=53787, y=79.1, align="mc"),
        label(text="Somalia", x=620, y=55.5, color="#983c00", dx=10, dy=-1),
    ],
    tooltip_title='<big>{{ country }}</big> in <big>{{ FORMAT(year, "YYYY") }}</big>',
    tooltip_body=tooltip,
)

chart.create()
