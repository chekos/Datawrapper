"""Write a first draft of a chart gallery example from a saved chart sample.

A sample is ``tests/samples/<folder>/<name>.json`` with its ``.csv``. The draft is
``docs/gallery/examples/<folder>/<name>.py``. It holds the settings that differ from
the chart class's defaults. A person still has to tidy it and fill in the ``TODO``
lines; until then ``gallery.parse_header`` rejects it.

Usage::

    uv run python scripts/draft_example.py bar/happiness-scores
    uv run python scripts/draft_example.py bar/happiness-scores --stdout
    uv run python scripts/draft_example.py area/tate line/covid --force

Nothing here needs the network or a Datawrapper account.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import warnings
from io import StringIO
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
for _folder in (ROOT, ROOT / "scripts"):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

from compare_gallery import original_id  # noqa: E402
from gallery import EXAMPLES, SAMPLE_URL  # noqa: E402

import datawrapper as dw  # noqa: E402
from datawrapper.charts.base import BaseChart  # noqa: E402
from tests.registry import SAMPLE_CLASSES, SAMPLES_DIR  # noqa: E402
from tests.utils.roundtrip import build_chart, load_sample, sample_names  # noqa: E402

FIRST_SETTINGS = ("title", "intro", "notes", "source_name", "source_url", "byline")
"""Chart settings written before ``data=df``, in this order."""

ACCOUNT_SETTINGS = frozenset(
    "chart_type chart_id data raw_metadata forkable theme custom share_buttons "  # noqa: SIM905
    "share_url get_the_data download_image download_pdf download_svg embed logo "
    "logo_id force_attribution".split()
)
"""Chart fields a draft never writes: they describe the account, not the chart."""

EDIT_HISTORY = frozenset(
    "id time previous index external_data upload_method use_datawrapper_cdn".split()  # noqa: SIM905
)
"""Fields inside settings that record edits and uploads, not how a chart looks."""

STARTING_VALUES: dict[type[BaseModel], dict[str, object]] = {
    dw.TableColumn: {
        "alignment": "auto",
        "alignment_vertical": "middle",
        "border_right": "none",
        "compact_mode": False,
        "use_category_colors": False,
        "flag_style": "1x1",
        "min_width": 30.0,
        "replace_flags": False,
        "show_on_desktop": True,
        "show_on_mobile": True,
        "sortable": True,
    },
    dw.TableTextStyle: {
        "bold": False,
        "italic": False,
        "underline": False,
        "font_size": 1.0,
    },
    dw.TableRow: {"stick_to": "top"},
    dw.TableHeatmap: {"palette": 0},
    dw.TableLegend: {"interactive": False, "old_show_title": True},
    dw.MiniLine: {
        "baseline": False,
        "baseline_at": 0.0,
        "max_dot": False,
        "min_dot": False,
    },
    dw.MiniColumn: {
        "baseline": False,
        "baseline_at": 0.0,
        "max_dot": False,
        "min_dot": False,
    },
    dw.MapPlaceLabel: {"inverted": False},
    dw.MapColorLegend: {
        "labels": "ranges",
        "offset_x": 0.0,
        "offset_y": 0.0,
        "orientation": "horizontal",
        "reverse": False,
    },
    dw.MapColorScale: {"category_palette": 0},
}
"""What Datawrapper draws when these settings are left out, so a draft leaves them out.
The text style is only that of a table's columns. Its header starts out bold."""

COLUMN_LISTS = ("changes", "column_format", "columns", "transformations")
"""Fields that are trimmed by hand, so they are never put back whole."""


class DraftError(Exception):
    """A draft cannot be written. The message is one line saying why."""


