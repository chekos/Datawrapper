"""When it comes to Social Security, support for tax increases depends on how the question is asked

Grouped bars show support for and opposition to four ways of paying for Social Security. Each long survey question sits on its own line above its bars.

Original: https://datawrapper.dwcdn.net/pcBDj/
Shows: color key, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/grouped_bar/social-security.csv"
)

chart = dw.GroupedBarChart(
    title="When it comes to Social Security, support for tax increases depends on how the question is asked",
    intro="A survey asked Americans whether they support four proposals to fix Social Security's funding gap. Backing was strong for general tax increases, but dropped to 23% when respondents were shown a specific cost of $1300 per year.",
    notes="The survey used 2025 projections, but the 2026 Social Security Trustee Report now forecasts benefit cuts starting in 2032, not 2033 as the question stated.",
    source_name="Cato Institute",
    source_url="https://www.cato.org/blog/social-securitys-finances-are-getting-worse-americans-dont-know-how-hard-choices-will-be",
    byline="Guillermina Sutter Schneider",
    data=df,
    color_category={"Total Favor": "#f7b267", "Total Oppose": "#15607a"},
    show_color_key=True,
    # The questions are too long to fit beside the bars
    block_labels=True,
    value_label_format="0%",
)

chart.create()
