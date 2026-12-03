# Design notes

How the code inside `datawrapper/` is put together, for people changing it. If you
only want to use the library, start with the [quickstart](quickstart.md) instead.

## Prefer the chart classes

The library has two ways to work with Datawrapper:

1. **The chart classes** (recommended): `BarChart`, `LineChart`, `ColumnChart` and
   the others in `datawrapper.charts`. Each one has type hints, checks its own
   settings, and knows how to read and write its own chart type.
2. **The older client methods** on the `Datawrapper` class, such as `create_chart()`
   and `add_data()`. These still work, but they are on their way out. They warn with
   a `DeprecationWarning`, and the warning names the replacement.

New code, new tests and new examples should use the chart classes.

| Older client method | Use instead |
| --- | --- |
| `create_chart()` | `chart.create()` |
| `update_chart()` | `chart.update()` |
| `publish_chart()` | `chart.publish()` |
| `delete_chart()` | `chart.delete()` |
| `copy_chart()` | `chart.duplicate()` |
| `fork_chart()` | `chart.fork()` |
| `add_data()` | Pass `data=` to the chart, or set `chart.data` |
| `get_chart()` | `datawrapper.get_chart()`, which returns the right chart class |

```python
from datawrapper.charts import BarChart

chart = BarChart(title="My Chart", data=df).create().publish()

chart = BarChart.get("abc123")
chart.title = "New Title"
chart.update()
```

`create()`, `update()` and `publish()` return the chart itself, so they can be
chained. The chart classes call the older client methods inside, and they hide
those methods' warnings so people using the chart classes never see them.

The eight chart classes are `AreaChart`, `ArrowChart`, `BarChart`, `ColumnChart`,
`LineChart`, `MultipleColumnChart`, `ScatterPlot` and `StackedBarChart`.

## Where things live

- `datawrapper/__main__.py`: the `Datawrapper` client (the older methods).
- `datawrapper/chart_factory.py`: `get_chart()`, which picks the right chart class
  for a chart ID.
- `datawrapper/charts/base.py`: `BaseChart`, the shared parent of every chart class.
- `datawrapper/charts/<type>.py`: one file per chart class.
- `datawrapper/charts/models/`: Pydantic models for pieces of a chart, such as text
  and range annotations, plus the mixins that share settings between chart classes.
- `datawrapper/charts/enums/`: named choices (such as `NumberFormat` or `LineDash`)
  so people do not have to type magic strings.
- `datawrapper/charts/serializers/`: small helpers that turn one kind of setting
  into the form the API wants, and back.

## Reading and writing a chart

Every chart class converts between Python and the JSON Datawrapper speaks:

- `serialize_model()` turns the chart into the JSON the API expects.
- `deserialize_model()` is a class method. It turns the API's JSON back into the
  values used to build a chart. `BaseChart.deserialize_model()` handles the shared
  settings, and each chart class adds its own on top of that.
- `Chart.get(chart_id)` fetches the chart and its data, then builds the chart.

### Let Pydantic fill in defaults

When reading, only copy a setting into the starting values if the API sent it.
Pydantic then fills in everything else from the field's default:

```python
if "label-alignment" in visualize:
    init_data["label_alignment"] = visualize["label-alignment"]
```

This way each default is written down once, on the field, and not repeated in the
reading code. Do not write `visualize.get("label-alignment", "left")`.

### Shared settings live in mixins

Mixins in `datawrapper/charts/models/mixins.py` hold settings that several chart
classes share. A mixin is a plain class that is listed before `BaseChart`:

```python
class ScatterPlot(AnnotationsMixin, ColorByColumnMixin, BaseChart): ...
```

Look in that file for the current list.

## Annotations

All eight chart classes share `AnnotationsMixin`. It provides two fields,
`text_annotations` and `range_annotations`, and two helpers:

- `_serialize_annotations()` returns `text-annotations` and `range-annotations` for
  the API. Both keys are always written, as empty lists when there is nothing to
  write.
- `_deserialize_annotations(visualize)` reads both keys back when they are present.

A chart class calls them from its own `serialize_model()` and
`deserialize_model()`:

```python
visualize.update(self._serialize_annotations())
...
init_data.update(cls._deserialize_annotations(visualize))
```

Some charts need annotations with extra settings. `ArrowChart` and
`MultipleColumnChart` have their own subclasses (`ArrowTextAnnotation`,
`MultipleColumnTextAnnotation` and so on). Those charts do two things:

1. Redeclare the two fields with the subclass types, so Pydantic checks the right
   type.
2. Pass the subclasses into the helpers with `text_annotation_class=` and
   `range_annotation_class=`.

Annotations do not get IDs from this library. Datawrapper makes them when it saves
the chart.

Lists of models are written by `ModelListSerializer.serialize()` in
`datawrapper/charts/serializers/model_list.py`. It accepts models or plain dicts,
checks each dict against the model, and returns a list of dicts. It only writes.
Reading is done by each model's own `deserialize_model()`.

## Serializer helpers

`CustomTicks` and `CustomRange` in `datawrapper/charts/serializers/` follow the
`BaseSerializer` pattern: a `serialize()` and a `deserialize()` for one setting.

- `CustomTicks` turns a list of tick values into the comma-separated string the API
  uses (`custom-ticks-x`, `custom-ticks-y`) and back. Numeric text becomes numbers
  again; other text, such as dates like `"2020-01-01"`, stays as it is.
- `CustomRange` does the same for axis ranges.

`CustomTicksMixin` and `CustomRangeMixin` apply them for the chart classes that
have axes.

## Checking your changes against real charts

The files in `tests/samples/` are real chart exports. A round-trip test reads each
one, writes it back, and lists every difference, so a new setting is easy to check
against what Datawrapper itself saves. See `tests/samples/README.md` and
`tests/README.md`.
