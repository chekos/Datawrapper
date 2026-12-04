.. _models:

Extra models
============

Model classes provide structured configuration for chart elements and features.

Annotations
-----------
.. currentmodule:: datawrapper.charts

.. autoclass:: TextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: RangeAnnotation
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

Multiple Line Annotations
-------------------------
.. currentmodule:: datawrapper.charts.multiple_line

These annotation classes are the multiple lines versions of the multiple column
annotations above. They also keep the annotation ID, the y axis and (for ranges) the
mobile and desktop visibility that Datawrapper saves.

.. autoclass:: MultipleLineTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: MultipleLineRangeAnnotation
   :members:
   :show-inheritance:

Arrow Annotations
-----------------
.. currentmodule:: datawrapper.charts.arrow

An arrow chart has no y axis, so its annotations are placed by group and row offset
instead of by a y position.

.. autoclass:: ArrowTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: ArrowRangeAnnotation
   :members:
   :show-inheritance:

Bullet Bar Annotations
----------------------
.. currentmodule:: datawrapper.charts.bullet_bar

A bullet bar chart is a stack of rows, so its text annotations are placed by row
index and row offset instead of by a y position.

.. autoclass:: BulletBarTextAnnotation
   :members:
   :show-inheritance:

Grouped Bar Annotations
-----------------------
.. currentmodule:: datawrapper.charts.grouped_bar

A grouped bar chart is a stack of rows, so its text annotations are placed by row
index and row offset instead of by a y position.

.. autoclass:: GroupedBarTextAnnotation
   :members:
   :show-inheritance:

Dot Plot Annotations
--------------------
.. currentmodule:: datawrapper.charts.dot

A dot plot is a stack of rows, so its text annotations are placed by row index and
row offset instead of by a y position. Its range annotations are
``ArrowRangeAnnotation``.

.. autoclass:: DotTextAnnotation
   :members:
   :show-inheritance:

Stacked Column Annotations
--------------------------
.. currentmodule:: datawrapper.charts.stacked_column

A stacked column chart's annotations keep the ``id`` that Datawrapper saves inside
each entry.

.. autoclass:: StackedColumnTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: StackedColumnRangeAnnotation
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

Grouped Column Annotations
--------------------------
.. currentmodule:: datawrapper.charts.grouped_column

A grouped column chart keeps the ``id``, ``yAxis`` and (for ranges) the stripe
``pattern`` Datawrapper saves with each annotation.

.. autoclass:: GroupedColumnTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: GroupedColumnRangeAnnotation
   :members:
   :show-inheritance:

Range Plot Annotations
----------------------
.. currentmodule:: datawrapper.charts.range_plot

A range plot places its text and range annotations by group and row, like an arrow
chart, and also keeps each annotation's ``id`` and ``yAxis``.

.. autoclass:: RangePlotTextAnnotation
   :members:
   :show-inheritance:

.. autoclass:: RangePlotRangeAnnotation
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

Column Format
-------------
.. currentmodule:: datawrapper.charts.models

.. autoclass:: ColumnFormat
   :members:
   :show-inheritance:

.. autoclass:: ColumnFormatList
   :members:
   :show-inheritance:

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