class DataReading:
    """Work out how ``pd.read_csv`` must be called to get a chart's table back.

    Attributes:
        text: The sample's CSV file.
        chart: The chart loaded from the sample.
    """

    def __init__(self, text: str, chart: BaseChart) -> None:
        """Keep the sample's text and loaded chart.

        Args:
            text: The sample's CSV file.
            chart: The chart loaded from the sample.

        Returns:
            None.

        Raises:
            DraftError: If the chart's data is not a table.

        Example:
            >>> DataReading(text, chart)  # doctest: +SKIP
        """
        if not isinstance(chart.data, pd.DataFrame):
            raise DraftError("the sample's data is not a table")
        self.text = text
        self.table = chart.data
        self.uploaded = chart.serialize_data()
        self.sep = chart.data_reader.guess_delimiter(text)

    def code(self, address: str) -> list[str]:
        """Write the lines that read the data into ``df``.

        The plainest ``read_csv`` call that uploads the same table is used. If none
        does, the lines start with a ``TODO`` comment.

        Args:
            address: Where the example reads the CSV file.

        Returns:
            The lines of code.

        Example:
            >>> DataReading(text, chart).code("a.csv")  # doctest: +SKIP
            ["df = pd.read_csv('a.csv')"]
        """
        base: dict[str, Any] = {} if self.sep == "," else {"sep": self.sep}
        keep_text = {"keep_default_na": False, "na_values": [""]}
        rows = {"skip_blank_lines": False}
        exact = {"float_precision": "round_trip"}
        first: list[str] = []
        for extra in ({}, exact, keep_text, rows, keep_text | rows | exact):
            options = base | extra
            frame, renames = self._read(options)
            # Name the type of each column pandas would otherwise upload differently.
            types = {
                str(column): "str"
                for column in self.table.columns
                if column in frame.columns
                and frame[column].to_csv(index=False)
                != self.table[column].to_csv(index=False)
            }
            attempts = [options]
            if types:
                back = {new: old for old, new in renames.items()}
                named = {back.get(k, k): v for k, v in types.items()}
                attempts = [options | {"dtype": named}]
                # Naming dozens of columns is noise when one word does the same.
                if len(types) > 5:
                    attempts.insert(0, options | {"dtype": "str"})
            for attempt in attempts:
                frame, renames = self._read(attempt)
                words = [repr(address)] + [f"{k}={v!r}" for k, v in attempt.items()]
                lines = [f"df = pd.read_csv({', '.join(words)})"]
                if renames:
                    lines.append(f"df = df.rename(columns={renames!r})")
                if frame.to_csv(index=False, lineterminator="\n") == self.uploaded:
                    return lines
                first = first or lines
        return ["# TODO: this table differs from the sample's", *first]

    def _read(self, options: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, str]]:
        """Read the sample's text and give columns the names the chart uses.

        Args:
            options: Keyword arguments for ``pd.read_csv``.

        Returns:
            The table, and the columns that had to be renamed.

        Example:
            >>> DataReading(text, chart)._read({})[1]  # doctest: +SKIP
            {'Unnamed: 0': 'X.1'}
        """
        frame = pd.read_csv(StringIO(self.text), **options)
        assert isinstance(frame, pd.DataFrame)
        renames = {
            str(read): str(wanted)
            for read, wanted in zip(frame.columns, self.table.columns, strict=False)
            if str(read) != str(wanted)
        }
        return frame.rename(columns=renames), renames


