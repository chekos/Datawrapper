# Tests

How the suite is laid out and why. The day-to-day rules are in
[CONTRIBUTING.md](../CONTRIBUTING.md) and [AGENTS.md](../AGENTS.md).

- `tests/unit/`: fast, isolated tests. `test_client_*.py` fake the Datawrapper web
  API and assert the exact requests the legacy client sends.
- `tests/integration/` and `tests/functional/`: charts working with a mocked client,
  and sample-based round trips.
- `tests/type_checking/`: runs `ty` on small good and bad programs.
- The folder sets the `unit`, `integration`, `functional` or `type_checking`
  marker. A test file outside those folders, or a test with a marker that
  disagrees with its folder, stops collection (see `tests/conftest.py`).
- The list of chart classes lives in one place, `datawrapper/charts/registry.py`.
  `tests/registry.py` builds on it, and tests that loop over every chart read it
  instead of repeating the list. `tests/unit/test_chart_class_contract.py` fails
  for a registered class that lacks samples, docs (including a short, runnable
  "A simple example" at the top of its page), exports or the like, and
  `tests/unit/test_ratchets.py` holds limits that may only go down, including the count of
  `Any` type hints in `datawrapper/charts` (exact match: lower the pinned number
  when you remove one). See "Checks
  every chart class must pass" in `docs/user-guide/design-notes.md`.
- Every test starts without `DATAWRAPPER_ACCESS_TOKEN`. Only `api` tests keep it.

## Practical broken-behavior evidence

Each row is a temporary change to the production code, made one at a time. We ran
the suite (`pytest -m "not api"`, fixed order) with the change in place, confirmed
that at least one test failed for the reason shown, then restored the file
with `git checkout -- <file>` and checked that `git diff` was empty. No production
change is committed.

| Area | Broken behavior | What failed |
| --- | --- | --- |
| Chart factory type map | `d3-bars` pointed at `ColumnChart` | `tests/functional/test_chart_factory.py::test_get_chart_bar_chart` (4 failed) |
| Chart factory type map | `column-chart` pointed at `BarChart` | `test_chart_factory.py::test_get_chart_column_chart` and, in the new `tests/unit/test_chart_factory_type_map.py`, `test_known_type_returns_its_class[column-chart-ColumnChart]` (3 failed). That new file checks all eight types in one place. |
| Chart factory type map | `d3-arrow-plot` removed from the map | `test_get_chart_arrow_chart` (fell back to `BaseChart` and warned) |
| Chart factory token | Empty `DATAWRAPPER_ACCESS_TOKEN` no longer turned into `None` | `test_public_api_guardrails.py::test_get_chart_converts_empty_environment_token_to_none` |
| Client headers | `Bearer` replaced with `Token` | `test_client_chart_requests.py::TestGetChart::test_get_chart` and 8 more |
| Client headers | PATCH sent `text/plain` | `test_client_transport.py::TestWriteVerbs::test_patch_sets_json_content_type` |
| Client headers | PATCH ignored `extra_headers` | Not caught at first. Added the `patch`, `put` and `delete` cases to `test_extra_headers_override_defaults`; now fails on `'*/*' == 'text/csv'` |
| Client timeouts | GET default cut from 15 to 5 seconds | `test_client_transport.py::TestTimeouts::test_default_timeouts[get-15]` |
| Client timeouts | POST default cut from 30 to 10 seconds | `test_client_chart_requests.py::TestCreateChart::test_minimal` (`10 == 30`) |
| Client error mapping | GET no longer raised `RateLimitError` on 429 | `TestErrorMapping::test_429_raises_rate_limit_with_api_message[get]` |
| Client response parsing | CSV replies returned as bytes, not a DataFrame | `test_client_chart_requests.py::TestChartData::test_get_data_csv` |
| Client query building | `published` sent as `True` instead of `true` | `TestGetCharts::test_defaults` |
| Client query building | `limit` sent as `limits` | `TestGetCharts::test_defaults` |
| Client export query | `borderWidth` sent as `borderwidth` | `TestExportChart::test_default_query_and_file` |
| Client export query | `transparent` sent as `True` instead of `true` | `TestExportChart::test_default_query_and_file` |
| Chart export | `theme` sent under the wrong name | `test_base_export.py::TestExportTheme::test_theme_sent_when_provided[png]` |
| Chart export | Width sent as the height | `TestExportPNG::test_export_png_with_all_parameters` (`'800' == '600'`) |
| Chart export | Color `mode` ignored | `TestExportHeightUnitMode::test_png_mode_default_and_override` |
| Chart export | `inch` rejected as a unit | Not caught at first. Added the `inch` case to `TestExportHeightUnitMode::test_unit_default_and_override`; now fails with `Invalid unit: inch` |
| Chart serialize | Chart language ignored | `test_roundtrip_samples.py::test_sample_survives_round_trip[column-working-hours]` |
| Chart serialize | Theme written only when empty | `test_base_serialization.py::test_base_chart_serialization_includes_root_metadata` and 3 more |
| Chart deserialize | `get()` forgot to set `chart_id` | `test_chart_get_method.py::TestBaseChartGet::test_get_client_creation` and 3 more |
| Chart deserialize | `get()` skipped the chart-type check | `TestChartGetIntegration::test_chart_type_mismatch_error` |
| Number-format transform | String `"0"` divisor written to the API | `test_column_format_list_number_divisor.py::...::test_serialize_string_zero_excluded` |
| Number-format transform | Column `type` default and non-default swapped | `test_roundtrip_samples.py::test_second_save_matches_first[stacked_bar-candy]` |
| Number-format transform | Column settings dropped when reading the API format | `...::test_deserialize_from_api_format` (`0 == 6`) |
| Serializers | Flag replacement `enabled` inverted | `test_arrow_chart.py::TestArrowChartCreation::test_serialize_with_flags` and 25 more |
| Serializers | Plot height `fixed` and `ratio` swapped | `test_column_chart.py::TestColumnChartCreation::test_serialize_plot_height_fixed` and 27 more |
| Y grid (column charts) | `ColumnChart` read `y_grid` from `y-grid` instead of `grid-lines` | `tests/unit/test_y_grid_keys.py` (9 failed). Datawrapper draws the grid of a column chart from `grid-lines` and ignores `y-grid`, as checked on the live API. |
| Y grid (column charts) | `ColumnChart` stopped writing `grid-lines` | `tests/unit/test_y_grid_keys.py::TestColumnChartYGrid::test_both_keys_are_written` and the save-and-read cases (11 failed) |
| Y grid (multiple columns) | `MultipleColumnChart` wrote the ignored `grid-lines` key again | `test_y_grid_keys.py::TestYGridKeysDifferByChartType::test_only_column_charts_write_grid_lines` (1 failed), and `test_y_grid_is_written_only_as_y_grid` in `test_serializer_edge_cases.py` |
| Color and group flags | `color-by-column` and `group-by-column` ignored what was read and were worked out from the color map and the grouping column again | `tests/unit/test_color_and_group_by_column.py` (24 failed across the six chart classes) and `test_roundtrip_samples.py::test_sample_survives_round_trip` for `bar/european-turnout`, `stacked_bar/sugar` and three `multiple_column` samples |

