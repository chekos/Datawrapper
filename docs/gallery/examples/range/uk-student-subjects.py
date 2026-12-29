"""What subjects UK students are studying

Each range compares the number of female and male students in a subject. The line
takes the color of the higher end, and notes with arrows pick out three findings.

Original: https://datawrapper.dwcdn.net/ZuJpr/
Shows: notes, color key, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/uk-student-subjects.csv",
    sep="\t",
    thousands=",",
    usecols=["Subject area", "Female", "Male"],
)
# The asterisk points to the footnote
df = df.replace("Subjects allied to medicine", "Subjects allied to medicine*")


def tag(words: str, style: str) -> str:
    """Give words a colored background, so they work as a color key in a note.

    Args:
        words: The words to color.
        style: CSS for the background, and for the text if it needs it.

    Returns:
        The words wrapped in bold HTML.

    Example:
        >>> tag("Male students", "background:#b8e0eb")
        '<b style="background:#b8e0eb; box-decoration-break: clone;">Male students</b>'
    """
    return f'<b style="{style}; box-decoration-break: clone;">{words}</b>'


female = tag("Female students", "background:#c56e53; padding:1px 4px; color:#ffffff")
female_text = f"{female} outnumber male ones in <b>medical-related subjects</b>."
male = tag("Male students", "background:#b8e0eb; padding:1px 4px")
male_text = f"{male} make up the majority of <b>computing and engineering degrees</b>."
business_text = (
    "<b>Business and management</b> is popular among both male and female students."
)

note = partial(
    dw.StoredConnectorArrowTextAnnotation, outline=False, size=12, color="#494949"
)
curve = dw.StoredConnectorLine(type="curveLeft", target_padding=10)
# Each note is written twice: once for wide screens and once for phones
wide = partial(note, show_mobile=False)
phone = partial(note, show_desktop=False)

chart = dw.RangePlot(
    title="What subjects UK students are studying",
    intro="Enrolments by subject of study in the United Kingdom, academic year 2023/24",
    notes="*Mostly nursing qualifications, but includes subjects such as pharmacology "
    "and anatomy.",
    source_name="Higher Education Statistics Agency",
    source_url="https://www.hesa.ac.uk/data-and-analysis/students/what-study#characteristics",
    byline="Elliot Bentley",
    aria_description="A range chart showing the number of students by gender in each "
    "subject area. Female students outnumber male ones in medical-related subjects "
    "and male students make up the majority of computing and engineering degrees. "
    "Business and management is popular among both male and female students.",
    data=df,
    start_column="Female",
    end_column="Male",
    base_color="#c56e53",
    base_color2="#b8e0eb",
    range_color="highest",
    show_color_key=True,
    show_value_labels=False,
    # Also sets how the axis numbers are shortened, such as 100K
    value_label_format="0.[0]a",
    label_alignment="right",
    text_annotations=[
        wide(text=female_text, x=251000, row_index=0, row_offset=1, dx=87, dy=49.5,
             align="tr", width=42.7, connector_line=curve),
        phone(text=female_text, x=251000, row_index=0, row_offset=1, dx=53, dy=58.5,
              align="tr", width=53, connector_line=curve),
        wide(text=business_text, x=300000, row_index=19, row_offset=-1, dx=35,
             dy=-103.5, align="br", width=43.7,
             connector_line=dw.StoredConnectorLine(target_padding=10)),
        phone(text=business_text, x=306000, row_index=19, row_offset=-15, dx=28,
              dy=-161, align="br", width=65.4,
              connector_line=dw.StoredConnectorLine()),
        wide(text=male_text, x=100400, row_index=20, row_offset=-2, dx=-32,
             dy=-53.5, align="bl", width=38.2, connector_line=curve),
        phone(text=male_text, x=104600, row_index=20, row_offset=-2, dx=-14,
              dy=-54.5, align="bl", width=48.7,
              connector_line=dw.StoredConnectorLine(target_padding=6)),
    ],
)  # fmt: skip

chart.create()
