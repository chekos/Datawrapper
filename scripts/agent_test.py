"""Test how well AI agents can use this library, with the same ten requests each time.

People ask AI tools for charts, and the tools learn the library from its descriptions,
its errors and ``AI_GUIDE.md``. This shows whether a change made that easier or harder.
It takes three steps:

1. ``prepare`` makes a folder for each request, with the request, its data and a fresh
   installation of the library beside them.
2. Any AI tool answers each request in a new conversation, by writing ``chart.py``.
   ``README.md`` in the prepared folder says how to ask.
3. ``grade`` runs every ``chart.py`` with a pretend Datawrapper and says what is wrong.

Usage::

    uv run python scripts/agent_test.py prepare /tmp/agents
    uv run python scripts/agent_test.py prepare /tmp/agents --testpypi 3.0.0rc4
    uv run python scripts/agent_test.py grade /tmp/agents

It needs no Datawrapper token, uses no credits and publishes nothing. It never runs in
CI, because the answers come from an AI tool and differ from one run to the next.
Grading runs code that an AI wrote, without any of your environment variables but with
your files in reach, so read the answers first if you do not trust where they came from.

The numbers in the requests are made up.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    import pandas as pd

    from datawrapper.charts.base import BaseChart

ROOT = Path(__file__).resolve().parent.parent
REQUESTS = Path(__file__).resolve().parent / "agent_requests"


@dataclass(frozen=True)
class Answer:
    """The chart an agent made, with the parts the expectations look at.

    Attributes:
        chart: The chart ``create()`` was called on.

    Examples:
        >>> import datawrapper as dw
        >>> answer = Answer(
        ...     dw.BarChart(title="Trips", data=[{"City": "Rome", "Trips": 5}])
        ... )
        >>> list(answer.table.columns)
        ['City', 'Trips']
    """

    chart: BaseChart

    @property
    def table(self) -> pd.DataFrame:
        """The data as it would be uploaded.

        Returns:
            The table, with every cell as text.

        Examples:
            >>> import datawrapper as dw
            >>> Answer(dw.BarChart(title="x", data=[{"a": 1}])).table["a"].tolist()
            ['1']
        """
        import pandas as pd

        return pd.read_csv(StringIO(self.chart.serialize_data() or "none"), dtype=str)

    @property
    def text(self) -> str:
        """Everything that would be sent about the chart except its data.

        Returns:
            The settings as JSON.

        Examples:
            >>> import datawrapper as dw
            >>> '"title": "Trips"' in Answer(dw.BarChart(title="Trips")).text
            True
        """
        return json.dumps(self.chart.serialize_model(), default=str)

    # The settings are of many kinds, and each expectation knows which one it reads.
    def setting(self, name: str) -> Any:  # noqa: ANN401
        """Give one of the chart's settings.

        Args:
            name: The setting's Python name.

        Returns:
            Its value, or ``None`` when the class has no such setting.

        Examples:
            >>> import datawrapper as dw
            >>> Answer(dw.BarChart(title="Trips")).setting("title")
            'Trips'
        """
        return getattr(self.chart, name, None)

    def numbers(self, column: str) -> list[float]:
        """Give the numbers in a column.

        Args:
            column: The column's name.

        Returns:
            The numbers. Empty when the column is missing or holds other text.

        Examples:
            >>> import datawrapper as dw
            >>> answer = Answer(dw.BarChart(title="x", data=[{"a": "$5", "b": 5}]))
            >>> answer.numbers("a"), answer.numbers("b")
            ([], [5.0])
        """
        try:
            return [float(cell) for cell in self.table[column]]
        except (KeyError, ValueError):
            return []

    def largest(self, setting: str) -> float | None:
        """Give the largest number in the column that a setting names.

        An agent may rename a column, so its numbers show better than its name
        whether the setting names the right one.

        Args:
            setting: The setting's Python name, such as ``"x_column"``.

        Returns:
            The number, or ``None`` when the setting names no column of numbers.

        Examples:
            >>> import datawrapper as dw
            >>> data = [{"a": 1, "b": 5}, {"a": 2, "b": 4}]
            >>> answer = Answer(dw.ScatterPlot(title="x", data=data, x_column="b"))
            >>> answer.largest("x_column"), answer.largest("size_column")
            (5.0, None)
        """
        return max(self.numbers(self.setting(setting) or ""), default=None)

    def color_of(self, column: str) -> str | None:
        """Give the color of a line.

        Args:
            column: The line's column.

        Returns:
            The color as text, or ``None`` when it has none of its own.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(
            ...     title="x", lines=[dw.Line(column="a", color="red")]
            ... )
            >>> Answer(chart).color_of("a")
            'red'
        """
        for line in self.setting("lines") or []:
            values = line if isinstance(line, dict) else line.model_dump()
            if values.get("column") == column and values.get("color") is not None:
                return str(values["color"])
        color = (self.setting("color_category") or {}).get(column)
        return None if color is None else str(color)


@dataclass(frozen=True)
class AgentRequest:
    """One chart to ask for, and what a good answer has.

    The words of the request are in ``agent_requests/<name>.md``, and its data, if it
    has any, in ``agent_requests/<name>.csv``.

    Attributes:
        name: The request's name, which is also its folder.
        charts: The chart classes that suit it.
        expects: What the chart must have. Each key completes the sentence "It should".

    Examples:
        >>> request = AgentRequest("price-bars", ("BarChart",), {"have data": bool})
        >>> "most expensive first" in request.words
        True
    """

    name: str
    charts: tuple[str, ...]
    expects: dict[str, Callable[[Answer], object]] = field(default_factory=dict)

    @property
    def words(self) -> str:
        """What the agent is asked.

        Returns:
            The text of the request.

        Examples:
            >>> "Hamburg" in AgentRequest("harbor-locator", ("LocatorMap",)).words
            True
        """
        return (REQUESTS / f"{self.name}.md").read_text(encoding="utf-8")

    @property
    def data(self) -> Path | None:
        """The file with the data.

        Returns:
            Its path, or ``None`` when the request has no data.

        Examples:
            >>> AgentRequest("harbor-locator", ("LocatorMap",)).data is None
            True
        """
        path = REQUESTS / f"{self.name}.csv"
        return path if path.is_file() else None

    def judge(self, chart: BaseChart) -> list[str]:
        """Compare a chart with what was asked.

        Args:
            chart: The chart the agent made.

        Returns:
            What is wrong with it. Empty for a good chart.

        Examples:
            >>> import datawrapper as dw
            >>> AgentRequest("price-bars", ("BarChart",)).judge(dw.PieChart(title="x"))[
            ...     0
            ... ]
            'It is a PieChart, and the request calls for BarChart.'
        """
        kind = type(chart).__name__
        if kind not in self.charts:
            return [f"It is a {kind}, and the request calls for {self._charts()}."]
        answer = Answer(chart)
        found = [
            f"It should {what}."
            for what, holds in self.expects.items()
            if not holds(answer)
        ]
        return found + [f"check() says {problem}" for problem in chart.check()]

    def _charts(self) -> str:
        """Write the suitable chart classes as part of a sentence.

        Returns:
            The names.

        Examples:
            >>> AgentRequest("x", ("LineChart", "AreaChart"))._charts()
            'LineChart or AreaChart'
        """
        return " or ".join(self.charts)


def is_gray(color: str | None) -> bool:
    """Say whether a color is a shade of gray.

    Args:
        color: The color, such as ``"#999999"`` or ``"lightgray"``.

    Returns:
        ``True`` for a gray. ``False`` for other colors and for ``None``.

    Examples:
        >>> is_gray("#a0a2a5"), is_gray("silver"), is_gray("#c71e1d"), is_gray(None)
        (True, True, False, False)
    """
    text = (color or "").lower()
    if re.fullmatch("#[0-9a-f]{3}", text):
        text = "#" + "".join(2 * letter for letter in text[1:])
    if re.fullmatch("#[0-9a-f]{6}", text):
        parts = [int(text[start : start + 2], 16) for start in (1, 3, 5)]
        return max(parts) - min(parts) < 24
    return "gray" in text or "grey" in text or text == "silver"


ASKED: list[AgentRequest] = [
    AgentRequest(
        "town-lines",
        ("LineChart",),
        {
            "have one column for each town": lambda a: (
                {
                    "Riverton",
                    "Lakeside",
                    "Hillview",
                }
                <= set(a.table.columns)
            ),
            "have one row for each month": lambda a: len(a.table) == 12,
            "give Riverton a strong color": lambda a: (
                a.color_of("Riverton") and not is_gray(a.color_of("Riverton"))
            ),
            "make the other towns gray": lambda a: (
                is_gray(a.color_of("Lakeside")) and is_gray(a.color_of("Hillview"))
            ),
            "name the source": lambda a: "Regional Labor Office" in a.text,
        },
    ),
    AgentRequest(
        "price-bars",
        ("BarChart",),
        {
            "have the prices as numbers": lambda a: (
                max(a.numbers(a.table.columns[1]), default=0) == 1899
            ),
            "show dollars": lambda a: "$" in a.text,
            "put the most expensive item first": lambda a: (
                not a.setting("reverse_order")
                and (a.setting("sort_bars") or a.numbers(a.table.columns[1])[0] == 1899)
            ),
        },
    ),
    AgentRequest(
        "energy-columns",
        ("StackedColumnChart",),
        {
            "have one column of data for each year": lambda a: (
                {"2021", "2025"} <= {str(name)[:4] for name in a.table.columns}
            ),
            "have one row for each source": lambda a: (
                set(a.table.iloc[:, 0]) == {"Coal", "Gas", "Wind", "Solar"}
            ),
            "name the unit": lambda a: "terawatt" in a.text.lower(),
        },
    ),
    AgentRequest(
        "income-scatter",
        ("ScatterPlot",),
        {
            "put income on the horizontal axis": lambda a: (
                a.largest("x_column") == 61000
            ),
            "put life expectancy on the vertical axis": lambda a: (
                a.largest("y_column") == 83.0
            ),
            "size the dots by population": lambda a: a.largest("size_column") == 120,
            "color the dots by region": lambda a: (
                a.setting("color_column") in a.table
                and set(a.table[a.setting("color_column")])
                == {"North", "South", "East"}
            ),
        },
    ),
    AgentRequest(
        "state-map",
        ("ChoroplethMap",),
        {
            # This base map has no key for the numeric codes.
            "turn the codes into names or abbreviations": lambda a: (
                a.table[a.setting("key_column") or a.table.columns[0]][0]
                in ("Alabama", "AL", "Ala.")
            ),
            "use a map of the states": lambda a: (
                "states" in (a.setting("basemap") or "")
            ),
            "say which key the map is matched on": lambda a: a.setting("basemap_key"),
            "have a color key with a title or labels": lambda a: a.setting(
                "color_legend"
            ),
        },
    ),
    AgentRequest(
        "city-symbols",
        ("SymbolMap",),
        {
            "use a map of the world": lambda a: "world" in (a.setting("basemap") or ""),
            "size the circles by visitors": lambda a: (
                "isitors" in (a.setting("size_column") or "")
            ),
            "have the places' columns": lambda a: (
                a.setting("latitude_column") and a.setting("longitude_column")
            ),
            "write columns in the tooltip the way Datawrapper reads them": lambda a: (
                "{{ city }}"
                in f"{a.setting('tooltip_title')} {a.setting('tooltip_body')}"
            ),
        },
    ),
    AgentRequest(
        "school-table",
        ("TableChart",),
        {
            "be searchable": lambda a: a.setting("searchable"),
            "be sorted by students, largest first": lambda a: (
                a.setting("sort_direction") == "desc"
                if a.setting("sort_table") and a.setting("sort_by") == "Students"
                else not (a.setting("sort_table") and a.setting("sort_by"))
                and a.numbers("Students") == sorted(a.numbers("Students"), reverse=True)
            ),
            "show dollars": lambda a: "$" in a.text,
            "shade the change since 2020": lambda a: any(
                column.heatmap and column.column.startswith("Change")
                for column in a.setting("columns")
            ),
        },
    ),
    AgentRequest(
        "share-bars",
        ("BarChart",),
        {
            "multiply the shares by 100": lambda a: (
                max(a.numbers(a.table.columns[1]), default=0) > 1
                or re.search(r'"number-divisor": "?-2', a.text)
            ),
            "show a percent sign": lambda a: "%" in a.text,
            "keep the order of the file": lambda a: (
                not a.setting("sort_bars")
                and not a.setting("reverse_order")
                and a.table.iloc[0, 0] == "18 to 24"
            ),
        },
    ),
    AgentRequest(
        "strike-notes",
        ("LineChart",),
        {
            "shade June to August 2024": lambda a: (
                a.setting("range_annotations") and "2024-06" in a.text.replace("/", "-")
            ),
            "have the note about the tram": lambda a: "New tram line opens" in a.text,
        },
    ),
    AgentRequest(
        "harbor-locator",
        ("LocatorMap",),
        {
            "have two markers": lambda a: len(a.setting("markers")) >= 2,
            "name both places": lambda a: (
                "Elbphilharmonie" in str(a.chart.serialize_data())
                and "tation" in str(a.chart.serialize_data())
            ),
        },
    ),
]


@dataclass(frozen=True)
class Grade:
    """How one request went.

    Attributes:
        name: The request.
        problems: What was wrong. Empty for a good answer.

    Examples:
        >>> print(Grade("price-bars", []))
        ok      price-bars
    """

    name: str
    problems: list[str]

    def __str__(self) -> str:
        """Write the grade for the report.

        Returns:
            One line, and one more for each problem.

        Examples:
            >>> print(Grade("price-bars", ["It has no data."]))
            WRONG   price-bars
                    - It has no data.
        """
        first = f"{'WRONG' if self.problems else 'ok':<8}{self.name}"
        return "\n".join(
            [first, *(f"        - {problem}" for problem in self.problems)]
        )


@dataclass(frozen=True)
class PretendDatawrapper:
    """Runs an agent's script without sending anything, and notes what it sent.

    Attributes:
        created: Each new chart, as it was when it was last saved.
        published: The charts ``publish()`` was called on.

    Examples:
        >>> PretendDatawrapper().created
        []
    """

    created: list[BaseChart] = field(default_factory=list)
    published: list[BaseChart] = field(default_factory=list)

    #: Stands in for the chart's own picture. It is only the start of a PNG file.
    PICTURE: ClassVar[bytes] = b"\x89PNG\r\n\x1a\n"

    def run(self, script: Path) -> list[str]:
        """Run a script and say what went wrong.

        Args:
            script: The ``chart.py`` an agent wrote.

        Returns:
            The problems. ``created`` then holds the charts.

        Examples:
            >>> PretendDatawrapper().run(Path("nowhere/chart.py"))
            ['There is no chart.py.']
        """
        if not script.is_file():
            return ["There is no chart.py."]
        from datawrapper.charts.base import BaseChart

        def create(chart: BaseChart, *_args: object, **_options: object) -> BaseChart:
            chart.chart_id = f"fake{len(self.created)}"
            # A copy, because changes made after the last save never reach Datawrapper.
            self.created.append(chart.model_copy(deep=True))
            return chart

        def publish(chart: BaseChart, *_args: object, **_options: object) -> BaseChart:
            self.published.append(chart)
            return chart

        def update(chart: BaseChart, *_args: object, **_options: object) -> BaseChart:
            for place, saved in enumerate(self.created):
                if saved.chart_id == chart.chart_id:
                    self.created[place] = chart.model_copy(deep=True)
            return chart

        def picture(*_args: object, **_options: object) -> bytes:
            return self.PICTURE

        pretend: dict[str, Callable[..., object]] = {
            "create": create,
            "publish": publish,
            "update": update,
            "export_png": picture,
            "export_pdf": picture,
            "export_svg": picture,
        }
        real = {name: getattr(BaseChart, name) for name in pretend}
        for name, stand_in in pretend.items():
            setattr(BaseChart, name, stand_in)
        try:
            runpy.run_path(str(script), run_name="__main__")
        except Exception as error:  # noqa: BLE001 - whatever the agent's code raises
            return [f"chart.py stopped with {type(error).__name__}: {error}"]
        finally:
            for name, method in real.items():
                setattr(BaseChart, name, method)
        problems = []
        if len(self.created) != 1:
            problems.append(f"It called create() {len(self.created)} times, not once.")
        if self.published:
            problems.append("It published the chart, which nobody asked for.")
        return problems


@dataclass(frozen=True)
class Workspace:
    """The folder where the requests are answered.

    Attributes:
        path: The folder.

    Examples:
        >>> Workspace(Path("/tmp/agents")).python.name
        'python'
    """

    path: Path

    #: What every request says after the words of its own
    RULES: ClassVar[str] = """
