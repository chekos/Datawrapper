"""Vaccine Development: Historical comparison

Each range runs from the year the cause of a disease was found to the year a
vaccine against it was licensed. Both ends are labeled with their year.

Original: https://datawrapper.dwcdn.net/zgY4W/
Shows: value labels, color key, custom axis
"""

import pandas as pd

import datawrapper as dw

# The column names appear above the first range, so spell them out
found, licensed = "Cause of disease found", "License for vaccine"
df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/vaccine-development.csv",
    sep="\t",
).rename(columns={"Start": found, "License": licensed})

chart = dw.RangePlot(
    title="Vaccine Development: Historical comparison",
    intro="The timespan between identification of a disease cause and the license of "
    "a vaccination against it. License dates are for the US. ",
    source_name="Our World In Data",
    source_url="https://ourworldindata.org/vaccination#vaccine-innovation",
    byline="Licensed under CC-BY by the author Max Roser",
    aria_description="Diagram showing the time it took between identification of a "
    "disease agent to licensing a vaccine in the US. \nThe cause for Typhoid Fever "
    "was found in 1884, a vaccine was available in 1989. \nIt usually took several "
    "decades of research to find a working vaccine. The time to find and license a "
    "vaccine against Covie-19 was remarkably low, it took less than a year. ",
    data=df,
    start_column=found,
    end_column=licensed,
    base_color=2,
    base_color2=2,
    range_color="gradient",
    show_color_key=True,
    # Plain numbers, so the years are not read as dates
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=column, type="number")
            for column in (found, licensed)
        ],
    ),
    value_label_format=" ",
    range_value_labels="both",
    range_extent="custom",
    custom_range=[1860, 2030],
)

chart.create()
