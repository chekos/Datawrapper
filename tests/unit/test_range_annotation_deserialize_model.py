"""Check how range annotations are read back from API data and saved lists."""

from datawrapper.charts import RangeAnnotation, XRangeAnnotation


class TestDeserializeModel:
    """RangeAnnotation.deserialize_model with every input shape."""

    def test_empty_inputs_give_empty_list(self) -> None:
        """None, an empty dict and an empty list all give an empty list."""
        assert RangeAnnotation.deserialize_model(None) == []
        assert RangeAnnotation.deserialize_model({}) == []
        assert RangeAnnotation.deserialize_model([]) == []

    def test_dict_format_keeps_ids_and_flattens_position(self) -> None:
        """Id-keyed API data gets its key as the id and a flat position."""
        api = {
            "abc": {
                "type": "x",
                "color": "#ff0000",
                "position": {"x0": 1, "x1": 2, "y0": 3, "y1": 4},
            }
        }
        assert RangeAnnotation.deserialize_model(api) == [
            {
                "type": "x",
                "color": "#ff0000",
                "id": "abc",
                "x0": 1,
                "x1": 2,
                "y0": 3,
                "y1": 4,
            }
        ]

    def test_dict_format_with_partial_position(self) -> None:
        """Only the position keys that exist are copied out."""
        api = {"a": {"position": {"x0": 5}}, "b": {"position": {"y1": 9}}}
        assert RangeAnnotation.deserialize_model(api) == [
            {"id": "a", "x0": 5},
            {"id": "b", "y1": 9},
        ]

    def test_list_format_flattens_position(self) -> None:
        """A list from a previous save also gets a flat position."""
        saved = [
            {
                "id": "one",
                "type": "y",
                "position": {"y0": 1, "y1": 2, "x0": 0, "x1": 3},
            },
            {"id": "two", "type": "x", "position": {"x0": 7}},
        ]
        assert RangeAnnotation.deserialize_model(saved) == [
            {"id": "one", "type": "y", "y0": 1, "y1": 2, "x0": 0, "x1": 3},
            {"id": "two", "type": "x", "x0": 7},
        ]

    def test_list_format_without_position_is_unchanged(self) -> None:
        """Items that have no position are copied as they are."""
        saved = [{"id": "one", "type": "x", "x0": 4}]
        assert RangeAnnotation.deserialize_model(saved) == saved

    def test_position_that_is_not_a_dict_is_dropped(self) -> None:
        """A position that is not a dict is removed rather than copied."""
        assert RangeAnnotation.deserialize_model([{"id": "a", "position": None}]) == [
            {"id": "a"}
        ]
        assert RangeAnnotation.deserialize_model({"a": {"position": 3}}) == [
            {"id": "a"}
        ]

    def test_input_is_not_changed(self) -> None:
        """The caller's data is left alone."""
        saved = [{"id": "one", "position": {"x0": 1}}]
        RangeAnnotation.deserialize_model(saved)
        assert saved == [{"id": "one", "position": {"x0": 1}}]

    def test_list_round_trips_through_serialize(self) -> None:
        """What serialize_model writes, deserialize_model reads back to the same values."""
        anno = XRangeAnnotation(x0=1, x1=5, color="#123456")
        written = {**anno.serialize_model(), "id": anno.id}
        (read,) = RangeAnnotation.deserialize_model([written])
        rebuilt = XRangeAnnotation(**read)
        assert (rebuilt.x0, rebuilt.x1, rebuilt.color) == (1, 5, "#123456")
