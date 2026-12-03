"""Arrow charts place annotations by group and row offset, not by a y position."""

import json
from pathlib import Path

import pandas as pd
import pytest

from datawrapper.charts import ArrowChart, ArrowRangeAnnotation, ArrowTextAnnotation

SAMPLES = Path(__file__).parent.parent / "samples" / "arrow"
DATA = pd.DataFrame({"Country": ["A", "B"], "2013": [1, 2], "2023": [3, 4]})


def sample_visualize(name: str) -> dict:
    """Read the visualize settings from a real arrow chart sample."""
    chart = json.loads((SAMPLES / f"{name}.json").read_text())["chart"]
    return chart["crdt"]["data"]["metadata"]["visualize"]


class TestArrowTextAnnotation:
    """The text annotation keeps the group and row offset Datawrapper stores."""

    def test_position_has_group_and_row_offset_and_no_y(self):
        """The saved position is x, group, rowIndex and rowOffset only."""
        note = ArrowTextAnnotation(
            text="Hi", x="85.4", group="Europe", row_index=1, row_offset=-4
        )
        assert note.serialize_model()["position"] == {
            "x": "85.4",
            "group": "Europe",
            "rowIndex": 1,
            "rowOffset": -4,
        }

    def test_y_is_written_when_set(self):
        """An arrow chart drawn against a y axis keeps its y."""
        note = ArrowTextAnnotation(text="Hi", x=1, y=2, group="G")
        assert note.serialize_model()["position"] == {"x": 1, "y": 2, "group": "G"}

    def test_unset_parts_are_left_out(self):
        """Only the position parts that were set are written."""
        assert ArrowTextAnnotation(text="Hi", x=1).serialize_model()["position"] == {
            "x": 1
        }

    def test_deserialize_reads_group_and_offsets(self):
        """Reading a stored annotation keeps its id, group and row offsets."""
        stored = {
            "abc": {
                "text": "Hi",
                "id": "abc",
                "position": {"x": "5", "group": "Asia", "rowIndex": 2, "rowOffset": -3},
            }
        }
        (result,) = ArrowTextAnnotation.deserialize_model(stored)
        assert result["id"] == "abc"
        assert result["x"] == "5"
        assert result["y"] is None
        assert result["group"] == "Asia"
        assert result["rowIndex"] == 2
        assert result["rowOffset"] == -3

    def test_deserialize_nothing(self):
        """No stored annotations gives an empty list."""
        assert ArrowTextAnnotation.deserialize_model(None) == []
        assert ArrowTextAnnotation.deserialize_model({}) == []

    def test_deserialize_list_format(self):
        """A list of annotations is read the same way as a dictionary."""
        (result,) = ArrowTextAnnotation.deserialize_model(
            [{"text": "Hi", "position": {"x": 1, "group": "G", "rowOffset": 2}}]
        )
        assert result["group"] == "G"
        assert result["rowOffset"] == 2


class TestArrowRangeAnnotation:
    """The range annotation keeps its group and show-in-every-group setting."""

    def test_group_goes_in_position(self):
        """The group is saved inside the position, and showInAllPlots at the top."""
        saved = ArrowRangeAnnotation(x0=1, x1=2, group="Europe").serialize_model()
        assert saved["position"] == {"x0": 1, "x1": 2, "group": "Europe"}
        assert saved["showInAllPlots"] is False

    def test_show_in_all_plots(self):
        """Showing in every group is written as showInAllPlots."""
        saved = ArrowRangeAnnotation(
            x0=1, x1=2, show_in_all_plots=True
        ).serialize_model()
        assert saved["showInAllPlots"] is True
        assert "group" not in saved["position"]

    def test_deserialize_reads_group(self):
        """Reading a stored range annotation keeps its group and flag."""
        stored = {
            "r1": {
                "type": "x",
                "position": {"x0": "400", "x1": "500", "group": "Low"},
                "showInAllPlots": True,
            }
        }
        (result,) = ArrowRangeAnnotation.deserialize_model(stored)
        assert result["id"] == "r1"
        assert result["x0"] == "400"
        assert result["group"] == "Low"
        assert result["showInAllPlots"] is True

    def test_deserialize_nothing(self):
        """No stored annotations gives an empty list."""
        assert ArrowRangeAnnotation.deserialize_model(None) == []


class TestArrowChartAnnotations:
    """The chart writes and reads its own annotation classes."""

    def test_dicts_become_arrow_annotations(self):
        """Annotations given as dictionaries become the arrow classes."""
        chart = ArrowChart(
            title="t",
            data=DATA,
            text_annotations=[{"text": "Hi", "x": 1, "group": "G", "row_offset": 2}],
            range_annotations=[{"x0": 1, "x1": 2, "group": "G"}],
        )
        assert isinstance(chart.text_annotations[0], ArrowTextAnnotation)
        assert isinstance(chart.range_annotations[0], ArrowRangeAnnotation)

    def test_serialized_chart_has_annotations(self):
        """The chart saves the arrow style position."""
        chart = ArrowChart(
            title="t",
            data=DATA,
            text_annotations=[ArrowTextAnnotation(text="Hi", x=1, group="G")],
            range_annotations=[ArrowRangeAnnotation(x0=1, x1=2, group="G")],
        )
        visualize = chart.serialize_model()["metadata"]["visualize"]
        assert visualize["text-annotations"][0]["position"] == {"x": 1, "group": "G"}
        assert visualize["range-annotations"][0]["position"] == {
            "x0": 1,
            "x1": 2,
            "group": "G",
        }

    def test_no_annotations_are_empty_lists(self):
        """A chart with no annotations writes empty lists."""
        visualize = ArrowChart(title="t", data=DATA).serialize_model()["metadata"][
            "visualize"
        ]
        assert visualize["text-annotations"] == []
        assert visualize["range-annotations"] == []

    @pytest.mark.parametrize("name", ["english", "ev", "babies"])
    def test_sample_annotations_read_back_exactly(self, name):
        """Reading a real chart's annotations and writing them back changes nothing."""
        visualize = sample_visualize(name)
        init = ArrowChart.deserialize_model({"metadata": {"visualize": visualize}})
        chart = ArrowChart(title="t", data=DATA, **init)
        saved = chart.serialize_model()["metadata"]["visualize"]
        for key in ("text-annotations", "range-annotations"):
            original = list(visualize[key].values()) if visualize[key] else []
            assert len(saved[key]) == len(original)
            for stored, written in zip(original, saved[key], strict=True):
                assert written["position"] == stored["position"]
                for field, value in written.items():
                    if field == "connectorLine":
                        continue
                    assert stored[field] == value, (name, key, field)
