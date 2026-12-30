"""What Datawrapper says about a chart, apart from its settings."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Self

from pydantic import BaseModel, ConfigDict, Field

from .settings import JsonObject, SettingsReader

if TYPE_CHECKING:
    from datawrapper.charts.base import BaseChart


def _read_time(text: str | None) -> datetime | None:
    """Read a time as Datawrapper writes it.

    Args:
        text: The time, such as ``"2025-10-01T13:42:55.000Z"``.

    Returns:
        The time, or ``None`` when there is none or it cannot be read.

    Examples:
        >>> _read_time("2025-10-01T13:42:55.000Z")
        datetime.datetime(2025, 10, 1, 13, 42, 55, tzinfo=datetime.timezone.utc)
        >>> _read_time(None) is None
        True
    """
    if text in (None, ""):
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


class ChartInfo(BaseModel):
    """Where a chart lives and whether it is published.

    These are facts Datawrapper keeps about a chart. They are not settings: a
    chart never sends them back, and changing them here is not possible. Read
    them from :attr:`~datawrapper.charts.BaseChart.info`, or search for charts
    with :func:`~datawrapper.find_charts`.

    Anything Datawrapper did not send is ``None`` (an empty string for
    ``title``). Nothing here comes from the chart's ``metadata``, so a list of
    charts without it can be read the same way.

    Args:
        chart_id: The chart's ID.
        title: The headline.
        chart_type: Datawrapper's name for the type, such as ``"d3-lines"``.
        folder_id: The folder the chart is in. ``None`` for the top level.
        team_id: The team that owns the chart, which the API calls
            ``organizationId``. ``None`` for a private chart.
        workspace: The short name of the workspace the chart is in.
        author_id: The ID of the user who made the chart.
        created_at: When the chart was made.
        last_modified_at: When the chart was last changed.
        published_at: When the chart was last published. ``None`` if it is not.
        public_url: The web address of the published chart. ``None`` if it is not
            published, even when Datawrapper still lists the old address.
        public_version: A number that goes up each time the chart is published.
            Unpublishing sets it back to 0.

    Returns:
        A ``ChartInfo`` that cannot be changed.

    Raises:
        ValueError: If a value is not the kind its field takes.

    Examples:
        >>> ChartInfo(chart_id="abc12").is_published
        False
    """

    model_config = ConfigDict(frozen=True)

    #: The chart's ID
    chart_id: str = Field(description="The chart's ID")
    #: The chart's headline
    title: str = Field(default="", description="The chart's headline")
    #: Datawrapper's name for the type, such as d3-lines
    chart_type: str | None = Field(
        default=None, description="Datawrapper's name for the type, such as d3-lines"
    )
    #: The folder the chart is in. None for the top level
    folder_id: int | None = Field(
        default=None, description="The folder the chart is in. None for the top level"
    )
    #: The team that owns the chart, which the API calls organizationId. None for a
    #: private chart
    team_id: str | None = Field(
        default=None,
        description="The team that owns the chart, which the API calls organizationId. None for a private chart",
    )
    #: The short name of the workspace the chart is in
    workspace: str | None = Field(
        default=None, description="The short name of the workspace the chart is in"
    )
    #: The ID of the user who made the chart
    author_id: int | None = Field(
        default=None, description="The ID of the user who made the chart"
    )
    #: When the chart was made
    created_at: datetime | None = Field(
        default=None, description="When the chart was made"
    )
    #: When the chart was last changed
    last_modified_at: datetime | None = Field(
        default=None, description="When the chart was last changed"
    )
    #: When the chart was last published. None if it is not
    published_at: datetime | None = Field(
        default=None, description="When the chart was last published. None if it is not"
    )
    #: The web address of the published chart. None if it is not published, even when
    #: Datawrapper still lists the old address
    public_url: str | None = Field(
        default=None,
        description="The web address of the published chart. None if it is not published, even when Datawrapper still lists the old address",
    )
    #: A number that goes up each time the chart is published. Unpublishing sets it back
    #: to 0
    public_version: int | None = Field(
        default=None,
        description="A number that goes up each time the chart is published. Unpublishing sets it back to 0",
    )

    @property
    def is_published(self) -> bool:
        """Say whether the chart is published.

        This goes by ``published_at``. ``public_version`` is not used, because
        charts that have no publication date can still have a version above 0.

        Returns:
            ``True`` when there is a publication date.

        Examples:
            >>> ChartInfo(chart_id="abc12", public_version=1).is_published
            False
        """
        return self.published_at is not None

    def get_chart(self, access_token: str | None = None) -> BaseChart:
        """Open the full chart, with its settings and data.

        This asks Datawrapper again, so the result is the chart as it is now.

        Args:
            access_token: Optional Datawrapper API access token. If not provided,
                will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment
                variable. A token given to the search is not remembered.

        Returns:
            The chart, as the class for its type. See
            :func:`~datawrapper.get_chart`.

        Raises:
            ValueError: If the chart metadata is missing a type.
            FailedRequestError: If the API request fails.
            InvalidRequestError: If the request is invalid.

        Examples:
            >>> info = ChartInfo(chart_id="abc12")
            >>> chart = info.get_chart()  # doctest: +SKIP
        """
        # Import here to avoid circular imports
        from datawrapper.chart_factory import get_chart

        return get_chart(self.chart_id, access_token=access_token)

    @classmethod
    def from_api(cls, response: JsonObject) -> Self:
        """Read a chart as the Datawrapper API describes it.

        Keys that are missing, ``null`` or of an unexpected kind are left out,
        and keys this class does not use are ignored.

        Args:
            response: One chart from the API, with an ``id``.

        Returns:
            The information about the chart.

        Raises:
            ValueError: If there is no ``id``.

        Examples:
            >>> info = ChartInfo.from_api({"id": "abc12", "organizationId": "news"})
            >>> info.chart_id, info.team_id, info.folder_id
            ('abc12', 'news', None)
        """
        chart = SettingsReader(response)
        published_at = _read_time(chart.get_str("publishedAt"))
        chart_id = chart.get_str("id")
        if chart_id in (None, ""):
            raise ValueError("A chart from Datawrapper needs an id.")
        return cls(
            chart_id=chart_id,
            title=chart.get_str("title") or "",
            chart_type=chart.get_str("type"),
            folder_id=chart.get_int("folderId"),
            team_id=chart.get_str("organizationId"),
            workspace=chart.get_str("workspace"),
            author_id=chart.get_int("authorId"),
            created_at=_read_time(chart.get_str("createdAt")),
            last_modified_at=_read_time(chart.get_str("lastModifiedAt")),
            published_at=published_at,
            # Datawrapper keeps listing the address of an unpublished chart, though
            # it no longer works.
            public_url=chart.get_str("publicUrl") if published_at else None,
            public_version=chart.get_int("publicVersion"),
        )
