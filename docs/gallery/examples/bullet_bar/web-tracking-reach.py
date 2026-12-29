"""Google dominates the web tracking industry

Thin bars for the share of top websites each company can reach sit inside wide bars for its share of web traffic. A note with two arrows reads out Google's numbers.

Original: https://datawrapper.dwcdn.net/jF4eR/
Shows: notes, color key, custom colors
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bullet_bar/web-tracking-reach.csv",
    sep=";",
)

# The color key shows the column names, so write them the way readers should see them
traffic = "Percentage of total web traffic reached"
websites = "Percentage of top 10,000 websites reached"
# Keep the labels, the wide bars and the thin bars
df = df[["company_name", "reach", "site_reach_top10k_percent"]].rename(
    columns={"reach": traffic, "site_reach_top10k_percent": websites}
)
df = df.replace({"Rubicon": "The Rubicon Project"})

# The values are fractions. A divisor of -2 multiplies them by 100.
percent = partial(dw.ColumnFormat, number_append="%", number_divisor=-2)

arrow_note = partial(
    dw.RowTextAnnotation,
    row_index=0,
    align="tc",
    mobile_fallback=True,
)

chart = dw.BulletBarChart(
    title="Google dominates the web tracking industry",
    intro="This is how much of the web’s traffic and how many of the top 10,000 websites companies can reach through all tracking services they operate.",
    notes=(
        '<span style="display: block; margin-bottom: 2px; font-size: 11px; color: rgb(136, 136, 136)">'
        'Data from <a href="https://github.com/whotracksme/whotracks.me">whotracks.me</a> is licensed '
        'under <a href="https://creativecommons.org/licenses/by/4.0/">CC-BY-4.0</a>.</span>'
    ),
    source_name="Ghostery / whotracks.me (Dec 2024)",
    source_url="https://github.com/whotracksme/whotracks.me",
    byline="Jona Pomerance",
    data=df,
    transformations=dw.Transform(
        column_format=[percent(column=traffic), percent(column=websites)],
    ),
    base_color="#f0cadb",
    base_color2="#cc4e88",
    show_color_key=True,
    thick_bars=True,
    # The largest possible share is 1, or 100%
    custom_range=["", 1],
    force_grid=True,
    # The column formats already add a %, so the axis needs a format without one
    axis_label_format="0a",
    value_label_format="0%",
    value_label_alignment="right",
    text_annotations=[
        # A note can only have one arrow, so a blank second note draws the other one
        arrow_note(
            text="&nbsp;" * 11,
            x=0.7108,
            row_offset=12,
            dx=37.5,
            dy=41,
            width=32.02,
            outline=False,
            connector_line=dw.ConnectorLine(type="curveRight"),
        ),
        arrow_note(
            text="Google reaches <b>71.5%</b> of all traffic and <b>9,938</b> of the top 10,000 websites",
            x=0.9935,
            row_offset=5,
            dx=-92,
            dy=48,
            width=33.25,
            connector_line=dw.ConnectorLine(type="curveLeft"),
        ),
    ],
)

chart.create()
