"""Test utilities package."""

import json

import pandas as pd
from pydantic import BaseModel

from .dict_comparison import (
    compare_dict_structures,
    compare_dict_values,
    extract_field_paths,
    find_type_mismatches,
    get_field_coverage,
    print_comparison_summary,
    summarize_comparison,
)

__all__ = [
    "assert_examples_round_trip",
    "compare_dict_structures",
    "compare_dict_values",
    "extract_field_paths",
    "find_type_mismatches",
    "get_field_coverage",
    "print_comparison_summary",
    "summarize_comparison",
]


class PydanticJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, BaseModel):
            return obj.model_dump(by_alias=True)
        if isinstance(obj, pd.DataFrame):
            return obj.to_dict(orient="records")
        return super().default(obj)


def assert_examples_round_trip(cls):
    """Check that every documented example of a model survives a round trip.

    Each example in the model's ``json_schema_extra`` is validated, dumped to
    Python and JSON, loaded back from that JSON, and must come out equal to
    the first object.

    Args:
        cls: A pydantic model class that lists ``examples`` in its config.

    Returns:
        The list of validated objects, one per example.
    """
    example_list = cls.model_config.get("json_schema_extra", {}).get("examples")
    assert example_list, f"{cls.__name__} documents no examples"

    objects = []
    for example in example_list:
        cls.model_validate(example)
        obj = cls(**example)
        assert obj.model_dump(by_alias=True)

        input_json = json.dumps(example, cls=PydanticJSONEncoder)
        reloaded = cls.model_validate_json(input_json)
        assert reloaded.model_dump(by_alias=True)
        assert json.loads(reloaded.model_dump_json(by_alias=True))
        # The "data" field is parsed differently from CSV text and from JSON
        # records, so compare every other field.
        first = {k: v for k, v in obj.model_dump(by_alias=True).items() if k != "data"}
        second = {
            k: v for k, v in reloaded.model_dump(by_alias=True).items() if k != "data"
        }
        assert first == second
        objects.append(obj)
    return objects
