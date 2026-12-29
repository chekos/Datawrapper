"""The most visited art museums in the world

A ranked, searchable table of museums, their cities and their 2018 visitors. Country flags sit beside each city and bars are drawn in the visitor column.

Original: https://datawrapper.dwcdn.net/nLiRr/
Shows: flags, value labels, search box, sorting, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/art-museums.csv",
    sep="\t",
)

gray_text = dw.TableTextStyle(color="#989898")

chart = dw.TableChart(
    title="The most visited art museums in the world",
    # A blank intro keeps a little space above the search box
    intro=" ",
    notes="As of 2023, art museum attendance around the world is still well below these pre-pandemic figures.",
    source_name="Wikipedia",
    source_url="https://en.wikipedia.org/wiki/List_of_most_visited_art_museums",
    data=df,
    # Three cells edited by hand, counting rows and columns from 0. Row 0 is the header.
    transformations=dw.Transform(
        changes=[
            dw.DataChange(row=0, column=3, value="Visitors in 2018"),
            dw.DataChange(row=42, column=1, value="Getty Center"),
            dw.DataChange(
                row=48,
                column=1,
                value="Museum of European and Mediterranean Civilisations (MUCEM)",
            ),
        ],
    ),
    searchable=True,
    per_page=10,
    sort_by="Visitors 2018",
    # Number the rows ourselves, so hide the data's own Rank column below
    show_rank=True,
    striped=True,
    columns=[
        dw.TableColumn(column="Rank", show_on_mobile=False, show_on_desktop=False),
        dw.TableColumn(column="Name", width=0.41),
        # Codes such as :fr: in the cells are drawn as round flags
        dw.TableColumn(column="City", style=gray_text, width=0.3, flag_style="circle"),
        dw.TableColumn(
            column="Visitors 2018",
            format="0.[0]a",
            width=0.33,
            bar=dw.TableBar(color="#cf0048"),
        ),
    ],
    header=dw.TableHeader(
        style=dw.TableTextStyle(font_size=0.9),
        border_bottom="1px",
    ),
)

chart.create()
