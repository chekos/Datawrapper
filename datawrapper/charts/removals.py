"""Find the settings a user removed, so that Datawrapper can be told to drop them.

Datawrapper keeps any setting a save leaves out. It drops a setting only when the
save sends ``null`` under its name, at any depth. Lists are replaced whole.

A chart object therefore keeps a note of the settings its own fields wrote when it
was last read or saved. Anything in that note that the fields no longer write was
removed by the user. Settings the library has no field for are never in the note,
so they are never removed.
"""

from copy import deepcopy
from dataclasses import dataclass
from typing import ClassVar

from datawrapper.charts.models.settings import JsonObject, JsonValue


@dataclass(frozen=True)
class SavedSettings:
    """The settings a chart's fields wrote when it was last read or saved.

    Attributes:
        chart_id: The chart the settings belong to.
        written: The ``metadata`` the fields wrote, without ``raw_metadata``.

    Examples:
        >>> saved = SavedSettings("abc12", {"custom": {"a": 1, "b": 2}})
        >>> saved.removed_from({"custom": {"a": 1}}, {})
        [('custom', 'b')]
    """

    #: Dictionaries whose names are entries the user adds and removes, so a
    #: removed entry goes whole, with anything Datawrapper added to it.
    _ENTRY_DICTS: ClassVar[frozenset[str]] = frozenset(
        {
            "categoryLabels",
            "column-format",
            "custom",
            "lines",
            "map",
            "panelSortIndexes",
            "panels",
            "symbol",
        }
    )

    #: Dictionaries that a save also writes outside the fields, so they are never
    #: removed whole: ``labels`` holds what turns map labels on.
    _SHARED_DICTS: ClassVar[frozenset[str]] = frozenset({"labels"})

    chart_id: str
    written: JsonObject

    def removed_from(
        self, written_now: JsonObject, raw: JsonObject
    ) -> list[tuple[str, ...]]:
        """Name the settings that were written before and are not written now.

        Args:
            written_now: The ``metadata`` the fields write now, without
                ``raw_metadata``.
            raw: The chart's ``raw_metadata``, which can hold settings the
                library has no field for.

        Returns:
            The path of each removed setting, such as
            ``("visualize", "lines", "b")``.

        Examples:
            >>> saved = SavedSettings("abc12", {"axes": {"x": "year"}})
            >>> saved.removed_from({}, {"axes": {"x": "year", "bars": "b"}})
            [('axes', 'x')]
        """
        removed: list[tuple[str, ...]] = []
        for section, before in self.written.items():
            # A whole section is never removed, only the settings inside it.
            if isinstance(before, dict):
                self._compare(
                    before,
                    written_now.get(section),
                    raw.get(section),
                    (section,),
                    removed,
                )
        return removed

    def _compare(
        self,
        before: JsonObject,
        now: JsonValue,
        raw: JsonValue,
        path: tuple[str, ...],
        removed: list[tuple[str, ...]],
    ) -> None:
        """Collect the removed settings inside one dictionary.

        Args:
            before: The dictionary as written before.
            now: The same dictionary as written now, if it still is one.
            raw: The same dictionary in ``raw_metadata``, if there is one.
            path: The names that lead to this dictionary.
            removed: The list the removed paths are added to.

        Returns:
            None.

        Examples:
            >>> found: list[tuple[str, ...]] = []
            >>> SavedSettings("a", {})._compare({"x": 1}, {}, None, ("v",), found)
            >>> found
            [('v', 'x')]
        """
        now = now if isinstance(now, dict) else {}
        raw = raw if isinstance(raw, dict) else {}
        for name, value in before.items():
            if value is None:
                continue
            here = (*path, name)
            saved = raw.get(name)
            if name in now:
                if isinstance(value, dict) and isinstance(now[name], dict):
                    self._compare(value, now[name], saved, here, removed)
            elif (
                isinstance(value, dict)
                and path[-1] not in self._ENTRY_DICTS
                and (
                    name in self._SHARED_DICTS
                    or (isinstance(saved, dict) and saved.keys() - value.keys())
                )
            ):
                # The section holds settings that have to stay.
                self._compare(value, None, saved, here, removed)
            else:
                removed.append(here)

    @staticmethod
    def send_as_null(metadata: JsonObject, paths: list[tuple[str, ...]]) -> None:
        """Put ``None`` at each path, adding the dictionaries that lead there.

        Args:
            metadata: The ``metadata`` about to be sent. It is changed in place.
            paths: The paths of the removed settings.

        Returns:
            None.

        Examples:
            >>> metadata: JsonObject = {}
            >>> SavedSettings.send_as_null(metadata, [("custom", "b")])
            >>> metadata
            {'custom': {'b': None}}
        """
        for *parents, name in paths:
            node = metadata
            for parent in parents:
                child = node.get(parent)
                if not isinstance(child, dict):
                    child = node[parent] = {}
                node = child
            node[name] = None

    @staticmethod
    def forget(raw: JsonObject, paths: list[tuple[str, ...]]) -> JsonObject:
        """Copy ``raw_metadata`` without the settings that were removed.

        Without this, the next save would send their old values again.

        Args:
            raw: The chart's ``raw_metadata``. It is not changed.
            paths: The paths of the removed settings.

        Returns:
            The copy.

        Examples:
            >>> SavedSettings.forget({"custom": {"a": 1, "b": 2}}, [("custom", "b")])
            {'custom': {'a': 1}}
        """
        result = deepcopy(raw)
        for *parents, name in paths:
            node: JsonValue = result
            for parent in parents:
                node = node.get(parent) if isinstance(node, dict) else None
            if isinstance(node, dict):
                node.pop(name, None)
        return result
