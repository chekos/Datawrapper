"""Offline tests for scripts/capture_sample.py (no network, no curl)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

import tests.utils.roundtrip as roundtrip

SCRIPT = Path(__file__).parent.parent.parent / "scripts" / "capture_sample.py"
spec = importlib.util.spec_from_file_location("capture_sample", SCRIPT)
capture_sample = importlib.util.module_from_spec(spec)
sys.modules["capture_sample"] = capture_sample
spec.loader.exec_module(capture_sample)

TABLE = "\tA\tB\nx\t1\t2\ny\t3\t4\n"


def make_chart(**extra):
    chart = {
        "id": "abc12",
        "publicId": "abc12",
        "type": "d3-bars",
        "title": "Test",
        "metadata": {"visualize": {"x": 1}, "describe": {"intro": "hi"}},
        "authorId": 99,
        "organizationId": "org",
        "folderId": 5,
        "workspace": "w",
        "publicUrl": "https://example.com",
        "externalData": "",
        "forkedFrom": None,
        "readonlyKeys": [],
    }
    chart.update(extra)
    return chart


def make_page(chart):
    inner = json.dumps({"chart": chart})
    return f"<script>window.__DW_SVELTE_PROPS__ = JSON.parse({json.dumps(inner)});</script>"


@pytest.fixture
def web(monkeypatch, tmp_path):
    """Fake the web: a dict of url -> bytes (or an Exception to raise)."""
    pages = {
        "https://datawrapper.dwcdn.net/abc12/": b'<meta content="0;url=/abc12/3/">',
        "https://datawrapper.dwcdn.net/abc12/3/": make_page(make_chart()).encode(),
        "https://datawrapper.dwcdn.net/abc12/3/dataset.csv": TABLE.encode(),
    }

    def fake_fetch(url):
        value = pages[url]
        if isinstance(value, Exception):
            raise value
        return value

    monkeypatch.setattr(capture_sample, "fetch", fake_fetch)
    monkeypatch.setattr(capture_sample, "SAMPLES_DIR", tmp_path / "existing")
    return pages


def test_happy_path_writes_both_files_in_the_sample_shape(web, tmp_path, monkeypatch):
    entry = capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    raw = json.loads((tmp_path / "newclass" / "demo.json").read_text())
    assert raw["data"] == TABLE
    assert (tmp_path / "newclass" / "demo.csv").read_bytes() == TABLE.encode()
    assert raw["chart"]["clock"] == ""
    assert raw["chart"]["crdt"]["timestamps"] == {}
    assert raw["chart"]["crdt"]["pathsToItemArrays"] == []
    data = raw["chart"]["crdt"]["data"]
    assert data["type"] == "d3-bars"
    assert data["publicId"] == "abc12"
    assert entry["version"] == 3
    assert entry["source_url"] == "https://datawrapper.dwcdn.net/abc12/3/"
    assert entry["path"] == "newclass/demo.json"
    # The repository's own loader can read it.
    monkeypatch.setattr(roundtrip, "SAMPLES_DIR", tmp_path)
    metadata, csv = roundtrip.load_sample("newclass", "demo")
    assert metadata["type"] == "d3-bars"
    assert csv == TABLE


def test_identifiers_are_removed(web, tmp_path):
    capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    text = (tmp_path / "newclass" / "demo.json").read_text()
    for key in capture_sample.IDENTIFIER_KEYS:
        assert f'"{key}"' not in text


def test_scrub_finds_nested_identifiers_and_keeps_public_id():
    chart = make_chart()
    chart["metadata"]["deep"] = [{"authorId": 1}]
    paths = capture_sample.find_identifiers(chart)
    assert "metadata.deep.0.authorId" in paths
    clean = {k: v for k, v in chart.items() if k not in capture_sample.IDENTIFIER_KEYS}
    assert capture_sample.find_identifiers(clean) == ["metadata.deep.0.authorId"]
    with pytest.raises(capture_sample.CaptureError, match="remain"):
        capture_sample.scrub(chart)
    assert capture_sample.scrub(make_chart())["publicId"] == "abc12"


def test_dry_run_writes_nothing(web, tmp_path):
    entry = capture_sample.capture("abc12", "newclass", "demo", tmp_path, dry_run=True)
    assert entry["version"] == 3
    assert not (tmp_path / "newclass").exists()


def test_refuses_unpublished_chart(web, tmp_path):
    web["https://datawrapper.dwcdn.net/abc12/"] = b"<html>nothing here</html>"
    with pytest.raises(capture_sample.CaptureError, match="published"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


def test_refuses_failed_download(web, tmp_path):
    web["https://datawrapper.dwcdn.net/abc12/"] = capture_sample.CaptureError("404")
    with pytest.raises(capture_sample.CaptureError, match="404"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


def test_refuses_when_props_are_gone(web, tmp_path):
    web["https://datawrapper.dwcdn.net/abc12/3/"] = b"<html>new format</html>"
    with pytest.raises(capture_sample.CaptureError, match="format"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


def test_refuses_missing_keys(web, tmp_path):
    chart = make_chart()
    del chart["metadata"]
    web["https://datawrapper.dwcdn.net/abc12/3/"] = make_page(chart).encode()
    with pytest.raises(capture_sample.CaptureError, match="metadata"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


@pytest.mark.parametrize(
    "table", [b"", b"header only\n", b"<!DOCTYPE html><html>x</html>\nmore"]
)
def test_refuses_bad_table(web, tmp_path, table):
    web["https://datawrapper.dwcdn.net/abc12/3/dataset.csv"] = table
    with pytest.raises(capture_sample.CaptureError, match="data table"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    assert not (tmp_path / "newclass").exists()


def test_refuses_existing_sample_unless_forced(web, tmp_path):
    capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    with pytest.raises(capture_sample.CaptureError, match="already exists"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    capture_sample.capture("abc12", "newclass", "demo", tmp_path, force=True)


def test_refuses_type_that_does_not_match_the_folder(web, tmp_path, monkeypatch):
    existing = tmp_path / "existing"
    (existing / "column").mkdir(parents=True)
    sample = {"chart": {"crdt": {"data": {"type": "column-chart"}}}}
    (existing / "column" / "one.json").write_text(json.dumps(sample))
    assert capture_sample.known_type("column", existing) == "column-chart"
    with pytest.raises(capture_sample.CaptureError, match="column-chart"):
        capture_sample.capture("abc12", "column", "demo", tmp_path / "out")


def test_new_folder_is_allowed_with_a_warning(web, tmp_path, capsys):
    capture_sample.capture("abc12", "brandnew", "demo", tmp_path)
    assert "new chart class" in capsys.readouterr().err


def test_main_returns_nonzero_with_clear_message(web, tmp_path, capsys):
    web["https://datawrapper.dwcdn.net/abc12/"] = b"nothing"
    code = capture_sample.main(["abc12", "newclass", "demo", "--out", str(tmp_path)])
    assert code == 1
    assert "Refused:" in capsys.readouterr().err


def test_fetch_uses_plain_curl_with_a_fixed_argument_list(monkeypatch):
    calls = []

    class Done:
        returncode = 0
        stdout = b"ok"
        stderr = b""

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return Done()

    monkeypatch.setattr(capture_sample.subprocess, "run", fake_run)
    assert capture_sample.fetch("https://example.com/") == b"ok"
    command, kwargs = calls[0]
    assert command[0] == "curl"
    assert command[-1] == "https://example.com/"
    assert "--fail" in command
    assert not kwargs.get("shell")
    assert not any(arg in ("-A", "--user-agent", "-H", "--header") for arg in command)


def test_fetch_stops_clearly_when_refused(monkeypatch):
    class Refused:
        returncode = 22
        stdout = b""
        stderr = b"curl: (22) The requested URL returned error: 403"

    monkeypatch.setattr(capture_sample.subprocess, "run", lambda *a, **k: Refused())
    with pytest.raises(capture_sample.CaptureError, match="403"):
        capture_sample.fetch("https://example.com/")


def test_capture_adds_a_manifest_entry_and_refresh_replaces_it(web, tmp_path):
    capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    capture_sample.capture("abc12", "newclass", "other", tmp_path)
    capture_sample.capture("abc12", "newclass", "demo", tmp_path, force=True)
    manifest = json.loads((tmp_path / "manifest.json").read_text())["samples"]
    assert [e["path"] for e in manifest] == [
        "newclass/demo.json",
        "newclass/other.json",
    ]
    entry = manifest[0]
    assert entry["version"] == 3
    assert entry["rows"] == 2
    assert entry["exercises"]["visualize_settings_set"] == 1


def test_dry_run_leaves_the_manifest_alone(web, tmp_path):
    capture_sample.capture("abc12", "newclass", "demo", tmp_path, dry_run=True)
    assert not (tmp_path / "manifest.json").exists()


def test_describe_counts_what_a_sample_exercises():
    chart = {
        "metadata": {
            "visualize": {
                "text-annotations": {"a": {"x": 1}, "b": {"x": 2}},
                "range-annotations": [{"x": 1}],
                "overlays": {},
                "sort-bars": True,
                "custom-colors": {},
                "empty": "",
            }
        }
    }
    facts = capture_sample.describe(chart)
    assert facts["text_annotations"] == 2
    assert facts["range_annotations"] == 1
    assert facts["overlays"] == 0
    assert facts["key_settings"] == ["sort-bars"]
    assert facts["visualize_settings_set"] == 4


def test_dry_run_prints_the_title_type_and_version(web, tmp_path, capsys):
    capture_sample.capture("abc12", "newclass", "demo", tmp_path, dry_run=True)
    err = capsys.readouterr().err
    assert "'Test'" in err
    assert "type d3-bars" in err
    assert "version 3" in err


def test_tables_are_saved_with_lf_endings_and_a_final_newline(web, tmp_path):
    web["https://datawrapper.dwcdn.net/abc12/3/dataset.csv"] = b"A,B\r\nx,1\r\ny,2"
    capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    saved = (tmp_path / "newclass" / "demo.csv").read_bytes()
    assert saved == b"A,B\nx,1\ny,2\n"
    raw = json.loads((tmp_path / "newclass" / "demo.json").read_text())
    assert raw["data"] == "A,B\nx,1\ny,2\n"


def test_normalize_table_leaves_a_clean_table_alone():
    assert capture_sample.normalize_table("a\n1\n") == "a\n1\n"
    assert capture_sample.normalize_table("a\r1") == "a\n1\n"


def test_refuses_an_annotation_with_empty_text(web, tmp_path):
    chart = make_chart()
    chart["metadata"]["visualize"]["text-annotations"] = [
        {"text": "fine"},
        {"text": ""},
    ]
    web["https://datawrapper.dwcdn.net/abc12/3/"] = make_page(chart).encode()
    with pytest.raises(capture_sample.CaptureError, match="annotation 2 has no text"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    assert not (tmp_path / "newclass").exists()


def test_empty_annotation_text_is_saved_with_the_override_flag(web, tmp_path):
    chart = make_chart()
    chart["metadata"]["visualize"]["text-annotations"] = {"a": {"text": ""}}
    web["https://datawrapper.dwcdn.net/abc12/3/"] = make_page(chart).encode()
    capture_sample.capture("abc12", "newclass", "demo", tmp_path, allow_unloadable=True)
    assert (tmp_path / "newclass" / "demo.json").exists()


def test_refuses_a_table_the_reader_and_the_older_parser_read_differently(
    web, tmp_path, monkeypatch
):
    monkeypatch.setattr(
        capture_sample, "reader_difference", lambda text: "they disagree"
    )
    with pytest.raises(capture_sample.CaptureError, match="read two ways"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


def test_a_dry_run_also_refuses_a_sample_that_would_not_load(web, tmp_path, capsys):
    web["https://datawrapper.dwcdn.net/abc12/3/dataset.csv"] = b"\n\n\n"
    with pytest.raises(capture_sample.CaptureError):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path, dry_run=True)
    assert "'Test'" in capsys.readouterr().err


def test_the_real_reader_check_accepts_a_plain_table():
    assert capture_sample.reader_difference("a,b\n1,2\n3,4\n") is None
    assert capture_sample.find_load_problems({}, "a,b\n1,2\n") == []


def test_main_accepts_the_override_flag(web, tmp_path):
    chart = make_chart()
    chart["metadata"]["visualize"]["text-annotations"] = [{"text": ""}]
    web["https://datawrapper.dwcdn.net/abc12/3/"] = make_page(chart).encode()
    args = ["abc12", "newclass", "demo", "--out", str(tmp_path)]
    assert capture_sample.main(args) == 1
    assert capture_sample.main([*args, "--allow-unloadable"]) == 0


def test_normalize_table_trims_spaces_at_the_end_of_a_line():
    table = "Group,Violent \r\nA,1 \r\nB,2\t"
    assert capture_sample.normalize_table(table) == "Group,Violent\nA,1\nB,2\n"


def _manifest_paths(path):
    return [e["path"] for e in json.loads(path.read_text())["samples"]]


def test_update_manifest_leaves_other_entries_where_they_are(tmp_path):
    path = tmp_path / "manifest.json"
    # A manifest that is not in sorted order must stay exactly as it is.
    path.write_text(
        json.dumps({"samples": [{"path": "b/x.json"}, {"path": "a/y.json"}]}) + "\n"
    )
    capture_sample.update_manifest(path, {"path": "c/z.json"})
    assert _manifest_paths(path) == ["b/x.json", "a/y.json", "c/z.json"]


def test_update_manifest_puts_a_new_entry_before_the_first_later_path(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps({"samples": [{"path": "a/1.json"}, {"path": "c/1.json"}]}) + "\n"
    )
    capture_sample.update_manifest(path, {"path": "b/1.json"})
    assert _manifest_paths(path) == ["a/1.json", "b/1.json", "c/1.json"]


def test_update_manifest_replaces_an_entry_in_place(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps({"samples": [{"path": "b/1.json", "rows": 1}, {"path": "a/1.json"}]})
        + "\n"
    )
    capture_sample.update_manifest(path, {"path": "b/1.json", "rows": 9})
    entries = json.loads(path.read_text())["samples"]
    assert [e["path"] for e in entries] == ["b/1.json", "a/1.json"]
    assert entries[0]["rows"] == 9


def test_the_committed_manifest_is_in_sorted_order():
    manifest = Path(__file__).parents[1] / "samples" / "manifest.json"
    paths = _manifest_paths(manifest)
    assert paths == sorted(paths)


MARKERS = json.dumps(
    {"markers": [{"type": "point"}, {"type": "area"}, {"type": "point"}]}
)


def locator_web(web, data=MARKERS):
    """Make the fake web serve a locator map and its marker file."""
    chart = make_chart(type="locator-map")
    web["https://datawrapper.dwcdn.net/abc12/3/"] = make_page(chart).encode()
    web["https://datawrapper.dwcdn.net/abc12/3/dataset.json"] = data.encode()


def test_a_locator_map_saves_its_marker_file(web, tmp_path, monkeypatch):
    locator_web(web)
    entry = capture_sample.capture("abc12", "newclass", "demo", tmp_path)
    saved = (tmp_path / "newclass" / "demo.markers").read_text()
    assert saved == MARKERS + "\n"
    assert not (tmp_path / "newclass" / "demo.csv").exists()
    raw = json.loads((tmp_path / "newclass" / "demo.json").read_text())
    assert raw["data"] == ""
    assert "authorId" not in raw["chart"]["crdt"]["data"]
    assert entry["rows"] == 3
    assert entry["markers"] == {"area": 1, "point": 2}
    monkeypatch.setattr(roundtrip, "SAMPLES_DIR", tmp_path)
    assert roundtrip.load_sample("newclass", "demo")[1] == saved


@pytest.mark.parametrize("data", ["not json", "[]", '{"markers": 1}'])
def test_refuses_a_file_with_no_markers(web, tmp_path, data):
    locator_web(web, data)
    with pytest.raises(capture_sample.CaptureError, match="list of markers"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)


def test_does_not_replace_a_marker_sample(web, tmp_path):
    locator_web(web)
    (tmp_path / "newclass").mkdir()
    (tmp_path / "newclass" / "demo.markers").write_text("{}")
    with pytest.raises(capture_sample.CaptureError, match="already exists"):
        capture_sample.capture("abc12", "newclass", "demo", tmp_path)
