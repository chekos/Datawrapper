from collections.abc import Sequence
from typing import Any


class ModelListSerializer:
    """Utility class for serializing lists of model objects to API format.

    This helper only writes. Unlike the other serializers, it does not extend
    ``BaseSerializer`` and has no ``deserialize`` method, because reading a list
    back is done by each model's own ``deserialize_model`` (for example
    ``TextAnnotation.deserialize_model``), which knows that model's API layout.
    """

    @staticmethod
    def serialize(
        items: Sequence[Any],
        model_class: type[Any],
    ) -> list[dict[str, Any]]:
        """Serialize a list of model objects to API format.

        This utility handles converting a list of model objects (or dicts) into
        the list format for serialization.

        Args:
            items: List of model objects or dicts
            model_class: The model class (e.g., TextAnnotation, RangeAnnotation, AreaFill)

        Returns:
            List of serialized model dictionaries

        Example:
            >>> from datawrapper.charts import TextAnnotation
            >>> annotations = [
            ...     TextAnnotation(x=0, y=0, text="Label 1"),
            ...     {"x": 1, "y": 1, "text": "Label 2"},
            ... ]
            >>> result = ModelListSerializer.serialize(annotations, TextAnnotation)
            >>> [item["text"] for item in result]
            ['Label 1', 'Label 2']
            >>> [item["position"] for item in result]
            [{'x': 0, 'y': 0}, {'x': 1, 'y': 1}]
        """
        result: list[dict[str, Any]] = []
        for item in items:
            # Convert to model object if needed
            if isinstance(item, dict):
                obj = model_class.model_validate(item)
            else:
                obj = item

            # Serialize the object using its serialize_model method
            result.append(obj.serialize_model())

        return result
