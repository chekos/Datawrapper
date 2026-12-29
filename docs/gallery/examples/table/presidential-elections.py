"""States won by Democrats and Republicans in the U.S. presidential election

A table drawn as stripes: one column per state, as wide as its electoral vote, colored by the winning party's share. A column built with pandas names the two candidates. As in the original, Nebraska and Maine are given two votes each, so the votes add up to 533 rather than 538.

Original: https://datawrapper.dwcdn.net/0nJmp/
Shows: heatmap, color key, notes, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/table/presidential-elections.csv",
    # The blank first row and the last row hold the "West" and "East" labels
    skip_blank_lines=False,
    dtype="str",
)
label_rows = [0, 13]

# Electoral votes as the original draws them, with states running from west to east
# fmt: off
votes = {
    "Alaska": 3, "Hawaii": 4, "Washington": 12, "Oregon": 7, "California": 55,
    "Idaho": 4, "Nevada": 6, "Montana": 3, "Utah": 6, "Wyoming": 3, "Arizona": 11,
    "Colorado": 9, "New Mexico": 5, "North Dakota": 3, "South Dakota": 3,
    "Nebraska": 2, "Minnesota": 10, "Kansas": 6, "Oklahoma": 7, "Iowa": 6,
    "Texas": 38, "Wisconsin": 10, "Missouri": 10, "Arkansas": 6, "Illinois": 20,
    "Louisiana": 8, "Michigan": 16, "Indiana": 11, "Mississippi": 6,
    "Tennessee": 11, "Kentucky": 8, "Alabama": 9, "Ohio": 18, "West Virginia": 5,
    "Georgia": 16, "South Carolina": 9, "North Carolina": 15, "Pennsylvania": 20,
    "Virginia": 13, "District of Columbia": 3, "Maryland": 10, "New York": 29,
    "Florida": 29, "Delaware": 3, "Vermont": 3, "New Jersey": 14,
    "Connecticut": 7, "New Hampshire": 4, "Massachusetts": 11,
    "Rhode Island": 4, "Maine": 2,
}
# fmt: on


# Puts a small square in the party's color before each candidate's name
def marked(color: str, name: pd.Series) -> pd.Series:
    style = f"background:{color}; display: inline-block; width: 10px; height: 10px; margin-right: 5px"
    return f'<span style="{style}"></span>' + name


# Name both candidates in one cell, the winner first and in bold (Markdown)
democrat = marked("#4374b3", df["democrats"])
republican = marked("#cd4d49", df["republicans"])
df["candidates"] = ("__" + democrat + "__<br>" + republican).where(
    df["winner"] == "democrats", "__" + republican + "__<br>" + democrat
)

# A column that is empty except for the two "West ... East" rows
half = '<span style="display: inline-block; width:{}; text-align: {};">{}</span>'
df["Label"] = ""
df.loc[label_rows, "Label"] = (
    half.format("45%; padding-left:5%", "left", "←&nbsp;West")
    + "&nbsp;&nbsp;"
    + half.format("42%", "right", "East&nbsp;→")
)
df.loc[label_rows, ["year", "candidates"]] = "&nbsp;"
df.loc[label_rows, list(votes)] = ""
# Something in the next cell keeps the bottom label from spreading over the stripes
df.loc[13, "Alaska"] = "&nbsp;"
df = df[["year", "candidates", "Label", *votes]]

gray = dw.TableTextStyle(color="#858585")

chart = dw.TableChart(
    title='States won by <b style="color: #29609d; background: #d3e3e6; padding: 0px 5px;">Democrats</b> and <b style="color: #cd4d49; background: #f9d9c3; padding: 0px 5px;">Republicans</b> in the U.S. presidential election',
    intro="The width of the stripes is proportional to each states' votes in the electoral college.",
    notes='<span style="font-style: normal">✱ The data for 2020 is taken from the <a href="https://edition.cnn.com/election/2020/results/president" target="_blank" rel="nofollow noopener noreferrer">CNN Projection</a>\n(Updated 02:15 p.m. ET, Nov. 17).</span>',
    source_name="MIT Election Data + Science Lab",
    source_url="https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/42MVDX",
    byline="Simon Jockers",
    data=df,
    # Keeps the year from being read as a number
    transformations=dw.Transform(
        column_format=[dw.ColumnFormat(column="year", type="text")]
    ),
    sort_by="year",
    markdown=True,
    # Lets "West ... East" run across the empty state cells
    merge_empty_cells=True,
    columns=[
        dw.TableColumn(
            column="year",
            style=gray,
            alignment="right",
            width=0.08,
            min_width=15,
            show_on_mobile=False,
        ),
        dw.TableColumn(column="candidates", width=0.18, min_width=140),
        # Dividing by 756 leaves room for the columns on the left
        *[
            dw.TableColumn(
                column=state,
                format="(0.0%)",
                width=count / 756,
                min_width=1 if state in ("Alaska", "Hawaii") else 2,
                heatmap=True,
            )
            for state, count in votes.items()
        ],
    ],
    rows=[
        dw.TableRow(row=0, style=gray, move_to="top"),
        dw.TableRow(row=13, style=gray),
    ],
    # Positive numbers are Democratic wins, negative ones Republican wins
    heatmap=dw.TableHeatmap(
        colors=[
            dw.TableColorStop(color=color, position=position)
            for color, position in [
                ("#c3333a", 0),
                ("#f6b89b", 0.1338),
                ("#f8efe0", 0.3025),
                ("#f8f6e9", 0.7038),
                ("#a5cce3", 0.8597),
                ("#29609d", 1),
            ]
        ],
        range_min=-78,
        range_max=78,
        range_center=0,
        value_tooltips=True,
    ),
    legend=dw.TableLegend(
        size=240,
        label_min="Republicans win",
        label_center="",
        label_max="Democrats win",
        position="below",
    ),
    show_header=False,
    header=dw.TableHeader(style=dw.TableTextStyle(color="#858585", font_size=1)),
)

chart.create()
