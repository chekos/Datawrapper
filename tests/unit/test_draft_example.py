"""The script that writes a first draft of a gallery example."""

import sys
import warnings
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "scripts"))

import compare_gallery  # noqa: E402
import draft_example  # noqa: E402
import gallery  # noqa: E402
from gallery_differences import ExampleDifferences, load_accepted, matches  # noqa: E402

from tests.registry import SAMPLE_CLASSES, SAMPLES_DIR  # noqa: E402
from tests.utils.roundtrip import sample_names  # noqa: E402

# Drafts are written only for samples with a table. A locator map has markers.
SAMPLES = [
    f"{folder}/{name}"
    for folder in SAMPLE_CLASSES
    for name in sample_names(folder)
    if (SAMPLES_DIR / folder / f"{name}.csv").exists()
]

# Settings a draft may save differently from the loaded sample, and why.
ACCEPTED = load_accepted()["every example"] | {
    "visualize.labels.places*.custom": (
        "a new map label is always marked as your own; no field says otherwise"
    ),
    "cell*": "the uploaded text is checked below, which is stricter",
}

# Accepted only when the draft saves nothing: the sample holds the default, or a
# value that cannot be used.
LEFT_OUT = (
    "visualize.area-separator-color",
    "visualize.hover-highlight",
    "visualize.valueLabelFormatPercentage",
    "visualize.xGridAlignment",
    "visualize.sortBy",
    "data.column-format.*.number-format",
)

# Differences in single samples that are not worth more code in the script.
ONE_OFF = {
    "scatter/elements": {
        "visualize.size": "size has to be passed by name to stay fixed",
    },
}


def is_accepted(key, name, after, columns):
    """Say whether a difference in one setting is understood."""
    if any(matches(name, pattern) for pattern in ACCEPTED | ONE_OFF.get(key, {})):
        return True
    if after is None and any(matches(name, pattern) for pattern in LEFT_OUT):
        return True
    # A setting of a column the table does not have does nothing.
    for prefix in ("data.column-format.", "visualize.columns."):
        if name.startswith(prefix):
            return not any(name.startswith(f"{prefix}{c}.") for c in columns)
    return False


@cache
def draft(key):
    """Write a sample's draft once for all the tests that need it."""
    return draft_example.DraftWriter(key).draft()


@pytest.mark.parametrize("key", SAMPLES)
def test_draft_runs_and_saves_the_samples_settings(key, tmp_path):
    path = tmp_path / "draft.py"
    path.write_text(draft(key), encoding="utf-8")
    with warnings.catch_warnings():
        # Samples hold old settings that the classes warn about.
        warnings.simplefilter("ignore")
        original = draft_example.DraftWriter(key).load()
        built = compare_gallery.run_example(path)
        differences = ExampleDifferences(key, built).find()

    assert type(built) is SAMPLE_CLASSES[key.split("/")[0]]
    assert built.serialize_data() == original.serialize_data()
    columns = {str(column) for column in original.data.columns}
    unexpected = {
        name: values
        for name, values in differences.items()
        if not is_accepted(key, name, values[1], columns)
    }
    assert unexpected == {}


def test_unfinished_draft_is_rejected_by_the_gallery():
    text = draft("area/tate")
    docstring = text.split('"""')[1]

    with pytest.raises(gallery.GalleryError, match="TODO"):
        gallery.parse_header(docstring)


def test_header_names_the_original_and_reads_the_samples_address():
    text = draft("split_bar/ai-gender-gap")

    assert text.startswith('"""The AI gender imbalance\n\nTODO')
    assert "Original: https://datawrapper.dwcdn.net/cnbJ1/\n" in text
    assert f"{gallery.SAMPLE_URL}/split_bar/ai-gender-gap.csv" in text


def test_leaves_out_settings_that_change_nothing():
    text = draft("split_bar/ai-gender-gap")

    assert "changes=[]" not in text
    assert "theme=" not in text
    assert "time=" not in draft("table/art-museums")


def test_leaves_out_what_datawrapper_starts_with():
    table = draft("table/nintendo-consoles")
    place_labels = draft("symbol/asian-cities")

    for setting in ("alignment_vertical=", "sortable=True", "flag_style="):
        assert setting not in table
    assert "mini_chart=dw.MiniColumn(" in table
    assert "inverted=False" not in place_labels


def test_writes_the_file_and_will_not_replace_it(tmp_path, capsys):
    path = tmp_path / "area" / "tate.py"
    assert draft_example.main(["area/tate"], examples=tmp_path) == 0
    path.write_text("mine", encoding="utf-8")

    assert draft_example.main(["area/tate"], examples=tmp_path) == 1
    assert path.read_text(encoding="utf-8") == "mine"
    assert "already exists" in capsys.readouterr().err

    assert draft_example.main(["area/tate", "--force"], examples=tmp_path) == 0
    assert path.read_text(encoding="utf-8").startswith('"""')


def test_stdout_writes_no_file(tmp_path, capsys):
    assert draft_example.main(["area/tate", "--stdout"], examples=tmp_path) == 0

    assert capsys.readouterr().out == draft("area/tate")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", ["area/nothing", "nothing/tate", "tate", "../x"])
def test_bad_name_gives_one_line(name, tmp_path, capsys):
    assert draft_example.main([name], examples=tmp_path) == 1

    error = capsys.readouterr().err
    assert error.count("\n") == 1
    assert "there is no sample" in error


def test_a_sample_without_a_table_is_refused(capsys, tmp_path):
    assert draft_example.main(["locator/belgium"], examples=tmp_path) == 1

    assert "has no table" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("html", "pictures", "is_map", "expected"),
    [
        (["a", "a"], [b"1", b"2"], False, True),
        (["a", "b"], [b"1", b"1"], False, True),
        (["a", "b"], [b"1", b"2"], False, False),
        # A map is painted on a canvas, which looks the same in the HTML every time.
        (["a", "a"], [b"1", b"2"], True, False),
        (["a", "b"], [b"1", b"1"], True, True),
    ],
)
def test_maps_are_compared_by_their_pictures(html, pictures, is_map, expected):
    same = compare_gallery.looks_the_same(html, pictures, is_map=is_map)

    assert same is expected
