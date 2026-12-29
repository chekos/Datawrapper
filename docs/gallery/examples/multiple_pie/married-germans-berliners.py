"""44% of Germans are married, but only 30% of Berliners (2024 figures)

Two pies side by side compare marital status in Germany and in Berlin. One color
key above them serves both, and the married slice has the strongest color.

Original: https://datawrapper.dwcdn.net/JOo9F/
Shows: small multiples, custom colors, color key, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_pie/married-germans-berliners.csv",
    sep="\t",
)

chart = dw.MultiplePieChart(
    title="44% of Germans are married, but only 30% of Berliners",
    source_name="Amt für Statistik Berlin-Brandenburg & Destatis, 2024",
    source_url="https://www.statistik-berlin-brandenburg.de/datenportal/mats-bevoelkerungsstand",
    data=df,
    # Start every pie with the same slice, so they are easy to compare
    slice_order="original",
    # The data are head counts; draw them as shares of each pie
    show_percent=True,
    pie_size=92,
    min_col_grid_width=146,
    color_by_column=True,
    color_category={
        "Married & civil union": "#4339ca",
        "Single": "#849baf",
        "Divorced": "#adc0d0",
        "Widowed": "#c2d0dc",
    },
)

chart.create()
