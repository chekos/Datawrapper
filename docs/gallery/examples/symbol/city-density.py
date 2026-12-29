"""Population & population density of US cities

Spikes show the population of US cities: the taller the spike, the more people. Their color shows how many people live on each square mile.

Original: https://datawrapper.dwcdn.net/rCMHk/
Shows: symbols, color key, tooltips, notes
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/symbol/city-density.csv",
    sep=";",
    # Keep the numbers as they are written in the file
    dtype={"Lat": "str", "2016 land area sq mi": "str", "2016 land area km2": "str"},
)

tooltip_body = """
<table>
  <tr>
    <td><big><big><big>{{ FORMAT(_2019_estimate, "0.[0]a") }}</big></big></big></td>
    <td><big><big><big>{{ FORMAT(_2016_population_density_per_sqm, "0,0.[00]") }}</big></big></big></td>
  </tr>
  <tr>
    <td><small>population 2019&nbsp;&nbsp;</small></td>
    <td><small>people per square mile 2016</small></td>
  </tr></b>
</table>"""

chart = dw.SymbolMap(
    title="population & population density of US cities",
    hide_title=True,
    notes="The height of the spikes shows the population estimate 2019 for the biggest US cities.",
    source_name="United States Census Bureau",
    data=df,
    basemap="us-states",
    latitude_column="Lat",
    longitude_column="Lon",
    size_column="2019 estimate",
    color_column="2016 population density per sqm",
    symbol_shape="spike",
    symbol_opacity=0.9,
    blend_multiply=True,
    max_size=88,
    size_legend=dw.MapSizeLegend(enabled=False),
    symbol_stroke=dw.MapSymbolStroke(enabled=False),
    color_scale=dw.MapColorScale(
        colors=["#bfe6b5", "#6abebc", "#2b7cab", "#043a56"],
        # Spread the colors by fifths of the cities, as a few are far denser
        interpolation="quantiles-5",
    ),
    color_legend=dw.MapColorLegend(
        title="Population <br>per sq mi",
        show_title=True,
        format="0.[0]a",
        position="inside-left-top",
        orientation="vertical",
        interactive=True,
    ),
    zoomable=True,
    zoom_button_position="bl",
    map_padding=3.5,
    map_align="right",
    max_map_height=1143,
    tooltip_enabled=True,
    tooltip_sticky=True,
    tooltip_title="<big>{{ city }}</big>, {{ state }}",
    tooltip_body=tooltip_body,
)

chart.create()
