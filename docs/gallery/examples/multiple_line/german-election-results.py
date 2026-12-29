"""Election results in Germany since 1949

Small multiples give each party its own panel, with results drawn as steps. A text note in each panel names the party, in place of a panel title.

Original: https://datawrapper.dwcdn.net/4GBh0/
Shows: small multiples, notes, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/german-election-results.csv",
    sep="\t",
)

# Each panel's line color; numbers are colors of the chart's theme
colors = {
    "CDU/CSU": "#322d2e",
    "SPD": 7,
    "FDP": "#ffb940",
    "Bündnis 90/Die Grünen": "#6cb674",
    "Die Linke. PDS": "#c1008e",
    "AfD": 0,
}

note = partial(dw.MultipleColumnTextAnnotation, size=13, mobile_fallback=True)


# A large party name with a smaller description under it
def party(
    plot: str, name: str, about: str, **settings: object
) -> dw.MultipleColumnTextAnnotation:
    return note(
        plot=plot, text=f'<b style="font-size:20px">{name}</b>\n{about}', **settings
    )


chart = dw.MultipleLineChart(
    title="Election results in Germany since 1949",
    intro="Second (party-list) votes. Not including votes for other parties.",
    source_name="Deutscher Bundestag",
    source_url="https://www.bundestag.de/parlament/wahlen/ergebnisse_seit1949-244692",
    data=df,
    # Blank titles, because the notes name the parties. "Sonstige" (others) is hidden.
    panels=[dw.MultipleColumnPanel(column=column, title=" ") for column in colors]
    + [
        dw.MultipleColumnPanel(
            column="Sonstige", show_on_mobile=False, show_on_desktop=False
        )
    ],
    lines={column: {"title": " ", "width": "style1"} for column in colors},
    color_category=colors,
    interpolation="step",
    area_fill=dw.MultipleLineAreaFill(enabled=True, color="#aaaaaa"),
    grid_column=3,
    grid_row_height_mode="ratio",
    grid_row_height_ratio=1.6,
    x_grid="on",
    x_grid_label_all=True,
    y_grid_labels="outside",
    custom_ticks_x=[1949, 1990, 2021],
    custom_ticks_y=[0, 10, 20, 30, 40, 50],
    x_grid_format="YYYY",
    y_grid_format="0.[0]%",
    text_annotations=[
        party(
            "CDU/CSU",
            "CDU/CSU",
            "Center-right Christian democratic political alliance ",
            x="1953/07/01",
            y=2.11,
            align="bl",
            width=87.8,
            color="#3f3938",
            outline=False,
        ),
        party(
            "SPD",
            "SPD",
            "Social Democratic Party",
            x="1953/11/18",
            y=2.26,
            align="bl",
            width=85.4,
            color="#c71e1d",
            outline=False,
        ),
        party(
            "FDP",
            "FDP",
            "Free Democratic Party",
            x="1955/06/22",
            y=46.85,
            width=79.7,
            color="#fa8c00",
        ),
        party(
            "Bündnis 90/Die Grünen",
            "Alliance 90/<br>The Greens",
            "Greens",
            x="1955/01/13",
            y=47.66,
            width=84.6,
            color="#389900",
        ),
        party(
            "Die Linke. PDS",
            "Die Linke",
            "The Left",
            x="1954/08/06",
            y=47.19,
            width=79.7,
            color="#cb0077",
        ),
        party(
            "AfD",
            "AfD",
            "Alternative for Germany<br> Right-wing populist ",
            x="1954/08/06",
            y=48.08,
            width=86,
            color="#18a1cd",
        ),
        note(
            plot="Die Linke. PDS",
            text="German reunification in 1990 ▶",
            x="1985/10/03",
            y=5.59,
            align="br",
            size=12,
            width=52.8,
            color="#727272",
        ),
    ],
)

chart.create()
