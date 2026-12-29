"""Offline tests for scripts/check_doc_examples.py."""

import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
import check_doc_examples as cde

FENCE = "```"


def write_doc(tmp_path, *blocks, skip=None):
    parts = []
    for i, code in enumerate(blocks):
        if skip and i == skip[0]:
            parts.append(f"<!-- skip-example: {skip[1]} -->")
        parts.append(f"{FENCE}python\n{code}\n{FENCE}\n")
    path = tmp_path / "doc.md"
    path.write_text("\n".join(parts))
    return path


def statuses(path):
    return [(o.status, o.detail) for o in cde.check_file(path)]


def test_chart_block_runs(tmp_path):
    doc = write_doc(
        tmp_path,
        "import pandas as pd\nchart = dw.ColumnChart(title='t', data=pd.DataFrame({'a': [1]}))\nchart.serialize_model()",
    )
    assert statuses(doc) == [("ran", "")]


def test_block_reaching_the_network_is_counted_separately(tmp_path):
    doc = write_doc(
        tmp_path,
        "import pandas as pd\nchart = dw.BarChart(title='t', data=pd.DataFrame({'a': [1]}))\nchart.create()",
    )
    assert statuses(doc) == [("network", "")]


def test_network_is_really_blocked():
    with cde.network_blocked():
        with pytest.raises(cde.NetworkBlockedError):
            requests.get("https://example.com", timeout=1)


def test_failing_block_fails(tmp_path):
    doc = write_doc(tmp_path, "chart = dw.ColumnChart(title='t', data=undefined_thing)")
    [(status, detail)] = statuses(doc)
    assert status == "failed" and "undefined_thing" in detail


def test_placeholder_data_is_skipped_with_a_reason(tmp_path):
    doc = write_doc(tmp_path, "chart = dw.ColumnChart(title='t', data=df)")
    [(status, detail)] = statuses(doc)
    assert status == "skipped" and "`df`" in detail


def test_skip_comment_is_honoured_and_reason_shown(tmp_path):
    doc = write_doc(
        tmp_path,
        "chart = dw.ColumnChart(title='t', data=1/0)",
        skip=(0, "needs a file"),
    )
    assert statuses(doc) == [("skipped", "needs a file")]


def test_non_chart_blocks_run_but_do_not_count(tmp_path):
    doc = write_doc(
        tmp_path,
        "import pandas as pd\ndf = pd.DataFrame({'a': [1]})",
        "chart = dw.ColumnChart(title='t', data=df)",
        "raise RuntimeError('account example')",
    )
    result = statuses(doc)
    assert [s for s, _ in result] == ["skipped", "ran", "skipped"]
    assert result[0][1] == cde.NOT_A_CHART


def test_class_definitions_are_not_chart_blocks():
    assert not cde.BUILDS_CHART.search("class ScatterPlot(Mixin, BaseChart): ...")
    assert cde.BUILDS_CHART.search("chart = dw.ScatterPlot(title='t')")


def test_sample_urls_read_the_local_checkout(tmp_path):
    doc = write_doc(
        tmp_path,
        "import pandas as pd\n"
        "df = pd.read_csv('https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples/column/unemployment.csv')\n"
        "chart = dw.ColumnChart(title='t', data=df)",
    )
    assert statuses(doc) == [("ran", "")]


def test_summary_and_exit_code(tmp_path, capsys):
    good = write_doc(
        tmp_path, "chart = dw.ColumnChart(title='t', data=undefined_thing)"
    )
    assert cde.main([str(good)]) == 1
    out = capsys.readouterr().out
    assert "FAILED" in out and "1 failed" in out


def test_the_real_docs_have_no_failures(capsys):
    assert cde.main([]) == 0
    assert "0 failed" in capsys.readouterr().out


def test_placeholder_list_may_only_shrink():
    assert len(cde.PLACEHOLDERS) <= 3


REPOSITORY = "https://raw.githubusercontent.com/chekos/Datawrapper/main"


def test_requests_get_reads_only_this_repositorys_samples():
    """A sample comes from the checkout. Every other address stays blocked."""
    with cde.network_blocked():
        sample = requests.get(f"{REPOSITORY}/tests/samples/manifest.json", timeout=30)

        assert sample.status_code == 200
        assert "samples" in sample.json()


@pytest.mark.parametrize(
    "address",
    [
        "https://example.com/tests/samples/manifest.json",
        "https://api.datawrapper.de/v3/charts",
        f"{REPOSITORY}/pyproject.toml",
        f"{REPOSITORY}/tests/samples/../../pyproject.toml",
        f"{REPOSITORY}//etc/hosts",
        "https://raw.githubusercontent.com/someone/else/main/tests/samples/manifest.json",
        "tests/samples/manifest.json",
    ],
)
def test_requests_get_blocks_every_other_address(address):
    with cde.network_blocked(), pytest.raises(cde.NetworkBlockedError):
        requests.get(address, timeout=30)
