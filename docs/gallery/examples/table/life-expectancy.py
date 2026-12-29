"""Life expectancy at birth, 1960-2019

Each country is a row of stripes, one for each year, colored by life expectancy. The year columns are all set up in one list comprehension.

Original: https://datawrapper.dwcdn.net/3fQ8i/
Shows: heatmap, flags, custom colors, sorting
"""

import pandas as pd

import datawrapper as dw

# Read as text, so every number reaches the chart as written in the file
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/life-expectancy.csv",
    sep="\t",
    dtype="str",
)
years = [str(year) for year in range(1960, 2020)]

chart = dw.TableChart(
    title="Life expectancy at birth, 1960-2019",
    # The first row of the data serves as the heading
    hide_title=True,
    notes="Life expectancy in countries with the biggest change since 1960. Life expectancy at birth is defined as the average number of years that a newborn could expect to live if he or she were to pass through life subject to the age-specific mortality rates of a given period.",
    source_name="Data was compiled by Our World in Data based on estimates by James C. Riley, Clio Infra, and the United Nations Population Division.",
    source_url="https://ourworldindata.org/life-expectancy#:~:text=Today%20most%20people%20in%20the,any%20country%20back%20in%201950.",
    byline="Lisa Charlotte Rost, Datawrapper",
    data=df,
    # The biggest change since 1960 comes first
    sort_by="diff",
    per_page=75,
    compact_mode=True,
    # Lets the heading in the first row run across the empty year cells
    merge_empty_cells=True,
    show_header=False,
    columns=[
        dw.TableColumn(column="country", width=0.2, flag_style="circle"),
        *[dw.TableColumn(column=year, heatmap=True) for year in years],
        # Only used for sorting
        dw.TableColumn(column="diff", show_on_mobile=False, show_on_desktop=False),
    ],
    rows=[dw.TableRow(row=0, border_bottom="1px", sticky=True, move_to="top")],
    heatmap=dw.TableHeatmap(
        colors=[
            "#a80f06",
            "#ec900b",
            "#f3e5c0",
            "#f5f7ea",
            "#cdebfa",
            "#38b1de",
            "#095a74",
        ],
        interpolation="natural-9",
        # Hides the numbers, and shows one when a reader points at its cell
        value_tooltips=True,
    ),
)

chart.create()
