"""Meat and dairy compared with plant-based food

Three donuts compare the shares of farmland, calories and emissions that go to meat
and dairy and to plant-based food. Styled column headers form a sentence under them.

Original: https://datawrapper.dwcdn.net/gQGpQ/
Shows: small multiples, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/meat-dairy-vs-plant-based.csv",
    sep="\t",
)

PINK = "#ED217C"
YELLOW = "#FFC852"


def pill(text: str, background: str, style: str = "color:white;") -> str:
    """Put text on a rounded block of color.

    Args:
        text: The words to mark.
        background: The color behind them.
        style: Extra CSS for the text.

    Returns:
        The text as HTML.

    Example:
        >>> pill("17%", PINK)[-11:]
        '>17%</b>'
    """
    return (
        f'<b style="padding: 1px 4px; border-radius: 5px; {style}'
        f'background:{background}">{text}</b>'
    )


# The headers under the donuts read as one sentence and stand in for a color key
headers = {
    1: (  # Agriculture
        f'<span style="line-height:1.4">{pill("80%", PINK)} of <b>agricultural land</b> '
        f"is used for producing<br>{pill('meat &amp; dairy', PINK)}</span>"
    ),
    2: (  # Calories
        f'<span style="line-height:1.4">...providing only {pill("17%", PINK)} of '
        f"<b>calories</b>, compared to {pill('83%', YELLOW, '')} from "
        f"{pill('plant-based', YELLOW, 'white-space:nowrap;')} food</span>"
    ),
    4: (  # Emissions. Column 3, Protein, is left out
        f'<span style="line-height:1.3">...while causing {pill("65%", PINK)} of '
        "<b>emissions</b>.</span>"
    ),
}

chart = dw.MultipleDonutChart(
    byline="Elana Levin Schtulberg, Datawrapper",
    data=df,
    transformations=dw.Transform(
        # Draw no donut for protein
        column_format=[dw.ColumnFormat(column="Protein", ignore=True)],
        # Set the headers as edits to row 0. Written into the table itself, the
        # semicolons in their styles could be mistaken for column separators
        changes=[
            dw.DataChange(row=0, column=column, value=header)
            for column, header in headers.items()
        ],
    ),
    color_category={"Meat & Dairy": PINK.lower(), "Plant-based": YELLOW.lower()},
    donut_hole_size=51,
    min_column_width=126,
    value_label_format="0%",
    color_key=False,
)

chart.create()
