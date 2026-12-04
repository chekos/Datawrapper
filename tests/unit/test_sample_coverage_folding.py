"""Check the folding rules that ``scripts/sample_coverage.py`` applies.

Each rule turns reporting noise into one setting. These tests use small made-up
charts, plus one check against the real samples.
"""

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent.parent.parent / "scripts" / "sample_coverage.py"
spec = importlib.util.spec_from_file_location("sample_coverage", SCRIPT)
sample_coverage = importlib.util.module_from_spec(spec)
sys.modules["sample_coverage"] = sample_coverage
spec.loader.exec_module(sample_coverage)

folded_paths = sample_coverage.folded_paths


def chart(visualize: dict) -> dict:
    """Wrap settings the way a saved chart holds them."""
    return {"metadata": {"visualize": visualize}}


def test_list_positions_fold_together():
    paths = folded_paths(chart({"a": [{"b": 1}, {"b": 2}]}))
    assert paths == {"metadata.visualize.a[].b"}


def test_null_settings_are_ignored():
    paths = folded_paths(
        chart({"keep": 1, "gone": None, "pos": {"x": None, "y": None, "z": 2}})
    )
    assert paths == {"metadata.visualize.keep", "metadata.visualize.pos.z"}


def test_null_beside_real_values_in_a_list_item_is_ignored():
    paths = folded_paths(
        chart({"range-annotations": [{"x0": None, "position": {"x0": 1}}]})
    )
    assert paths == {"metadata.visualize.range-annotations[].position.x0"}


def test_empty_dicts_are_ignored():
    assert folded_paths(chart({"a": {}, "b": 1})) == {"metadata.visualize.b"}


def test_series_named_maps_fold_to_one_star_setting():
    paths = folded_paths(
        chart(
            {
                "lines": {
                    "Belgium": {"width": "style3"},
                    "Greece": None,
                    "new.avg": {"directLabel": False, "symbols": {"on": "last"}},
                }
            }
        )
    )
    assert paths == {
        "metadata.visualize.lines.*.width",
        "metadata.visualize.lines.*.directLabel",
        "metadata.visualize.lines.*.symbols.on",
    }


def test_every_listed_map_folds():
    for prefix in sample_coverage.DYNAMIC_MAPS:
        tree: dict = {}
        node = tree
        parts = prefix.split(".")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = {"Col A": 1, "Col B": 2}
        assert folded_paths(tree) == {f"{prefix}.*"}, prefix


def test_maps_not_on_the_list_are_not_folded():
    paths = folded_paths(chart({"sharing": {"enabled": True, "url": "x"}}))
    assert paths == {
        "metadata.visualize.sharing.enabled",
        "metadata.visualize.sharing.url",
    }


def test_independent_y_scales_spellings_count_once():
    old = folded_paths(
        chart({"independentYScales": False, "independentYScalesRounded": True})
    )
    new = folded_paths(
        chart({"independentYScales": {"enabled": False, "rounded": True}})
    )
    assert (
        old
        == new
        == {
            "metadata.visualize.independentYScales.enabled",
            "metadata.visualize.independentYScales.rounded",
        }
    )


def test_real_line_sample_no_longer_reports_series_names():
    coverage = sample_coverage.coverage_for(
        "line", sample_coverage.CHART_CLASSES["line"]
    )
    assert not any("Belgium" in p for p in coverage.used)
    assert "metadata.visualize.lines.*.width" in coverage.used
    assert coverage.unmodeled == []


def test_real_arrow_flag_is_now_modelled():
    """The arrow sample's range annotation ``isValid`` used to be unmodelled.

    The shared range annotation now has an ``is_valid`` field, so the report no
    longer lists it.
    """
    coverage = sample_coverage.coverage_for(
        "arrow", sample_coverage.CHART_CLASSES["arrow"]
    )
    assert coverage.unmodeled == []
