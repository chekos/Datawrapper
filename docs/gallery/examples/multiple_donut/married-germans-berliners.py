"""43% of Germans are married, but only 34% of Berliners (donuts)

Two donuts compare marital status in Germany and in Berlin, with the married share
picked out in a strong color and the other groups in shades of blue-gray.

Original: https://datawrapper.dwcdn.net/vlBXp/
Shows: small multiples, color key, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/married-germans-berliners.csv",
    sep="\t",
)

chart = dw.MultipleDonutChart(
    title="43% of Germans are married, but only 34% of Berliners",
    source_name="daten.berlin.de und Destatis",
    source_url="https://daten.berlin.de/datensaetze/einwohnerregister-berlin",
    byline="Lisa Charlotte Rost",
    data=df,
    color_category={
        "Married & civil union": "#bf004e",
        "Single": "#849bb0",
        "Divorced": "#adc0d0",
        "Widowed": "#c2d0dc",
    },
    donut_hole_size=47,
    # Keep the file's row order instead of sorting by size
    slice_order="original",
    pie_size=92,
    min_column_width=146,
    # The file holds head counts; show each one's share of its donut
    show_percent=True,
)

chart.create()
