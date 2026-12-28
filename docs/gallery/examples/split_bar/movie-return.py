"""Return on investment of movies, by budget

Two panels set the average gross of movies beside the dollars returned for each dollar spent, by budget size. The intro stands in for a title, which is hidden.

Original: https://datawrapper.dwcdn.net/ZRMXD/
Shows: small multiples, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/split_bar/movie-return.csv",
    sep="\t",
)
gross = "Average returnment"
ratio = "Average returned dollar for each dollar invested"
df = df.drop(columns="Average loss when the budget is not met").rename(
    columns={
        "Average gross when the budget is met": gross,
        "ROI on each dollar spent for movies that meet the budget": ratio,
    }
)
df["category"] = df["category"].replace(">300m", ">$300m")

text = "Return on investment of all-time movies <b> that grossed their production budget</b>, for different budget categories:"

chart = dw.SplitBarChart(
    title=text,
    hide_title=True,
    intro=text,
    notes="Movies released before 2020 are ignored. <b>Budgets are not inflation-adjusted.</b>",
    source_name="The Numbers",
    source_url="https://www.the-numbers.com/movie/budgets",
    byline="Lisa Charlotte Rost, Datawrapper",
    data=df,
    # Dollars and ratios cannot share a scale
    independent_scales=True,
    color_by_column=True,
    color_category={gross: "#bfd3dc", ratio: "#bfd3dc"},
    background=True,
    # Shortens large amounts to $641.4M or $1.1B
    value_label_format="$0.[0]a",
)

chart.create()
