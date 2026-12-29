"""Functions for finding charts and retrieving typed chart instances."""

from __future__ import annotations

import os
import re
import warnings
from typing import TYPE_CHECKING, Literal, cast, get_args

from datawrapper.charts.models.chart_info import ChartInfo

if TYPE_CHECKING:
    from datawrapper.charts.base import BaseChart

ChartOrderField = Literal[
    "authorId",
    "author",
    "createdAt",
    "lastEditStep",
    "lastModifiedAt",
    "publishedAt",
    "title",
    "type",
    "locale",
    "teamId",
    "chartId",
    "theme",
    "deletedAt",
    "deletedBy",
]
"""The fields Datawrapper can sort a chart search by, besides custom fields."""

# A workspace's own field, written as Datawrapper's API specification allows it.
_CUSTOM_ORDER_FIELD = re.compile(r"custom_[a-zA-Z0-9_-]+")

# The most charts Datawrapper gives in one answer.
_MAX_PAGE_SIZE = 500

# How long to wait for one page, in seconds. Searches of a large archive are slow.
_SEARCH_TIMEOUT = 60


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


def find_charts(
    search: str | None = None,
    *,
    folder_id: int | None = None,
    team_id: str | None = None,
    no_team: bool = False,
    workspace: str | None = None,
    author_id: int | Literal["me"] | None = None,
    published: bool | None = None,
    deleted: bool = False,
    order_by: ChartOrderField | str = "createdAt",
    order: Literal["ASC", "DESC"] = "DESC",
    limit: int | None = 100,
    access_token: str | None = None,
) -> list[ChartInfo]:
    """Search for charts, newest first.

    Further pages are fetched until ``limit`` charts are found or there are no
    more. A chart is listed only once, even if the results move between pages
    while they are being fetched. Filters left out are not sent.

    Args:
        search: Text to look for in the title, description, notes, byline, source
            and custom fields.
        folder_id: Only charts in this folder.
        team_id: Only charts that belong to this team.
        no_team: ``True`` for only your private charts, the ones outside any
            team. It cannot be combined with ``team_id``.
        workspace: Only charts in the workspace with this short name.
        author_id: Only charts made by the user with this ID, or ``"me"`` for
            your own.
        published: ``True`` for only published charts, ``False`` for only
            unpublished ones, ``None`` for both. Datawrapper cannot list only
            unpublished charts, so ``False`` goes through every match and leaves
            out the published ones, which takes longer in a large archive.
        deleted: ``True`` to list the charts in the trash instead.
        order_by: The field to sort by. A custom field is written
            ``custom_`` followed by its name.
        order: ``"DESC"`` for descending, ``"ASC"`` for ascending.
        limit: The most charts to return. ``None`` for every match.
        access_token: Optional Datawrapper API access token. If not provided,
            will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

    Returns:
        list[ChartInfo]: The matching charts, in the order Datawrapper gave them.
        Open one as its chart class with :meth:`ChartInfo.get_chart`.

    Raises:
        ValueError: If ``limit`` is below 1, ``order_by`` is not a field that can
            be sorted by, both ``team_id`` and ``no_team`` are given, or
            Datawrapper answers with something that is not a list of charts.
        FailedRequestError: If the API request fails

    Examples:
        >>> from datawrapper import find_charts
        >>> charts = find_charts("election", published=True)  # doctest: +SKIP
        >>> chart = charts[0].get_chart()  # doctest: +SKIP
    """
    # Import here to avoid circular imports
    from datawrapper import Datawrapper

    if limit is not None and limit < 1:
        raise ValueError(f"limit must be 1 or more, or None for every chart: {limit}")
    if order_by not in get_args(ChartOrderField) and not _CUSTOM_ORDER_FIELD.fullmatch(
        order_by
    ):
        raise ValueError(
            f"Cannot sort charts by {order_by!r}. Use one of "
            f"{', '.join(get_args(ChartOrderField))}, or custom_<name>."
        )
    if no_team and team_id is not None:
        raise ValueError("Give team_id or no_team=True, not both.")

    # Unpublished charts are picked out here, so a page can hold few of them.
    only_unpublished = published is False
    page_size = _MAX_PAGE_SIZE
    if limit is not None and not only_unpublished:
        page_size = min(limit, _MAX_PAGE_SIZE)
    params: dict[str, str | int] = {
        "order": order,
        "orderBy": order_by,
        "limit": page_size,
    }
    if search:
        params["search"] = search
    if folder_id is not None:
        params["folderId"] = folder_id
    if no_team:
        # Datawrapper reads the word "null" as "not in any team".
        params["teamId"] = "null"
    elif team_id is not None:
        params["teamId"] = team_id
    if workspace is not None:
        params["workspace"] = workspace
    if author_id is not None:
        params["authorId"] = author_id
    if published:
        # "false" is not sent: Datawrapper ignores it and lists every chart.
        params["published"] = "true"
    if deleted:
        params["deleted"] = "true"

    access_token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN") or None
    dw = Datawrapper(access_token=access_token)
    seen: set[str] = set()
    found: list[ChartInfo] = []
    offset = 0
    while True:
        response = dw.get(
            dw._CHARTS_URL,
            params={**params, "offset": offset},
            timeout=_SEARCH_TIMEOUT,
        )
        page = response.get("list") if isinstance(response, dict) else None
        if not isinstance(response, dict) or not isinstance(page, list):
            raise ValueError("Datawrapper did not answer with a list of charts.")

        count_before = len(seen)
        for position, item in enumerate(page, start=offset):
            if not isinstance(item, dict) or not item.get("id"):
                raise ValueError(f"Search result number {position + 1} has no id.")
            info = ChartInfo.from_api(item)
            if info.chart_id in seen:
                continue
            seen.add(info.chart_id)
            if not (only_unpublished and info.is_published):
                found.append(info)
        offset += len(page)

        # A page with nothing new, empty ones included, means going on is no use.
        if len(seen) == count_before:
            break
        if limit is not None and len(found) >= limit:
            break
        total = response.get("total")
        if isinstance(total, int):
            if offset >= total:
                break
        elif len(page) < page_size and not response.get("next"):
            break

    return found[:limit]
