"""Aprils in New York City are getting warmer

A line of April temperatures can be read in Fahrenheit on the left axis and in Celsius on the right. A dashed line marks 50°F and two notes compare early and recent years.

Original: https://datawrapper.dwcdn.net/Jgk1p/
Shows: notes, highlighted ranges, symbols, custom axis
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/nyc-april-warming.csv"
)


def to_celsius(fahrenheit: float | pd.Series) -> float | pd.Series:
    return (fahrenheit - 32) * 5 / 9


# Dates such as 189504 become years, followed by each temperature in both units
df = pd.DataFrame(
    {
        "Year": df["Date"] // 100,
        "Value": df["Value"],
        "Value in Celcius": to_celsius(df["Value"]),
    }
)

temperature_line = {
    "symbols": {"enabled": True, "on": "every", "size": 3},
    "bgStroke": True,
}

note = partial(
    dw.DualAxisTextAnnotation,
    size=13,
    use_axis_color=True,
    mobile_fallback=True,
)

chart = dw.DualAxisChart(
    title="Aprils in New York City are getting warmer",
    intro="Average temperature in Central Park, New York City, in April, 1895-2025",
    source_name="NOAA",
    source_url="https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/city/time-series/USW00094728/tavg/1/4/1895-2025",
    data=df,
    # The two lines fall exactly on top of each other, because the right axis
    # covers the same temperatures as the left one
    y_columns=["Value"],
    y2_columns=["Value in Celcius"],
    custom_range_y=[41, 60],
    custom_range_y2=[to_celsius(41), to_celsius(60)],
    other_mark_type="line",
    other_mark_axis="y2",
    lines={"Value": temperature_line, "Value in Celcius": temperature_line},
    color_category={"Value": "#335da5", "Value in Celcius": "#335da5"},
    category_labels={"Value": "Temp.", "Value in Celcius": "Temp."},
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Value", number_append="°F"),
            dw.ColumnFormat(column="Value in Celcius", number_append="°C"),
        ],
    ),
    custom_ticks_y=[40, 45, 50, 55, 60],
    x_grid="ticks",
    x_grid_format="YYYY",
    y_grid="on",
    y_grid_format="0",
    # Gray axis labels and black notes, not the color of the lines
    use_base_colors=False,
    y_grid_labels="outside",
    y2_grid_labels="outside",
    y2_grid_format="0.[0]",
    hover_highlight=True,
    tooltip_auto_hide_no_data=False,
    tooltip_x_format="YYYY",
    plot_height_fixed=186,
    text_annotations=[
        note(
            text="19 of the 30 Aprils since 1895 averaged below 50°F (10°C).",
            x="1896/08/22",
            y=60.3,
            width=30.7,
        ),
        note(
            text="Just one of the last 30 Aprils was cooler than 50°F on average.",
            x="1996/05/16",
            y=48.5,
            width=23.9,
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(
            type="y",
            y0=50,
            y1=48.35,
            display="line",
            color="#c71e1d",
            opacity=100,
            stroke_type="dashed",
        ),
    ],
)

chart.create()
