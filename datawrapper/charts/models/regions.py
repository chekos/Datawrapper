"""Check which rows of a map's data match the regions of its base map.

Datawrapper draws a gray map, without any message, when the region keys in the
data do not match the base map. :class:`RegionReport` says what did not match.
It compares keys the way Datawrapper's drawing code does.

Nothing here touches the network unless :meth:`RegionCheck.run` is called.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Self
from urllib.parse import quote

from pydantic import BaseModel, Field

from datawrapper.__main__ import Datawrapper
from datawrapper.exceptions import FailedRequestError

#: Characters Datawrapper reads as a hyphen in a text key
_DASHES = re.compile("[-\u2015\u2014\u2013\u2012\u23bc\u2212]+")

#: Characters Datawrapper reads as one space in a text key
_SPACES = re.compile("[ \u00a0\u1680\u2002-\u200b\u202f\u205f\u3000]+")

#: A number as JavaScript reads it from text
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")

#: A plain number, as found in a column Datawrapper reads as numbers
_PLAIN_NUMBER = re.compile(r"\s*-?\d+(\.\d+)?\s*")

#: Cells that Datawrapper draws as having no data
_NO_DATA = ("", "null", "-")


def _as_text(value: str | int | float) -> str:
    """Write a region key or number the way JavaScript does.

    Args:
        value: A region key from Datawrapper, or a number.

    Returns:
        The value as text, a whole number without ``.0``.

    Examples:
        >>> _as_text(16075.0), _as_text("01001")
        ('16075', '01001')
    """
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@dataclass(frozen=True)
class RegionReport:
    """What did not match between a map's data and its base map.

    Attributes:
        basemap: Datawrapper's name for the base map.
        basemap_key: The kind of region key that was compared, or ``None`` when
            the base map's keys could not be read.
        unmatched_rows: Keys in the data that are not on the map, as written.
        empty_regions: Regions on the map with no data.
        repeated_keys: Keys used by more than one row. Datawrapper draws the
            last of those rows.
        unknown_key: The ``basemap_key`` you gave, if the base map has no such
            key. Datawrapper then uses the map's first key, and so does the
            check.
        available_keys: The keys the base map does have, filled in only when
            ``unknown_key`` is set.
        cannot_check: Why the keys could not be compared with the map, or
            ``None`` when they were. ``unmatched_rows`` and ``empty_regions``
            are empty when it is set, which does not mean that all is well.

    Examples:
        >>> RegionReport(basemap="us-states", basemap_key="NAME").unmatched_rows
        []
    """

    basemap: str
    basemap_key: str | None = None
    unmatched_rows: list[str] = field(default_factory=list)
    empty_regions: list[str] = field(default_factory=list)
    repeated_keys: list[str] = field(default_factory=list)
    unknown_key: str | None = None
    available_keys: list[str] = field(default_factory=list)
    cannot_check: str | None = None


class RegionKey(BaseModel):
    """One kind of region key of a base map, as Datawrapper's service gives it.

    Examples:
        >>> RegionKey(value="NAME", values=["Ohio"]).match("  OHIO ")
        'ohio'
    """

    #: The key's name, such as ``"NAME"``
    value: str = Field(description="The key's name, such as NAME")

    #: Whether keys are compared as text. If not, they are compared as numbers
    alphanum: bool = Field(
        default=True,
        description="Whether keys are compared as text. If not, they are compared as numbers",
    )

    #: The key of each region on the map. Some base maps list none
    values: list[str | int | float | None] = Field(
        default_factory=list,
        description="The key of each region on the map. Some base maps list none",
    )

    @classmethod
    def fetch(cls, client: Datawrapper, basemap: str, name: str) -> Self | None:
        """Get one kind of key of one base map from Datawrapper.

        Args:
            client: The API client to ask with.
            basemap: Datawrapper's name for the base map.
            name: The key's name.

        Returns:
            The key, or ``None`` if the base map or its key was not found.

        Raises:
            FailedRequestError: If Datawrapper answers with any other error.

        Examples:
            >>> RegionKey.fetch(client, "us-states", "NAME")  # doctest: +SKIP
        """
        try:
            reply = client.get_basemap_key(
                quote(basemap, safe=""), quote(name, safe="")
            )
        except FailedRequestError as error:
            if error.status_code == 404:
                return None
            raise
        return cls.model_validate(reply)

    def match(self, text: str) -> str | float | None:
        """Give the form of a key that Datawrapper compares.

        Text keys ignore capitals, soft hyphens, the kind of dash, repeated
        spaces and spaces at either end. Number keys are compared as numbers, so
        ``"01001"`` is ``"1001"``.

        Args:
            text: A key from the data or from the map.

        Returns:
            The text or number to compare, or ``None`` when a number key is not
            a number.

        Examples:
            >>> RegionKey(value="id").match(" New  York")
            'new york'
            >>> RegionKey(value="fips", alphanum=False).match("01001")
            1001.0
        """
        if self.alphanum:
            text = _DASHES.sub("-", text.lower().replace("\u00ad", ""))
            return _SPACES.sub(" ", text).strip()
        text = text.strip()
        if not text:
            return 0.0
        return float(text) if _NUMBER.fullmatch(text) else None


@dataclass
class RegionCheck:
    """Compares the rows of a map's data with the regions of its base map.

    Attributes:
        basemap: Datawrapper's name for the base map.
        basemap_key: The kind of key the data holds, or ``None`` for the map's
            first.
        rows: The key and the value of each row, as text. The value is ``None``
            when there is no value column.
        numbers: Whether Datawrapper reads the key column as numbers, when
            every key in it is one.

    Examples:
        >>> check = RegionCheck("us-states", "NAME", [("Ohio", "1")])
        >>> check.run(client)  # doctest: +SKIP
    """

    basemap: str
    basemap_key: str | None
    rows: Sequence[tuple[str, str | None]]
    numbers: bool = False

    def run(self, client: Datawrapper) -> RegionReport:
        """Fetch the base map's keys and compare the rows with them.

        Only this base map is asked for.

        Args:
            client: The API client to ask with.

        Returns:
            The report.

        Raises:
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> RegionCheck("us-states", None, []).run(client)  # doctest: +SKIP
        """
        name = self.basemap_key
        if self.basemap == "custom_upload":
            return self._cannot(
                name,
                "this map uses an uploaded base map, whose region keys Datawrapper "
                "does not list. Set custom_basemap to check against your file",
            )
        key = (
            RegionKey.fetch(client, self.basemap, name)
            if name not in (None, "")
            else None
        )
        unknown: str | None = None
        available: list[str] = []
        if key is None:
            names = self._key_names(client)
            if names is None:
                return self._cannot(
                    name, f"Datawrapper has no base map named {self.basemap!r}"
                )
            if name not in (None, "") and name not in names:
                unknown, available = name, names
            # Datawrapper uses the map's first key in place of a missing one.
            name = name if name in names else next(iter(names), None)
            key = (
                RegionKey.fetch(client, self.basemap, name)
                if name not in (None, "")
                else None
            )
        if key is None:
            return self._cannot(
                name,
                f"Datawrapper lists no region keys for {self.basemap!r}",
                unknown,
                available,
            )
        return self._compare(key, unknown, available)

    def compare_with(self, name: str, values: Sequence[object]) -> RegionReport:
        """Compare the rows with keys you already have, without any request.

        Args:
            name: The kind of key.
            values: The key of each region on the map.

        Returns:
            The report.

        Examples:
            >>> check = RegionCheck("custom_upload", "n", [("Narnia", "1")])
            >>> check.compare_with("n", ["Ohio"]).unmatched_rows
            ['Narnia']
        """
        keys = [value if value is None else _as_text(value) for value in values]  # ty: ignore[invalid-argument-type]
        return self._compare(RegionKey(value=name, values=list(keys)), None, [])

    def _key_names(self, client: Datawrapper) -> list[str] | None:
        """Get the names of the base map's keys, the default one first.

        Args:
            client: The API client to ask with.

        Returns:
            The names, or ``None`` if Datawrapper has no such base map.

        Raises:
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> check._key_names(client)  # doctest: +SKIP
            ['NAME', 'id', 'NAME_ABBR']
        """
        try:
            reply = client.get_basemap(quote(self.basemap, safe=""))
        except FailedRequestError as error:
            if error.status_code == 404:
                return None
            raise
        return [key["value"] for key in reply["meta"].get("keys") or []]

    def _cannot(
        self,
        name: str | None,
        reason: str,
        unknown: str | None = None,
        available: list[str] | None = None,
        key: RegionKey | None = None,
    ) -> RegionReport:
        """Report that the keys cannot be compared with the map.

        Repeated keys are still reported, compared as text unless ``key`` says
        they are numbers.

        Args:
            name: The kind of key that was wanted.
            reason: Why the check cannot be made.
            unknown: The key name the base map does not have.
            available: The key names it does have.
            key: The kind of key, when it could be read.

        Returns:
            The report.

        Examples:
            >>> check = RegionCheck("x", None, [("a", None), ("A ", None)])
            >>> check._cannot(None, "no list").repeated_keys
            ['a']
        """
        return RegionReport(
            basemap=self.basemap,
            basemap_key=name,
            repeated_keys=self._repeated(key or RegionKey(value=name or "")),
            unknown_key=unknown,
            available_keys=available or [],
            cannot_check=reason,
        )

    def _keyed_rows(
        self, key: RegionKey
    ) -> list[tuple[str, str | float | None, str | None]]:
        """Give each row that has a key, with the form Datawrapper compares.

        Args:
            key: The kind of key that says how to compare.

        Returns:
            The key as written, the key as compared and the row's value.

        Examples:
            >>> check = RegionCheck("x", None, [("A", "1"), ("", "2")])
            >>> check._keyed_rows(RegionKey(value="n"))
            [('A', 'a', '1')]
        """
        rows = [(text, value) for text, value in self.rows if text.strip()]
        as_numbers = self.numbers and all(
            _PLAIN_NUMBER.fullmatch(text) for text, _ in rows
        )
        return [
            (text, key.match(_as_text(float(text)) if as_numbers else text), value)
            for text, value in rows
        ]

    def _repeated(self, key: RegionKey) -> list[str]:
        """List the keys that more than one row uses, each as first written.

        Args:
            key: The kind of key that says how to compare.

        Returns:
            The repeated keys, in the order they first appear.

        Examples:
            >>> check = RegionCheck("x", None, [("1", None), ("01", None)])
            >>> check._repeated(RegionKey(value="n", alphanum=False))
            ['1']
        """
        written: dict[str | float, list[str]] = {}
        for text, compared, _ in self._keyed_rows(key):
            if compared is not None:
                written.setdefault(compared, []).append(text)
        return [texts[0] for texts in written.values() if len(texts) > 1]

    def _compare(
        self, key: RegionKey, unknown: str | None, available: list[str]
    ) -> RegionReport:
        """Compare the rows with the regions of one kind of key.

        Args:
            key: The kind of key, with its regions.
            unknown: The key name the base map does not have.
            available: The key names it does have.

        Returns:
            The report.

        Examples:
            >>> check = RegionCheck("x", "n", [("Ohio", "1"), ("Narnia", "2")])
            >>> report = check._compare(
            ...     RegionKey(value="n", values=["Ohio", "Iowa"]), None, []
            ... )
            >>> report.unmatched_rows, report.empty_regions
            (['Narnia'], ['Iowa'])
        """
        regions: dict[str | float | None, str] = {}
        for value in key.values:
            if value is not None:
                text = _as_text(value)
                compared = key.match(text)
                # A code that is not a number on a number map matches no row.
                regions.setdefault(text if compared is None else compared, text)
        if not regions:
            return self._cannot(
                key.value,
                f"Datawrapper lists no region keys for the {key.value!r} key of "
                f"{self.basemap!r}",
                unknown,
                available,
                key,
            )
        rows = self._keyed_rows(key)
        # A later row with the same key takes the place of an earlier one.
        values = {compared: value for _, compared, value in rows}
        with_data = {
            compared
            for compared, value in values.items()
            if compared is not None and (value is None or value.strip() not in _NO_DATA)
        }
        unmatched = [text for text, compared, _ in rows if compared not in regions]
        return RegionReport(
            basemap=self.basemap,
            basemap_key=key.value,
            unmatched_rows=list(dict.fromkeys(unmatched)),
            empty_regions=[
                text for compared, text in regions.items() if compared not in with_data
            ],
            repeated_keys=self._repeated(key),
            unknown_key=unknown,
            available_keys=available,
        )
