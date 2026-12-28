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

The chart classes are `AreaChart`, `ArrowChart`, `BarChart`, `BulletBarChart`,
`ChoroplethMap`, `SymbolMap`, `ColumnChart`, `DonutChart`, `DotPlot`, `DualAxisChart`, `ElectionDonutChart`,
`GroupedBarChart`, `GroupedColumnChart`, `LineChart`, `LocatorMap`, `MultipleColumnChart`,
`MultipleDonutChart`, `MultipleLineChart`, `MultiplePieChart`, `PieChart`,
`RangePlot`, `ScatterPlot`, `SplitBarChart`, `StackedBarChart`,
`StackedColumnChart`, `TableChart` and `WaterfallChart`.

## Where things live

- `datawrapper/__main__.py`: the `Datawrapper` client (the older methods).
- `datawrapper/chart_factory.py`: `get_chart()`, which picks the right chart class
  for a chart ID. It reads `datawrapper/charts/registry.py`, the one list of chart
  classes.
- `datawrapper/charts/base.py`: `BaseChart`, the shared parent of every chart class.
- `datawrapper/charts/<type>.py`: one file per chart class.
- `datawrapper/charts/models/`: Pydantic models for pieces of a chart, such as text
  and range annotations, plus the mixins that share settings between chart classes.
  `settings.py` there holds `JsonObject` and `SettingsReader` (see "Typed settings").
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
init_data.update(drop_none({"label_alignment": visualize.get_str("label-alignment")}))
```

`drop_none` leaves out anything that was not read. This way each default is written
down once, on the field, and not repeated in the reading code. Do not write
`visualize.get_str("label-alignment", "left")`. See "Typed settings" below for
`visualize` and `get_str`.

### Shared settings live in mixins

Mixins in `datawrapper/charts/models/mixins.py` hold settings that several chart
classes share. A mixin is a plain class that is listed before `BaseChart`:

```python
class ScatterPlot(AnnotationsMixin, ColorByColumnMixin, BaseChart): ...
```

Look in that file for the current list.

## Typed settings

Datawrapper's settings are nested JSON, and what it sends is not always what we
expect: a number where text should be, `null` for "not set", a missing section. The
library types them in three small pieces, all in
`datawrapper/charts/models/settings.py`:

- `JsonObject` is a dictionary of JSON values (`dict[str, JsonValue]`). Use it in
  signatures where you would have written `dict[str, Any]`. Do not define an alias
  of `dict[str, Any]` yourself: a test in `tests/unit/test_ratchets.py` fails if one
  appears, because it would hide the `Any` from the count.
- `SettingsReader` wraps one `JsonObject` and gives typed getters. `get_str`,
  `get_bool`, `get_int`, `get_float`, `get_number`, `get_list` and `get_dict` return
  the value only when it is that kind, and otherwise return the default (`None`
  unless you pass one). They never raise, so one odd setting cannot stop a chart
  from loading. `section("name")` reads a nested dictionary (an empty reader when it
  is missing or null), `has("name")` says whether a key is there even when it is
  `null`, and `get("name")` is the raw value for settings that really can be
  anything. `True` is not a number here, and the text `"5"` is not a number.
- `writable_section(model, "metadata", "visualize")` is the writing side: it returns
  the live dictionary to put settings in, making it when missing.

`BaseChart.deserialize_model()` returns `InitData`, the starting values for the
chart (field name to value), and the mixins and serializers use the same types. A new
chart class reads its settings like this (`ReplaceFlags` and `CustomRange` are
serializers that read one setting):

```python
@classmethod
def deserialize_model(cls, api_response: JsonObject) -> InitData:
    init_data = super().deserialize_model(api_response)
    metadata = SettingsReader(api_response).section("metadata")
    visualize = metadata.section("visualize")
    init_data.update(
        drop_none(
            {
                "label_alignment": visualize.get_str("label-alignment"),
                "block_labels": visualize.get_bool("block-labels"),
                "groups_column": metadata.section("axes").get_str("groups"),
            }
        )
    )
    init_data["custom_range"] = CustomRange.deserialize(visualize.get("custom-range"))
    init_data.update(cls._deserialize_annotations(visualize.as_dict()))
    return init_data