## How to answer

- Write one script, `chart.py`, in this folder. It makes the chart and sends it to
  Datawrapper with the Python library `datawrapper`. Do not publish the chart.
- The library is installed for `../python/bin/python`. Read what comes with it to learn how
  it works. Do not use other documentation, and do not look in the other folders.
- There is no Datawrapper token here, so sending the chart will fail. Do not look for one.
  Finish when you believe the script would work for someone with a token.
"""

    #: What the person or agent that starts the others reads
    README: ClassVar[str] = """# Ten chart requests for AI agents

Each folder has a `REQUEST.md`. Start one new agent, without any earlier conversation, for
each of them, with these words and nothing more:

> Do what REQUEST.md in this folder asks: <the folder>

Do not help, hint or correct. Then run this in the library's repository:

    uv run python scripts/agent_test.py grade <this folder>
"""

    @property
    def python(self) -> Path:
        """The Python that has the library.

        Returns:
            Its path.

        Examples:
            >>> str(Workspace(Path("/tmp/agents")).python)
            '/tmp/agents/python/bin/python'
        """
        return self.path / "python" / "bin" / "python"

    def prepare(self, testpypi: str | None = None) -> None:
        """Make the folders and install the library.

        Args:
            testpypi: A version to take from TestPyPI. ``None`` for this checkout.

        Returns:
            None.

        Raises:
            SystemExit: If the folder exists and is not empty.

        Examples:
            >>> Workspace(Path("/tmp/agents")).prepare("3.0.0rc4")  # doctest: +SKIP
        """
        if self.path.exists() and any(self.path.iterdir()):
            raise SystemExit(f"{self.path} is not empty. Give a new folder.")
        for request in ASKED:
            folder = self.path / request.name
            folder.mkdir(parents=True)
            text = f"{request.words}{self.RULES}"
            (folder / "REQUEST.md").write_text(text, encoding="utf-8")
            if request.data:
                shutil.copy(request.data, folder / "data.csv")
        (self.path / "README.md").write_text(self.README, encoding="utf-8")
        package = [str(ROOT)]
        if testpypi:
            package = [
                *("--index-url", "https://test.pypi.org/simple/"),
                *("--extra-index-url", "https://pypi.org/simple/"),
                *("--index-strategy", "unsafe-best-match", "--prerelease", "allow"),
                f"datawrapper=={testpypi}",
            ]
        folder = str(self.python.parent.parent)
        install = ["uv", "pip", "install", "-q", "--python", str(self.python)]
        subprocess.run(["uv", "venv", "-q", folder], check=True)  # noqa: S603, S607
        subprocess.run([*install, *package], check=True)  # noqa: S603
        # An agent that runs its script must never reach a real account.
        (libraries,) = Path(folder).glob("lib/python*/site-packages")
        (libraries / "sitecustomize.py").write_text(
            'import os\n\nos.environ.pop("DATAWRAPPER_ACCESS_TOKEN", None)\n',
            encoding="utf-8",
        )

    def grade(self) -> list[Grade]:
        """Grade every answer, each in a process of its own.

        Returns:
            The grades, in the order of the requests.

        Examples:
            >>> Workspace(Path("/tmp/agents")).grade()  # doctest: +SKIP
        """
        return [self._grade_one(request) for request in ASKED]

    def _grade_one(self, request: AgentRequest) -> Grade:
        """Grade one answer without passing on any environment variables.

        Args:
            request: The request to grade.

        Returns:
            The grade.

        Examples:
            >>> Workspace(Path("/tmp/agents"))._grade_one(ASKED[0])  # doctest: +SKIP
        """
        script = [str(self.python.absolute()), str(Path(__file__).resolve())]
        try:
            done = subprocess.run(  # noqa: S603
                [*script, "judge", request.name],
                cwd=self.path / request.name,
                env={"PATH": os.defpath},
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return Grade(request.name, ["chart.py ran for more than two minutes."])
        last = done.stdout.strip().rsplit("\n", 1)[-1]
        if done.returncode or not last.startswith("["):
            return Grade(
                request.name, [f"Grading failed: {done.stderr.strip()[-300:]}"]
            )
        return Grade(request.name, json.loads(last))


def judge_here(name: str) -> list[str]:
    """Judge the ``chart.py`` in the current folder.

    Args:
        name: The request it answers.

    Returns:
        What is wrong with it.

    Examples:
        >>> judge_here("price-bars")
        ['There is no chart.py.']
    """
    (request,) = (request for request in ASKED if request.name == name)
    pretend = PretendDatawrapper()
    problems = pretend.run(Path("chart.py").absolute())
    if pretend.created:
        problems += request.judge(pretend.created[0])
    return problems


def main(arguments: list[str] | None = None) -> int:
    """Run the command.

    Args:
        arguments: What was typed after the script's name. ``None`` reads it from the
            command line.

    Returns:
        ``0``, or ``1`` when an answer is wrong.

    Examples:
        >>> main(["grade", "/tmp/agents"])  # doctest: +SKIP
        0
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    steps = parser.add_subparsers(dest="step", required=True)
    prepare = steps.add_parser("prepare", help="Make the folders with the requests.")
    prepare.add_argument("folder", type=Path)
    prepare.add_argument(
        "--testpypi", metavar="VERSION", help="Use a release candidate."
    )
    grade = steps.add_parser("grade", help="Grade the answers.")
    grade.add_argument("folder", type=Path)
    judge = steps.add_parser("judge", help="Used by grade: judge the current folder.")
    judge.add_argument("name")
    given = parser.parse_args(arguments)

    if given.step == "judge":
        print(json.dumps(judge_here(given.name)))
        return 0
    workspace = Workspace(given.folder)
    if given.step == "prepare":
        workspace.prepare(given.testpypi)
        print(f"Ready. Read {workspace.path / 'README.md'} next.")
        return 0
    grades = workspace.grade()
    print(*grades, sep="\n")
    good = sum(not grade.problems for grade in grades)
    print(f"\n{good} of {len(grades)} answers are good.")
    return int(good < len(grades))


if __name__ == "__main__":
    sys.exit(main())
