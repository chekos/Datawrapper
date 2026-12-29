"""Every registered chart class must come with the files and tests the project expects.

The checks here are discovered from the registry (``datawrapper.charts.registry``,
through ``tests/registry.py``). Add a class there and each check below starts
running for it with no further edits. A failing message says plainly what to add.

Gaps that already existed when the checks were written are listed in the
``GRANDFATHERED_*`` tables below, each with a reason. The tables may only get
shorter: a stale entry (the gap was fixed) fails, so it has to be deleted.
New classes get no exceptions.
"""

from __future__ import annotations

import inspect
import json
import re
import sys
from pathlib import Path

import pytest

import datawrapper
import datawrapper.charts
from datawrapper.charts.registry import CHART_CLASSES
from tests.integration import test_all_fields_roundtrip, test_roundtrip_samples
from tests.registry import ENTRIES, REPO_ROOT, ChartEntry
from tests.type_checking import test_type_rules
from tests.unit.test_api_docs_cover_exports import documented_names
from tests.unit.test_doctest_inventory import (
    TESTED,
    _modules_with_examples,
    _read_paths,
)
from tests.utils.roundtrip import DATA_SUFFIXES, load_sample, sample_names

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_doc_examples as cde

MIN_SAMPLES = 4
"""How many real sample charts a new class needs."""

SIMPLE_EXAMPLE = "A simple example"
"""The heading of the short example that opens every chart docs page."""

REQUIRED_DOCS_HEADINGS = (SIMPLE_EXAMPLE, "The data", "Key settings", "Reference")
"""Section headings every chart docs page has."""

IOWA_COUNTIES = (
    "https://raw.githubusercontent.com/chekos/Datawrapper/main/docs/data/"
    "iowa-counties.csv"
)
"""The only file a simple example may read, for charts that show all 99 counties."""

SIMPLE_EXAMPLE_MAX_LINES = 20
"""The most code lines (blank lines not counted) the simple example may have.

The docs ask for about 15; 20 is the point where the check fails.
"""

GRANDFATHERED_SAMPLE_COUNTS: dict[str, tuple[int, str]] = {
    "BarChart": (
        2,
        "Only two bar samples were captured; add more and delete this entry.",
    ),
    "ElectionDonutChart": (
        2,
        "Datawrapper publishes only two election donuts on its own help pages "
        "(approved by the maintainer); add more if it ever publishes them and "
        "delete this entry.",
    ),
    "ColumnChart": (
        3,
        "Only three column samples were captured; add one more and delete this entry.",
    ),
}
"""Existing classes with fewer than ``MIN_SAMPLES`` samples: class name to (count today, reason)."""

GRANDFATHERED_MISSING_CSV: dict[str, str] = {}
"""Samples with no ``.csv`` beside them: ``folder/name`` to reason."""

GRANDFATHERED_PLACEHOLDER_TABLE: dict[str, str] = {}
"""Samples whose data is still the ``"0-0"`` placeholder: ``folder/name`` to reason."""

GRANDFATHERED_NO_DOCS_SECTIONS: dict[str, tuple[str, ...]] = {}
"""Docs pages missing a required heading: class name to the headings it lacks."""

GRANDFATHERED_NO_TYPE_TEST: dict[str, str] = {}
"""Classes the type-checking test does not cover: class name to reason."""

ALL_GRANDFATHERED = {
    "sample counts": GRANDFATHERED_SAMPLE_COUNTS,
    "missing CSV files": GRANDFATHERED_MISSING_CSV,
    "placeholder tables": GRANDFATHERED_PLACEHOLDER_TABLE,
    "docs sections": GRANDFATHERED_NO_DOCS_SECTIONS,
    "type-checking": GRANDFATHERED_NO_TYPE_TEST,
}
"""Every table above, so the ratchet tests can count and check them."""

ENTRY_IDS = [e.name for e in ENTRIES]

