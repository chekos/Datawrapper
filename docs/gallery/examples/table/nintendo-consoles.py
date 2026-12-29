"""Sales of Nintendo's home consoles

One small column chart per console shows its yearly sales from 1997 to 2019. The charts share a timeline, and each row is scaled to its own best year.

Original: https://datawrapper.dwcdn.net/EAYec/
Shows: mini charts, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/nintendo-consoles.csv",
    sep="\t",
    dtype="str",
)

# Neighboring columns with the same mini chart are joined into one chart per row
sales = dw.MiniColumn(height=50, color="#ff7870")
years = [
    dw.TableColumn(column=str(year), width=0.57, mini_chart=sales)
    for year in range(1997, 2020)
]

dark = "#2e2e2e"
gray_rows = [
    dw.TableRow(
        row=row,
        style=dw.TableTextStyle(background="#f0f0f0"),
        # A thick, nearly white line leaves a gap between the gray rows
        border_top="3px" if row else "none",
        border_top_color="#f9f9f9",
    )
    for row in range(len(df))
]

chart = dw.TableChart(
    title=(
        '<b style="color:#C71D1B; ; line-height:28px; border-bottom:3px solid #E8C6C7;">'
        "Sales of Nintendo's home consoles</b>"
    ),
    intro="Worldwide unit sales, 1997 – 2019. Nintendo's fiscal year ends March 31.",
    source_name="Statista/Nintendo",
    source_url="https://www.statista.com/statistics/227012/lifetime-unit-sales-of-nintendos-home-consoles/",
    data=df,
    transformations=dw.Transform(column_order=[0, 3, 2, 4, 1, 5]),
    # X.2 holds pictures written in Markdown
    markdown=True,
    columns=[
        dw.TableColumn(
            column="X.1",
            style=dw.TableTextStyle(bold=True, color=dark, font_size=1.2),
            width=0.16,
        ),
        dw.TableColumn(
            column="X.2",
            style=dw.TableTextStyle(font_size=3),
            alignment="center",
            show_on_mobile=False,
        ),
        dw.TableColumn(
            column="Release year",
            style=dw.TableTextStyle(bold=True, color=dark),
            format="0,0",
            show_on_mobile=False,
        ),
        *years,
    ],
    rows=gray_rows,
    header=dw.TableHeader(
        style=dw.TableTextStyle(font_size=0.9),
        border_bottom="none",
    ),
)

chart.create()
