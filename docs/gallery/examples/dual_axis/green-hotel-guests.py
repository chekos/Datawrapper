"""International guests return to our Green Hotel, at a higher price

Stacked columns count domestic and international guests while a line on a second axis shows the nightly rate. A shaded range and a note mark two years.

Original: https://datawrapper.dwcdn.net/q8BKm/
Shows: notes, highlighted ranges, color key, custom colors, value labels
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/dual_axis/green-hotel-guests.csv"
)

chart = dw.DualAxisChart(
    title="International guests return to our Green Hotel, at a higher price",
    source_name="Fictional data",
    data=df,
    transformations=dw.Transform(
        column_format=[
            dw.ColumnFormat(column="Avg nightly rate (€)", number_append="€")
        ],
    ),
    # The guests are stacked columns, the rate is a line on the right axis
    y_columns=["Domestic guests", "International guests"],
    bar_padding=27,
    lines={
        "Avg nightly rate (€)": {
            "width": "style2",
            "symbols": {"enabled": True, "on": "every", "size": 6, "style": "hollow"},
            "valueLabels": {"enabled": True},
        },
    },
    value_label_colors_y2=False,
    color_category={
        "Domestic guests": "#bdd899",
        "International guests": "#00ba87",
        "Avg nightly rate (€)": "#295961",
    },
    category_labels={
        "Domestic guests": "Domestic",
        "International guests": "International",
        "Avg nightly rate (€)": "Avg. nightly rate",
    },
    show_color_key=True,
    stack_color_legend=False,
    axis_title_y="Number of guests",
    show_y_axis_titles=True,
    custom_range_y=["", 36000],
    custom_range_y2=[0, ""],
    dual_y_ticks_aligned=True,
    y_grid_format="0a",
    y2_grid="on",
    plot_height_fixed=262,
    text_annotations=[
        dw.DualAxisTextAnnotation(
            text='<b style="color:#3c916b">International bookings</b>&nbsp;\ncollapsed due to COVID-19',
            x="2021/04/26",
            y=38550,
            align="tr",
            width=66.4,
            outline=False,
        ),
    ],
    range_annotations=[
        dw.RangeAnnotation(x0="2019/06/22", x1="2021/07/03", color="#888", opacity=10),
    ],
)

chart.create()
