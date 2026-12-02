Mixins
======

The mixins module provides reusable functionality that can be shared across multiple chart types. These mixins handle common chart configuration patterns like grid display, formatting, and axis customization.

.. currentmodule:: datawrapper.charts.models.mixins

Annotations Configuration
-------------------------

AnnotationsMixin
~~~~~~~~~~~~~~~~

Provides functionality to add and customize annotations on charts.

.. autoclass:: AnnotationsMixin
   :members:
   :inherited-members:
   :show-inheritance:

Grid Configuration
------------------

GridDisplayMixin
~~~~~~~~~~~~~~~~

Controls the visibility of grid lines on chart axes.

.. autoclass:: GridDisplayMixin
   :members:
   :inherited-members:
   :show-inheritance:

GridFormatMixin
~~~~~~~~~~~~~~~

Controls the formatting of grid labels on chart axes.

.. autoclass:: GridFormatMixin
   :members:
   :inherited-members:
   :show-inheritance:

Axis Customization
------------------

CustomRangeMixin
~~~~~~~~~~~~~~~~

Sets custom minimum and maximum values for chart axes.

.. autoclass:: CustomRangeMixin
   :members:
   :inherited-members:
   :show-inheritance:

CustomTicksMixin
~~~~~~~~~~~~~~~~

Sets custom tick mark positions on chart axes.

.. autoclass:: CustomTicksMixin
   :members:
   :inherited-members:
   :show-inheritance:

Color and grouping
------------------

CategoryLabelsOrderMixin
~~~~~~~~~~~~~~~~~~~~~~~~

Lets a chart relabel and reorder the categories in its color key.

.. autoclass:: CategoryLabelsOrderMixin
   :members:
   :inherited-members:
   :show-inheritance:

ColorByColumnMixin
~~~~~~~~~~~~~~~~~~

Keeps whether a chart's colors come from a column of the data, separately from its color map, as Datawrapper stores it.

.. autoclass:: ColorByColumnMixin
   :members:
   :inherited-members:
   :show-inheritance:

GroupByColumnMixin
~~~~~~~~~~~~~~~~~~

Keeps whether a chart's data is grouped by the grouping column, separately from the choice of that column, as Datawrapper stores it.

.. autoclass:: GroupByColumnMixin
   :members:
   :inherited-members:
   :show-inheritance:
