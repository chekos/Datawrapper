.. _models:

Extra models
============

Model classes provide structured configuration for chart elements and features.

Chart information
-----------------
.. currentmodule:: datawrapper.charts

.. autoclass:: ChartInfo
   :members:
   :exclude-members: model_config

Likely mistakes
---------------
.. currentmodule:: datawrapper.charts

.. autoclass:: ChartProblem
   :members:

Folders
-------
.. currentmodule:: datawrapper

.. autoclass:: Folder
   :members:
   :exclude-members: model_config

Annotations
-----------
.. currentmodule:: datawrapper.charts

.. autoclass:: TextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: RangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: RangePattern
   :members:
   :show-inheritance:

.. autoclass:: RowRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: XRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: YRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: XLineAnnotation
   :members:
   :show-inheritance:

.. autoclass:: YLineAnnotation
   :members:
   :show-inheritance:

.. autoclass:: AreaFill
   :members:
   :show-inheritance:

.. autoclass:: ConnectorLine
   :members:
   :show-inheritance:

Area charts and scatter plots read a connector line that Datawrapper saved switched off
as a ``StoredConnectorLine`` (with ``enabled=False``) on a ``StoredConnectorTextAnnotation``.
You can also build them yourself, to write such a block back as it was stored.

.. autoclass:: StoredConnectorLine
   :members:
   :show-inheritance:

.. autoclass:: StoredConnectorTextAnnotation
   :members:
   :show-inheritance:

Scatter Plot Custom Lines
-------------------------
.. currentmodule:: datawrapper.charts.scatter

.. autoclass:: ScatterCustomLine
   :members:
   :show-inheritance:

Multiple Column Panels
----------------------
.. currentmodule:: datawrapper.charts.multiple_column

.. autoclass:: MultipleColumnPanel
   :members:
   :show-inheritance:

Multiple Column Annotations
---------------------------
.. currentmodule:: datawrapper.charts.multiple_column

These annotation classes are the multiple column versions of the annotations above.
They add the option to show an annotation on every panel or on chosen panels only.

.. autoclass:: MultipleColumnTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleColumnRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleColumnXRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleColumnYRangeAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleColumnXLineAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleColumnYLineAnnotation
   :members:
   :show-inheritance:

Dual Axis Settings
------------------
.. currentmodule:: datawrapper.charts.dual_axis

The value labels and the text annotation of a dual axis chart.

.. autoclass:: DualAxisValueLabels
   :members:
   :show-inheritance:

.. autoclass:: DualAxisTextAnnotation
   :members:
   :show-inheritance:

Multiple Line Settings
----------------------
.. currentmodule:: datawrapper.charts.multiple_line

The symbols and the fill under the lines of a multiple lines chart.

.. autoclass:: MultipleLineSymbols
   :members:
   :show-inheritance:

.. autoclass:: MultipleLineAreaFill
   :members:
   :show-inheritance:

Arrow Annotations
-----------------
.. currentmodule:: datawrapper.charts.arrow

An arrow chart has no y axis, so its annotations are placed by group and row offset
instead of by a y position. ``StoredConnectorArrowTextAnnotation`` is the same text
annotation that also keeps a switched-off connector line as Datawrapper stored it, as
dot plots and range plots do.

.. autoclass:: ArrowTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: StoredConnectorArrowTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: ArrowRangeAnnotation
   :members:
   :show-inheritance:

Row Annotations
---------------
.. currentmodule:: datawrapper.charts.models.text_annotations

Bullet bar, grouped bar, split bar, arrow and dot charts are stacks of rows, so their
text annotations are placed by row index and row offset instead of by a y position.
Bullet bar and grouped bar charts use ``RowTextAnnotation`` as it is.

.. autoclass:: RowTextAnnotation
   :members:
   :show-inheritance:

Split Bar Annotations
---------------------
.. currentmodule:: datawrapper.charts.split_bar

A split bar chart draws one panel for each data column, so its text annotations are
placed by the column they sit in, a row index and a row offset instead of by a y position.

.. autoclass:: SplitBarTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: SplitBarRangeAnnotation
   :members:
   :show-inheritance:

Bar Overlays
------------
.. currentmodule:: datawrapper.charts.bar

.. autoclass:: BarOverlay
   :members:
   :show-inheritance:

API Sections
------------
.. currentmodule:: datawrapper.charts.models

These models describe the sections of the metadata that Datawrapper stores for
a chart. Each chart class builds them for you, so you rarely need them directly.

.. autoclass:: Annotate
   :members:
   :show-inheritance:

.. autoclass:: Describe
   :members:
   :show-inheritance:

.. autoclass:: Transform
   :members:
   :show-inheritance:

.. autoclass:: Visualize
   :members:
   :show-inheritance:

.. autoclass:: Sharing
   :members:
   :show-inheritance:

.. autoclass:: Logo
   :members:
   :show-inheritance:

