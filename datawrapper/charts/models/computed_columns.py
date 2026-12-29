"""Columns that Datawrapper works out from the chart's data with a formula."""

import re
from collections.abc import Sequence

from pydantic import ConfigDict, Field

from datawrapper.charts.models.known_settings import KnownSettings

from .settings import JsonObject, JsonValue


def formula_name(name: str) -> str:
    """Give the name a formula uses for a column.

    Datawrapper makes it from the column's name: lower case, underscores for
    spaces and hyphens, and no other symbols. It keeps only the letters a to z, so
    a name in another alphabet has none.

    Args:
        name: The column's name in the data.

    Returns:
        The name to write in a formula, or empty text if there is none.

    Examples:
        >>> formula_name("Bike sales"), formula_name("% Change, 2020")
        ('bike_sales', 'change_2020')
        >>> formula_name("2020"), formula_name("In")
        ('_2020', 'in_')
    """
    text = re.sub(r"\s+", "_", name.lower())
    text = re.sub(r"[^\w-]+", "", text, flags=re.ASCII).replace("-", "_")
    text = re.sub(r"_+", "_", text).strip("_")
    text = re.sub(r"^(\d)", r"_\1", text)
    return re.sub(r"^(and|or|in|true|false)$", r"\1_", text)


class ComputedColumn(KnownSettings):
    """A column that Datawrapper adds to the data by working out a formula.

    Give a list of them to ``computed_columns``, which every chart class has. Other
    settings, such as ``value_column``, can then use the new column by its name.

    A formula names a column in lower case, with underscores for spaces and hyphens
    and without other symbols: ``Bike sales`` is ``bike_sales`` and ``% Change`` is
    ``change``. A name that starts with a number gets an underscore in front, such as
    ``_2020``, and letters outside a to z are left out. One computed column can use another, in any order. An empty formula
    makes an empty column.

    For a column of numbers, ``bike_sales__sum`` is the sum of the whole column. The
    same works with ``__min``, ``__max``, ``__mean`` and ``__median``. ``ROWNUMBER``
    is the number of the row, starting at 0.

    Datawrapper does the sums when it draws the chart. A mistake in a formula, such
    as a column that does not exist, leaves the whole column empty without a message.

    Examples:
        >>> total = ComputedColumn(name="Total", formula="bike_sales + e_bike_sales")
        >>> total.name
        'Total'
    """

    model_config = ConfigDict(strict=True, validate_assignment=True, extra="forbid")

    #: The name of the new column
    name: str = Field(min_length=1, description="The name of the new column")

    #: How to work out its values
    formula: str = Field(
        default="",
        description="How to work out its values, such as bike_sales + e_bike_sales",
    )

    @classmethod
    def read_list(cls, saved: JsonValue) -> list["ComputedColumn"]:
        """Read the computed columns of a saved chart.

        Older charts save a dictionary of names and formulas. An entry without a
        name is left out.

        Args:
            saved: The ``computed-columns`` value as Datawrapper saves it.

        Returns:
            The computed columns, in the order they are saved.

        Examples:
            >>> ComputedColumn.read_list({"Total": "a + b"})
            [ComputedColumn(name='Total', formula='a + b')]
        """
        entries: list[JsonValue] = []
        if isinstance(saved, dict):
            entries.extend({"name": name, "formula": saved[name]} for name in saved)
        elif isinstance(saved, list):
            entries.extend(saved)
        columns = []
        for entry in entries:
            name = entry.get("name") if isinstance(entry, dict) else None
            if isinstance(entry, dict) and isinstance(name, str) and name:
                formula = entry.get("formula")
                columns.append(
                    cls(name=name, formula=formula if isinstance(formula, str) else "")
                )
        return columns

    @staticmethod
    def write_list(
        columns: Sequence["ComputedColumn"], as_dictionary: bool
    ) -> list[JsonValue] | JsonObject:
        """Give the computed columns as Datawrapper saves them.

        Args:
            columns: The computed columns.
            as_dictionary: Whether to use the form of older charts.

        Returns:
            A list of names and formulas, or a dictionary of them.

        Examples:
            >>> ComputedColumn.write_list([ComputedColumn(name="a")], False)
            [{'name': 'a', 'formula': ''}]
        """
        if as_dictionary:
            return {column.name: column.formula for column in columns}
        return [{"name": column.name, "formula": column.formula} for column in columns]

    @staticmethod
    def check_names(columns: Sequence["ComputedColumn"]) -> None:
        """Refuse two columns that Datawrapper cannot tell apart.

        It looks columns up by the name a formula uses, so of two that share one it
        draws only the last, without a message.

        Args:
            columns: The computed columns.

        Returns:
            None.

        Raises:
            ValueError: If two columns have the same name in a formula.

        Examples:
            >>> ComputedColumn.check_names([ComputedColumn(name="a")])
        """
        seen: dict[str, str] = {}
        for column in columns:
            key = formula_name(column.name)
            if key in seen:
                raise ValueError(
                    f"computed_columns {seen[key]!r} and {column.name!r} are the same "
                    f"to Datawrapper, which calls both {key!r} in a formula and draws "
                    "only the last. Give them names that differ in the letters a to "
                    "z or in numbers."
                )
            seen[key] = column.name
