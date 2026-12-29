"""Opinions divided on what ending daylight saving should mean

Each range compares the share of a country's respondents who want permanent
summer time or permanent winter time. Notes written in HTML add colored labels
and shade the countries where the two are close.

Original: https://datawrapper.dwcdn.net/d1crq/
Shows: notes, highlighted ranges, value labels, custom colors, color key
"""

from functools import partial

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/range/daylight-saving-opinions.csv",
    sep="\t",
)
# The column names appear above the first range, so shorten them
summer, winter = "<b>summertime</b>", "<b>wintertime</b>"
df = df.rename(columns={"Permanent summertime": summer, "Permanent wintertime": winter})

# A two-part button in HTML; the second part links to the companion chart
toggle = (
    "<span style='margin:0px 3px;display:inline-flex;"
    "box-shadow: 0px 0px 4px 1px #16487b1a;border-radius: 5px;'>"
    "<span style=' padding: 2px 5px; font-weight:bold; border: 1px solid #0e39498c; "
    "background: #072d5f; color: white; border-radius: 5px 0px 0px 5px; '>Citizen</span>"
    "<a target='_self' href='https://datawrapper.dwcdn.net/248j7/' style=' "
    "cursor:pointer; padding: 2px 5px; border: 1px solid #00000017; "
    "background: #f4f4f4; color: #7d7d7d; border-radius: 0px 5px 5px 0px; '>"
    "Business & Stakeholder</a></span></span>"
)
note_text = (
    "In many countries, the choice between <span style='display:inline-block;"
    "background:#072d5f; color:white;border-radius:4px;padding:0px 5px; '>winter</span>"
    " and <span style='display:inline-block;background:#fec12c;border-radius:4px;"
    "padding:0px 5px; '>summer</span> time is a fairly close call"
)
# Every note here sits on the chart with no outline and no line to the data
note = partial(
    dw.StoredConnectorArrowTextAnnotation,
    outline=False,
    connector_line=dw.StoredConnectorLine(enabled=False),
    row_index=0,
)
close_call = partial(note, text=note_text, align="tr", x=90)

chart = dw.RangePlot(
    title="Opinions divided on what ending daylight saving¹ should mean",
    intro=f"% of {toggle} respondents who would prefer to keep permanent...",
    notes="Excludes 'don't know / no opinion' responses\n<br><br>\n¹ despite what "
    'people think, it is indeed called "daylight saving time", and not '
    '"daylight savings time"',
    source_name="EU, 2019 Survey",
    source_url="https://op.europa.eu/en/publication-detail/-/publication/3cada343-b33d-11e9-9d01-01aa75ed71a1",
    data=df,
    label_column="Country",
    start_column=summer,
    end_column=winter,
    base_color="#fec12c",
    base_color2="#072d5f",
    range_color="gradient",
    highlight_range=True,
    range_end_shape="line",
    show_color_key=True,
    range_value_labels="both",
    value_label_format="0%",
    label_alignment="right",
    tick_position="top",
    range_extent="custom",
    custom_range=["", 90],
    text_annotations=[
        # The same words, placed once for phones and once for wider screens
        close_call(dx=5, dy=5, width=27.72, row_offset=-5, show_desktop=False),
        close_call(dx=-2, dy=2, width=29.04, row_offset=-2, show_mobile=False),
        # A pale block, stretched across the chart, shades the closest countries
        note(
            text="<span style='display:block; width: 100%; height: 219px;"
            "background:lightgrey;opacity:0.2'></span>",
            width=100,
            x=9.73,
            row_offset=-9,
        ),
    ],
)

chart.create()
