"""UK Government spending as shares of GDP

Three small column charts, stacked one above another, follow spending over five decades. Highlighted years carry their values, and a note in each panel matches its color.

Original: https://datawrapper.dwcdn.net/eaJlM/
Shows: small multiples, highlighting, notes, value labels, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_column/uk-spending.csv",
    sep="\t",
)

# The data holds more kinds of spending than the chart shows
hidden = [
    "Transport",
    "Overseas aid",
    "Long-term care",
    "Net debt interest",
    "Public order & safety",
    "Social security (pensioners)",
    "Housing & community amenities",
    "Social security (working-age & children)",
]

note = partial(dw.MultipleColumnTextAnnotation, bold=True, mobile_fallback=True)

chart = dw.MultipleColumnChart(
    title="UK Government spending as shares of GDP",
    source_name="IFS",
    source_url="https://ifs.org.uk/taxlab/taxlab-key-questions/what-does-government-spend-money",
    data=df,
    panels=[
        *[
            dw.MultipleColumnPanel(column=name)
            for name in ["Health", "Defence", "Education"]
        ],
        *[
            dw.MultipleColumnPanel(
                column=name, show_on_mobile=False, show_on_desktop=False
            )
            for name in hidden
        ],
    ],
    sort=True,
    grid_column=1,
    grid_column_mobile=1,
    grid_row_height=149,
    color_category={
        "Health": "#5161a1",
        "Defence": "#bc1812",
        "Education": "#e77d01",
    },
    color_by_column=False,
    bar_padding=27,
    # Highlighted columns stand out from the rest. Only some show their value.
    highlights=[
        {"element": {"key": year, "column": panel}, "settings": {"showValue": value}}
        for panel, year, value in [
            ("Health", "2020", True),
            ("Health", "2021", False),
            ("Health", "2022", False),
            ("Education", "2009", True),
            ("Defence", "1984", True),
            ("Defence", "2022", True),
            ("Education", "2022", True),
        ]
    ],
    custom_range_y=[0, 10],
    custom_ticks_y=[0, 5, 10],
    custom_ticks_x=[1970, 1980, 1990, 2000, 2010, 2020],
    x_grid_all="on",
    y_grid_format="0.[0]%",
    text_annotations=[
        note(
            text="Health spending in 2020/21 was £179 billion higher than pre-pandemic plans.",
            plot="Health",
            x="2015/10/18 22:40",
            y="8.2",
            align="br",
            width=79.2,
            color="#54619c",
        ),
        note(
            text="Defense spending fell to 2.2% in 2022, down from 4.6% in 1984.",
            plot="Defence",
            x="1989/06/21",
            y="6.75",
            width=57.1,
            color="#c71e1d",
        ),
        note(
            text="Education spending as a share of GDP peaked in 2009 and has declined since.",
            plot="Education",
            x="2005/09/22",
            y="6.47",
            align="br",
            width=51.7,
            color="#d86320",
        ),
    ],
)

chart.create()
