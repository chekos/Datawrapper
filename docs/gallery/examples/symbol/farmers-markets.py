"""New York Counties Farmer Markets

Circles sized by the number of farmers markets stand for New York counties.

Original: https://datawrapper.dwcdn.net/0EAVv/
Shows: symbols, tooltips
Differs: About half the counties in the original are drawn in the wrong place, or are missing because their coordinates fall in other states and countries. This one uses the correct coordinates from the same file.
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/farmers-markets.csv",
    sep=";",
)

chart = dw.SymbolMap(
    title="New York Counties Farmer Markets",
    intro="This map shows the number of farmers markets in each NY county that occurs at some point during the year.",
    source_name="NY Data",
    source_url="https://data.ny.gov/Economic-Development/Farmers-Markets-in-New-York-State-Map/gfni-eg8a",
    data=df,
    basemap="new-york-counties",
    # The file also has columns named Lat and Lon. The original uses those, but they put
    # Ulster County in Northern Ireland and Orange County in California
    latitude_column="Latitude",
    longitude_column="Longitude",
    size_column="Number of Farmer Markets",
    symbol_color=4,  # A color from the theme's palette
    max_size=30,
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    size_legend=dw.MapSizeLegend(enabled=False),
    zoomable=True,
    map_padding=15,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="{{ title }}",
    tooltip_body="{{ number_of_farmer_markets }}",
)

chart.create()
