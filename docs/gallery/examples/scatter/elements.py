"""When were chemical elements discovered?

The periodic table drawn as a scatter plot, with one circle per element placed by its group and period. Color shows when the element was discovered.

Original: https://datawrapper.dwcdn.net/z62cb/
Shows: custom colors, color key, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/scatter/elements.csv",
    sep="\t",
)

chart = dw.ScatterPlot(
    title="When were chemical elements discovered?",
    source_name="periodictable.com",
    source_url="http://periodictable.com",
    byline="Lisa Charlotte Muth, Datawrapper",
    data=df,
    # The table's columns and rows become x and y
    x_column="Group",
    x_range=[0.6, 18.4],
    x_position="off",
    x_grid_lines="off",
    y_column="Period",
    # Reversed, so period 1 is at the top
    y_range=[7.4, 0],
    y_position="off",
    y_grid_lines="off",
    color_by_column=True,
    color_column="time range",
    color_category={
        "BC": "#b9723e",
        "since 2000": "#151a1a",
        "after mendeleev": "#15607a",
        "before mendeleev": "#d3a558",
    },
    category_labels={
        "after mendeleev": "after Mendeleev",
        "before mendeleev": "before Mendeleev",
    },
    show_color_key=True,
    hover_highlight=True,
    # Every circle is the same size
    size="fixed",
    fixed_size=20,
    plot_height_fixed=280,
    label_column="Symbol",
    highlight_labeled=False,
    tooltip_title="<big>{{ name }}</big> <br><small>Atomic weight: {{ mass }}</small>",
    tooltip_body="<b>{{ in_universe_in }}%</b> of the universe and <b>{{ in_humans_in }}%</b> of a human body consists of {{ name }}.\n<br><br>\n{{ lifetime_text }}",
)

chart.create()
