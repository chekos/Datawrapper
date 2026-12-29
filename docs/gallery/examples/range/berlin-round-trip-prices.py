"""Estimated price of a round trip from Berlin

Each range compares the price of going by plane and by train. The rows are split
by which is dearer, sorted by the difference and labeled with it.

Original: https://datawrapper.dwcdn.net/sYX3Y/
Shows: grouping, sorting, value labels, color key, custom colors
"""

import numpy as np
import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/berlin-round-trip-prices.csv",
    sep="\t",
)

# Short, English city names for the row labels
df["Destination"] = (
    df["To and From"]
    .str.removeprefix("Berlin - ")
    .replace({"Copenhague": "Copenhagen", "Vienne": "Vienna"})
)
df["Better by..."] = np.where(
    df["Average best price plane"] > df["Average best price train"],
    "The plane is more expensive",
    "The plane is cheaper",
)
# The column names appear above the first range, so shorten them
plane, train = "<b>Plane</b>", "<b>Train</b>"
df = df.rename(
    columns={"Average best price plane": plane, "Average best price train": train}
)

chart = dw.RangePlot(
    title="Estimated price of a round trip from Berlin",
    intro="Between January 20th and January 23rd",
    notes="Average prices come from Google Flights and Omio",
    data=df,
    label_column="Destination",
    groups_column="Better by...",
    group_by_column=True,
    start_column=train,
    end_column=plane,
    base_color="#00c28d",
    base_color2="#5700d0",
    # Each line takes the color of the cheaper end
    range_color="lowest",
    show_color_key=True,
    range_value_labels="diff",
    # Biggest price gap in favor of the train first
    sort_ranges=True,
    sort_by="diff",
    reverse_order=True,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=column, number_append="€")
            for column in (plane, train)
        ],
    ),
    tick_position="top",
    # Start the axis at 35 and let Datawrapper pick the other end
    range_extent="custom",
    custom_range=[35, ""],
)

chart.create()
