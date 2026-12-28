"""Women are more excited for the Olympics than their usual sports-watching habits would predict

Thin bars for excitement about the Games sit inside wide bars for how many people regularly follow sports. The rows are grouped by gender and age.

Original: https://datawrapper.dwcdn.net/vquWw/
Shows: grouping, color key, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/bullet_bar/olympics-excitement.csv",
    sep="\t",
)

# The color key shows the column names, so write them the way readers should see them
followers = "Regularly keep up with sports news and events"
excited = "Are eagerly awaiting the Games"
df = df.rename(
    columns={"Regularly (Weekly)": followers, "Impatient for the Games": excited}
)
# Keep the labels, the wide bars and the thin bars, then add a column to group by
df = df[["keep up with sports news and events", followers, excited]].assign(
    group=["Overall"] + ["Gender"] * 2 + ["Age"] * 5
)

chart = dw.BulletBarChart(
    title="Women are more exited for the Olympics than their usual sports-watching habits would predict",
    intro=(
        "Proportion of respondents who say they keep up with sports news and events at least "
        "weekly compared to the proportion who say they are eagerly awaiting the Games."
    ),
    notes=(
        "Sample of 1001 people, representative of the population aged 18 and over and living in "
        "mainland France. Representativeness ensured by the quota method. Interviewed from "
        "February 29th to March 4th, 2024."
    ),
    source_name="Viavoice for the International Agora for Journalism in Tours",
    source_url="https://www.institut-viavoice.com/barometre-journalisme/",
    byline="Jack Goodall, Datawrapper",
    data=df,
    groups_column="group",
    base_color="#ffca76",
    base_color2="#412907",
    show_color_key=True,
    value_label_format="0%",
    tick_position="bottom",
)

chart.create()