.. autoclass:: PublishBlocks
   :members:
   :show-inheritance:

.. autoclass:: Publish
   :members:
   :show-inheritance:

Reading Datawrapper's settings
------------------------------
.. currentmodule:: datawrapper.charts.models

``SettingsReader`` is how the chart classes read the dictionary of settings that
Datawrapper sends. Each getter returns the value only when it is the right kind
and otherwise gives the default, so one unexpected value never stops a chart from
loading. It is meant for people adding or changing chart classes.

.. autoclass:: SettingsReader
   :members:
   :show-inheritance:

Table Column
------------
.. currentmodule:: datawrapper.charts

This sets one column of a :class:`TableChart`.

.. autoclass:: TableColumn
   :members:
   :show-inheritance:
   :member-order: bysource

Table Bar
---------
.. currentmodule:: datawrapper.charts

This draws the numbers of a :class:`TableColumn` as bars.

.. autoclass:: TableBar
   :members:
   :show-inheritance:
   :member-order: bysource

Mini Line
---------
.. currentmodule:: datawrapper.charts

This makes a :class:`TableColumn` part of a small line chart.

.. autoclass:: MiniLine
   :members:
   :inherited-members: BaseModel
   :show-inheritance:
   :member-order: bysource

Mini Column
-----------
.. currentmodule:: datawrapper.charts

This makes a :class:`TableColumn` part of a small column chart.

.. autoclass:: MiniColumn
   :members:
   :inherited-members: BaseModel
   :show-inheritance:
   :member-order: bysource

Table Row
---------
.. currentmodule:: datawrapper.charts

This sets one row of a :class:`TableChart`.

.. autoclass:: TableRow
   :members:
   :show-inheritance:
   :member-order: bysource

Table Header
------------
.. currentmodule:: datawrapper.charts

These style the header row of a :class:`TableChart`.

.. autoclass:: TableHeader
   :members:
   :show-inheritance:

.. autoclass:: TableTextStyle
   :members:
   :show-inheritance:

Table Heatmap
-------------
.. currentmodule:: datawrapper.charts

These color the number columns of a :class:`TableChart`.

.. autoclass:: TableHeatmap
   :members:
   :show-inheritance:
   :inherited-members: BaseModel
   :member-order: bysource

.. autoclass:: TableColorStop
   :members:
   :show-inheritance:
   :member-order: bysource

Map Color Scale
---------------
.. currentmodule:: datawrapper.charts

This says how the values of a :class:`ChoroplethMap` become colors.

.. autoclass:: MapColorScale
   :members:
   :show-inheritance:
   :inherited-members: BaseModel
   :member-order: bysource

.. autoclass:: ColorStop
   :members:
   :show-inheritance:
   :member-order: bysource

Map Color Legend
----------------
.. currentmodule:: datawrapper.charts

This is the key that explains the colors of a :class:`ChoroplethMap`.

.. autoclass:: MapColorLegend
   :members:
   :show-inheritance:
   :inherited-members: BaseModel
   :member-order: bysource

Map Place Label
---------------
.. currentmodule:: datawrapper.charts

This is a place name on a :class:`ChoroplethMap`.

.. autoclass:: MapPlaceLabel
   :members:
   :show-inheritance:
   :member-order: bysource

Map Inset
---------
.. currentmodule:: datawrapper.charts

This is the small map in a corner of a :class:`ChoroplethMap`.

.. autoclass:: MapInset
   :members:
   :show-inheritance:
   :member-order: bysource

Map Symbol Stroke
-----------------
.. currentmodule:: datawrapper.charts

This is the outline around the symbols of a :class:`SymbolMap`.

.. autoclass:: MapSymbolStroke
   :members:
   :show-inheritance:
   :member-order: bysource

Map Size Legend
---------------
.. currentmodule:: datawrapper.charts

This is the legend that explains the symbol sizes of a :class:`SymbolMap`.

.. autoclass:: MapSizeLegend
   :members:
   :show-inheritance:
   :member-order: bysource

Map Arrow Style
---------------
.. currentmodule:: datawrapper.charts

This is how the arrows of a :class:`SymbolMap` lean.

.. autoclass:: MapArrowStyle
   :members:
   :show-inheritance:
   :member-order: bysource

Map Clustering
--------------
.. currentmodule:: datawrapper.charts

This gathers the close symbols of a :class:`SymbolMap`.

.. autoclass:: MapClustering
   :members:
   :show-inheritance:
   :member-order: bysource

Map Cluster Tooltip
-------------------
.. currentmodule:: datawrapper.charts

This is the tooltip of a cluster of a :class:`SymbolMap`.

.. autoclass:: MapClusterTooltip
   :members:
   :show-inheritance:
   :member-order: bysource

Map Search
----------
.. currentmodule:: datawrapper.charts

This is the reader search box of a :class:`SymbolMap`.

.. autoclass:: MapSearch
   :members:
   :show-inheritance:
   :member-order: bysource

