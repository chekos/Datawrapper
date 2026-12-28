"""Staying cool in New York summers still means burning fossil fuels

Stacked columns show electricity from fossil and low-carbon sources while a line on a second axis shows temperature. Notes inside the chart name the columns, so they need no color key.

Original: https://datawrapper.dwcdn.net/lbtSj/
Shows: notes, color key, custom colors, custom lines
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/nyc-summer-cooling.csv",
    sep="\t",
)

# Add up the low-carbon sources into one column
sources = ["Nuclear", "Hydropower", "Wind", "Other low-carbon"]
df["All low-carbon"] = df[sources].sum(axis=1).round(2)
df = df[["date", "Fossil/other", "All low-carbon", "Temperature in °F"]]

# Labels on the columns themselves, standing in for a color key
label = partial(
    dw.DualAxisTextAnnotation,
    bold=True,
    size=16,
    outline=False,
)

chart = dw.DualAxisChart(
    title="Staying cool in New York summers still means burning fossil fuels",
    intro="Electricity consumption in New York, US, in terawatt-hour (TWh), vs. average temperature in New York in Fahrenheit, per month.",
    source_name="Low Carbon Power, NOAA",
    source_url="https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/statewide/time-series/30/tavg/1/0/2023-2025",
    data=df,
    # The temperature is left over, so it becomes a line on the right axis
    y_columns=["Fossil/other", "All low-carbon"],
    sort_areas="asc",
    bar_padding=22,
    lines={
        "Temperature in °F": {
            "width": "style2",
            "interpolation": "monotone-x",
            "bgStroke": True,
        },
    },
    color_category={
        "Fossil/other": "#e57a63",
        "All low-carbon": "#bdd4c4",
        "Temperature in °F": "#00344c",
    },
    category_labels={"Temperature in °F": "Temperature"},
    show_color_key=True,
    exclude_from_color_key=["Fossil/other", "All low-carbon"],
    legend_side_keys=False,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Fossil/other", number_append=" TWh"),
            dw.ColumnFormat(column="All low-carbon", number_append=" TWh"),
            dw.ColumnFormat(column="Temperature in °F", number_append="°F"),
        ],
    ),
    # Start the chart partway through the data
    custom_range_x=["2024/04", ""],
    axis_title_y="Electricity consumption",
    dual_y_ticks_aligned=True,
    proportional_y_domains=True,
    x_grid="ticks",
    y_grid_labels="inside",
    y2_grid="on",
    hover_highlight=True,
    plot_height_fixed=291,
    text_annotations=[
        label(
            text='<span style="background:#bdd4c4; padding:3px">Low-carbon</span>',
            x="2024/04/24",
            y=3.09,
            width=50.9,
            color="#4e6354",
        ),
        label(
            text='<span style="background:#e57a63; padding:3px">Fossil/other</span>',
            x="2024/04/21",
            y=9.44,
            width=17.4,
            color="#fffff8",
        ),
        dw.DualAxisTextAnnotation(
            text="Fossil fuel use in summer is <b>double</b> that of spring and fall",
            x="2025/07/06",
            y=13.8,
            dx=-56,
            dy=-47,
            align="br",
            width=24.4,
            size=15,
            color="#86281a",
            connector_line=dw.StoredConnectorLine(
                type="curveRight",
                inherit_color=True,
            ),
            show_mobile=False,
            mobile_fallback=True,
        ),
    ],
)

chart.create()
