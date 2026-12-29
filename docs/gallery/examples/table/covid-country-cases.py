"""Coronavirus COVID-19 cases in all countries

A searchable table of cases and deaths by country, ten rows to a page. It has flags, slim bars and shaded columns, and highlights European countries.

Original: https://datawrapper.dwcdn.net/AMdho/
Shows: search box, flags, highlighting, sorting, custom colors
Differs: The original was updated every 20 minutes. This is a saved copy, and its note says so.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/covid-country-cases.csv",
    # Read as text, so the numbers keep the spaces and decimals in the file
    dtype={"that's like ... out of a million inhabitants": "str"},
)

# The three blue columns differ only in their background and text size
blue = partial(dw.TableTextStyle, bold=True, color="#15607a")

chart = dw.TableChart(
    title="Coronavirus COVID-19 cases in all countries",
    intro='<b style="background-color:#FFF8E6;padding:0px 3px;">European countries are highlighted.</b> Use the search field to look up countries or continents. Countries with "0" recoveries don\'t report them.',
    notes='Number of total confirmed COVID–19 cases, and number of people who died and recovered due to the virus. This is a saved copy of a table that was updated every 20min with <a href="https://www.arcgis.com/apps/opsdashboard/index.html#/bda7594740fd40299423467b48e9ecf6" target="_blank" rel="noreferrer noopener">data by Johns Hopkins</a>. <b style="background-color:#FFF8E6;padding:0px 3px;"></b>',
    source_name="Johns Hopkins CSSE",
    source_url="https://github.com/CSSEGISandData/COVID-19",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    searchable=True,
    per_page=10,
    sort_by="Total confirmed cases",
    # Turns codes such as :fr: into flags
    markdown=True,
    columns=[
        dw.TableColumn(
            column="Country",
            style=dw.TableTextStyle(color="#2e2e2e"),
            width=0.28,
            flag_style="4x3",
            # Colors each cell by the row's continent
            color_by="continent",
            background_colors={"Europe": "#ffe59c40"},
        ),
        # Hidden, but still searchable and used for the colors
        dw.TableColumn(column="continent", show_on_mobile=False, show_on_desktop=False),
        dw.TableColumn(
            column="Total confirmed cases",
            style=blue(background="#dfebec", font_size=1.4),
            format="0,0",
            bar=dw.TableBar(color="#8dafc4", style="slim"),
        ),
        dw.TableColumn(
            column="that's like ... out of a million inhabitants",
            style=blue(background="#d5e4e5", font_size=1.2),
            format="1,000",
        ),
        dw.TableColumn(
            column="or one in ... inhabitants",
            style=blue(background="#d1dfe0", font_size=1.2),
            format="0,0",
        ),
        dw.TableColumn(
            column="Deaths",
            style=dw.TableTextStyle(color="#353135", background="#e0e0e0"),
            format="0,0",
            border_left="1px",
            bar=dw.TableBar(color="#aaaaaa", style="slim"),
        ),
    ],
    header=dw.TableHeader(style=dw.TableTextStyle(font_size=0.9)),
)

chart.create()
