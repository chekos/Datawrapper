"""EU Election 2019: Current poll results suggest that six German parties have a chance to gain more votes than in 2014

A table of German parties, with their logos and seats won. A small line chart in each row compares the 2014 result with a 2019 poll, and rows where the poll is higher are highlighted.

Original: https://datawrapper.dwcdn.net/EGg61/
Shows: mini charts, highlighting, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/eu-election-polls.csv",
    sep="\t",
    dtype={"2014 EU election results": "str"},
)

# Draw each party's logo with a Markdown image, in the order of the rows
logos = "cdu spd gruene linke afd fdp freie-waehler piraten tierschutz npd familien odp die-partei"
df["party"] = [
    f"![](https://cdn.datawrapper.de/charts/EGg61/{logo}.png)" for logo in logos.split()
]
# Keep the columns readers see, and name them for the header
df = df[
    [
        "party",
        "2014 EU election results",
        "Latest poll result",
        "selected MEPs",
        "EU party",
    ]
].rename(columns={"party": "German party", "selected MEPs": "Elected MEPs 2014"})

# Parties polling above their 2014 result. "--" means there is no poll.
before = pd.to_numeric(df["2014 EU election results"])
gained = pd.to_numeric(df["Latest poll result"], errors="coerce") > before

# Both columns take the same mini chart, so Datawrapper joins them into one
line = dw.MiniLine(
    height=50,
    color="#000000",
    range_min=0,
    range_max=40,
    line_width=3,
    format="0.0%",
)

chart = dw.TableChart(
    title='<b style="line-height: 30px">EU Election 2019: Current poll results suggest that <b style="background:#e4ff00; padding:1px 6px; border-bottom:3px solid black">six German parties have a chance to gain more votes than in 2014</b> </b>',
    intro="German parties, their 2014 election result for the EU parliament and latest poll results (INSA, May 10th), elected members of the parliament and to which political party they belong. <b>No poll results for NPD, Familien-Partei and ödp available</b>.",
    source_name="europarl.europa.eu",
    source_url="http://www.europarl.europa.eu/elections2014-results/en/country-results-de-2014.html",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # "--" would otherwise turn this column into text, which gets no line
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="Latest poll result", type="number")]
    ),
    markdown=True,
    columns=[
        # A large text size makes room for the logos
        dw.TableColumn(
            column="German party",
            style=dw.TableTextStyle(font_size=2),
            alignment="center",
            width=0.06,
        ),
        *[
            dw.TableColumn(column=column, mini_chart=line, border_left="2px")
            for column in ["2014 EU election results", "Latest poll result"]
        ],
        dw.TableColumn(
            column="Elected MEPs 2014",
            border_left="2px",
            bar=dw.TableBar(color="#000000", show_background=False),
        ),
        dw.TableColumn(
            column="EU party",
            style=dw.TableTextStyle(bold=True, font_size=1.21),
            width=0.14,
            border_left="2px",
        ),
    ],
    # A line above every row but the first, and a yellow background for the gainers
    rows=[
        dw.TableRow(
            row=row,
            style=dw.TableTextStyle(background="#e4ff00" if gained[row] else None),
            border_top="2px",
            border_bottom="2px" if row == len(df) - 1 else None,
        )
        for row in range(1, len(df))
    ],
    header=dw.TableHeader(
        style=dw.TableTextStyle(color="#f0f0f0", background="#000000", font_size=1),
        border_top="2px",
        border_top_color="#000000",
    ),
)

chart.create()