```

`serialize_model()` calls `super().serialize_model()` and then writes through
`writable_section(model, "metadata", "visualize")`. Pitfalls:

- A `dict[str, str]` does not fit where a `JsonObject` is expected, because
  dictionaries do not accept a narrower value type. Build the dictionary as
  `JsonObject` from the start (`result: JsonObject = {}`), copy with
  `JsonObject(other)`, or take a `Mapping[str, JsonValue]` when you only read.
- Pydantic models, enums and `DataFrame`s are not JSON values. Settings that are
  read into models (`InitData` holds `object`, so a `Transform` can go in it) are
  fine; before writing, turn them into plain values (an enum's `.value`).
- Every chart class now uses the reader, `JsonObject` and `writable_section`, and
  `BaseChart.serialize_model()` returns `JsonObject`. A new class has to do the same.
- `Any` is left in a few places, each with a comment saying why: axis limits, ticks
  and labels that accept numpy numbers and dates (a JSON-only type would reject them),
  `**data` keywords passed through to pydantic, the serializer base class (its
  subclasses take different arguments), the legacy client's return values, and the
  annotation unions where a typed dictionary changes how pydantic reads the input.
  The pinned count in `tests/unit/test_ratchets.py` (39) is the new baseline: a
  new class should add none, and lowering it is always welcome.
- `serialize_model()` is a `JsonObject` (not a `TypedDict`): every class adds its own
  keys to the payload, so a fixed outer shape would add casts and no safety.

## Maps

Maps that draw on one of Datawrapper's base maps share `MapBase`, in
`datawrapper/charts/map_base.py`. It is not a chart type, so it is not registered or
exported. It reads and writes the base map, the color scale and its key, place labels,
the inset map, tooltips, cropping and zoom, size and borders, and text annotations.

A map class built on it adds its own settings in three class attributes
(`_COLUMN_AXES`, `_VISUALIZE_KEYS` and `_OTHER_SETTINGS`) and overrides
`_write_own_settings`, `_write_layers`, `_turn_on_labels`, `_note_loaded`,
`_note_saved` or `_convert_old_settings` where it differs.

Some saved settings are numbers or yes-or-no values written as text. A class that must
not rewrite them uses `KeptSetting` and the readers beside it, in
`datawrapper/charts/models/kept_settings.py`. These do not depend on `MapBase`, so a
chart class that is not built on it can use them too.

## Annotations

Every chart class except the pie and donut classes, `ElectionDonutChart` and
`TableChart` shares `AnnotationsMixin`. It provides two fields,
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

To add a sample, run `scripts/capture_sample.py` on a chart from one of Datawrapper's
published example pages. It saves the settings and the real data table, removes account
identifiers, and records where the sample came from in `tests/samples/manifest.json`.
A `--dry-run` prints the chart's title, type and version and writes nothing. The script
refuses a chart that would not load (empty annotation text, a data table the reader and the
older parser read differently).
`scripts/sample_coverage.py` shows how much of what the samples use each chart class
understands. The steps and rules are in `tests/samples/README.md`.

### What the coverage report folds, and why

A setting is "modelled" when the class writes it back out for at least one sample. Some
things in the samples look like gaps but are not settings, so the report folds them:

- A setting saved as `null` (or an empty `{}`) says nothing, so it is ignored. Examples:
  a Line series stored as `lines.Greece: null`, stray `x: null, y: null` beside an
  annotation's `position`, and the empty top-level `x0`/`x1` on Line range annotations
  whose real values sit under `position`.
- Maps named after the chart's own data fold to one `*` entry, because each key is a
  series, column or panel, not a setting: `lines`, `color-category.map`,
  `color-category.categoryLabels`, `color-key`, `panels`, `symbol`, `line-dashes`,
  `line-widths` and `tooltip.legacy.fields`. The list, with a reason for each, is
  `DYNAMIC_MAPS` in the script. It is an explicit list, not a guess.
- `independentYScales` saved as a plain true/false (older charts) counts as
  `independentYScales.enabled`, and `independentYScalesRounded` as
  `independentYScales.rounded`.

The same folding applies to what the class writes, so both sides are counted alike.

The report has a second, stricter column, "by field". A chart keeps the metadata it was
read from (`raw_metadata`) and writes it back out, so a setting the class has no field for
still comes back and counts as "modelled". For the "by field" column the script builds the
chart from each sample, empties that pass-through, and writes the chart again; a setting
counts only if something the class itself writes is still there. Read the "no field"
column (and `--list`) to see which settings only survive through the pass-through. Its
floor, which may only go up, is `PINNED_BY_FIELD` in
`tests/unit/test_sample_coverage_floor.py`. The limits of the measure are in the script's
docstring.

One real item remains: ArrowChart `range-annotations[].isValid` is on every arrow range
annotation in the samples but is not in the class. It looks like an editor-only check
flag, but we could not confirm that against Datawrapper's definition, so it is left
visible instead of hidden.

### Known unmodelled definition settings

Datawrapper's chart definitions list a few settings that no sample uses. They were
left out on purpose, so nobody needs to look into them again.

| Class | Setting | Why it is not modelled |
| --- | --- | --- |
| MultipleColumnChart | `tooltip-x-format` | No sample uses it. The library adds a setting only when a sample uses it or a live render shows it changes the picture; neither happened. |
| ArrowChart | `valueLabelFormatPercentage` | No sample uses it, and no live render has shown it changes the picture. |

If a real sample ever uses one of these, model it then.

## Checks every chart class must pass

Every chart class in `datawrapper/charts/registry.py` is held to the same checks,
and they start running the moment the class is added there. Most live in
`tests/unit/test_chart_class_contract.py`, and each failure says what to add. Older
classes have a few short, explained gaps that may only get smaller. New classes get
no exceptions.

| Check | What it requires |
| --- | --- |
| Registered | The class is in `CHART_CLASSES`, under the type string its `chart_type` field accepts. `get_chart()` reads the same list. |
| Samples | A folder `tests/samples/<name>/` with at least four real chart exports. Each has a `.json` capture and a `.csv` table beside it. |
| Real data | Each sample's table is real data, not the placeholder `"0-0"` and not empty. |
| Round trips | The sample round-trip test and the every-setting round-trip test pick the class up on their own. |
| Docs page | `docs/user-guide/charts/<name>-charts.md` (or `-plots.md`) with the sections "A simple example", "The data", "Key settings" and "Reference". |
| Simple example | "A simple example" is the first `##` section of the page: one Python block of about 15 lines (never more than 20), a few rows of data written inline (no `http`, no `read_csv`), and `chart.create()` at the end. `scripts/check_doc_examples.py` must run it, not skip it. |
| API reference | An `autoclass` entry in `docs/user-guide/api/chart-classes.rst`. |
| Exports | The class is in `__all__` of both `datawrapper` and `datawrapper.charts`. |
| Type checking | `tests/type_checking/test_type_rules.py` covers the class on its own. |
| Doctests | If the class's module has `>>>` examples, it is listed in `tests/doctest_modules.txt`. |

