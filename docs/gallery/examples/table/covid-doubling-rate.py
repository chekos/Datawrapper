"""Does the doubling rate go up or down? How about the number of confirmed cases?

A searchable table compares two five-day periods for each country. Colored arrows show the change, and European countries are highlighted.

Original: https://datawrapper.dwcdn.net/gyOY1/
Shows: search box, flags, highlighting, sorting, custom colors
Differs: The original was updated once a day. This is a saved copy, and its note says so.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

last_time = "doubling time in the last five days"
prior_time = "doubling time in the five days before that"
last_cases = "new confirmed cases in the last five days"
prior_cases = "new confirmed cases in the five days before that"

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/covid-doubling-rate.csv",
    dtype={last_time: "str", prior_time: "str"},
)

# The arrows in the two "change" columns, each with its color
arrows = {
    "~": "#989898",
    "▲": "#f6704a",
    "▼": "#5fb550",
    "▲▲": 7,  # a color from the theme
    "▼▼": "#078355",
}
change = partial(
    dw.TableColumn,
    style=dw.TableTextStyle(font_size=1.2),
    alignment="center",
    text_colors=arrows,
)

# Bold, gray cells: darker and larger for the last five days
last = dw.TableTextStyle(bold=True, background="#e0e0e0", font_size=1.3)

chart = dw.TableChart(
    title="Does the doubling rate go up or down?<br> How about the number of confirmed cases?",
    intro='This table compares doubling times of <b>confirmed cases</b> in the last five days (between 6 days ago and yesterday) with the doubling time in the five days before; as well as  the number of confirmed cases in the last five days with the number of confirmed cases in the five days before that. The "change" column compares them to see if  if cases doubled <b style="color:#F6704A;">▲ faster</b>, <b style="color:#5FB550;">▼ slower</b> or at <b style="color:#989898;">~ about the same </b> speed; or if countries reported  <b style="color:#F6704A;">▲ more</b>, <b style="color:#5FB550;">▼ less</b> or <b style="color:#989898;">~ about the same </b> number of cases. <b style="background-color:#FFF8E6;padding:0px 3px;">European countries are highlighted.</b>',
    notes="This is a saved copy of a table that was updated once a day. Only countries in which more than 10 days passed since more than 100 confirmed cases were reported are included.",
    source_name="Johns Hopkins CSSE",
    source_url="https://github.com/CSSEGISandData/COVID-19",
    data=df,
    transformations=dw.Transform(
        # Moves "change in doubling time" next to the two doubling times
        column_order=[0, 2, 3, 1, 4, 5, 6, 7],
        column_format=[
            dw.ColumnFormat(column=column, number_append=" days")
            for column in [last_time, prior_time]
        ],
    ),
    searchable=True,
    per_page=10,
    sort_by=last_cases,
    # Turns codes such as :fr: into flags
    markdown=True,
    columns=[
        dw.TableColumn(
            column="country",
            width=0.15,
            flag_style="circle",
            color_by="continent",
            background_colors={"Europe": "#fff8e6"},
        ),
        dw.TableColumn(column="continent", show_on_mobile=False, show_on_desktop=False),
        dw.TableColumn(
            column=last_time,
            style=last,
            alignment="right",
            format="0",
            border_left="2px",
        ),
        dw.TableColumn(
            column=prior_time,
            style=dw.TableTextStyle(bold=True, color="#494949", background="#f0f0f0"),
            format="0",
        ),
        change(column="change in doubling time"),
        dw.TableColumn(column=last_cases, style=last, format="0,0", border_left="2px"),
        dw.TableColumn(
            column=prior_cases,
            style=dw.TableTextStyle(bold=True, background="#f0f0f0"),
            format="0,0",
        ),
        # This column's darkest green is a shade apart from the other's
        change(
            column="change in confirmed cases",
            text_colors=arrows | {"▼▼": "#078356"},
        ),
    ],
    header=dw.TableHeader(style=dw.TableTextStyle(font_size=0.85)),
)

chart.create()