One change was not tested for, on purpose. Dropping the `accept: */*` header from
GET is invisible on the wire, because `requests` adds `Accept: */*` by default, so
no test about real requests can tell the difference.

## Defaults match Datawrapper's own

`tests/fixtures/datawrapper_default_settings.json` is a saved copy of the settings
Datawrapper's own chart definitions give a new chart of each type.
`tests/unit/test_default_settings_parity.py` compares it with what each chart class
saves, offline and without a token.

- Refresh the copy with `uv run --env-file .env python scripts/refresh_default_settings.py`.
  It needs an API token, only reads from Datawrapper and uses no credits. It reports
  "Nothing changed" when the copy is current.
- A failure names the setting and both values. Either fix the library default, or,
  after rendering both versions live and seeing the same picture, add an entry with a
  plain reason to `KNOWN_DIFFERENCES`. If a listed difference stops differing, the
  test fails until you remove it.
- A new chart class goes into the class lists in that test (and, if its type is not
  in the copy, refresh the copy first).

## Live checks (maintainers only)

The scripts named `live_*.py` in `scripts/` ask the real Datawrapper service questions the offline tests cannot, such as whether a setting changes the picture. They need `DATAWRAPPER_ACCESS_TOKEN` and spend API credits, and every one that creates, changes or deletes refuses to run without `--yes` on its command line (a token can reach any `uv run` here, so the token alone is not permission; test with `--help` or the fakes, never with real arguments), so they never run in CI and no test calls the network. Their own tests (`tests/unit/test_live_harness.py`, `tests/unit/test_live_check_scripts.py`, `tests/unit/test_live_smoke.py`, `tests/unit/test_make_example_chart.py`) use a pretend Datawrapper.

- `make live-credits`: one create-and-delete, prints `ok` or the 402 message.
- `make live-smoke`: one chart through create, `update()`, read back, publish and delete with the library's own classes; a table of steps, non-zero exit on any failure. Run it once with a real token before a release.
- `make live-example LIVE_ARGS="range-plots"` (or `scripts/make_example_chart.py PAGE --yes`): runs a chart docs page's "A simple example" for real, publishes the chart, saves the PNG and prints the id, the address and the embed code (fixed size, and the responsive iframe-plus-script style the docs use). `--detailed` runs the detailed example as a throwaway "(safe to delete)" chart and deletes it; `--reuse-id ID` updates an existing chart instead of making a new one; `--png-dir` says where the pictures go. `--help` needs no token. It is not part of `check`, `verify` or `test`.
- `make live-strays`: lists leftover "(safe to delete)" charts; add `LIVE_ARGS="--delete --yes"` to remove them.
- `scripts/live_check_settings.py CASES.json --yes`: `SAME` or `CHANGES` for each case (example: `scripts/examples/live_cases_example.json`).
- `scripts/live_check_defaults.py ClassName --yes`: library defaults against Datawrapper's own, with the settings that differ.

Evidence rule: add a setting only if a sample uses it or a live render shows it changes the picture. Budget rules: reuse one chart, stop at the first 402, and clean up strays. See "Live checks" in `docs/user-guide/design-notes.md`.

`scripts/local_render.py CASES.json` is not a live check: it needs no token or credits. It borrows the drawing code from a public published chart, draws each case in a headless Chrome on your computer and prints `SAME` or `CHANGES` (examples: `scripts/examples/local_cases_table.json` and `local_cases_map.json`; `--png-dir` saves pictures; `--help` for the rest). It needs Chrome and the network, so it never runs in CI. It compares the drawn HTML, and for maps a screenshot as well (maps are painted on a canvas, so a color change does not show in the HTML). Tables and choropleth maps have a default chart to borrow from (pass `--embed-chart` for other types, or for a map with another base map than `us-states`). Map case files name the data columns with `axes` and `column_format`. Use it for a first look, then confirm with a live check. A case file written for `live_check_settings.py` works here; the reverse is not always true, because the live script needs a `baseline` value for every key a case sets and ignores `compare_with`, `axes` and `column_format`.

`make docs-examples` (no token, no credits) runs the chart-building Python examples in the docs with the network blocked. `tests/unit/test_check_doc_examples.py` runs it as part of the normal tests.