class CodeWriter:
    """Write a loaded chart as the Python that would build it.

    Attributes:
        chart: The chart to write.
        columns: The column names of the chart's data.
        transposed: Whether rows and columns are swapped before drawing.
    """

    def __init__(self, chart: BaseChart) -> None:
        """Note which columns the chart has.

        Args:
            chart: The chart to write.

        Returns:
            None.

        Example:
            >>> CodeWriter(chart).columns  # doctest: +SKIP
            {'Country', 'Score'}
        """
        self.chart = chart
        self.columns = (
            {str(c) for c in chart.data.columns}
            if isinstance(chart.data, pd.DataFrame)
            else set()
        )
        self.transposed = bool(getattr(chart.transformations, "transpose", False))

    def chart_call(self) -> str:
        """Write the statement that makes the chart.

        Returns:
            The statement, not yet formatted.

        Example:
            >>> CodeWriter(chart).chart_call()  # doctest: +SKIP
            "chart = dw.BarChart(title='A', data=df,)"
        """
        chosen = self._chosen(self.chart, ACCOUNT_SETTINGS)
        settings = {name: self._value(value) for name, value in chosen.items()}
        first = [f"{n}={settings.pop(n)}" for n in FIRST_SETTINGS if n in settings]
        rest = [f"{name}={code}" for name, code in settings.items()]
        return f"chart = {self._call(type(self.chart), [*first, 'data=df', *rest])}"

    def _call(self, kind: type, words: list[str]) -> str:
        """Write a call of a public ``datawrapper`` class.

        Args:
            kind: The class to call.
            words: The arguments, already written as code.

        Returns:
            The call, with a trailing comma so the formatter puts one per line.

        Raises:
            DraftError: If ``datawrapper`` does not offer the class by name.

        Example:
            >>> CodeWriter(chart)._call(dw.Transform, ["a=1"])  # doctest: +SKIP
            'dw.Transform(a=1,)'
        """
        if getattr(dw, kind.__name__, None) is not kind:
            raise DraftError(f"datawrapper has no public name for {kind.__name__}")
        return f"dw.{kind.__name__}({''.join(f'{word},' for word in words)})"

    def _chosen(
        self, model: BaseModel, skip: frozenset[str] = EDIT_HISTORY
    ) -> dict[str, Any]:
        """Choose the settings of a model that a person would have to write.

        Args:
            model: A chart or one of its settings objects.
            skip: Field names never to write.

        Returns:
            Field name to value.

        Example:
            >>> CodeWriter(chart)._chosen(chart.transformations)  # doctest: +SKIP
            {'transpose': True}
        """
        chosen: dict[str, Any] = {}
        refused: set[str] = set()
        model = self._without_starting_values(model)
        for name, info in type(model).model_fields.items():
            if name in skip or info.exclude:
                continue
            value = getattr(model, name)
            if not info.is_required():
                default = info.get_default(call_default_factory=True)
                if value == default or self._changes_nothing(name, value, default):
                    continue
            if name in ("column_format", "columns"):
                value = self._useful_columns(value)
                if not value:
                    continue
            if isinstance(value, dw.DataChangeList):
                value = sorted(value.changes, key=lambda change: change.index or 0)
                if not value:
                    continue
            if isinstance(value, dw.Transform) and not self._chosen(value):
                continue
            # A table cannot be built to sort by a column it does not have.
            sorts = name == "sort_by" and isinstance(model, dw.TableChart)
            if sorts and not self.transposed and value not in self.columns:
                refused.add(name)
                continue
            chosen[name] = value
        return chosen | self._switched_on_by_others(model, chosen, skip | refused)

    def _without_starting_values(self, model: BaseModel) -> BaseModel:
        """Empty the settings that say what Datawrapper would do anyway.

        Args:
            model: A chart or one of its settings objects.

        Returns:
            A copy without those settings, or ``model`` if it has none.

        Example:
            >>> column = dw.TableColumn(column="Year", sortable=True)
            >>> CodeWriter(chart)._without_starting_values(column)  # doctest: +SKIP
            TableColumn(column='Year', sortable=None, ...)
        """
        starts = STARTING_VALUES.get(type(model), {})
        if isinstance(model, dw.TableTextStyle):
            return model
        empty: dict[str, Any] = {
            name: None
            for name, start in starts.items()
            if getattr(model, name) == start
        }
        if isinstance(model, dw.TableColumn):
            if not model.fixed_width:
                empty |= dict.fromkeys(("fixed_width", "width", "min_width"))
            if model.border_left in (None, "none"):
                empty |= dict.fromkeys(("border_left", "border_left_color"))
            plain = STARTING_VALUES[dw.TableTextStyle].items()
            empty["style"] = model.style.model_copy(
                update={k: None for k, v in plain if getattr(model.style, k) == v}
            )
        if isinstance(model, dw.MapColorLegend) and model.labels != "custom":
            empty |= dict.fromkeys(("label_min", "label_center", "label_max"))
        if isinstance(model, dw.MapColorScale):
            smooth = model.mode in (None, "continuous")
            unused = ("stops", "stop_count") if smooth else ("interpolation",)
            empty |= dict.fromkeys(unused)
        return model.model_copy(update=empty) if empty else model

    def _changes_nothing(self, name: str, value: object, default: object) -> bool:
        """Say whether a value that is not the default still has no effect.

        Args:
            name: The field name.
            value: Its value.
            default: Its default.

        Returns:
            True if leaving it out draws the same chart.

        Example:
            >>> CodeWriter(chart)._changes_nothing("intro", " ", "")  # doctest: +SKIP
            True
        """
        if default == "" and isinstance(value, str):
            return not value.strip()
        if default is None and value in ("", [], {}, ["", ""]):
            # A blank legend label is not the same as none: that would say "medium".
            return not name.startswith("label_")
        if (name, value) in (("ignored", False), ("number_format", "auto")):
            return True
        in_order = list(range(len(self.columns)))
        return name == "column_order" and value == in_order and not self.transposed

    def _switched_on_by_others(
        self, model: BaseModel, chosen: dict[str, Any], skip: frozenset[str]
    ) -> dict[str, Any]:
        """Find settings that would change if left out.

        Some settings turn others on: ``sort_by`` turns on ``sort_table``. When the
        chart has it off, the draft has to say so.

        Args:
            model: A chart or one of its settings objects.
            chosen: The settings already chosen, name to value.
            skip: Field names never to write.

        Returns:
            The extra settings, name to value.

        Example:
            >>> CodeWriter(chart)._switched_on_by_others(t, {}, skip)  # doctest: +SKIP
            {'sort_table': False}
        """
        given = chosen
        if isinstance(model, BaseChart):
            given = chosen | {"data": model.data}
        try:
            rebuilt = type(model)(**given)
        except ValueError:
            return {}
        return {
            name: getattr(model, name)
            for name, info in type(model).model_fields.items()
            if name not in {*given, *skip, *COLUMN_LISTS}
            and not info.exclude
            and getattr(rebuilt, name) != getattr(model, name)
            and not self._changes_nothing(name, getattr(model, name), None)
        }

    def _useful_columns(self, value: object) -> object:
        """Drop column settings that only name a column, or name one the data lacks.

        Args:
            value: A list of column settings, or something else with that field name.

        Returns:
            The list without the useless entries, or ``value`` if it is not such a list.

        Example:
            >>> CodeWriter(chart)._useful_columns(entries)  # doctest: +SKIP
            []
        """
        entries = getattr(value, "formats", value)
        if not isinstance(entries, list):
            return value
        if not all(isinstance(e, BaseModel) and hasattr(e, "column") for e in entries):
            return value
        return [
            entry
            for entry in entries
            if set(self._chosen(entry)) - {"column"}
            and (self.transposed or str(getattr(entry, "column", "")) in self.columns)
        ]

    def _value(self, value: object) -> str:
        """Write one value as code.

        Args:
            value: A setting's value.

        Returns:
            The code.

        Example:
            >>> CodeWriter(chart)._value({"a": [1, 2]})  # doctest: +SKIP
            "{'a': [1, 2],}"
        """
        if isinstance(value, dw.ColumnFormatList):
            return self._value(value.formats)
        if isinstance(value, BaseModel):
            words = [f"{k}={self._value(v)}" for k, v in self._chosen(value).items()]
            return self._call(type(value), words)
        if isinstance(value, list):
            items = [self._value(v) for v in value]
            # A trailing comma makes the formatter put one item on each line.
            nested = any(isinstance(v, BaseModel | list | dict) for v in value)
            return f"[{', '.join(items)}{',' if nested else ''}]"
        if isinstance(value, dict):
            pairs = (f"{k!r}: {self._value(v)}," for k, v in value.items())
            return f"{{{''.join(pairs)}}}"
        return repr(value)


