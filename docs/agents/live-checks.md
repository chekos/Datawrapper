# Live checks

Checks that ask Datawrapper itself, run by maintainers and AI sessions. Part of the [design notes](design-notes.md).


Some questions can only be answered by Datawrapper itself: "does this setting change the picture?" and "does a chart saved with the library's defaults look like one left to Datawrapper's own?" A few small tools in `scripts/` ask Datawrapper and compare the pictures. They are for maintainers and AI sessions. They need `DATAWRAPPER_ACCESS_TOKEN`, they spend API credits (creating a chart counts), and CI never runs them. No test calls the network.

| Question | Tool |
| --- | --- |
| Is there any credit left? | `make live-credits` (or `scripts/live_check_credits.py --yes`) makes and deletes one chart and prints `ok` or the 402 message. |
| Does a setting change the picture? | `scripts/live_check_settings.py CASES.json --yes` draws a baseline and each named case on one chart, and prints `SAME` or `CHANGES` for each. `scripts/examples/live_cases_example.json` shows the file format. |
| Do the library's defaults match Datawrapper's own picture? | `scripts/live_check_defaults.py ColumnChart --yes` draws a chart with nothing saved and one with the library's defaults. If they differ, it adds the library's settings one at a time on a second chart and lists the ones that changed the picture. |
| Does a chart still survive its whole life: create, `update()`, read back, publish, delete? | `make live-smoke` (or `scripts/live_smoke.py --yes`, with `--chart-class NAME` for another class) walks one throwaway chart through those steps with the library's own classes, prints one line per step, and exits non-zero if any step fails. A pretend API accepts anything, so only this can show that Datawrapper refuses a field. Run it once with a real token before a release. |
| What does a docs page's example really look like? | `make live-example LIVE_ARGS="range-plots"` (or `scripts/make_example_chart.py PAGE --yes`) runs the page's "A simple example" for real, publishes the chart, saves a PNG and prints the id, address and embed code. `--reuse-id ID` updates a chart you already made. |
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
