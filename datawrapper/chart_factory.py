"""Functions for finding charts and retrieving typed chart instances."""

from __future__ import annotations

import os
import re
import warnings
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast, get_args

from datawrapper.charts.models.chart_info import ChartInfo

if TYPE_CHECKING:
    from datawrapper import Datawrapper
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
    metadata = dw._get_chart(chart_id)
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


@dataclass(frozen=True)
class _ChartSearch:
    """One search for charts, and the fetching of its pages.

    The fields are the arguments of :func:`find_charts`, which describes them.

    Args:
        search: Text to look for.
        folder_id: Only charts in this folder.
        team_id: Only charts that belong to this team.
        workspace: Only charts in the workspace with this short name.
        author_id: Only charts made by this user, or ``"me"``.
        published: ``True`` for only published charts, ``False`` for only
            unpublished ones, ``None`` for both.
        deleted: ``True`` to list the charts in the trash instead.
        order_by: The field to sort by.
        order: ``"DESC"`` or ``"ASC"``.
        limit: The most charts to return. ``None`` for every match.

    Raises:
        ValueError: If ``limit`` is below 1 or ``order_by`` is not a field that
            can be sorted by.

    Examples:
        >>> search = _ChartSearch(  # doctest: +SKIP
        ...     "election", None, None, None, None, None, False, "title", "ASC", 10
        ... )
        >>> charts = search.run(Datawrapper())  # doctest: +SKIP
    """

    search: str | None
    folder_id: int | None
    team_id: str | None
    workspace: str | None
    author_id: int | Literal["me"] | None
    published: bool | None
    deleted: bool
    order_by: ChartOrderField | str
    order: Literal["ASC", "DESC"]
    limit: int | None

    def __post_init__(self) -> None:
        """Refuse a search that makes no sense, before anything is sent.

        Args:
            None.

        Returns:
            Nothing.

        Raises:
            ValueError: If ``limit`` is below 1 or ``order_by`` is not a field
                that can be sorted by.

        Examples:
            >>> _ChartSearch(  # doctest: +SKIP
            ...     None, None, None, None, None, None, False, "title", "ASC", 0
            ... )
            Traceback (most recent call last):
            ...
            ValueError: limit must be 1 or more, or None for every chart: 0
        """
        if self.limit is not None and self.limit < 1:
            raise ValueError(
                f"limit must be 1 or more, or None for every chart: {self.limit}"
            )
        fields = get_args(ChartOrderField)
        if self.order_by not in fields and not _CUSTOM_ORDER_FIELD.fullmatch(
            self.order_by
        ):
            raise ValueError(
                f"Cannot sort charts by {self.order_by!r}. Use one of "
                f"{', '.join(fields)}, or custom_<name>."
            )

    @property
    def only_unpublished(self) -> bool:
        """Say whether published charts have to be left out of the answers.

        Args:
            None.

        Returns:
            True if only unpublished charts were asked for.

        Examples:
            >>> search.only_unpublished  # doctest: +SKIP
            False
        """
        return self.published is False

    @property
    def page_size(self) -> int:
        """Give the number of charts to ask for at a time.

        Args:
            None.

        Returns:
            The limit, up to the most Datawrapper gives in one answer. Always
            that most for unpublished charts, as a page can hold few of them.

        Examples:
            >>> search.page_size  # doctest: +SKIP
            10
        """
        if self.limit is None or self.only_unpublished:
            return _MAX_PAGE_SIZE
        return min(self.limit, _MAX_PAGE_SIZE)

    def query(self) -> dict[str, str | int]:
        """Give the query parameters that every page is asked for with.

        Args:
            None.

        Returns:
            Datawrapper's parameters. Filters left out are not included.

        Examples:
            >>> search.query()["orderBy"]  # doctest: +SKIP
            'title'
        """
        filters = {
            "search": self.search if self.search != "" else None,
            "folderId": self.folder_id,
            "teamId": self.team_id,
            "workspace": self.workspace,
            "authorId": self.author_id,
            # "false" is not sent: Datawrapper ignores it and lists every chart.
            "published": "true" if bool(self.published) else None,
            "deleted": "true" if self.deleted else None,
        }
        return {
            "order": self.order,
            "orderBy": self.order_by,
            "limit": self.page_size,
            **{name: value for name, value in filters.items() if value is not None},
        }

    def run(self, client: Datawrapper) -> list[ChartInfo]:
        """Fetch pages until there are enough charts or no more.

        Args:
            client: The client to ask Datawrapper with.

        Returns:
            The matching charts, each once, no more than ``limit``.

        Raises:
            ValueError: If Datawrapper answers with something that is not a list
                of charts.
            FailedRequestError: If the API request fails.

        Examples:
            >>> charts = search.run(Datawrapper())  # doctest: +SKIP
        """
        seen: set[str] = set()
        found: list[ChartInfo] = []
        offset = 0
        while True:
            response, page = self._fetch_page(client, offset)
            new = self._read_new_charts(page, offset, seen)
            found.extend(
                info
                for info in new
                if not (self.only_unpublished and info.is_published)
            )
            offset += len(page)

            # A page with nothing new, empty ones included, means going on is no use.
            if not new or (self.limit is not None and len(found) >= self.limit):
                break
            if self._is_last_page(response, len(page), offset):
                break
        return found[: self.limit]

    def _fetch_page(
        self, client: Datawrapper, offset: int
    ) -> tuple[dict[str, object], list[object]]:
        """Ask Datawrapper for one page of results.

        Args:
            client: The client to ask Datawrapper with.
            offset: How many results came before this page.

        Returns:
            The whole answer, and the list of results in it.

        Raises:
            ValueError: If the answer holds no list of charts.
            FailedRequestError: If the API request fails.

        Examples:
            >>> response, page = search._fetch_page(Datawrapper(), 0)  # doctest: +SKIP
        """
        response = client.get(
            client._CHARTS_URL,
            params={**self.query(), "offset": offset},
            timeout=_SEARCH_TIMEOUT,
        )
        page = response.get("list") if isinstance(response, dict) else None
        if not isinstance(response, dict) or not isinstance(page, list):
            raise ValueError("Datawrapper did not answer with a list of charts.")
        return cast("dict[str, object]", response), cast("list[object]", page)

    @staticmethod
    def _read_new_charts(
        page: list[object], offset: int, seen: set[str]
    ) -> list[ChartInfo]:
        """Read the charts on a page that no earlier result has listed.

        Args:
            page: The results on the page.
            offset: How many results came before this page.
            seen: The IDs of the charts listed so far. New ones are added.

        Returns:
            The new charts, in the order given.

        Raises:
            ValueError: If a result has no ID.

        Examples:
            >>> page = [{"id": "a"}, {"id": "a"}]  # doctest: +SKIP
            >>> len(_ChartSearch._read_new_charts(page, 0, set()))  # doctest: +SKIP
            1
        """
        new: list[ChartInfo] = []
        for number, item in enumerate(page, start=offset + 1):
            if not isinstance(item, dict) or not item.get("id"):
                raise ValueError(f"Search result number {number} has no id.")
            info = ChartInfo.from_api(item)
            if info.chart_id not in seen:
                seen.add(info.chart_id)
                new.append(info)
        return new

    def _is_last_page(
        self, response: dict[str, object], page_length: int, offset: int
    ) -> bool:
        """Say whether Datawrapper has no results after this page.

        Args:
            response: The whole answer holding the page.
            page_length: The number of results on the page.
            offset: How many results have come so far, this page included.

        Returns:
            True if the total has been reached or, when no total is given, the
            page is short and has no link to a next one.

        Examples:
            >>> search._is_last_page({"total": 3}, 1, 3)  # doctest: +SKIP
            True
        """
        total = response.get("total")
        if isinstance(total, int):
            return offset >= total
        return page_length < self.page_size and not response.get("next")


def find_charts(
    search: str | None = None,
    *,
    folder_id: int | None = None,
    team_id: str | None = None,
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
            be sorted by, or Datawrapper answers with something that is not a
            list of charts.
        FailedRequestError: If the API request fails

    Examples:
        >>> from datawrapper import find_charts
        >>> charts = find_charts("election", published=True)  # doctest: +SKIP
        >>> chart = charts[0].get_chart()  # doctest: +SKIP
    """
    # Import here to avoid circular imports
    from datawrapper import Datawrapper

    chart_search = _ChartSearch(
        search=search,
        folder_id=folder_id,
        team_id=team_id,
        workspace=workspace,
        author_id=author_id,
        published=published,
        deleted=deleted,
        order_by=order_by,
        order=order,
        limit=limit,
    )
    access_token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN") or None
    return chart_search.run(Datawrapper(access_token=access_token))