class DraftWriter:
    """Turn one sample into the text of a gallery example.

    Attributes:
        key: The sample, such as ``"bar/happiness-scores"``.
        folder: The sample folder.
        name: The sample name.
    """

    def __init__(self, key: str) -> None:
        """Check that the sample exists.

        Args:
            key: The sample, such as ``"bar/happiness-scores"``.

        Returns:
            None.

        Raises:
            DraftError: If there is no such sample, or it has no table.

        Example:
            >>> DraftWriter("bar/happiness-scores").name
            'happiness-scores'
        """
        folder, _, name = key.partition("/")
        if folder not in SAMPLE_CLASSES or name not in sample_names(folder):
            raise DraftError(f"there is no sample {key!r} (use folder/name)")
        if not (SAMPLES_DIR / f"{key}.csv").exists():
            raise DraftError(
                f"{key} has no table (a locator map has markers); write its example "
                "by hand"
            )
        self.key = key
        self.folder = folder
        self.name = name

    def load(self) -> BaseChart:
        """Load the sample into its chart class.

        Returns:
            The chart.

        Example:
            >>> DraftWriter("area/tate").load()  # doctest: +SKIP
        """
        metadata, table = load_sample(self.folder, self.name)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return build_chart(SAMPLE_CLASSES[self.folder], metadata, table)

    def draft(self) -> str:
        """Write the whole example.

        Returns:
            The text of the Python file.

        Raises:
            DraftError: If the chart cannot be written as code.

        Example:
            >>> DraftWriter("area/tate").draft()  # doctest: +SKIP
        """
        chart = self.load()
        table = (SAMPLES_DIR / f"{self.key}.csv").read_text(encoding="utf-8")
        lines = [
            self._header(chart.title),
            "",
            "import pandas as pd",
            "",
            "import datawrapper as dw",
            "",
            *DataReading(table, chart).code(f"{SAMPLE_URL}/{self.key}.csv"),
            "",
            CodeWriter(chart).chart_call(),
            "",
            "chart.create()",
            "",
        ]
        return self._format("\n".join(lines))

    def _header(self, title: str) -> str:
        """Write the docstring at the top of the example.

        Args:
            title: The chart's title, which may hold HTML.

        Returns:
            The docstring, with its quotes.

        Example:
            >>> DraftWriter("area/tate")._header("<b>A</b>").splitlines()[0]
            '\"\"\"A'
        """
        plain = re.sub(r"<br\s*/?>", " ", title)
        plain = html.unescape(re.sub(r"<[^>]*>", "", plain))
        plain = " ".join(plain.split()) or "TODO: title"
        plain = plain.replace("\\", "\\\\").replace('"""', "'''")
        chart_id = original_id(self.key)
        address = f"https://datawrapper.dwcdn.net/{chart_id}/" if chart_id else "TODO"
        return (
            f'"""{plain}\n\n'
            "TODO: say what the chart shows and which feature it demonstrates.\n\n"
            f'Original: {address}\nShows: TODO\n"""'
        )

    def _format(self, code: str) -> str:
        """Run ``ruff format`` on the draft, if ruff is installed.

        Args:
            code: The unformatted Python.

        Returns:
            The formatted code, or ``code`` unchanged when ruff is not found.

        Raises:
            DraftError: If ruff cannot read the code.

        Example:
            >>> DraftWriter("area/tate")._format("a=1")  # doctest: +SKIP
        """
        beside = Path(sys.executable).with_name("ruff")
        ruff = str(beside) if beside.exists() else shutil.which("ruff")
        if not ruff:
            return code
        done = subprocess.run(  # noqa: S603
            [ruff, "format", "-"],
            input=code,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=ROOT,
            check=False,
        )
        if done.returncode:
            raise DraftError(f"ruff could not format it: {done.stderr.splitlines()[0]}")
        return done.stdout


def main(argv: list[str] | None = None, examples: Path = EXAMPLES) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.
        examples: The folder to write into.

    Returns:
        0, or 1 if any draft could not be written.

    Example:
        >>> main(["area/tate", "--stdout"])  # doctest: +SKIP
        0
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("names", nargs="+", help="samples, such as area/tate")
    parser.add_argument("--stdout", action="store_true", help="print, do not write")
    parser.add_argument("--force", action="store_true", help="replace existing files")
    args = parser.parse_args(argv)
    status = 0
    for key in args.names:
        try:
            writer = DraftWriter(key)
            path = examples / writer.folder / f"{writer.name}.py"
            if not args.stdout and not args.force and path.exists():
                print(f"{key}: {path} already exists; use --force", file=sys.stderr)
                status = 1
                continue
            text = writer.draft()
        except DraftError as error:
            print(f"{key}: {error}", file=sys.stderr)
            status = 1
            continue
        if args.stdout:
            print(text, end="")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
    return status


if __name__ == "__main__":
    sys.exit(main())
