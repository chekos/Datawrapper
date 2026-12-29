"""Factory function for retrieving typed chart instances from Datawrapper API."""

from __future__ import annotations

import os
import warnings
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from datawrapper.charts.base import BaseChart


def get_chart(chart_id: str, access_token: str | None = None) -> BaseChart:
    """Retrieve a chart and return the appropriate typed chart instance.

    This function fetches a chart from the Datawrapper API and automatically
    returns an instance of the appropriate chart class (LineChart, BarChart,
    ColumnChart, etc.) based on the chart's type.

    Args:
        chart_id: The ID of the chart to retrieve
        access_token: Optional Datawrapper API access token. If not provided,
            will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

    Returns:
        BaseChart: A typed chart instance when the chart type is supported, or a
        BaseChart compatibility instance for maps and other Datawrapper
        visualization types that do not yet have a dedicated class.

    Raises:
        ValueError: If the chart metadata is missing a type
        FailedRequestError: If the API request fails
        InvalidRequestError: If the request is invalid

    Example:
        >>> from datawrapper import get_chart
        >>> chart = get_chart("abc123")  # doctest: +SKIP
        >>> print(type(chart))  # doctest: +SKIP
        <class 'datawrapper.charts.line.LineChart'>
        >>> chart.title = "Updated Title"  # doctest: +SKIP
        >>> chart.update()  # doctest: +SKIP
    """
    # Import here to avoid circular imports
    from datawrapper import Datawrapper
    from datawrapper.charts import BaseChart
    from datawrapper.charts.registry import CHART_CLASSES

    # Fetch chart metadata to determine type
    # Handle empty strings from environment variable by converting to None
    access_token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN") or None
    dw = Datawrapper(access_token=access_token)
    metadata = dw.get_chart(chart_id)
    chart_type = metadata.get("type")

    # Validate chart type exists
    if not chart_type:
        raise ValueError(f"Chart {chart_id} has no type field in metadata")

    # Get the appropriate chart class. Unsupported types intentionally fall back to
    # BaseChart so users can still create, fetch, update and publish maps and
    # newly introduced Datawrapper types while dedicated classes are added gradually.
    chart_class = CHART_CLASSES.get(chart_type)
    if not chart_class:
        warnings.warn(
            f"Chart type {chart_type!r} does not have a dedicated datawrapper class yet. "
            "Returning BaseChart as a compatibility shim; raw metadata is preserved "
            "for round-trip updates, but chart-specific convenience fields are not "
            "available until a dedicated class is added.",
            UserWarning,
            stacklevel=2,
        )
        chart_class = BaseChart

    # Cast to satisfy type checkers while avoiding circular imports
    # Use string literal to avoid NameError at runtime
    chart_class_typed = cast("type[BaseChart]", chart_class)
    return chart_class_typed.get(chart_id=chart_id, access_token=access_token)


def restore_chart(chart_id: str, access_token: str | None = None) -> BaseChart:
    """Bring a deleted chart back from the trash and return it.

    Datawrapper keeps a deleted chart for 30 days. A chart deleted with
    ``delete(permanent=True)`` cannot be restored.

    Args:
        chart_id: The ID of the deleted chart.
        access_token: Optional Datawrapper API access token. If not provided,
            will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

    Returns:
        BaseChart: The restored chart, as :func:`get_chart` returns it.

    Raises:
        ValueError: If the chart metadata is missing a type
        FailedRequestError: If Datawrapper cannot restore or return the chart
        InvalidRequestError: If the request is invalid

    Example:
        >>> from datawrapper import restore_chart
        >>> chart = restore_chart("abc12")  # doctest: +SKIP
    """
    # Import here to avoid circular imports
    from datawrapper import Datawrapper

    access_token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN") or None
    dw = Datawrapper(access_token=access_token)
    dw.post(f"{dw._CHARTS_URL}/{chart_id}/restore")
    return get_chart(chart_id, access_token=access_token)
