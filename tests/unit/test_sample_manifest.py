"""Check that tests/samples/manifest.json describes every sample, and only them."""

import json
from pathlib import Path

SAMPLES = Path(__file__).parent.parent / "samples"
REQUIRED = (
    "path",
    "type",
    "source",
    "source_url",
    "version",
    "captured",
    "rows",
    "exercises",
)
EXERCISES = (
    "text_annotations",
    "range_annotations",
    "overlays",
    "visualize_settings_set",
    "key_settings",
)

# How many samples have no recorded source. This number may only go DOWN:
# when you find where a sample came from, fill in its source and lower it.
NOT_RECORDED_COUNT = 5

# Samples saved from someone's own copy of a published chart. The link goes to the
# published chart, but we do not know which version was copied, or when.
COPY = "Copy of a Datawrapper published example"

entries = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))["samples"]


def test_every_sample_has_an_entry_and_every_entry_has_a_sample():
    on_disk = {f"{p.parent.name}/{p.name}" for p in SAMPLES.glob("*/*.json")}
    listed = [e["path"] for e in entries]
    assert len(listed) == len(set(listed)), "a sample is listed twice"
    assert on_disk - set(listed) == set(), "samples missing from the manifest"
    assert set(listed) - on_disk == set(), "manifest entries with no sample file"


def test_every_entry_has_the_required_fields():
    for entry in entries:
        assert set(REQUIRED) <= set(entry), entry["path"]
        assert set(EXERCISES) <= set(entry["exercises"]), entry["path"]


def test_entry_type_matches_the_sample_file():
    for entry in entries:
        raw = json.loads((SAMPLES / entry["path"]).read_text(encoding="utf-8"))
        assert raw["chart"]["crdt"]["data"]["type"] == entry["type"], entry["path"]


def test_new_samples_record_their_version_and_capture_date():
    for entry in entries:
        if entry["source_url"] is not None and entry["source"] != COPY:
            assert entry["version"], f"{entry['path']} needs its version"
            assert entry["captured"], f"{entry['path']} needs its capture date"
            assert entry["source_url"].startswith("https://"), entry["path"]


def test_copies_link_to_the_chart_they_were_copied_from():
    copies = [entry for entry in entries if entry["source"] == COPY]
    for entry in copies:
        raw = json.loads((SAMPLES / entry["path"]).read_text(encoding="utf-8"))
        copied_from = raw["chart"]["crdt"]["data"]["forkedFrom"]
        link = f"https://datawrapper.dwcdn.net/{copied_from}/"
        assert entry["source_url"] == link, entry["path"]
    assert len(copies) == 25


def test_unrecorded_sources_only_go_down():
    unrecorded = [e for e in entries if e["source"].startswith("not recorded")]
    assert all(e["source_url"] is None for e in unrecorded)
    assert len(unrecorded) <= NOT_RECORDED_COUNT, (
        "A sample without a source was added. Capture samples with "
        "scripts/capture_sample.py so the source is recorded."
    )
    assert len(unrecorded) == NOT_RECORDED_COUNT, (
        f"Only {len(unrecorded)} samples lack a source now. "
        "Good: lower NOT_RECORDED_COUNT in this file to match."
    )
