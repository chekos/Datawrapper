"""Democrats have won a majority in the US House

A half donut shows how many seats each party has won, with the races not yet
called in gray between them.

Original: https://datawrapper.dwcdn.net/VG4kh/
Shows: custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/election_donut/us-house-majority.csv"
)

chart = dw.ElectionDonutChart(
    title="Democrats have won a majority in the US House",
    intro="Seats won in the 2026 elections to the US House of Representatives. A party needs 218 of the 435 seats for a majority.",
    notes="As of midday Eastern time on November 9, 2026.",
    source_name="Associated Press race calls, via Yahoo News",
    source_url="https://www.yahoo.com/news/politics/live/midterms-2026-results-and-latest-updates-house-could-vote-to-impeach-hegseth-this-week-mississippi-and-alaska-senate-races-still-too-close-to-call-134833800.html",
    data=df,
    # Keep the file's order, so the uncalled seats sit between the parties
    sort_values=False,
    color_category={
        "Democrats": "#5da1be",
        "Not yet called": "#d4d4d4",
        "Republicans": "#e0615e",
    },
)

chart.create()
