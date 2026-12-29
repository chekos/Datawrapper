"""Long research, but no cure

Each line runs from the year the cause of a disease was identified to 2021. The
end dots are see-through, so the lines look as if they are still going.

Original: https://datawrapper.dwcdn.net/1v22s/
Shows: custom colors, value labels, custom axis
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/long-research-no-cure.csv",
    sep="\t",
)

# Row labels on two lines, with a raised number after each disease
diseases = [
    ("Malaria", "Plasmodium spp."),
    ("Tuberculosis", "Mycobacterium tuberculosis"),
    ("Dengue fever", "Dengue virus"),
    ("Zika Fever", "Zika virus"),
    ("Birth defects, mononucleosis", "Human cytomegalovirus"),
    ("Ebola", "Ebolavirus"),
    ("AIDS", "HIV"),
]
df[df.columns[0]] = [
    f"{disease}<sup> {number})</sup><br><i>{cause}</i>"
    for number, (disease, cause) in enumerate(diseases, start=1)
]

chart = dw.RangePlot(
    title="Long research, but no cure",
    intro="There is no guarantee for finding the cure: While the infectious agent has "
    "been identified for all diseases below, the search for effective vaccines is "
    "still ongoing.",
    source_name="Our World in Data",
    source_url="https://ourworldindata.org/vaccination#vaccine-innovation",
    aria_description="Diagram showing length of search for a number of diseases,  "
    "where no fully working vaccine has been found so far. \nResearch for a malaria "
    "treatment started in 1880, for tuberculosis in 1992. \nSimilarly the search for "
    "a vaccine for dengue fever started in 1907.",
    data=df,
    start_column="Start",
    end_column="Current",
    base_color=2,
    # The last two digits make this color fully see-through
    base_color2="#f0f0f000",
    fixed_range_color="#bd1117",
    # Plain numbers, so the years are not read as dates
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column=column, type="number")
            for column in ("Start", "Current")
        ],
    ),
    value_label_format=" ",
    custom_grid_lines=list(range(1860, 2040, 20)),
)

chart.create()
