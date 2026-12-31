"""Moving from Amsterdam to Lisbon: warmer winters, sunnier summers, rainier autumns

Four small line charts compare monthly temperature, rainfall, sunshine and daylight in two cities. Each panel holds two lines, shaded bands show the range between average lows and highs, and each panel has its own unit.

Original: https://datawrapper.dwcdn.net/IfpHM/
Shows: small multiples, shaded range, custom colors, symbols
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/multiple_line/amsterdam-lisbon-climate.csv"
)

chart = dw.MultipleLineChart(
    title="What to expect when moving from Amsterdam to Lisbon: warmer winters, sunnier summers, and rainier autumns",
    source_name="Climates to Travel",
    source_url="https://www.climatestotravel.com",
    data=df,
    text_annotations=[
        dw.MultipleColumnTextAnnotation(
            bold=True,
            text="Amsterdam",
            align="br",
            color="#ed7062",
            width=23.716814159292035,
            x="2026/09/07 00:04",
            y="7.8121",
            mobile_fallback=True,
            y_axis="y",
            plot='Temperature<br><span style="font-weight:normal">Daily mean with range from average low to high</span>',
        ),
        dw.MultipleColumnTextAnnotation(
            bold=True,
            text="Lisbon",
            align="br",
            color="#883ba9",
            width=23.716814159292035,
            x="2026/05/13 21:19",
            y="23.0809",
            mobile_fallback=True,
            y_axis="y",
            plot='Temperature<br><span style="font-weight:normal">Daily mean with range from average low to high</span>',
        ),
    ],
    custom_ticks_x=[
        "2026-01-15",
        "2026-04-08",
        "2026-07-01",
        "2026-09-22",
        "2026-12-15",
    ],
    x_grid_format="MMM",
    y_grid_format="auto",
    x_grid="on",
    panels=[
        dw.MultipleColumnPanel(
            column='Rainfall<br><span style="font-weight:normal">Total per month</span>',
            override_format=True,
            append=" mm",
        ),
        dw.MultipleColumnPanel(
            column='Sunshine<br><span style="font-weight:normal">Hours of sunshine per day</span>',
            override_format=True,
            append=" h",
        ),
        dw.MultipleColumnPanel(
            column='Daylight<br><span style="font-weight:normal">Hours from sunrise to sunset</span>',
            override_format=True,
            append=" h",
        ),
        dw.MultipleColumnPanel(
            column='Temperature<br><span style="font-weight:normal">Daily mean with range from average low to high</span>',
            override_format=True,
            append=" °C",
        ),
    ],
    grid_column=2,
    grid_row_height=128,
    independent_y_scales=True,
    independent_y_scales_rounded=False,
    independent_y_scales_extend_to_zero=False,
    dataset_type="auto",
    x_grid_label_all=True,
    color_category={
        "Berlin": "#ff665b",
        "Lisbon": "#a444be",
    },
    lines={
        "Berlin": {
            "title": "Amsterdam",
            "symbols": {
                "on": "every",
                "enabled": True,
            },
        },
        "Lisbon": {
            "symbols": {
                "on": "every",
                "enabled": True,
            },
            "interpolation": "linear",
        },
        "Berlin low": {
            "title": "Amsterdam low",
            "width": "invisible",
            "symbols": {
                "on": "every",
            },
        },
        "Lisbon low": {
            "width": "invisible",
            "symbols": {
                "on": "every",
            },
        },
        "Berlin high": {
            "title": "Amsterdam high",
            "width": "invisible",
            "symbols": {
                "on": "every",
            },
        },
        "Lisbon high": {
            "width": "invisible",
            "symbols": {
                "on": "every",
            },
        },
    },
    custom_area_fills=[
        dw.AreaFill(
            from_column="Lisbon low",
            to_column="Lisbon high",
            color="#984ab8",
            opacity=0.16,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
        dw.AreaFill(
            from_column="Berlin low",
            to_column="Berlin high",
            color="#ed7062",
            opacity=0.14,
            color_negative="#F76454",
            interpolation="monotone-x",
            use_mixed_colors=False,
        ),
    ],
)

chart.create()