Point Report
------------
.. currentmodule:: datawrapper.charts

This is what :meth:`SymbolMap.check_points` found.

.. autoclass:: PointReport
   :members:
   :show-inheritance:
   :member-order: bysource

Map Patterns
------------
.. currentmodule:: datawrapper.charts

These are the stripes drawn over regions of a :class:`ChoroplethMap`, and the key
that explains them.

.. autoclass:: MapPatterns
   :members:
   :show-inheritance:
   :member-order: bysource

.. autoclass:: MapPattern
   :members:
   :show-inheritance:
   :member-order: bysource

.. autoclass:: MapPatternLegend
   :members:
   :show-inheritance:
   :member-order: bysource

Region Report
-------------
.. currentmodule:: datawrapper.charts

This is what :meth:`ChoroplethMap.check_regions` returns.

.. autoclass:: RegionReport
   :members:
   :show-inheritance:
   :member-order: bysource

Table Legend
------------
.. currentmodule:: datawrapper.charts

This shows the color legend of a :class:`TableChart` heatmap.

.. autoclass:: TableLegend
   :members:
   :show-inheritance:
   :inherited-members: BaseModel
   :member-order: bysource

Column Format
-------------
.. currentmodule:: datawrapper.charts.models

.. autoclass:: ColumnFormat
   :members:
   :show-inheritance:

.. autoclass:: ColumnFormatList
   :members:
   :show-inheritance:

Computed Columns
----------------
.. currentmodule:: datawrapper.charts.models

Every chart class takes a list of these as ``computed_columns``. Datawrapper's guide
to `calculations in added columns <https://www.datawrapper.de/docs/calculations-in-added-columns-and-tooltips>`_
lists what a formula can do.

.. autoclass:: ComputedColumn
   :members: name, formula

Data Changes
------------
.. currentmodule:: datawrapper.charts.models

``DataChange`` models individual cell corrections made in Datawrapper's
**Check & Describe** tab. Datawrapper stores these corrections under
``metadata.data.changes`` as zero-based row/column indexes, the replacement
``value``, an edit ``time`` in Unix milliseconds when available, and
``previous`` for overwritten cells. The ``previous`` field is optional because
Datawrapper omits it for entries such as added-column headers.

Datawrapper's developer docs show ``changes`` as a list. Existing API responses
can also return an object keyed by internal change IDs, with fields such as
``id``, ``ignored``, and ``_index``. ``Transform`` accepts both shapes and
round-trips object-shaped API responses without converting them to lists.

Live API smoke verification for this behavior used an authorized unpublished
Datawrapper test chart. The API accepted an object-map ``changes`` payload,
returned that object-map shape on read-back, and preserved the relevant
``id``, ``ignored``, and ``_index`` fields after a ``Transform``
deserialize/serialize write-back. The documented list-shaped compatibility
input was also accepted and read back as a list. The smoke restored the test
chart's corrections to an empty object and did not publish or verify behavior
for production-facing charts.

.. code-block:: python

   chart = dw.BarChart(
       title="Corrected values",
       data=df,
       transformations=dw.Transform(
           changes=[
               dw.DataChange(
                   row=9,
                   column=3,
                   value="1.7",
                   time=1573134075869,
                   previous="0.7",
               )
           ]
       ),
   )

.. autoclass:: DataChange
   :members:
   :show-inheritance:

.. autoclass:: DataChangeList
   :members:
   :show-inheritance:

Line Configuration
------------------
.. currentmodule:: datawrapper.charts.line

For practical workflow guidance, examples, and migration notes, see the
:doc:`LineChart guide </user-guide/charts/line-charts>`.

.. autoclass:: Line
   :members:
   :show-inheritance:

.. autoclass:: LineSymbol
   :members:
   :show-inheritance:

.. autoclass:: LineValueLabel
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MapView
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MapLayers
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.Marker
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.IconText
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerConnectorLine
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerGroup
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerIcon
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerIconBackground
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerIconStroke
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerIconText
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerText
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.PointMarker
   :members:
   :inherited-members: BaseModel
   :show-inheritance:

.. autoclass:: datawrapper.AreaMarker
   :members:
   :inherited-members: BaseModel
   :show-inheritance:

.. autoclass:: datawrapper.LineMarker
   :members:
   :inherited-members: BaseModel
   :show-inheritance:

.. autoclass:: datawrapper.ArrowMarker
   :members:
   :inherited-members: BaseModel
   :show-inheritance:

.. autoclass:: datawrapper.ArrowCurve
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.ArrowTaper
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.CustomIcon
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.LocatorKey
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.LocatorKeyItem
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.HighlightedRegion
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.InsetBoundary
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.CustomBasemap
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.LocatorInset
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.RegionHighlight
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.OtherMarker
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerTooltip
   :members:
   :show-inheritance:

.. autoclass:: datawrapper.MarkerVisibility
   :members:
   :show-inheritance:
