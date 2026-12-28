"""Which party has a better policy?

A dot plot built as a scatter plot: each issue has a dot for each party, joined by a thick gray line. Text notes name the issues, and labels give the size of each lead.

Original: https://datawrapper.dwcdn.net/lC3IT/
Shows: custom lines, notes, custom colors, color key, value labels
Differs: The original has since been updated with a newer poll.
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/policy-poll.csv"
)

# The issues sit at x = 1, 2, 3 and 4
issues = ["Cost of living", "Respect for democracy", "Immigration", "Crime"]
# The two parties' shares for each issue, in the same order
ends = [(33, 34), (40, 37), (44, 33), (46, 26)]

heading = partial(
    dw.StoredConnectorTextAnnotation,
    y=48,
    size=15,
    bold=True,
    color="#404040",
    align="mc",
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
)

chart = dw.ScatterPlot(
    title="Which party has a better policy?",
    intro="Reuters/Ipsos polled 805 registered voters on October 24-26, 2025",
    notes="The margin of error is +/- 4 percentage points.",
    aria_description="Chart showing the which party has a better policy",
    data=df,
    # Blank the y column's header so the axis has no title
    transformations=dw.Transform(changes=[dw.DataChange(row=0, column=2, value="")]),
    x_column="policy",
    x_ticks=[1, 2, 3, 4],
    x_position="off",
    x_grid_lines="off",
    y_range=[25, 52],
    y_ticks=[25, 30, 35, 40, 45, 50],
    y_format="0%",
    color_by_column=True,
    color_column="party_name",
    color_category={"Democratic Party": "#1f8fce", "Republican Party": "#ec2033"},
    show_color_key=True,
    hover_highlight=True,
    fixed_size=13.2,
    # One upright line per issue, from one party's dot to the other's
    custom_lines="\n".join(
        f"{x},{first},{x},{second} @width:5 @color:#cccc"
        for x, (first, second) in enumerate(ends, start=1)
    ),
    # Only label the rows that hold a lead
    label_column="diff",
    auto_labels=False,
    add_labels=["+1R", "+3D", "+11R", "+20R"],
    highlight_labeled=False,
    tooltip_title="{{ party_name }}",
    tooltip_body="On {{ policy_name }}: {{ FORMAT(party, 0) }}%",
    text_annotations=[
        # The first name is narrower, so it wraps onto two lines
        heading(text=issue, x=x, width=10.9 if x == 1 else 15)
        for x, issue in enumerate(issues, start=1)
    ],
)

chart.create()
