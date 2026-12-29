"""What the most popular websites load in the background

A donut for each of eight websites counts its tracking services by purpose. The
notes under the donuts are a color key that also explains each purpose.

Original: https://datawrapper.dwcdn.net/utp2A/
Shows: small multiples, notes, color key, value labels, custom colors
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_donut/website-background-loads.csv",
    sep="\t",
)

# Each entry of the color key: a color, a name and what the name means
purposes = [
    (
        "#d14d41",
        "Advertising",
        "Services that perform data collection, behavioral analysis, and user retargeting for advertising purposes.",
    ),
    (
        "#DA702C",
        "Customer Interaction",
        "Chat widgets, customer support, and other interaction tools.",
    ),
    ("#d0a215", "Audio/Video Player", "Most audio and video players used on websites."),
    (
        "#879A39",
        "Extensions",
        "Software that intercepts, redirects, and analyzes browser requests. These include browser hijacking extensions, but also legitimate applications like anti-virus software.",
    ),
    ("#3AA99F", "Hosting", "Services that provide access to websites."),
    (
        "#4385BE",
        "Site Analytics",
        "Data analytics, site usage, and performance trackers.",
    ),
    (
        "#8B7EC8",
        "Social Media",
        "Features related to social media platforms, for example a script used to embed a content feed on another site.",
    ),
    (
        "#CE5D97",
        "Utilities",
        "Site requests that may be critical to website functionality, such as tag managers and privacy notices.",
    ),
    ("#858585", "Miscellaneous", "Different types of unclassified trackers."),
]


def key_entry(color: str, name: str, meaning: str) -> str:
    """Write one entry of the color key in the notes.

    Args:
        color: The color of the square and the name.
        name: The name of the purpose.
        meaning: What the purpose covers.

    Returns:
        The entry as HTML.

    Example:
        >>> key_entry("#000", "Hosting", "Servers.").count("#000")
        2
    """
    return (
        '<span style="display: block; break-inside: avoid;">'
        '<span style="display: inline-block; width: 14px; height: 14px; '
        f'background: {color}; vertical-align: -2px; margin-right: 2px;"></span> '
        f'<strong style="color: {color}">{name}</strong><br>'
        '<span style="display: block; opacity: 0.7; margin: 2px 0 8px 20px; '
        f'font-size: 11px; text-wrap: pretty; line-height: 1.3;">{meaning}</span></span>'
    )


# The built-in color key has no room for explanations, so the notes hold a two-column one
notes = (
    '<span style="display: block; font-style: normal; font-size: 14px; '
    'columns: 2 218px; margin-bottom: 18px;">'
    + "".join(key_entry(*purpose) for purpose in purposes)
    + "</span>\n\n"
    '<span style="line-height: 1.3">*\u2009These are most-visited sites as recorded by '
    'the ad-blocking browser plugin <a href="https://www.ghostery.com/">Ghostery</a> '
    "through anonymous statistics from its users, which are not necessarily "
    "representative of all internet users.</span>\n\n"
    '<span style="display: block; margin-top: 20px; margin-bottom: 2px; font-size: 11px; '
    'color: rgb(136, 136, 136)">Data from '
    '<a href="https://github.com/whotracksme/whotracks.me">whotracks.me</a> is licensed '
    'under <a href="https://creativecommons.org/licenses/by/4.0/">CC-BY-4.0</a>. '
    'Includes data from <a href="https://github.com/ghostery/trackerdb" target="_blank" '
    'rel="nofollow noopener">TrackerDB</a>,  licensed under '
    '<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" '
    'rel="nofollow noopener">CC-BY-NC-SA-4.0</a>.</span>'
)

chart = dw.MultipleDonutChart(
    title="What the most popular websites load in the background",
    intro='<span style="display: block; margin-bottom: 8px; line-height: 1.3">Number of unique tracking services observed on eight popular websites,* along with their purposes.</span>',
    notes=notes,
    source_name="Ghostery / whotracks.me (Dec 2024)",
    source_url="https://github.com/whotracksme/whotracks.me",
    byline="Jona Pomerance",
    data=df,
    # The file has one row for each website; turn it so each website gets a donut
    transformations=dw.Transform(transpose=True),
    color_category={
        "advertising": "#d14d41",
        "customer_interaction": "#da702c",
        "audio_video_player": "#d0a215",
        "extensions": "#879a39",
        "hosting": "#3aa99f",
        "site_analytics": "#4385be",
        "social_media": "#8b7ec8",
        "utilities": "#ce5d97",
        "misc": "#858585",
    },
    donut_hole_size=55,
    slice_order="original",
    pie_size=80,
    min_column_width=150,
    # Show every purpose instead of grouping some into "Other"
    group_num_slices=10,
    value_label_format="0",
    # The notes explain the colors
    color_key=False,
    # The hole shows each website's total
    donut_center_label=True,
)

chart.create()
