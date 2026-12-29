"""Milan has the highest population density in northern Italy

A map cropped to northern Italy colors each province on a smooth scale by its population
density. Labels name the main cities.

Original: https://datawrapper.dwcdn.net/UjpKe/
Shows: place labels, custom colors, color key, tooltips
"""

import pandas as pd

import datawrapper as dw

df = pd.read_csv(
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/choropleth/italian-density.csv",
    sep="\t",
)

# Name, longitude, latitude and where the name sits next to its dot.
# The map is cut to the north, so the southern places fall outside it.
places = [
    ("Venice", 12.3105232, 45.4046171, "tr"),
    ("Italy", 12.6741027, 42.6379998, "mc"),
    ("San\nMarino", 12.458496, 43.9453723, "mc"),
    ("Rome", 12.4859619, 41.8951218, "bl"),
    ("City of\nSan\nMarino", 12.4461364, 43.9364727, "bl"),
    ("Milan", 9.19006347, 45.4668728, "tl"),
    ("Palermo", 13.3525085, 38.1107887, "bl"),
    ("Florence", 11.2554931, 43.7701021, "tl"),
    ("Catania", 15.086975, 37.5020999, "br"),
    ("Turin", 7.68218994, 45.0677014, "tl"),
    ("Genoa", 8.93325805, 44.4072973, "bl"),
    ("Sassari", 8.56109619, 40.7233234, "tl"),
    ("Trento", 11.1264038, 46.0665612, "br"),
    ("Verona", 10.9918212, 45.4389355, "tr"),
    ("Parma", 10.3285217, 44.8013268, "bl"),
    ("Bergamo", 9.66934204, 45.6946698, "tl"),
]

# Every other place is drawn as an ordinary point
kinds = {"Italy": "country", "San\nMarino": "country", "Rome": "capital"}
hidden = {"San\nMarino", "Florence"}

chart = dw.ChoroplethMap(
    title="Milan has the highest population density in northern Italy",
    source_name="Eurostat",
    source_url="https://ec.europa.eu/eurostat/databrowser/view/demo_r_d3dens/default/table?lang=en&category=reg.reg_dem.reg_dempoar",
    data=df,
    basemap="italy-nuts3-2024",
    basemap_key="NUTS_ID",
    key_column="where",
    value_column="number",
    # Cut the map to the regions that have data
    map_view="crop",
    crop_padding=0,
    map_align="left",
    max_map_height=1199,
    color_scale=dw.MapColorScale(
        colors=[
            "#fbe6c5",
            "#f5ba98",
            "#ee8a82",
            "#dc7176",
            "#c8586c",
            "#9c3f5d",
            "#70284a",
        ],
        # Without this the words under the key are not shown
        mode="continuous",
        # Fixed ends, so a few very dense places do not wash out the rest
        range_min=30,
        range_max=1000,
        # Halfway. Without it the top label is drawn in the wrong place
        range_center=515,
    ),
    color_legend=dw.MapColorLegend(
        title="Population density (people/km²)",
        labels="custom",
        label_min="30 ",
        label_center="",  # No word in the middle
        label_max=">1,000",
        size=214,
        position="above",
        interactive=True,
    ),
    place_labels=[
        dw.MapPlaceLabel(
            text=name,
            longitude=lon,
            latitude=lat,
            align=align,
            kind=kinds.get(name, "point"),
            visible=name not in hidden,
            inverted=True,
        )
        for name, lon, lat, align in places
    ],
    tooltip_title="{{ name }}",
    tooltip_body='<big><big><big>{{ FORMAT(number, "0") }}',
)

chart.create()
