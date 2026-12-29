"""What are the student cities in Germany?

Each circle is a city, placed by its number of students and their share of the population. Bigger circles mean more students, and darker ones a higher share.

Original: https://datawrapper.dwcdn.net/GQDw3/
Shows: custom colors, color key, notes, tooltips
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/german-students.csv",
    sep="\t",
)

# Bold notes that tell readers how to read the two axes
note = partial(
    dw.StoredConnectorTextAnnotation,
    bold=True,
    color="#000000",
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

tooltip = """<table>
  <tr>
    <td>Population: &emsp; </td>
    <td>Students:</td>
  </tr>
  <tr>
    <td><b>{{ pop }}</b></td>
  </b>
    <td><b>{{ students }}</b></td>
</tr>
</table>
<hr>
<big><b>{{ percent }}% of the population are students.</big></b>"""

chart = dw.ScatterPlot(
    title="What are the student cities in Germany?",
    intro=(
        "There were 2.807.000 students in Germany in 2016. Where were they based, and which cities "
        "had the highest share of students? <b>The size of the circle represents the number of "
        "students in these cities. The darker the circle, the higher the share of students.</b>"
    ),
    source_name="Eurostat 2016",
    source_url="https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Statistics_on_European_cities/de#Bildung_und_Besch.C3.A4ftigung",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="percent", number_append=" %", number_format="n1"),
        ],
        # Rename header cells: they become the axis titles
        changes=[
            dw.DataChange(row=0, column=1, value="Number of students"),
            dw.DataChange(row=0, column=3, value="Inhabitants"),
            dw.DataChange(row=0, column=5, value="Share of students in %"),
        ],
    ),
    x_column="students",
    x_range=[0, 200000],
    x_format="0a",
    y_column="percent",
    y_range=[0, 52],
    y_format="0",
    size_column="students",
    max_size=33.85,
    base_color="#5b881d",
    color_by_column=True,
    color_column="color",
    color_category={
        "less than 5%": "#A8DA9B",
        "5-10%": "#96C797",
        "10%-20%": "#78AA91",
        "more than 20%": "#406274",
    },
    category_order=["less than 5%", "5-10%", "10%-20%", "more than 20%"],
    show_color_key=True,
    hover_highlight=True,
    plot_height_fixed=357,
    label_column="city",
    # Label these cities as well as the ones picked automatically
    add_labels=["Berlin", "Frankfurt am Main", "München"],
    tooltip_title="<big>{{ city }}</big>",
    tooltip_body=tooltip,
    text_annotations=[
        note(text="↑\nhigher share \nof students", x=146000, y=41.2, align="br"),
        note(text="more \nstudents\nlive in these \ncities\n→", x=154000, y=38.7),
    ],
)

chart.create()