HEADING = re.compile(r"^## (.+?)\s*$", re.MULTILINE)
CODE_BLOCK = re.compile(r"^```python\s*$\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)


def simple_example_problems(text: str) -> list[str]:
    """List what is wrong with the "A simple example" section of a docs page.

    Args:
        text: The Markdown text of a chart docs page.

    Returns:
        Plain sentences saying what to fix. Empty if the section is fine. If the
        heading is missing, the list is empty, because the required headings
        check reports that on its own.

    Example:
        >>> page = "# T\\n\\n## A simple example\\n\\n```python\\nx = 1\\n```\\n"
        >>> simple_example_problems(page)
        []
    """
    headings = HEADING.findall(text)
    if SIMPLE_EXAMPLE not in headings:
        return []
    problems = []
    if headings[0] != SIMPLE_EXAMPLE:
        problems.append(
            f"'## {SIMPLE_EXAMPLE}' must be the first '##' heading on the page, "
            f"but '## {headings[0]}' comes first. Move the section up, right after "
            "the title and a one-sentence description."
        )
    start = text.index(f"## {SIMPLE_EXAMPLE}")
    following = HEADING.search(text, start + 3)
    section = text[start : following.start() if following else len(text)]
    blocks = CODE_BLOCK.findall(section)
    if len(blocks) != 1:
        problems.append(
            f"The '{SIMPLE_EXAMPLE}' section has {len(blocks)} Python code blocks "
            "but needs exactly one."
        )
        return problems
    code = blocks[0]
    lines = [line for line in code.splitlines() if line.strip()]
    if len(lines) > SIMPLE_EXAMPLE_MAX_LINES:
        problems.append(
            f"The simple example has {len(lines)} lines of code; keep it to about "
            f"15 and never more than {SIMPLE_EXAMPLE_MAX_LINES}. Move extra "
            "settings to a gallery example (docs/gallery/examples/)."
        )
    rest = re.sub(rf'pd\.read_csv\(\s*"{re.escape(IOWA_COUNTIES)}"', "", code, count=1)
    if "http" in rest or "read_csv" in rest:
        problems.append(
            "The simple example must not download or read a file (no 'http' and no "
            "'read_csv'). Write a few rows of data inline as a pandas DataFrame. The "
            f"one exception is the shared table of Iowa's 99 counties, {IOWA_COUNTIES}"
        )
    return problems


def _all_samples() -> list[tuple[ChartEntry, str]]:
    """List every sample of every registered class.

    Returns:
        Pairs of the class entry and the sample name.

    Example:
        ``("BarChart", "happiness-scores")`` is among them.
    """
    return [(e, name) for e in ENTRIES for name in sample_names(e.sample_folder)]


SAMPLES = _all_samples()
SAMPLE_IDS = [f"{e.sample_folder}/{name}" for e, name in SAMPLES]


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_registered_under_its_own_type(entry: ChartEntry) -> None:
    """The type string in the registry is the one the class accepts."""
    entry.chart_class._validate_chart_type(entry.chart_type)


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_has_a_sample_folder(entry: ChartEntry) -> None:
    """Each class has a folder of real chart exports to round trip."""
    assert entry.sample_dir.is_dir(), (
        f"{entry.name} has no sample folder. Add real chart exports in "
        f"tests/samples/{entry.sample_folder}/ (see tests/samples/README.md)."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_has_enough_samples(entry: ChartEntry) -> None:
    """New classes need at least four samples; old ones keep their current count."""
    count = len(sample_names(entry.sample_folder))
    if entry.name in GRANDFATHERED_SAMPLE_COUNTS:
        today, _reason = GRANDFATHERED_SAMPLE_COUNTS[entry.name]
        assert count < MIN_SAMPLES, (
            f"{entry.name} now has {count} samples, enough to pass. Delete its entry "
            "from GRANDFATHERED_SAMPLE_COUNTS in tests/unit/test_chart_class_contract.py."
        )
        assert count >= today, (
            f"{entry.name} lost samples: it had {today} and has {count}. "
            "Restore them; the count may only go up."
        )
        return
    assert count >= MIN_SAMPLES, (
        f"{entry.name} has {count} samples in tests/samples/{entry.sample_folder}/ "
        f"but needs at least {MIN_SAMPLES}. Add more real chart exports, each with "
        "a .json capture and a .csv table."
    )


@pytest.mark.parametrize(("entry", "name"), SAMPLES, ids=SAMPLE_IDS)
def test_sample_has_a_csv_beside_it(entry: ChartEntry, name: str) -> None:
    """Every sample JSON has its data beside it: a .csv table or .markers file."""
    key = f"{entry.sample_folder}/{name}"
    exists = any(
        (entry.sample_dir / f"{name}{suffix}").exists() for suffix in DATA_SUFFIXES
    )
    if key in GRANDFATHERED_MISSING_CSV:
        assert not exists, (
            f"{key} now has a CSV. Delete its entry from GRANDFATHERED_MISSING_CSV "
            "in tests/unit/test_chart_class_contract.py."
        )
        return
    assert exists, (
        f"tests/samples/{key}.json has no table beside it. Add "
        f"tests/samples/{key}.csv with the chart's real data."
    )


@pytest.mark.parametrize(("entry", "name"), SAMPLES, ids=SAMPLE_IDS)
def test_sample_has_a_real_table(entry: ChartEntry, name: str) -> None:
    """The table a sample loads is real data, not the "0-0" placeholder or empty."""
    key = f"{entry.sample_folder}/{name}"
    _, table = load_sample(entry.sample_folder, name)
    if (entry.sample_dir / f"{name}.markers").exists():
        is_real = bool(json.loads(table)["markers"])
    else:
        is_real = table.strip() != "0-0" and len(table.strip().splitlines()) >= 2
    if key in GRANDFATHERED_PLACEHOLDER_TABLE:
        assert not is_real, (
            f"{key} now has a real table. Delete its entry from "
            "GRANDFATHERED_PLACEHOLDER_TABLE in tests/unit/test_chart_class_contract.py."
        )
        return
    assert is_real, (
        f"{key} has no real data table (it is empty or the placeholder '0-0'). "
        f"Add tests/samples/{key}.csv with a header row and at least one data row."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_in_the_round_trip_tests(entry: ChartEntry) -> None:
    """The sample and all-fields round-trip tests include every registered class."""
    assert (
        test_roundtrip_samples.CHART_CLASSES.get(entry.sample_folder)
        is entry.chart_class
    ), (
        f"{entry.name} is missing from tests/integration/test_roundtrip_samples.py. "
        "That test must read its classes from tests/registry.py."
    )
    assert entry.chart_class in test_all_fields_roundtrip.CHART_CLASSES, (
        f"{entry.name} is missing from tests/integration/test_all_fields_roundtrip.py. "
        "That test must read its classes from tests/registry.py."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_has_a_docs_page(entry: ChartEntry) -> None:
    """Each class has a user-guide page with the standard sections."""
    page: Path = entry.docs_page
    assert page.is_file(), (
        f"{entry.name} has no docs page. Add "
        f"docs/user-guide/charts/{page.name} with the sections "
        + ", ".join(f'"{h}"' for h in REQUIRED_DOCS_HEADINGS)
        + " (copy an existing page), and list it in the docs table of contents."
    )
    headings = set(
        re.findall(r"^## (.+?)\s*$", page.read_text(encoding="utf-8"), re.MULTILINE)
    )
    missing = tuple(h for h in REQUIRED_DOCS_HEADINGS if h not in headings)
    lacks = GRANDFATHERED_NO_DOCS_SECTIONS.get(entry.name, ())
    assert missing == lacks, (
        f"docs/user-guide/charts/{page.name} should have exactly these sections "
        f"missing {lacks}, but is missing {missing}. Add a '## <name>' heading for "
        "each missing one, or update GRANDFATHERED_NO_DOCS_SECTIONS if you fixed one."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_docs_page_opens_with_a_short_simple_example(entry: ChartEntry) -> None:
    """The simple example is first, short, written inline and has no download."""
    page: Path = entry.docs_page
    problems = simple_example_problems(page.read_text(encoding="utf-8"))
    assert not problems, f"docs/user-guide/charts/{page.name}: " + " ".join(problems)


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_simple_example_is_run_by_the_docs_checker(entry: ChartEntry) -> None:
    """scripts/check_doc_examples.py runs the simple example; it is not skipped."""
    page: Path = entry.docs_page
    text = page.read_text(encoding="utf-8")
    assert f"## {SIMPLE_EXAMPLE}" in text, f"{page.name} has no '## {SIMPLE_EXAMPLE}'."
    line = text.count("\n", 0, text.index(f"## {SIMPLE_EXAMPLE}")) + 1
    outcomes = cde.check_file(page)
    ours = next(o for o in outcomes if o.block.line > line)
    assert ours.status in ("ran", "network"), (
        f"The simple example in docs/user-guide/charts/{page.name} was "
        f"{ours.status} by scripts/check_doc_examples.py ({ours.detail}). It must run "
        "offline as written: build the chart from inline data and end with chart.create()."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_in_the_api_reference(entry: ChartEntry) -> None:
    """Each class has an ``autoclass`` entry in docs/user-guide/api/."""
    assert entry.name in documented_names(), (
        f"{entry.name} has no page in docs/user-guide/api/charts/. "
        f"Copy another one, change it to '.. autoclass:: {entry.name}', and list it in "
        "docs/user-guide/api/chart-classes.rst."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_exported(entry: ChartEntry) -> None:
    """Each class is in ``datawrapper.__all__`` and ``datawrapper.charts.__all__``."""
    for package in (datawrapper, datawrapper.charts):
        assert entry.name in package.__all__, (
            f"{entry.name} is not in {package.__name__}.__all__. Import it in "
            f"{package.__name__.replace('.', '/')}/__init__.py and add it to __all__."
        )
        assert getattr(package, entry.name) is entry.chart_class


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_in_the_type_checking_tests(entry: ChartEntry) -> None:
    """The type-checking test covers every registered class by name."""
    if entry.name in GRANDFATHERED_NO_TYPE_TEST:
        assert entry.name not in test_type_rules.CHART_CLASSES
        return
    assert entry.name in test_type_rules.CHART_CLASSES, (
        f"{entry.name} is not covered by tests/type_checking/test_type_rules.py. "
        "That test must read its class names from tests/registry.py."
    )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_module_with_examples_is_in_the_doctest_list(entry: ChartEntry) -> None:
    """A class module with ``>>>`` examples is listed in tests/doctest_modules.txt."""
    module = Path(inspect.getfile(entry.chart_class)).resolve().relative_to(REPO_ROOT)
    path = module.as_posix()
    if path in _modules_with_examples():
        assert path in _read_paths(TESTED), (
            f"{path} has >>> examples but is not run in CI. Make them pass without "
            "network access, then add the path to tests/doctest_modules.txt."
        )


@pytest.mark.parametrize("entry", ENTRIES, ids=ENTRY_IDS)
def test_class_is_in_the_factory(entry: ChartEntry) -> None:
    """``get_chart`` maps the class's Datawrapper type to the class."""
    assert CHART_CLASSES[entry.chart_type] is entry.chart_class
    chart_type = entry.chart_class.model_fields["chart_type"].default
    assert chart_type == entry.chart_type, (
        f"{entry.name} is registered as {entry.chart_type!r} in "
        f"datawrapper/charts/registry.py but its chart_type default is {chart_type!r}."
    )


def test_no_class_is_registered_twice() -> None:
    """Each class appears once, so one class cannot hide another."""
    classes = list(CHART_CLASSES.values())
    assert len(classes) == len(set(classes))


def test_grandfather_tables_only_name_real_things() -> None:
    """Grandfather entries name classes and samples that still exist."""
    names = {e.name for e in ENTRIES}
    samples = set(SAMPLE_IDS)
    for table in (
        GRANDFATHERED_SAMPLE_COUNTS,
        GRANDFATHERED_NO_DOCS_SECTIONS,
        GRANDFATHERED_NO_TYPE_TEST,
    ):
        assert set(table) <= names, (
            f"Remove entries for classes that are gone: {set(table) - names}"
        )
    for table in (GRANDFATHERED_MISSING_CSV, GRANDFATHERED_PLACEHOLDER_TABLE):
        assert set(table) <= samples, (
            f"Remove entries for samples that are gone: {set(table) - samples}"
        )


GOOD_PAGE = """# Thing

One sentence.

## A simple example

Shows a thing.

```python
import pandas as pd
x = 1
```

## More examples

```python
y = 2
```

## The data
"""


def test_simple_example_rules_pass_a_good_page() -> None:
    """A page that follows the rules has no problems."""
    assert simple_example_problems(GOOD_PAGE) == []


def test_simple_example_must_be_the_first_section() -> None:
    """The heading in second place is reported."""
    page = GOOD_PAGE.replace("## A simple example", "## Intro\n\n## A simple example")
    [problem] = simple_example_problems(page)
    assert "first '##' heading" in problem


def test_simple_example_must_be_short() -> None:
    """More than 20 lines of code is reported; blank lines do not count."""
    code = "\n\n".join(f"x{i} = {i}" for i in range(20))
    page = GOOD_PAGE.replace("x = 1", code)
    [problem] = simple_example_problems(page)
    assert "21 lines" in problem
    ok = GOOD_PAGE.replace("x = 1", "\n\n".join(f"x{i} = {i}" for i in range(19)))
    assert simple_example_problems(ok) == []


def test_simple_example_rules_ignore_a_chart_embed_under_the_code() -> None:
    """A published-chart iframe (with a web address) after the code block is fine."""
    embed = (
        '<iframe src="https://datawrapper.dwcdn.net/abcde/1/"></iframe>'
        '<script type="text/javascript">var x = 1;</script>'
    )
    page = GOOD_PAGE.replace(
        "x = 1\n```\n", f"x = 1\n```\n\nThe chart this code makes:\n\n{embed}\n", 1
    )
    assert embed in page
    assert simple_example_problems(page) == []


def test_simple_example_must_not_download() -> None:
    """A web address or read_csv is reported."""
    for bad in ('url = "https://example.com/a.csv"', "df = pd.read_csv('a.csv')"):
        [problem] = simple_example_problems(GOOD_PAGE.replace("x = 1", bad))
        assert "must not download" in problem


def test_simple_example_may_read_the_iowa_counties() -> None:
    """The shared county table is the one file an example may read, and it exists."""
    read = f'df = pd.read_csv(\n    "{IOWA_COUNTIES}",\n    dtype={{"FIPS": str}},\n)'
    assert simple_example_problems(GOOD_PAGE.replace("x = 1", read)) == []
    path = Path(__file__).parents[2] / IOWA_COUNTIES.partition("/main/")[2]
    assert len(path.read_text().splitlines()) == 100


def test_simple_example_needs_exactly_one_code_block() -> None:
    """Two blocks, or none, in the section is reported."""
    two = GOOD_PAGE.replace("Shows a thing.", "Shows a thing.\n\n```python\nz = 3\n```")
    assert "2 Python code blocks" in simple_example_problems(two)[0]
    none = GOOD_PAGE.replace("```python\nimport pandas as pd\nx = 1\n```", "")
    assert "0 Python code blocks" in simple_example_problems(none)[0]


def test_no_simple_example_heading_is_left_to_the_headings_check() -> None:
    """A missing heading is not reported twice."""
    assert simple_example_problems("# T\n\n## The data\n") == []