`tests/unit/test_ratchets.py` adds limits that may only go down: the accepted
round-trip differences, the `Any` type hints in `datawrapper/charts` (a type alias of `dict[str, Any]` is
not allowed, so the count cannot be hidden; use `JsonObject`), and the
size of the gap lists above. When you reduce one, lower the number in that file.
If you have to raise one, explain why in the pull request.

To add a chart class:

1. Write the class in `datawrapper/charts/<name>.py` and export it from
   `datawrapper/charts/__init__.py` and `datawrapper/__init__.py` (add it to both
   `__all__` lists).
2. Add it to `CHART_CLASSES` in `datawrapper/charts/registry.py`, keyed by the
   Datawrapper chart type.
3. Add at least four real samples (a `.json` and a `.csv` each) to
   `tests/samples/<name>/`, following `tests/samples/README.md`. The folder name
   is the class name in lower snake case without "Chart", "Plot" or "Map".
4. Run `make test`. The round-trip tests will list every setting the class does
   not yet read and write back. Fix them, or explain each one in the known-differences
   lists in `tests/integration/test_roundtrip_samples.py`.
5. Write the docs page (starting with "A simple example") and add the `autoclass` entry to the API reference, then
   run `make docs-check`.
6. Run `make check`, `make test`, `make doctest` and `make type-regression`.

## Checking defaults against Datawrapper

Datawrapper publishes, for every chart type, the settings a brand new chart starts
with. A saved copy of those settings (27 chart types) lives in
`tests/fixtures/datawrapper_default_settings.json`. The offline test
`tests/unit/test_default_settings_parity.py` compares what each chart class saves
for a new chart with that copy, setting by setting.

The test is strict in both directions. A difference that is not listed in
`KNOWN_DIFFERENCES` fails, and so does a listed difference that has gone away.
Each listed difference has a one-line reason.

To refresh the copy, run this with an API token set. It only reads from
Datawrapper, creates no chart and uses no credits:

```bash
uv run --env-file .env python scripts/refresh_default_settings.py
```

It says so when nothing changed, and otherwise summarizes what was added, removed
or changed. Review the change to the file and commit it. The tests themselves never
read the token.

When the parity test fails, decide which side is right:

1. If Datawrapper draws what its definition says, change the library default to
   match.
2. If the two only differ in how an empty value is written (for example `""`
   against `null`), or the definition does not match what Datawrapper draws, make
   a chart with each value, render both live, and compare the pictures. If they
   match, add an entry to `KNOWN_DIFFERENCES` with a plain reason.

