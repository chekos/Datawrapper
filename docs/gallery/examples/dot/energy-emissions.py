"""How many grams of CO2 do different energy sources emit to produce one kWh?

Each row shows the spread of published estimates for one energy source, from lowest to highest, with a shaded line between them. The median is picked out in red.

Original: https://datawrapper.dwcdn.net/gZ30Y/
Shows: shaded range, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dot/energy-emissions.csv",
    sep="\t",
)

quartile = "#d8b88a"
extreme = "#dadada"

chart = dw.DotPlot(
    # The small lowered 2 in CO2 is written in HTML
    title='How many grams of CO<i style="font-style:normal;font-size:80%;vertical-align:sub;">2</i> do different energy sources emit to produce one kWh?',
    source_name="2011 IPCC aggregated results of available literature",
    source_url="http://www.ipcc-wg3.de/report/IPCC_SRREN_Annex_II.pdf",
    data=df,
    # The file has one column per energy source. Flip it to get one row per source.
    transformations=dw.Transform(
        transpose=True,
        column_format=[dw.ColumnFormat(column="Minimum", number_append="g")],
    ),
    color_by_column=True,
    color_category={
        "Minimum": extreme,
        "25th percentile": quartile,
        "50th percentile": "#ae000b",
        "75th percentile": quartile,
        "Maximum": extreme,
    },
    # The order of the color key
    category_order=[
        "25th percentile",
        "50th percentile",
        "75th percentile",
        "Maximum",
        "Minimum",
    ],
    show_color_key=True,
    highlight_range=True,
    # Shortens thousands, so 1,000g is written as 1Kg
    value_label_format="0.[00]a",
    # Show the values only when a reader hovers over a row
    value_label_visibility="hover",
    label_alignment="right",
    tick_position="top",
)

chart.create()
