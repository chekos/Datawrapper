"""Only 4% of all artworks acquired by Tate were created by women

Stacked areas drawn as steps show, year by year, the share of artworks the Tate acquired from men, from women and from artists of unknown gender. A text note explains one unusual year.

Original: https://datawrapper.dwcdn.net/tTdLr/
Shows: notes, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/area/tate.csv"
)
# The last row of the file has no real year
df = df[df["year"] > 0]

# Longer names for the color key, which reads as one sentence
names = [
    "Acquisition from an artwork created by a man",
    "...by an artist with unknown gender",
    "...by a woman",
]

chart = dw.AreaChart(
    title="Only 4% of all artworks acquired by Tate were created by women",
    intro="Percentage of female and male artists of the around 70,000 artworks which were acquired by the Tate gallery, or by the Tate gallery together with the National Galleries of Scotland, between 1823 and 2013.",
    notes='The data analysis can be found <a href="https://github.com/lisacharlotterost/dayprojects/blob/master/datawrapper-TATE-artworks/170606_Tate.md">in this R markdown file.',
    source_name="The Tate Collection",
    source_url="https://github.com/tategallery/collection",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=column, number_append="%", number_format="n0")
            for column in ["Male", "Female", "withoutgender"]
        ],
        # Replace the header cells, leaving the column names the colors refer to
        changes=[
            dw.DataChange(row=0, column=position, value=name)
            for position, name in enumerate(names, start=1)
        ],
    ),
    color_category={
        "Male": "#002a41",
        "Female": "#cbf94b",
        "withoutgender": "#394952",
    },
    # One flat step for each year
    interpolation="step",
    area_opacity=1.0,
    area_separator_color="background",
    plot_height_fixed=444,
    x_grid="ticks",
    y_grid="ticks",
    x_grid_format="YYYY",
    y_grid_format="0,0.[00]",
    tooltip_x_format="YYYY",
    tooltip_number_format="0,0.[00]",
    text_annotations=[
        dw.StoredConnectorTextAnnotation(
            text="← <br/>In 1860, the Tate<br/>acquired only <br/>2 artworks. <br/>One of them was <br/>from the British<br/>School.",
            x="1860M6",
            y=50,
            dx=9,
            dy=-12,
            size=12,
            color="#a4b1bb",
            outline=False,
            connector_line=dw.StoredConnectorLine(enabled=False),
        ),
    ],
)

chart.create()
