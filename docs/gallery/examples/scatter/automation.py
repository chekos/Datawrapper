"""Higher Risk of Job Automation in Lower Paying Jobs

Each circle is a job, placed by its chance of being automated and its average wage on a log scale. Circle size shows how many people do the job, color shows education, and a fitted line shows the trend.

Original: https://datawrapper.dwcdn.net/6A7hp/
Shows: log scale, custom colors, color key, notes, tooltips
Differs: This chart is taller, lists the colors in another order and names some other jobs, because Datawrapper chooses which labels fit.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/automation.csv",
    sep="\t",
)

blue, green, yellow, red, orange = "#1d81a2", "#00a669", "#ffd500", "#e74c41", "#ea985f"

# Words and arrows along the bottom, standing in for an x axis
label = partial(
    dw.StoredConnectorTextAnnotation,
    y=14000,
    color="#000000",
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

chart = dw.ScatterPlot(
    title="Higher Risk of Job Automation in Lower Paying Jobs",
    notes='Inspired by a <a href="https://www.bloomberg.com/graphics/2017-jobs-automation-risk/">Bloomberg chart.</a>',
    source_name="FREY & OSBORNE, BUREAU OF LABOR STATISTICS",
    data=df,
    # Rename the wage column's header so the y axis gets a readable title
    transformations=dw.Transform(
        changes=[dw.DataChange(row=0, column=3, value="Average annual wage")],
    ),
    x_column="prob",
    x_range=[-0.1, 1.1],
    x_ticks=[0.2, 0.4, 0.6, 0.8],
    x_format="0,0.[00]%",
    x_position="off",
    # Wages are bunched at the low end, so use a log scale
    y_column="medWage",
    y_log=True,
    y_range=[12000, 250000],
    y_ticks=[200000, 100000, 50000, 25000],
    y_format="0a",
    y_position="right",
    size_column="numbEmployed",
    max_size=29.34,
    base_color=7,
    opacity=0.86,
    outlines=True,
    color_by_column=True,
    color_column="education",
    show_color_key=True,
    hover_highlight=True,
    # Degrees that share a color and a name also share one entry in the key
    color_category={
        "Master's degree": blue,
        "Doctoral or professional degree": blue,
        "Bachelor's degree": green,
        "Associate's degree": green,
        "Postsecondary nondegree award": yellow,
        "No formal educational credential": red,
        "High school diploma or equivalent": orange,
    },
    category_labels={
        "Master's degree": "Doctoral & Master's degree",
        "Doctoral or professional degree": "Doctoral & Master's degree",
        "Bachelor's degree": "Bachelor & Associate's degree",
        "Associate's degree": "Bachelor & Associate's degree",
        "Postsecondary nondegree award": "Postsecondary non-degree award",
        "No formal educational credential": "No formal education",
    },
    regression=True,
    regression_method="exponential",
    label_column="short occupation",
    plot_height_fixed=544,
    tooltip_title="{{ occupation }}",
    tooltip_body='Income:  ${{ average_ann_wage }}<br>\nProbability: {{ FORMAT(prob * 100,"0") }}%<br>\nNumber of employed: {{ employed_may2016 }}',
    text_annotations=[
        label(text="Most likely to\nbe automated ", x=1, align="mr"),
        label(text="Least likely to\nbe automated", x=0, align="ml"),
        label(text="→", x=1, align="bl", dx=5, size=16),
        label(text="←", x=0, align="br", dx=-5, size=16),
    ],
)

chart.create()