When you add a chart class, add it to the class lists in that test. Refresh the
copy if the new type is missing from it, then work through any differences the
same way.

## Live checks

Some questions can only be answered by Datawrapper itself: "does this setting change the picture?" and "does a chart saved with the library's defaults look like one left to Datawrapper's own?" A few small tools in `scripts/` ask Datawrapper and compare the pictures. They are for maintainers and AI sessions. They need `DATAWRAPPER_ACCESS_TOKEN`, they spend API credits (creating a chart counts), and CI never runs them. No test calls the network.

| Question | Tool |
| --- | --- |
| Is there any credit left? | `make live-credits` (or `scripts/live_check_credits.py --yes`) makes and deletes one chart and prints `ok` or the 402 message. |
| Does a setting change the picture? | `scripts/live_check_settings.py CASES.json --yes` draws a baseline and each named case on one chart, and prints `SAME` or `CHANGES` for each. `scripts/examples/live_cases_example.json` shows the file format. |
| Do the library's defaults match Datawrapper's own picture? | `scripts/live_check_defaults.py ColumnChart --yes` draws a chart with nothing saved and one with the library's defaults. If they differ, it adds the library's settings one at a time on a second chart and lists the ones that changed the picture. |
| Does a chart still survive its whole life: create, `update()`, read back, publish, delete? | `make live-smoke` (or `scripts/live_smoke.py --yes`, with `--chart-class NAME` for another class) walks one throwaway chart through those steps with the library's own classes, prints one line per step, and exits non-zero if any step fails. A pretend API accepts anything, so only this can show that Datawrapper refuses a field. Run it once with a real token before a release. |
| What does a docs page's example really look like? | `make live-example LIVE_ARGS="range-plots"` (or `scripts/make_example_chart.py PAGE --yes`) runs the page's "A simple example" for real, publishes the chart, saves a PNG and prints the id, address and embed code. `--detailed` draws the detailed example as a throwaway chart and deletes it; `--reuse-id ID` updates a chart you already made. |
| Did an earlier run leave charts behind? | `make live-strays` lists charts whose title ends "(safe to delete)". Run `make live-strays LIVE_ARGS="--delete --yes"` to remove them. |

Run the scripts with `uv run python scripts/<name>.py ... --yes`, with the token in your environment. Pass `--budget N` to change how many charts a run may create.

**`--yes` is the guard.** Every script that creates, changes, publishes or deletes something refuses to start without `--yes` on its command line. It prints what it would do, sends nothing and exits with status 2. `live_find_strays.py` lists without `--yes`, but `--delete` needs it. `LiveSession` enforces the same rule: built without `confirmed=True` it raises `NotConfirmedError` before any request, so even a script that forgets to check cannot spend. A test fails if a new script that reaches the API is not in its list of scripts that require `--yes`.

Why a flag and not just the token: a token can reach any `uv run` in this repository, because the maintainer's shell sets `UV_ENV_FILE`, which loads the token file on its own. Removing the token variable with `env -u DATAWRAPPER_ACCESS_TOKEN` does not stop it. A builder once ran `make_example_chart.py` that way to test a refusal and it created and published a real chart. An environment variable can leak the same way; a flag typed in the command cannot. The `make live-*` targets are human commands and add `--yes` themselves. Builders and AI sessions must never add `--yes` to a command they were not asked to run live. Test with `--help` or the offline tests (`tests/unit/live_fakes.py`), never with real arguments.

The rule for adding a setting: add it only if a real sample uses it (`scripts/sample_coverage.py` shows which) or a live render shows it changes the picture. A setting that renders the same with and without it should not be in the library.

The budget rules, which `scripts/live_harness.py` enforces for every tool:

- Reuse one chart. Change its settings and draw it again rather than making a new chart for each case. Datawrapper merges what you save into what is already there, so a case file's `baseline` must list a starting value for every setting a case changes. The tool saves those values again before each case.
- A session may create 3 charts by default and never more than 20. Asking for one more fails before any credits are spent.
- Every chart is titled "... (safe to delete)" and is deleted when the run ends, even after an error or Ctrl-C. Each delete is checked by asking for the chart again and getting a 404. Anything that could not be deleted is named.
- The first 402 ("Insufficient API credits") stops the run with a plain message. Nothing is retried.
- The token is read only from the environment and is never printed or put in an error.

If a run is cut off hard (for example the computer loses power), run `make live-strays` afterwards to clean up.

Separately, `make docs-examples` runs the Python examples in the docs that build charts, with the network blocked. It needs no token and spends nothing. It lists how many examples ran, were skipped (with the reason) and failed, and a test runs it so a broken example fails CI.
