"""Rainfall and temperature in Perth

Columns show rainfall on one axis while lines show temperature on the other.

Original: https://datawrapper.dwcdn.net/JiXNq/2/
Shows: notes, color key, custom colors, value labels, symbols
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/perth-rainfall-temperature.csv",
    sep="\t",
)

# Datawrapper takes a bare "January" to mean January of the current year. The note below
# sits at a fixed date, so give the months a fixed year too
months = df.pop("Unnamed: 0")
df.insert(0, "Month", pd.to_datetime(months + " 2026", format="%B %Y"))

# Both temperature lines share a style: dots, and labels at the ends
temperature_line = {
    "symbols": {"enabled": True, "on": "every", "size": 4},
    "bgStroke": True,
    "valueLabels": {"enabled": True, "showCircles": False, "maxInnerLabels": 1},
}

chart = dw.DualAxisChart(
    title="Rainfall and temperature in Perth, Australia",
    intro="Average maximum and minimum temperature and average rainfall in mm in Perth (Metro), 1993-2026.",
    source_name="Australian Government, Bureau of Meteorology",
    source_url="https://www.bom.gov.au/climate/averages/tables/cw_009225.shtml",
    data=df,
    # Temperatures are lines on the left axis, rainfall is columns on the right
    y_columns=["Mean max temperature", "Mean min temperature"],
    y2_columns=["Mean rainfall in mm"],
    other_mark_axis="y2",
    lines={
        "Mean max temperature": temperature_line,
        "Mean min temperature": temperature_line,
    },
    bar_padding=8,
    show_color_key=True,
    legend_split="combined",
    legend_side_keys=False,
    hover_highlight=True,
    color_category={
        "Mean max temperature": "#c71e1d",
        "Mean min temperature": "#15607a",
        "Mean rainfall in mm": "#c0e8ea",
    },
    category_labels={
        "Mean max temperature": "Max temp.",
        "Mean min temperature": "Min temp.",
        "Mean rainfall in mm": "Rainfall",
    },
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Mean max temperature", number_append=" °C"),
            dw.ColumnFormat(column="Mean min temperature", number_append=" °C"),
            dw.ColumnFormat(column="Mean rainfall in mm", number_append=" mm"),
        ],
    ),
    # With values written on the chart, the grid and axis labels can go
    value_labels=dw.DualAxisValueLabels(enabled=True),
    value_labels_format_y2="0",
    y_grid="off",
    y_grid_labels="off",
    y2_grid="off",
    y2_grid_labels="off",
    x_grid_format="MMM",
    y_grid_format="0",
    tooltip_x_format="MMMM",
    plot_height_fixed=268,
    text_annotations=[
        dw.DualAxisTextAnnotation(
            text="Summers in Perth (December–February) are hot and dry.",
            x="2025/12/28 01:36",
            y=28.6,
            width=18.48,
            size=13,
            color="#5e5e5e",
            outline=False,
            mobile_fallback=True,
            connector_line=dw.StoredConnectorLine(enabled=False),
        ),
    ],
)

chart.create()
