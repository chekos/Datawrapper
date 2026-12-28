"""World happiness scores

Bars rank countries by happiness score, colored by continent. A patterned overlay shows the 95% confidence interval.

Original: https://datawrapper.dwcdn.net/o7hof/
Shows: bar overlay, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bar/happiness-scores.csv",
    sep="\t",
)

chart = dw.BarChart(
    title="Score of Happiness",
    intro=(
        "The ranking is based on life evaluations (the average answer to the question how people "
        "evaluate the quality of their current lives on a scale of 0 to 10) for each country, "
        "averaged over the years 2016-2018."
    ),
    source_name="World Happiness Report 2019",
    source_url="https://worldhappiness.report/ed/2019/changing-world-happiness/",
    byline="Daniela Haake",
    data=df,
    label_column="Country",
    bar_column="Happiness score",
    value_label_format="0,0.[00]",
    # Color the bars by a different column from the one that sets their length
    color_by_column=True,
    color_column="Continent",
    show_color_key=True,
    color_category={
        "Europe": "#ff9f51",
        "Asia": "#ec6951",
        "Africa": "#8c1946",
        "Oceania": "#e7d5c2",
        "North America": "#e7d5c2",
    },
    # The two continents share a color, so give them one name in the key
    category_labels={
        "Oceania": "Oceania & North America",
        "North America": "Oceania & North America",
    },
    # A striped range on each bar shows how uncertain the score is
    overlays=[
        dw.BarOverlay(
            type="range",
            title="95% Confidence Interval",
            from_column="Whisker-high",
            to_column="Whisker-low",
            color="#858585",
            opacity=0.7,
            pattern="diagonal-up",
        ),
    ],
)

chart.create()
