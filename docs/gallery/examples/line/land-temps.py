"""Global land temperature in July

A line follows July land temperatures since 1753. A shaded band shows the 95% confidence interval around it.

Original: https://datawrapper.dwcdn.net/BsBaq/
Shows: shaded range, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/line/land-temps.csv",
    sep="\t",
)

chart = dw.LineChart(
    title="Global land temperature in July, 1753-2015",
    notes="Grey part: the 95% confidence interval around the average.",
    source_name="Berkeley Earth",
    source_url="https://www.kaggle.com/berkeleyearth/climate-change-earth-surface-temperature-data/download",
    data=df,
    x_column="year",
    # Lines do not take the chart's curve setting, so each one names it.
    # The edges of the interval are drawn as invisible lines ...
    lines=[
        dw.Line(column="lower", width="invisible", interpolation="monotone-x"),
        dw.Line(column="upper", width="invisible", interpolation="monotone-x"),
        dw.Line(
            column="LandAverageTemperature",
            width=dw.LineWidth.THIN,
            interpolation="monotone-x",
        ),
    ],
    # ... and the space between them is shaded
    area_fills=[
        dw.AreaFill(
            from_column="lower",
            to_column="upper",
            color="#bcbcbc",
            opacity=0.49,
            interpolation="monotone-x",
        ),
    ],
    base_color=2,
    interpolation="monotone-x",
    # Temperatures need not start at zero
    custom_range_y=[8, ""],
    x_grid_format="YYYY",
    y_grid_format="0.[0]",
    tooltip_number_format="0,0.[00]",
    plot_height_fixed=312,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="LandAverageTemperature", number_append=" °C")
        ],
    ),
)

chart.create()
