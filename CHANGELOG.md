# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [3.0.1] - 2026-12-31

### Added

- `PointMarker` has `icon_background` and `icon_stroke`, and `MarkerIcon` has `text`, `default_colors`, `use_default_colors` and `keep_true_stroke_size`, so the improved icons of Datawrapper's locator maps keep their circles, outlines and colors. A `MarkerGroup` can sit inside another group with `group_id`. Three new sample maps are tested and one is added to the gallery (#1057).
- `MultipleColumnPanel` now has `override_format` and `append`, so each panel of a multiple line or multiple column chart can show its own unit, such as "mm" or "°C". Five new sample charts, including Datawrapper's new multiple-series small multiple line charts, are tested and shown in the gallery (#1055).

### Fixed

- `MultipleLineChart` now keeps `independent_y_scales_extend_to_zero=False` when a saved chart sets it. Before, an explicit false was read back as unset.
- Corrected the default timeout in the `Datawrapper.post` docstring from 15 to 30 seconds.

## [3.0.0] - 2026-12-30

### Added

- `GroupedColumnChart` now accepts the grid values the other column charts accept: `True`, `False`, `"on"` and `"off"` for `x_grid` and `y_grid` (#1045). The AI guide also lists the setting names that differ between bar and column charts and the two shapes of `lines`.
- The JSON Schema of each chart class now says exactly what the class accepts (#1040). A setting
  with a fixed list of choices no longer also allows any text, and unknown settings are marked as
  refused. This helps AI tools and anything else that reads `model_json_schema()`.
- The API reference describes every setting, gives each chart class its own page and says what
  each choice of an enum does, with a sample for every number and date format (#1029). The
  descriptions of `LineInterpolation`'s steps were wrong and are now correct.
- Three new guides in the documentation: preparing and formatting data, notes and highlights on
  charts, and what to do when something goes wrong (#1027).
- `chart.check()` looks over a chart for likely mistakes, without a token or the network (#1040).
  It lists names that are not in the data, text that is not a color, numbers written as text,
  formats from other tools, notes far outside the data and base maps that do not exist.
- Every chart class now says what the chart shows, when to use another one and how to lay out the
  data, which helps people and AI tools choose. A guide for AI tools comes with the package as
  `datawrapper/AI_GUIDE.md`, and the documentation has an `llms.txt` index with plain text copies
  of the guides and gallery examples (#1024).
- `dw.Folder` fetches, lists, creates, renames, moves, copies and deletes folders, and lists the
  charts and folders inside one. `delete()` refuses a folder that is not empty unless you pass
  `include_contents=True` (#1002).
- `dw.find_charts()` searches charts by text, folder, team, workspace, author, published
  state or in the trash, fetches further pages by itself and returns `ChartInfo` results,
  each of which opens with `get_chart()` (#1001).
- `chart.info` shows where a chart lives (folder, team, workspace), who made it and when, and
  whether it is published (#1000). It is a `ChartInfo`.
- `chart.move()` puts a chart in another folder, team or workspace, and `create()` takes
  `team_id` and `workspace` (#1000).
- `publish()` takes `wait_for_images` and `call_webhooks`, and `get_publish_status()` shows how
  far publishing has got (#1000).
- `live_data_url` on every chart class except the locator map has a chart read its data from a
  web address and keep it up to date, and `refresh_data()` asks Datawrapper to read it now
  (#999). `update()` does not upload `data` for a live chart, so it cannot overwrite newer data.
  A chart already set up this way through `transformations` is treated the same.
- `unpublish()` takes a chart offline, `dw.restore_chart()` brings a deleted chart back from the
  trash, and `delete(permanent=True)` skips the trash (#999).

- `computed_columns` on every chart class adds columns that Datawrapper works out with a formula,
  such as `dw.ComputedColumn(name="Total", formula="bike_sales + e_bike_sales")` (#936). Two names
  that Datawrapper cannot tell apart raise an error when you save, because it would draw only one.

- More settings for bars, columns, lines and donuts, found while building the chart gallery
  (#936). Each is saved only when you set it, or when the chart already has it.
  - `highlighted_series` on split, grouped, bullet and stacked bars and on multiple donuts
    keeps the rows or slices you name at full strength and fades the others.
  - `sort_by` on split, grouped and bullet bars names the column to sort by. Datawrapper needs
    it: `sort_bars=True` alone does not sort these charts.
  - `connect_bars` and `label_colors` on stacked columns draw pale bands between the columns
    and color the layer names.
  - `value_column` on `ColumnChart` chooses the column to draw, and `x_column` on
    `MultipleLineChart` the column for the x axis.
  - `axis_label_format` on bullet bars formats the axis on its own.
  - `value_label_alignment` on stacked bars. No visible effect is known.
- Fields for the last settings found in the sample charts that had none. No visible effect is
  known for any of them; they let you read and copy a chart exactly.
  - `TableColumn` takes `border_right`, `prepend`, `append` and `compact_mode`, and `TableRow`
    takes `stick_to`.
  - `MiniLine` and `MiniColumn` take `min_dot`, `max_dot`, `baseline` and `baseline_at`.
  - `TableHeatmap` takes `palette`, and `TableLegend` takes `interactive` and `old_show_title`.
  - `ColumnChart` takes `sort_by`.

- Maps: `show_labels=False` keeps the labels of a choropleth or symbol map but draws none, and
  `MapPlaceLabel` takes `custom`, whether you added the label yourself, which has no visible
  effect (#936).

- `WaterfallChart` takes `value_labels_format` and `difference_labels_format`, the number formats
  of its labels, and `MultipleLineChart` takes `sort_column`, the column whose values sort the
  panels when the data has one row per point (#1014).
- More values Datawrapper allows (#1014): `label_alignment="direct"` on `ArrowChart`,
  `sort_by="change"` on `RangePlot`, `value_label_alignment="diverging"` on bar, split bar and
  grouped bar charts, a size legend title on the right of a symbol map, and a `LocatorMap` style
  from your own theme.

- Python 3.14 is now tested and listed as supported.

- Maps: draw shapes of your own (#885). `ChoroplethMap` and `SymbolMap` take `custom_basemap`,
  GeoJSON or TopoJSON polygons as a dictionary, a file path or a `CustomBasemap`. The library
  converts it, turns the rings the way Datawrapper needs, uploads it when the map is saved and
  sets `basemap`, `basemap_projection` and `basemap_regions`. `check_regions()` compares your rows
  with your shapes without using the network. `basemap_key` is now a setting of `SymbolMap` too.
  Thanks to Claus Hesseling (chesselingfm), whose pull request #500 started this work.

- Maps: a locator map's inset can outline a region. `LocatorInset(outline=...)` takes GeoJSON or
  TopoJSON polygons, uploads them when the map is saved and works out `bounds` (#885).

- Maps: a new `ChoroplethMap` class for Datawrapper choropleth maps (`d3-maps-choropleth`),
  building on ideas from Claus Hesseling in pull request #500. It
  sets the base map and its kind of key, the key, value, label and pattern columns, tooltips,
  cropping, zoom, size, alignment, borders and text annotations. The key column of a new map is
  sent as text, so leading zeros survive. `color_scale` takes a `MapColorScale` for smooth, stepped and
  category colors, with your own boundaries given as a plain list; `ColorStop` places a color on
  the scale, and `exclude_from_key` leaves categories out of the key. `color_legend` takes a `MapColorLegend` for the key: position, size, direction,
  title, labels, number format and hidden steps. A stepped scale needs one custom label per step.
  A map that still uses an old saved form (`legend`, `map-key-position`, `gradient`, or a
  tooltip saved with `fields`) has it turned into the current one when loaded, as Datawrapper
  does, so that later changes take effect. `place_labels` takes a `MapPlaceLabel` for each place name, and `label_column`
  or place labels turn that kind of label on. `inset_map` takes a `MapInset` for the small map in
  a corner; a flat one on a map that is neither cropped nor zoomable raises an error. `patterns`
  takes a `MapPatterns` for stripes over regions, with a `MapPattern` (direction, line width, gap
  and label) or `None` for each value of the pattern column, and `pattern_legend` a
  `MapPatternLegend`. Patterns with no pattern column, or a value with no entry, raise an error.
  `check_regions()` returns a `RegionReport` of the rows that are not on the base map, the
  regions with no data and repeated keys. It is the only part that asks Datawrapper about the
  base map, and only when you call it (#744). Every setting used by the sample maps has a
  field, including `offset_x`, `offset_y` and `interactive` on both legends,
  `category_palette` on the color scale, `combined_legend_orientation`, `avoid_label_overlap`,
  `label_format`, `min_label_zoom`, settings of uploaded base maps and older or editor-only
  settings for which no effect is known. A loaded map keeps each as it was saved until it is
  changed.

- Maps: a new `LocatorMap` class for Datawrapper locator maps (`locator-map`) (#746).
  `get_chart()` returns it. It sets the view (`MapView`), the look, the projection, the
  map layers (`MapLayers`), the scale bar, the north arrow and the editor's settings,
  and keeps a loaded map's markers as they are. The marker file is uploaded only when
  a marker changed. Points are `PointMarker` objects, with a few built-in icons or a path of your
  own, label and line styles and tooltips; `PointMarker.from_dataframe()` makes them from
  a table, and `MarkerGroup` groups them. Areas and lines are `AreaMarker` and
  `LineMarker` objects, made from coordinates or GeoJSON, and arrows are `ArrowMarker` objects.
  The map key is a `LocatorKey`, `CustomIcon` lists icons of your own, `LocatorInset`
  draws the inset map and `RegionHighlight` holds the older region highlight.

- Maps: a new `SymbolMap` class for Datawrapper symbol maps (`d3-maps-symbols`), which puts
  symbols on a base map from latitudes and longitudes (#745). `get_chart()` returns it for symbol
  maps, which used to load as a plain `BaseChart`. It sets the base map, the latitude, longitude,
  size, color and address columns, tooltips, cropping, zoom, size, alignment, borders and text
  annotations. It also sets the symbols' shape, color, opacity and size, and their outline
  (`MapSymbolStroke`). Symbols can be colored by data with `MapColorScale` and `MapColorLegend`,
  and `MapColorScale` has a new `exclude_from_key` setting. `MapSizeLegend` sets up the size
  legend. `MapArrowStyle` sets how arrows lean. `MapClustering` and `MapClusterTooltip` set up
  clustering. It also takes place labels, an inset map and a reader search box (`MapSearch`).
  `check_points()` lists the rows of the data that will not be drawn. Settings with no known
  effect that maps save also have fields.

  A symbol map saved with Datawrapper's older settings (radii, cluster settings,
  color key) has them converted when it is loaded, as Datawrapper does when it
  draws it.
- Tables: a new `TableChart` class for Datawrapper tables (`tables`). It sets paging, search,
  sorting, row numbers, stripes, the compact and phone card layouts, Markdown, merged empty cells,
  a pinned first column and the header row, with `TableHeader` and `TableTextStyle` for the
  header's text and borders. `get_chart()` now returns it for tables. `columns` takes a
  `TableColumn` for each column to set: text style, alignment, format, width, left border,
  visibility, sorting, flags and category colors. `rows` does the same with a `TableRow` for
  each row to set: text style, top and bottom borders, number format, pinning, and moving to the
  top or bottom. When something saved was removed, `update()` sends `null` for it, so that it
  goes away. A column's `bar` takes a
  `TableBar` to draw its numbers as bars: color, negative color, slim style, range, background
  and color by category. A column's `mini_chart` takes a `MiniLine` or `MiniColumn` to draw
  neighboring columns as one small chart. Datawrapper uses the first column's settings, so
  `create()` and `update()` warn when a neighbor's differ. A column's `heatmap=True`
  colors its numbers, with a `TableHeatmap` for the color scale (colors, smooth or stepped, range,
  center, class boundaries, hidden and hover values) and a `TableLegend` for the color
  legend (#747).

- Column charts, multiple column charts and bar charts: overlays take `invisible`. When true the overlay
  is hidden. It is left out unless you set it. A live check on a column chart showed that it changes
  the picture (#819).

- Multiple line charts: `independent_y_scales_extend_to_zero` extends every panel y axis to include zero
  when `independent_y_scales` is on. It is left out unless you set it. A live check showed it changes the
  picture (#819).

- Line charts: custom area fills keep their `id` when a chart is loaded and saved again, and an
  `id` you set on `AreaFill` is written. It is left out unless set (#819).

- Bar, stacked bar, grouped bar and bullet bar charts: range annotations now take `group`, the group of
  rows the range is drawn in, as a new `RowRangeAnnotation`. Split bar charts use `SplitBarRangeAnnotation`,
  which adds `column`. Live checks showed that `group` (on a bar chart) and `column` (on a split bar chart)
  each move the range (#819).

- Bar charts and stacked bar charts: text annotations now take `group`, `row_index` and `row_offset`
  (the shared `RowTextAnnotation`), as the grouped, bullet and split bar charts already did. `group`
  is also on `RowTextAnnotation` itself, so those charts take it too. Live checks on a bar chart showed
  that each of the three moves the note (#819).

- Range annotations: `pattern` fills the range with stripes, as a new `RangePattern` (`type` of
  `"solid"`, `"diagonal-up"` or `"diagonal-down"`, and `width` and `gap` from 1 to 20) or a plain
  dictionary. It is on the shared `RangeAnnotation`, so every chart that takes range annotations can
  write it. It is left out unless you set it. Live checks on line, column and bar charts showed the
  stripes (#835).

- Dual axis charts: `tooltip_number_format` and `tooltip_number_format_y2` set the number format of
  the left and right axis values in tooltips. Multiple column charts: `tooltip_x_format` sets the format
  of the x values in tooltips. Each is left out unless you set it. Not live-checked, because a tooltip
  does not show in a still picture; they follow the schema's description (#819).

- Election donut charts: `show_color_key`, `stack_color_key` and `color_key_values` set the color legend
  (shown only when a slice has a custom color), stack its items vertically, and add the values to it.
  They match the pie and donut classes. A live check showed each one changes the picture (#819).

- Grouped bar charts: `axis_label_format` sets the number format of the horizontal grid labels
  (for example `"0,0.0"`, `"$0,0"` or `"0.0a"`). It is left out unless you set it. Live checks
  showed each of those formats changes the labels (#819).

- Scatter plots: `custom_line` sets the two end points of a custom trend line, as a new
  `ScatterCustomLine` (or a plain dictionary), and `RegressionMethod.CUSTOM` selects it.
  A live check showed that different end points draw different lines (#819).

- Scatter plots: `hover_highlight` (default `True`), which makes the legend highlight the
  matching points when a reader hovers over it. All five scatter samples store it (#831).

- Multiple column charts: `stack_color_legend` stacks the color key items vertically instead of side by side,
  matching the other chart types that already have it (#830).

- Arrow charts: `value_label_format_percentage`, `show_color_key` and `stack_color_legend`.
  Stacked column charts: `sort_by` (`"first"` or `"last"`). Live checks showed each one changes
  the picture (#819).

- Dual axis charts: six more settings from Datawrapper's schema, `stack`, `stack_to_100`,
  `totals_labels`, `rotate_labels`, `area_separator_lines` and `area_opacity`. Live checks
  against control charts showed each one changes the picture (#819).

- Dual axis charts: `area_separator_color` sets the color of the lines between stacked areas, as a
  hex color or a palette number (default `0`). All nine sample charts store it (#819).

- Range plots: the new `value_label_format_percentage` setting sets the number format of the
  percentage labels (default `"0.[0]%"`). A live check showed `"0.000%"` changes the labels (#819).

- Column charts: `x_grid_alignment` (`"baseline"` or `"bottom"`) sets where the x axis labels sit when
  the data has negative values, and `absolute_scale` keeps one shared scale across tabs. Stacked,
  multiple and grouped column charts take `x_grid_alignment` too, and multiple column charts take
  `y_grid_label_all_columns`. Each was shown to change the picture in a live check (#819).

- Dual axis charts: the new `sort_areas` setting (`"keep"`, `"asc"` or `"desc"`) sets the
  order of stacked areas from the bottom. It was found with `make schema-drift` and is read and
  written the same way as on area charts (#819).

- Newer settings Datawrapper now lists for existing types, found when the saved defaults were refreshed from the workspace endpoint (#810). Pie, donut, multiple pie, multiple donut and election donut charts take `group_color`, the color of the slice that holds the grouped rest. Election donut charts also take `donut_shape`, `color_by_column` and the majority line (`majority_line_enabled`, `majority_line_label`, `majority_line_show_label`, `majority_line_show_value`). Each is saved only when set, so existing charts save exactly as before. All of them were drawn live. `group_color` shows only when the slice colors come from a color map (`color_category` with `color_by_column` on). `donut_shape` takes `"extended-arc"` (the default) or `"semicircle"` (a flat bottom edge); about 30 other names drew the default. Datawrapper's `datasetType` default for multiple lines changed from `wide` to `auto`: with long-format data, `auto` splits the series into panels and `wide` draws one garbled line, so leaving `dataset_type` unset is right.

- Dual axis charts: the new `DualAxisChart` class for Datawrapper's `dual-axis` type (data
  columns drawn against a left and a right axis), so `get_chart()` now returns it for those
  charts instead of a plain base chart. It reads and writes nine of Datawrapper's own
  published example charts exactly. It sets which series sit on each axis (`y_columns`,
  `y2_columns`), how one axis is drawn (`other_mark_type`, `other_mark_axis`), per-series
  settings (`lines`), colors, axis titles, ranges, ticks and grids for both axes, value
  labels, plot height and tooltips. Text notes (`DualAxisTextAnnotation`) can name the axis
  they sit on and take its color. The chart has a fixed
  height (`sizes_own_height` is `False`), because Datawrapper's definition of the type has
  `supportsFitHeight`. The default values are checked against that definition, which comes from
  `GET /v3/workspaces/{slug}/visualizations/dual-axis` (the older `GET /v3/visualizations`
  does not list the type). Where they differ, a live check showed the library matches what
  Datawrapper draws: a chart with nothing saved and one with the library defaults draw the
  same. See
  [DualAxisChart](user-guide/charts/dual-axis-charts.md).
- Waterfall charts: the new `WaterfallChart` class for Datawrapper's `waterfall` type (the
  steps up and down from a starting value), so `get_chart()` now returns it for those
  charts instead of a plain base chart. It reads and writes the six published example
  charts exactly. It models the table layout (`data_format`, `subtotals`, sorting), the
  total, up and down colors, labels, tooltips, the start and end columns, the color key,
  grids, axis ranges and ticks, and text and range annotations. Every setting that is
  specific to this type is saved only when you set it. The default settings match Datawrapper's own definition of
  the type, and a live check drew a chart with nothing saved and one with the library
  defaults the same. The type has a fixed height (`sizes_own_height` is `False`), because its
  definition has `supportsFitHeight`. Both come from
  `GET /v3/workspaces/{slug}/visualizations/waterfall`, which serves the type even though the older
  `GET /v3/visualizations` does not list it. See
  [WaterfallChart](user-guide/charts/waterfall-charts.md).
- Pie charts: the new `PieChart` class for Datawrapper's `d3-pies` type (one pie cut into a
  slice for each row). It reads and saves the slice order and colors, the labels inside
  and outside the pie, the color key, the percentage view and the grouping of small
  slices. Charts of this type used to come back from `get_chart` as the plain base chart.
  It was built from five of Datawrapper's own published pie charts. See
  [PieChart](user-guide/charts/pie-charts.md).
- Multiple pie charts: the new `MultiplePieChart` class for Datawrapper's `d3-multiple-pies`
  type (one small pie for each number column of the data, side by side), so `get_chart()`
  now returns it for those charts instead of a plain base chart. It reads and saves the
  slice order, percent labels, how many slices to keep before joining the rest into one
  group, inside and outside labels, pie size, the color key (shown, where it sits, stacked),
  the colors of the slices, the narrowest column of the grid, and the label above each pie.
  It is built from four of Datawrapper's own published example charts and has its own
  page in the user guide.
- `MultipleDonutChart`, a chart class for Datawrapper's multiple donuts chart
  (`d3-multiple-donuts`), with a docs page. It draws one donut for each number column,
  with the hole size, slice order, percent labels, grouping of small slices, a label in
  each hole, a value label above each donut, and the color key. `get_chart` now returns a
  `MultipleDonutChart` for these charts instead of a generic chart. It is built from seven
  of Datawrapper's own example charts, which are the new samples in
  `tests/samples/multiple_donut/`.
- `RowTextAnnotation`, a text annotation for charts drawn as a stack of rows (bullet bar and
  grouped bar charts use it as it is). It is placed by `row_index` and `row_offset`
  instead of a `y` position. `ArrowTextAnnotation` and `SplitBarTextAnnotation` build on it.
- `StoredConnectorArrowTextAnnotation`, the arrow text annotation that also keeps a
  switched-off connector line as Datawrapper stored it. Dot plots and range plots use it.
- The shared `TextAnnotation` and `RangeAnnotation` now carry the settings that real
  charts store on every annotation, so a chart class no longer needs its own subclass
  just to keep them: `id` (written into the saved entry when it is set; an id read from
  the key of a dictionary is still not written), `y_axis` (saved as `yAxis` inside
  `position`), `is_valid` (`isValid`), and, for range annotations, `show_desktop` and
  `show_mobile`. A connector line can also hold `use_axis_color` (`useAxisColor`). All of
  them are written only when they are set, so charts that never set them save exactly
  what they did before.
- A subclass of `TextAnnotation` or `RangeAnnotation` can list extra keys in the class
  setting `position_keys` and they are read out of `position`, and its
  `keep_disabled_connector_line` setting now works without calling the base class
  directly.
- `DotPlot`, a chart class for Datawrapper's dot plot (`d3-dot-plot`), with a docs page.
  It has one dot for each value on a row, an optional shaded range between the dots
  (`highlight_range`), flags, colors, sorting, a color key, and text and range
  annotations (`StoredConnectorArrowTextAnnotation` and `ArrowRangeAnnotation`). `get_chart` now returns
  a `DotPlot` for these charts instead of a generic chart. It is built from four of
  Datawrapper's own example charts, which are the new samples in `tests/samples/dot/`.
- Stacked column charts: the new `StackedColumnChart` class for Datawrapper's
  `stacked-column-chart` type, so `get_chart()` now returns it for those charts instead of a
  plain base chart. It reads and writes the four published Datawrapper example charts
  exactly. It adds the settings that make a stacked column chart different from a column
  chart: `totals_labels` (a total above each column), `normalize` (stretch each column to
  100 percent), `show_category_labels`, `category_labels_position` and `label_space` (the
  layer names written on the chart), and `reverse_color_legend`. Its annotations are the
  shared `TextAnnotation` and `RangeAnnotation`, which keep the id Datawrapper saves inside
  each entry. It has its own page in the user guide.
- Split bar charts: the new `SplitBarChart` class for Datawrapper's `d3-bars-split`
  type, so `get_chart()` now returns it for those charts instead of a plain base chart.
  It reads and writes eight published Datawrapper example charts exactly. It adds
  `mirror_bars` (flip the first panel to face the second, as in a population pyramid),
  `independent_scales`, `space_between_cols` and `compact_group_labels`, and text notes
  (`SplitBarTextAnnotation`) that are placed by `column`, `row_index` and `row_offset`,
  like Datawrapper does. Colors in the color key may now also be a palette index. A live
  render showed the three panel settings that matter change the picture, and that a chart
  with the library's defaults looks like one with nothing saved.
- Grouped column charts: the new `GroupedColumnChart` class for Datawrapper's
  `grouped-column-chart`, which draws a cluster of columns for each row of the data. It
  has the settings of a column chart that this type uses, plus `series_padding` (the space
  between clusters), `color_key` and `sort_by`, and its own range annotation
  range annotations with the stripe `pattern` Datawrapper saves.
  Its text annotations are the shared `TextAnnotation`, which keeps the `yAxis` and `id`. It is built from five real
  Datawrapper example charts, and `get_chart` returns it for `grouped-column-chart`.
- `MultipleLineChart` for Datawrapper's multiple lines chart (small multiples: one small
  line chart for each column). It reads and saves the panel grid, panel titles and sorting,
  line colors and interpolation, symbols (`MultipleLineSymbols`), the fill under the lines
  (`MultipleLineAreaFill`), fills between two lines, settings for single lines, text and
  range annotations that belong to one panel (`MultipleColumnTextAnnotation` and
  `MultipleColumnRangeAnnotation`), and the tooltip settings. Charts of this type used to
  come back from `get_chart` as the plain base chart. It is built from eight of Datawrapper's own
  published example charts.
- Election donut charts: the new `ElectionDonutChart` class for Datawrapper's
  `election-donut-chart` type (a half donut that shows seats won by each party). It reads
  and saves the slice order, the grouping of small slices, the number format and the party
  colors. It was built from only two published examples, because Datawrapper publishes
  only two election donuts on its own help pages. See
  [ElectionDonutChart](user-guide/charts/election-donut-charts.md).
- Bullet bar charts: the new `BulletBarChart` class for Datawrapper's `d3-bars-bullet`
  type (a thin bar drawn inside a wider bar, to compare two numbers in the same unit).
  It adds `base_color2` for the inner bar and `RowTextAnnotation` notes, placed by
  `row_index` and `row_offset`. It was built from four real published examples. See
  [BulletBarChart](user-guide/charts/bullet-bar-charts.md).
- Donut charts: the new `DonutChart` class for Datawrapper's `d3-donuts` type (one ring cut
  into a slice for each row). It reads and saves the hole size, the donut size, the slice
  order, how many slices are drawn before the rest are joined into one, the labels inside
  and outside the slices, the percent labels, the label in the hole, the color key and the
  slice colors. It was built from four real published examples, and `get_chart` returns it
  for `d3-donuts`. See [DonutChart](user-guide/charts/donut-charts.md).
- `StoredConnectorLine` and `StoredConnectorTextAnnotation` can now be imported from
  `datawrapper` and `datawrapper.charts`, and are in the API reference. Area charts and
  scatter plots return them when they read a switched-off connector line. The old import
  from `datawrapper.charts.models.text_annotations` still works.
- Every chart page in the user guide now starts with a short, simple example: about 15
  lines, a few rows of data written in the code, and nothing to download. The long
  example stays below it under "A detailed example". New chart types must have the same
  short example; `tests/unit/test_chart_class_contract.py` checks that it is the first
  section, that it is short, and that the docs example checker runs it.
- `tooltip_legacy` on scatter plots. Four of the four real scatter sample charts carry
  Datawrapper's old-style tooltip (`tooltip.legacy`: a title, a body and one entry per
  data column). Reading and saving such a chart used to drop it. It is now kept as a
  plain dictionary and written back exactly as read. A new chart does not get one, and it
  is hover-only, so it does not change the picture.
- Area charts and scatter plots now keep a switched-off connector line on text
  annotations exactly as Datawrapper saves it (`StoredConnectorLine` is in
  `datawrapper.charts.models.text_annotations`). Real charts store a full connector line
  block with `enabled` set to false on each annotation; before, reading and saving such a
  chart left the block out. The annotation's `connector_line` is now a `StoredConnectorLine` with
  `enabled=False` (it was `None`) for those charts, so code that tests
  `connector_line is None` should also check `enabled`. It has no visible effect on the chart.
  Other chart types are unchanged.
- Line charts now read the label margin that Datawrapper's editor saves as `labelMargin`
  (an object with `custom` and `size`). When `custom` is on, its `size` becomes
  `LineChart.label_margin`, so a margin set in the editor is no longer reset to
  automatic when you save the chart through the library. A live render showed this key
  and the older `label-margin` move the labels the same way.
- Range plots: the new `RangePlot` class for Datawrapper's `d3-range-plot` type, so
  `get_chart()` now returns it for those charts instead of a plain base chart. It reads
  and writes the ten published Datawrapper example charts exactly. It adds the settings
  that make a range plot: the start and end dot colors (`base_color`, `base_color2`),
  how the line is colored (`range_color`), the line color (`fixed_range_color`), the
  end marks (`show_range_ends`, `range_end_shape`) and the color key. Notes and
  highlighted ranges (`StoredConnectorArrowTextAnnotation`, `ArrowRangeAnnotation`) are
  placed by group and row.
- Grouped bar charts: the new `GroupedBarChart` class for Datawrapper's `d3-bars-grouped`
  type, so `get_chart()` now returns it for those charts instead of a plain base chart.
  It reads and writes the five published Datawrapper example charts exactly. It adds
  `value_label_visibility` (show the value labels always, or only on hover), and text
  notes (`RowTextAnnotation`) that are placed by `row_index` and `row_offset`,
  like Datawrapper does. A chart that does not set a setting saves what Datawrapper
  saves, and a live render showed it looks the same as a chart with nothing saved.
- Text and range annotations on arrow charts: `ArrowChart.text_annotations` and
  `range_annotations`, with `ArrowTextAnnotation` and `ArrowRangeAnnotation`. An arrow
  chart has no y axis, so text is placed by `group`, `row_index` and `row_offset`
  (`y` is only for arrow charts drawn against a y axis), and a range by `group` or
  `show_in_all_plots`. They read and write the real arrow sample charts exactly, and
  a live render showed that text and range annotations change the picture.
- `label_format`, `symbol` and `stack_color_legend` on scatter plots.
  `label_format` formats the point labels when the label column holds numbers or
  dates (default `"auto"`). `symbol` says which shape each category gets when the
  shape comes from a column. `stack_color_legend` puts the color key and the size
  legend on top of one another. Each changed the picture in a live test, and each
  defaults to what Datawrapper itself saves.
- `size_legend_type` on scatter plots. It picks whether the circles in the size
  legend are drawn side by side (`"stacked"`, the default) or inside one another
  (`"nested"`). A chart that does not set it saves what Datawrapper itself saves.
- Sorting, comparing and overlays on column charts: `sort_values`, `compare` (with
  `compare_difference_label`), `disable_tabs` and `overlays`. Multiple column charts
  also get `overlays`. These use the same `BarOverlay` as bar charts. Each was
  checked with a live render to change the picture. A chart that does not set them
  looks the same as before.
- Panel settings on multiple column charts: `independent_y_scales` (and
  `independent_y_scales_rounded`), `color_panel_titles`, `panel_sort_indexes`,
  `highlights`, `grid_row_height_mode` and `grid_row_height_ratio`. Each was checked
  with a live render to change the picture. A chart that does not set them looks the
  same as before.
- Settings that Datawrapper has for column, area and multiple column charts and that
  the library could not set before: `stack_color_legend`, `reverse_order` and
  `rotate_labels` on column charts, `stack_color_legend` and `reverse_color_legend`
  on area charts, and `reverse_order`, `rotate_labels` and
  `value_labels_prevent_overlap` on multiple column charts. Each was checked with a
  live render to change the picture. A chart that does not set them looks the same
  as before.
- Bar charts have `date_label_format`, and arrow charts now have `date_label_format`,
  `axis_label_format`, `custom_grid_lines`, `tick_position`, `label_alignment`,
  `show_value_labels` and `show_group_labels`. A chart that does not set them looks
  the same as before. An arrow chart saved by Datawrapper with no axis format
  (`null`) now loads.
- Stacked bar charts now have the axis and label settings bar charts already had:
  `custom_range`, `tick_position`, `axis_label_format`, `force_grid` and
  `custom_grid_lines` for the axis, `label_alignment`, `swap_labels`,
  `show_group_labels` and `rules` for the labels and bars, and `stack_color_legend`
  for the color key. Text and range annotations (`text_annotations` and
  `range_annotations`) work the same way as on bar charts. A chart that does not
  set them looks the same as before. A stacked bar chart saved by Datawrapper with
  no axis format (`null`) now loads.
- Stacked bar charts can now show a total for each stack (`totals_labels`, with
  `totals_labels_position` to put it before or after the stack), hide the value
  labels (`show_value_labels`), show them only on hover (`value_label_visibility`),
  and show absolute values alongside percentages (`stack_show_absolute`). Charts
  that do not set them save the same values Datawrapper uses by default.
- `category_labels` and `category_order` on stacked bar, arrow and multiple column
  charts, and `exclude_from_color_key` on multiple column charts. They change the
  names, the order and the entries shown in the color key, as they already do on
  bar, column and scatter charts. A chart that does not set them saves exactly
  what it did before.
- API reference entries for `Annotate`, `Describe`, `Transform`, `Visualize`,
  `Sharing`, `Logo`, `PublishBlocks`, `Publish`, `BarOverlay`, `PlotHeightMode`,
  the six `MultipleColumn*Annotation` classes, `get_chart` and `get_country_flag`.
  A test now checks that every exported name has an entry.
- Export options on the chart classes: `export_png`, `export_svg` and `export_pdf`
  take a `theme`, which renders the export with another theme without changing the
  chart, and `height` can be `"auto"` to let Datawrapper size it. `unit` is
  available on all three, and `mode` on PNG and PDF. `sizes_own_height` on the
  chart classes says whether a chart sizes its own height, and `export_variants`
  makes several sizes from one chart in a single call. See the new "Exporting
  charts" guide.
- `ChartDataReader` in `datawrapper.chart_data`, and an optional `data_reader` for
  `Datawrapper`. See the new "Working with chart data" guide.
- Guides for exporting charts, working with chart data and upgrading, a changelog
  page, and an API reference entry for `ChartDataReader`.
- Document what each chart type expects and its key settings: every chart page
  now has "The data" and "Key settings" sections, checked against the live API.
  The quickstart ends with next steps, the README feature list matches what the
  library does, and the "Chart Operations" page under "Advanced usage" is now
  called "Legacy chart methods".
- Guardrails and tooling for people who add or change chart classes (contributor-facing,
  nothing changes for users): one list of chart classes
  (`datawrapper/charts/registry.py`) that `get_chart()` and the tests both read; checks
  every class must pass (`test_chart_class_contract.py`) and limits that may only go down
  (`test_ratchets.py`, including the count of `Any` hints); a test and a saved snapshot
  that compare each class's defaults with Datawrapper's own; scripts to capture sample
  charts, record where each came from, and report how much of each sample a class
  understands; an offline checker for the Python examples in the docs and a tool that
  compares a Datawrapper chart type with the classes we have; a safe toolkit and command
  line scripts for live checks against the real service (they spend API credits and are
  not part of the normal test run); `make type-regression` for the type checker rules;
  random test order and tests that run without a token; the new "Adding a chart type"
  guide and `new-chart-type` skill, and the design guidance moved from `.clinerules`
  into `docs/user-guide/design-notes.md`. Dependency version bumps are not listed.
- Adopt the `palewire/python-open-source-template` development and agentic
  tooling: `AGENTS.md`, an expanded `Makefile`, PEP 735 `dependency-groups`,
  `ty` type checking, `deptry`, `zizmor`, `check-manifest`, and expanded
  pre-commit hooks (secrets/spelling/workflow-lint checks).
- Add CodeQL and OpenSSF Scorecard security-scanning workflows, issue/PR
  templates, and `CODEOWNERS`.

### Changed

- A setting that does not exist raises an error that suggests the closest real one, such as
  "BarChart has no setting 'sort_bar'. Did you mean 'sort_bars'?" (#1022). This covers charts and
  the lines, annotations, overlays and other objects inside them. Before, a chart gave a warning
  and most other objects ignored it. Charts fetched from Datawrapper still open with settings the
  library does not know.
- Every setting now explains what it does, which values it takes and when it applies (#1017). The
  text shows in the documentation and in each class's JSON schema (`model_json_schema()`), which
  AI tools such as the Datawrapper MCP server read. `label_space` on stacked columns was
  described in pixels; it is a percentage of the chart's width.

- New line charts: `Line` and `AreaFill` follow the chart's `interpolation` unless you set their
  own. `LineChart(interpolation="monotone-x", lines=[dw.Line(column="a")])` now draws a curve. To
  keep a line straight on such a chart, give it `interpolation="linear"` (#936).

- `get_chart()` now returns a `ChoroplethMap` for choropleth maps. It used to return a plain
  `BaseChart` with a warning. A setting that `ChoroplethMap` has a field for is now changed
  through that field, not through `raw_metadata` (#744).

- `get_chart()` now returns a `TableChart` for tables. It used to return a plain `BaseChart`
  with a warning. A setting that `TableChart` has a field for is now changed through that
  field, not through `raw_metadata` (#747).

- Saving a table with `update()` can read the chart first: when you give `columns` or `rows`
  to a table you did not load, or when the last save failed, it needs to know what is saved
  to remove what you left out (#747).

- Line charts now save the label margin as Datawrapper's `labelMargin` object (`custom`,
  `autoMobile` and `size`) and no longer write the deprecated `label-margin` number, which
  Datawrapper removes when it loads a chart. `label_margin` keeps its meaning: a number sets
  `custom` to true and `size` to that number, and `0` turns `custom` off. A chart that already
  has a `labelMargin` keeps its other fields (a new one leaves `autoMobile` out, so Datawrapper's default of true applies), and an old chart with only `label-margin` still
  loads its size. A live check showed the object moves the labels (#819).

- `deserialize_model` on the annotation classes now uses the class it is called on, so
  `keep_disabled_connector_line` and `position_keys` of a subclass are honoured. A
  `MultipleColumnRangeAnnotation` read from a list keeps the `id` the entry carries; only
  an entry with no `id` still gets a temporary `temp-<n>` one, which is never saved.
- Setting `id` on a `TextAnnotation` or `RangeAnnotation` you build yourself now writes
  it into the saved entry. Before, the base classes dropped it.
- A dictionary given as `transformations` now warns when it holds keys the library does not
  know ("unrecognized transformations key(s)", once per call). Those keys were already
  dropped, but quietly, so a typo such as `colum-format` went unnoticed. Nothing is
  rejected, and charts read from Datawrapper never warn.
- Better type hints for editors across all chart classes: the `Any` type hints in the
  chart code dropped from 219 to 39. Settings dictionaries are now typed as dictionaries
  of JSON values instead of `Any`, so `serialize_model()` on every chart class
  (including `BaseChart`) is a `dict[str, JsonValue]` (assign it to
  `Mapping[str, object]` or `dict[str, Any]`, not `dict[str, object]`; the public typing
  test now accepts `Mapping[str, object]`). A setting Datawrapper
  sends as the wrong kind of value (a number where text goes) is now ignored when a chart
  is read, so the field keeps its default, instead of stopping the load. The saved JSON is
  unchanged.
- **Breaking (code):** `custom`, `raw_metadata` and a dictionary given as `transformations`
  are now checked as JSON values when a chart is built and when the field is set. A value
  JSON cannot hold (a `datetime`, a `date`, a `set`, a DataFrame, or a dictionary key that
  is not text) raises pydantic's `ValidationError` (a `ValueError`) right away, where
  before it was accepted and failed later. A dictionary given as `transformations` is read
  as a `Transform`: keys it knows are checked, unknown keys are dropped.
- **Breaking (code):** `ScatterPlot.size_legend_values` is now `None` when not set (it was an empty list), and
  is saved as `null`, which is what Datawrapper's own definition says. The picture is the
  same. The real scatter samples do not store the setting at all.
- A live render on throwaway charts confirmed that `use_mixed_colors` on a line
  chart, `y_grid_labels` and `y_grid_label_align` on line and area charts, and
  category labels and order on arrow and multiple column charts do change the
  picture. An area chart also writes a color key label setting (`categoryLabels`)
  that Datawrapper ignores; it is still written because Datawrapper saves it itself.
- **Breaking (charts look different):** a scatter plot with a size column and no
  `size` chosen is now saved with
  `size="dynamic"` (before: `"fixed"`, which hid the sizes). This is what
  Datawrapper itself does, so the picture now matches a chart left to Datawrapper's
  defaults. Set `size="fixed"` to keep the old result.
- **Breaking (charts look different):** chart defaults now match Datawrapper's own. A chart built in code with
  default settings now looks the same as one started in the Datawrapper editor. The
  settings below had a different default in this library, so **a chart you build
  without setting them will look different from before**. To keep the old look,
  pass the old value explicitly, for example `AreaChart(..., stack_areas=False)`.
  Settings not listed here are unchanged.

  | Chart | Setting | Old default | New default |
  | --- | --- | --- | --- |
  | `MultipleColumnChart` | `bar_padding` | `30` | `60` |
  | `MultipleColumnChart` | `grid_column` (panels across on a desktop) | `2` | `4` |
  | `MultipleColumnChart` | `sync_multiple_tooltips` | `False` | `True` |
  | `AreaChart` | `area_opacity` | `0.8` | `0.5` |
  | `AreaChart` | `show_color_key` | `False` | `True` |
  | `AreaChart` | `stack_areas` | `False` | `True` |
  | `AreaChart` | `area_separator_color` | `"#4682b4"` | `0` (use the area's own color) |
  | `LineChart` | `connector_lines` | `False` | `True` |
  | `LineChart` | `value_label_colors` | `False` | `True` |
  | `ArrowChart` | `sort_by` | `"end"` | `"start"` |
  | `ArrowChart` | `thick_arrows` | `True` | `False` |
  | `ArrowChart` | `range_value_labels` | `""` | `"start"` |
  | `ScatterPlot` | `max_size` | `25` | `10` |
  | `ScatterPlot` | `color_outline` | `"#000000"` | `"#fff"` |
  | `ScatterPlot` | `size_legend_title_enabled` | `False` | `True` |
  | `ScatterPlot` | `size_legend_label_position` | `"below"` | `"right"` |

  Two defaults that Datawrapper lists differently from how it draws a new chart
  were left alone because the live check showed the library already matched what
  is drawn: `ColumnChart.bar_padding` (`30`) and `StackedBarChart.show_color_key`
  (`False`).

- `get()`, `create()`, `update()`, `publish()`, `duplicate()` and `fork()` are now
  typed as returning the chart class they are called on, so `ColumnChart.get()`
  keeps its column-chart fields in an editor.
- `get()` now raises the package's own `FailedRequestError` or
  `InvalidRequestError` (both still ordinary `Exception`s) instead of a bare
  `Exception`, and a reply without a chart type is an `InvalidRequestError`
  instead of an `AssertionError`.
- Annotation positions (`x` and `y` on text annotations, `x0`, `x1`, `y0` and `y1`
  on range annotations) accept a number or text such as a date. Dates and other
  values that cannot be sent as JSON are now rejected up front.
- `CustomRange.serialize()` raises `ValueError` for a range with some values but
  not exactly two, instead of silently writing a blank range.
- `export_png()`, `export_pdf()` and `export_svg()` now reject a `logo` other than
  `"auto"`, `"on"` or `"off"` with `ValueError`, instead of sending it to Datawrapper.
- **Breaking:** settings with a fixed list of choices now raise `ValueError`
  for any other text, where before they accepted it silently: `x_grid`, `y_grid`,
  `y_grid_labels`, `y_grid_label_align`, `x_grid_all`, `value_label_alignment`,
  `value_labels_placement`, `show_value_labels` (Column and MultipleColumn),
  `StackedBarChart.value_label_mode` and, on `ScatterPlot`, `x_position`,
  `y_position`, `x_grid_lines`, `y_grid_lines`, `size`, `fixed_shape` and
  `regression_method` (the enum values plus `polynomial-2` and `polynomial-3`,
  which Datawrapper uses). Numbers are range checked too: `opacity` and
  `area_opacity` must be 0 to 1 (also bar overlays and line symbols),
  `bar_padding` at least 0, and `grid_column` and `grid_column_mobile` at least 1.
  A `custom_range`, `custom_range_x`, `custom_range_y`, `x_range` or `y_range`
  with some values must have exactly two, and `ScatterPlot` ranges are now saved
  through the same check. Fields that take custom text or a column name, such as
  `StackedBarChart.sort_by`, `ScatterPlot.shape` and the format fields, are
  unchanged. The shared checks live in `datawrapper.charts.models.validators`.
- Upgrade the `ty` type checker to 1.0 (now pinned as `ty>=1.0`). The built-in
  `json_schema_extra` examples on the chart classes now hold their data as plain
  lists of rows instead of a pandas DataFrame, so they are valid JSON.
- Replace `mypy` with [`ty`](https://github.com/astral-sh/ty) as the static
  type checker.
- **Breaking:** name columns with a blank header `X.1`, `X.2`, ... in order, as
  Datawrapper's own parser does, instead of pandas' `Unnamed: <position>`, so a
  chart's settings that refer to them (`axes`, `column-format`) still match
  after `update()`. Code that picks a blank-header column by its old name, such
  as `df["Unnamed: 0"]`, needs `df["X.1"]`. A column that is really called
  `Unnamed: 3` keeps its name.
- **Breaking:** `BaseChart.get()` and `get_chart()` keep the text of a chart's
  data, because `update()` uploads that data again. Codes with leading zeros
  (`05001`) became numbers, labels with spaces (`2025 `) lost them, so settings
  such as `highlighted-series` no longer matched, cells reading `NA` or `N/A`
  were emptied, and long decimals lost their last digit. Only empty cells are
  missing values now, and a column is numeric only if no cell has a leading or
  trailing space or a leading zero. A numeric column that holds `NA`, `-`,
  padded values or leading zeros therefore comes back as text; convert it with
  `pd.to_numeric(chart.data["column"], errors="coerce")`. A number can come back
  written another way (`20.50` as `20.5`); the chart is drawn the same.
  `Datawrapper.get()` is unchanged.
- **Breaking:** a new chart no longer turns off the theme's logo and the team's
  footer settings. `serialize_model()` always sent `logo`, `get-the-data`,
  `download-image`, `download-pdf`, `download-svg` and `embed` as `False` when
  they were not set, which overrides what the team and theme apply (a chart made
  in the editor gets them, one made from code did not). It now sends only the
  publish settings that were set in code or read from the API, so a chart made
  from code without them gets the team's and theme's defaults, as one made in the
  editor does. To keep one off, set it to `False`, for example `logo=False`.
  Charts fetched with `get()` are unchanged.

### Fixed

- A single grid line at 0 that Datawrapper saved as a number is now read into
  `custom_grid_lines` on bar, arrow, dot and range charts, instead of being dropped and erased
  the next time the chart was saved (#1044).
- The descriptions of `Line.dash`, `LineWidth` and the opacity settings of notes, fills, symbols
  and overlays. One named a value that is refused, one named the wrong default, and several did
  not give the scale (#1040). `tooltip_title` and `tooltip_body` now say to write column names in
  lower case with underscores, such as `{{ minimum_wage }}`.
- `Datawrapper.update_description()` can clear a field, and no longer shows a hidden title again
  (#1037). Empty text, such as `source_name=""`, and a `number_divisor` of `0` are now sent; before,
  they were ignored. The title setting changes only when you pass `hide_title`. If you relied on a
  call without it to show a hidden title, pass `hide_title=False`. A call with nothing to change
  now raises `InvalidRequestError`.
- `create()`, `update()` and `dw.get_chart()` no longer raise the library's own deprecation
  warnings for `add_data()` and `get_chart()`, which people could not get rid of (#1016).
- A color can be a number from the theme's palette wherever Datawrapper allows one (#1014). Before,
  a chart with one in `color_category` or on an overlay did not load, and saving a loaded chart
  lost one in `negative_color` or in the outline color of a scatter plot.
- `ArrowChart(sort_by="diff")` sorts by the difference (#1014). Before, the choice was called
  `"difference"`, which Datawrapper does not know, so it sorted by the start value. Use `"diff"`
  instead. A saved chart with the old word loads as `"start"`, so it looks the same.
- Tables: changing the legend of an older table no longer hides its title. Datawrapper shows the
  title when the table does not say whether to, but the library turned it off.
- Reading and updating a table or map keeps unsigned 64-bit IDs intact when the
  same column also has empty cells.
- Maps: your own words in the key of a smooth color scale now show, and in the right place (#936).
  Before, they were ignored without `MapColorScale(mode="continuous")`, and without a
  `range_center` the last one was drawn outside the key. A map you load is not changed until you
  change its scale or key.
- CSV uploads on Windows now use the same row endings as on other platforms. This keeps
  unchanged gallery examples from appearing out of date. Line breaks in cells are preserved.
  On Windows, gallery examples may be marked out of date once after this change.
- Maps: `map_padding` is read when the map saved it as text (#936).
- Maps: `MarkerIcon(enabled=False)`, for a label with no icon, no longer leaves a published locator
  map blank (#939). Datawrapper draws nothing if one icon has no name, so a new icon always gets
  one. The same happened to an icon with a `path` and no `id`. A map you load with such an icon is
  mended when you save it.
- Maps: lines, arrows and areas on a locator map can cross 180 degrees by counting past it, such as
  an arrow from 114 to 200 (#939). Before, they raised an error. The view made for a map without one
  keeps such a shape together.
- Maps: a locator map warns you when its inset outlines a region but has no `outline` (#939).
  Datawrapper leaves such an inset out and says nothing.
- Loading a chart and saving it again no longer changes how it looks when a setting was left out
  (#936):
  - Lines and shaded areas with no curve of their own keep following the chart's `interpolation`.
    Before, they were saved as straight lines.
  - Lines with no width stay 2 pixels wide. Before, they became 3 pixels wide.
  - Text notes with no width keep their line breaks. Before, they were given the library's usual
    width of 33.3 percent and could wrap. Pass `width=None` for a new note with no set width.
  - Scatter plots saved without a point size scale stay without one (#1051). Before, they were
    given `shape_size_version=1`, which made their points smaller. New charts still use `1`.

- Loading a locator map with `get_chart()` or `BaseChart.get()` no longer reads its
  markers as a CSV table, which gave an empty table, an error or a very long wait.
  With `BaseChart`, `chart.data` is now the text of the marker file (JSON), exactly as
  Datawrapper has it, and `update()` uploads it only if you changed it (#922).

- `update()` now removes what you take out of a chart you read or saved: an entry in a
  dictionary (such as one color, label or line), a column choice, or a setting set back to
  `None`. Before, Datawrapper kept the old value.

- Every chart type: a chart loads when Datawrapper saved a column with no format as an empty list. Before,
  loading it raised "column_format values must be dictionaries". A format saved for a column with a
  blank name no longer stops a chart from loading either. It is left out, because Datawrapper ignores
  it. Twelve of 26 published example maps now load that did not before (#869).

- Loading a saved column chart and saving it again no longer changes its value labels. A chart with
  value labels switched off keeps its `hover` setting instead of getting an empty one, and a chart
  with no label format no longer gets an empty `format` added. To clear a format on purpose, set
  `value_labels_format=""` and it is written as empty (#819).

- Line charts: a custom area fill saved with "use mixed colors" off and a negative color is no longer
  written back with it switched on (#819).

- Column and stacked column charts with the y axis labels off now save `placement` as `"outside"`,
  as Datawrapper does and as the grouped column chart already did, instead of an empty string that
  the schema does not allow (#819).
- Column, multiple column, stacked column, grouped column and waterfall charts now accept
  `rotate_labels="on"`, a value Datawrapper allows. A chart saved in Datawrapper with the labels
  always turned used to fail to load with a validation error (#818).
- Grid lines and ticks read from Datawrapper now keep exactly the text Datawrapper
  saved. A value typed as `150e3` or `-20e3` used to be turned into `150000` and
  `-20000`, so a chart read and saved again no longer matched the original. This
  affects `custom_grid_lines` on every chart that has it and `custom_ticks_x` and
  `custom_ticks_y` on line, area and column charts. An entry is now read as a number
  only when writing that number gives back the same text, so `150e3` and `1.50` come
  back as text (`"150e3"`, `"1.50"`), while `20` and `1.5` are still numbers. The field
  types are unchanged (`list[int | float | str]`), numbers you pass in are written as
  before, and `RangePlot` no longer needs its own workaround. Spaces after commas are
  still dropped.
- Fetching an area chart whose `area-opacity` is text that is not a number (for example
  `"high"`) no longer raises `ValueError`. Like every other setting with a wrong-kind value,
  it is ignored and the default of 0.5 applies. Numbers, numeric text such as `"0.3"`, `0`,
  `null` and empty text behave as before.
- Multiple column charts: a chart that saves `independentYScales` as a plain true or
  false now keeps the rounding choice stored beside it (`independentYScalesRounded`)
  instead of resetting it to rounded. Charts saved with the object form read as before.
- Fetching a column chart whose `grid-lines` setting is the text `"show"` (Datawrapper's
  own default) or any other text no longer fails (it used to raise a validation error). Datawrapper hides the horizontal grid
  only when the value is `false`; a live render showed `true`, `"show"`, `"hide"`,
  `"off"`, `"on"`, `"none"`, `"ticks"` and an unset value all draw the same grid. They now
  read as `y_grid=True`. What the library writes is unchanged.
- The legacy client's `update_my_account()`, `update_my_settings()`, `update_workspace()`,
  `update_workspace_team()`, `update_user()` and `update_settings()` now raise
  `InvalidRequestError` instead of a bare `Exception` when the updates are empty or a
  password change is missing its partner. It is still an `Exception`, so existing
  `except Exception` code keeps working. The `Raises:` notes on the chart methods
  (`create()`, `update()`, `export_*()`, `delete()`, `duplicate()`, `fork()` and
  others) now name `FailedRequestError` instead of `Exception`.
- `NegativeColor` and `ReplaceFlags` ignore a color or flag style that Datawrapper
  sends as something other than text.
- `publish()` now raises the package's own errors instead of a bare `Exception`.
  Datawrapper request errors pass through unchanged, any other failure becomes an
  `InvalidRequestError` that keeps the original as its cause, and an empty answer
  from Datawrapper raises `InvalidRequestError` ("Failed to publish chart ...").
  Code that catches `Exception` keeps working.
- The `ModelListSerializer` and `CustomRange` docstrings now say what they do:
  `ModelListSerializer` only writes (reading is done by each model), and
  `CustomRange.deserialize` reads an axis limit written as the text `"2020"` back
  as the number `2020`.
- A bar chart whose Datawrapper settings hold `null` for a text setting now loads
  (fixes #651). Datawrapper saves `null` for `axis-label-format` on some charts, and
  the same could happen for the value and date label formats, label and value label
  alignment, tick position and base color. A `null` now keeps the default, as it
  already does for stacked bar and arrow charts.
- `Datawrapper.get_workspace_team_members` is refused when called with an API token.
  Datawrapper answers that request (a 401 "Session not found") only for a person
  logged in to the website, and no token scope changes that. The method now raises
  `InvalidRequestError` with a plain explanation, and its docstring says so. Other
  failures still raise `FailedRequestError`, which now also has a `status_code`.
- A scatter plot saved by the library now looks the same as one left to
  Datawrapper's defaults (fixes #636). The cause was a missing setting:
  Datawrapper draws the points at a different size when `fixed-size` is saved
  without `shape-size-version`. The library now saves it for new charts, through the new
  `shape_size_version` field (default `1`, Datawrapper's value; 0, 1 and 2 drew
  the same picture in a live test).
- Multiple column charts now save the y-axis label settings (`y_grid_labels` and
  `y_grid_label_align`) under the keys Datawrapper reads, `y-grid-labels` and
  `y-grid-label-align`. Before, they were saved in a `yAxisLabels` block that
  Datawrapper ignores, so turning the labels off or moving them had no effect.
  Charts saved the old way still load. The default for `y_grid_labels` is now
  `"inside"`, which is Datawrapper's own default, so a new chart looks the same
  as before.
- **Breaking (charts look different):** make `ScatterPlot.fixed_shape` take effect. It was saved as `fixed-shape`, a key
  Datawrapper ignores; Datawrapper draws the point shape from `fixed-symbol`. A
  throwaway chart rendered the same picture with `fixed-shape` set as with nothing
  set, and a different picture with `fixed-symbol` set. The field keeps its name.
- **Breaking (charts look different):** change `ScatterPlot.y_position` to default to `"left"`, which is what Datawrapper uses
  for a scatter plot's y axis (it was `"bottom"`). A chart that does not set it
  now saves `y-pos: "left"`.
- Keep the `axes` settings Datawrapper stores that the library has no field for
  (such as `labels` and `bars` on a stacked bar chart) when a fetched chart is
  saved again. The stacked bar, line, scatter, arrow and bar charts replaced the
  whole `axes` section, so those entries were dropped. They now merge into it.
  The fields the classes do have still win, and setting one to `None` removes
  its entry.
- Stop `BarChart.color_column` from changing when a chart is read. Saving writes
  the label column as `colors` when there is no color column, and reading put
  that back as a color column. It is now only set when it differs from the label
  column.
- Read `BarChart.custom_grid_lines` the way custom ticks are read. `"10, abc"`
  raised an error, and whole numbers came back as floats (`[10.0, 20.0]`). Whole
  numbers stay ints, other numbers become floats, and text is kept.
- **Breaking (charts look different):** draw and keep a column chart's `x_grid`. The class saved it as `x-grid`, which
  Datawrapper ignores for column charts (checked on the live API), so the grid
  was never drawn and the value was lost when the chart was read back. It is now
  saved as `grid-lines-x`, the setting Datawrapper reads: `"ticks"` and
  `"lines"` are drawn, `"on"` and `True` are saved as `"lines"`, and `"off"` or
  `False` turns the grid off. A chart with only a `y-grid` setting still leaves
  `y_grid` unset, because Datawrapper ignores that too.
- Keep an area chart's `area_opacity` of 0 when the chart is read back. It came
  back as 0.8 because 0 was treated as "not set". Only a missing or empty value
  gives the default now. No other chart had the same mistake.
- `datawrapper.__all__` now lists `ColumnFormatList`, `Logo`, `Publish`,
  `PublishBlocks`, `Sharing` and `Visualize`, so `from datawrapper import *` and
  editors see them like the rest of `datawrapper.charts`.
- Fix wrong documentation and examples: the `ColumnChart` example used a field that
  does not exist (`value_labels`, now `show_value_labels`), `show_category_labels`
  was described as value labels, the grid mixin docstrings described behavior the
  code does not have, a `MultipleColumnChart` description was missing a word, and the
  two `BaseChart` transform examples were identical. `StackedBarChart` now has its
  own working example instead of inheriting one that failed validation.
- Axis ranges read from Datawrapper keep the text "nan" and "inf" as text
  instead of turning it into a float.
- The legacy `create_chart()` and `update_chart()` now send `forkable=False`
  instead of dropping it. Datawrapper only accepts `forkable` when a chart is
  created, so `update_chart(forkable=...)` is answered with an error; its docstring
  now says so. A different `access_token` passed on a later call to a
  chart method is now used, instead of the first token being reused.
- Let the four "recently edited" and "recently published" methods
  (`get_my_recently_edited_charts`, `get_my_recently_published_charts`,
  `get_recently_edited_charts` and `get_recently_published_charts`) send a
  `workspace`. Datawrapper's API now requires one and answered 400 "workspace is
  required", and the methods had no way to pass it. Without `workspace`, nothing is
  sent, as before.
- Fix the documentation build, which had 34 warnings. The index linked to a page
  that does not exist, 13 classes (the annotation models and the mixins) were
  missing from the API reference because their module paths had moved, and chart
  pages shared section names. CI now builds the docs with warnings as errors, so
  this cannot creep back. Redirected links in the docs point at their new
  addresses.
- Fetch a chart that has no data yet. `BaseChart.get()`, `get_chart()` and
  `Datawrapper.get()` failed with "No columns to parse from file" (wrapped in
  "Failed to fetch chart data") because Datawrapper returns empty text for such a
  chart. It now comes back with an empty `data` table, and `update()` leaves the
  chart's data alone until you set some.
- Keep `color-by-column` and `group-by-column` as Datawrapper stores them when a
  chart is read and saved again. They were switched on whenever the chart had a
  color map or a grouping column, but Datawrapper keeps them separately and a
  chart can have both set with the flags off. Turning them on changed how the
  chart is drawn (checked on the live API). The bar, column, scatter, arrow,
  stacked bar and multiple column charts now have `color_by_column`, and the
  bar, arrow and stacked bar charts `group_by_column`. When they are not set,
  the old rule applies, so charts built in code are unchanged.
- Correct the `CustomTicks.deserialize` docstring, which said ticks are
  converted to floats. Whole numbers become ints, other numbers floats, and
  text stays text.
- Point the deprecation warning of `Datawrapper.account_info()` at
  `get_my_account()`. It named `get_account_info()`, which does not exist. A new
  test checks that every method a deprecation warning names exists.
- Keep a `MultipleColumnChart`'s y grid when a fetched chart is saved again.
  The chart read `y_grid` from the old `grid-lines` key, which Datawrapper
  ignores for this chart type, so a chart with the grid on read back as off and
  `update()` turned the grid off. It now reads and writes `y-grid`, the setting
  Datawrapper draws the grid from, and no longer writes `grid-lines`.
- Accept annotation numbers the Datawrapper editor stores as strings or
  decimals: `RangeAnnotation.opacity` (`"10"`) and `TextAnnotation.dx` and
  `dy` (`"3"`, `-29.5`). Charts with such annotations loaded with `get()` but
  failed validation when serialized again, so `update()` raised.
- Send each column's `number-format` in `ColumnFormatList`. The serializer
  dropped it along with the default values, so a column's number or date
  format was lost on create, and on every `update()` of a fetched chart.
- Map the `multiple-columns` API type to `MultipleColumnChart` in `get_chart()`.
  The factory keyed the class under `d3-bars-split`, so real multiple-column
  charts fell back to `BaseChart` and split-bar charts raised a chart type
  mismatch instead of falling back.
- Keep chart settings that `BaseChart` does not model when a fetched chart is
  saved again. `serialize_model()` merged its section defaults over the raw API
  metadata one level deep, so an unchanged `get()` then `update()` reset
  `describe` number formatting (`number-format`, `number-divisor`,
  `number-prepend`, `number-append`), forced `visualize.sharing.auto` to
  `False` and replaced `publish.blocks` wholesale, dropping blocks such as
  `edit-in-datawrapper`. Sections are now merged deeply, with values set on the
  chart still taking precedence.
- Read chart data separated by semicolons, tabs or pipes, not only commas.
  `Datawrapper.get()` parsed every CSV response with a comma, so charts with
  semicolon-separated data could not be fetched, and tab-separated data (what
  the editor stores when you paste from a spreadsheet) came back as a single
  column. `get()` and `BaseChart.deserialize_data()` now share a
  `ChartDataReader` (new module `datawrapper.chart_data`) that guesses the
  delimiter with [CleverCSV](https://github.com/alan-turing-institute/CleverCSV),
  limited to the four delimiters Datawrapper accepts.

### Removed

- `Datawrapper.get_token_scopes()`. Datawrapper no longer has the address it used and answers
  "not found".

- **Breaking:** Python 3.10 is no longer supported. The package now needs Python 3.11 or
  newer. On Python 3.10, `pip` keeps installing 2.1.0.

- Annotation classes that only repeated the shared `id`, `y_axis`, visibility and validity
  settings are gone, and the charts use the shared classes instead: for charts that are not
  released yet, `StackedColumnTextAnnotation`, `StackedColumnRangeAnnotation`,
  `GroupedColumnTextAnnotation`, `MultipleLineTextAnnotation`, `MultipleLineRangeAnnotation`,
  `BulletBarTextAnnotation`, `GroupedBarTextAnnotation`, `DotTextAnnotation`,
  `RangePlotTextAnnotation`, `RangePlotRangeAnnotation` and `RangePlotConnectorLine` were
  never in a release, so nothing that was released is removed. Every class that was in
  2.1.0 (`TextAnnotation`, `RangeAnnotation`, the x and y range and line annotations and the
  `MultipleColumn` annotation classes) keeps its name and still works. The classes that
  stay (`ArrowTextAnnotation`, `ArrowRangeAnnotation`, `SplitBarTextAnnotation`,
  `StoredConnectorTextAnnotation`) keep only what is really different about them: a
  position shape. The stripe `pattern` is now part of the shared `RangeAnnotation`.
- **Breaking:** remove settings that Datawrapper ignores. Live render tests on
  throwaway charts found that none of them changed the picture. Passing a removed
  field now raises an error, like any setting that does not exist, and the
  matching keys are no longer written back to Datawrapper.
  - `MultipleColumnChart`: `plot_height_mode`, `plot_height_fixed`,
    `plot_height_ratio`, `label_colors` and `label_margin`. Use
    `grid_row_height_mode`, `grid_row_height` and `grid_row_height_ratio` to set the
    height of the rows. Nothing replaces `label_colors` and `label_margin`.
  - `ArrowChart`: `y_grid`. Datawrapper ignores the grid settings on an arrow plot.
- **Breaking:** remove `StackedBarChart.range_value_labels` (#832). Datawrapper lists
  `range-value-labels` only for arrow and range plots, none of the stacked bar samples
  store it, and a live check on a real stacked bar chart found that "change", "total",
  "start" and "First" all draw the same picture as leaving it empty. Passing
  `range_value_labels` now raises an error, like any setting that does not exist,
  and the key is no longer written by default. A chart loaded from Datawrapper that
  holds the key still saves it back through `raw_metadata`. The arrow and range plot
  settings are unchanged.
- **Breaking:** remove `StackedBarChart.sort_ranges`. It was never saved to or read from
  Datawrapper, so setting it did nothing (it was probably copied from the arrow
  chart). A live check found that a stacked bar chart has no range-sorting
  setting: `sort-ranges` and `sort-range` left the picture unchanged, while
  `sort-bars` changed it. Use `sort_bars` and `sort_by`. Passing `sort_ranges`
  now raises an error, like any setting that does not exist. The arrow
  chart's `sort_ranges` is unchanged.
- Remove the unused `rich` and `exceptiongroup` runtime dependencies.
- **Breaking:** remove the `dev`, `test`, `docs` and `mypy` install extras
  (`pip install "datawrapper[dev]"` and the like). They are now PEP 735
  dependency groups used with `uv sync` or `make bootstrap`, and `mypy` is
  superseded by `ty`. `pip install datawrapper` is unchanged.
