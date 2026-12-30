# Agent Guide

This repository is a Python library for building, publishing and managing
Datawrapper charts. It ships a single importable package, `datawrapper/`, with
an object-oriented chart API (`datawrapper.charts`) and a lower-level legacy
client (`datawrapper.Datawrapper`).

For the library's internal design conventions (the object-oriented chart API,
reading and writing patterns, annotation mixins, serializer helpers), see
`docs/agents/design-notes.md`. This file covers repository structure and the
development/CI workflow instead.

To add a chart type (a new chart class, or new settings on an existing one), follow
`docs/agents/new-chart-types.md`. The `new-chart-type` skill in
`.claude/skills/new-chart-type/SKILL.md` is the short version for AI assistants.

Prefer the object-oriented chart API (`BarChart`, `LineChart`, `get_chart`,
etc.) for new work. Treat lower-level `Datawrapper` methods as legacy
compatibility paths unless a task explicitly targets them.

## Repository Structure

- `datawrapper/`: The published package. `datawrapper/charts/` holds the
  chart classes; `datawrapper/__main__.py` is the CLI entry point.
- `tests/`: Unit, integration, and functional tests, organized under
  `tests/unit/`, `tests/integration/`, and `tests/functional/`.
- `docs/`: Sphinx documentation source, published to Read the Docs.
- `.github/workflows/`: Continuous integration, documentation, CodeQL, and
  Scorecard workflows.
- `Makefile`: Common development and verification commands.

## Development Workflow

Install dependencies with:

```sh
make bootstrap
```

The bootstrap uses Git metadata to identify the primary checkout. In a linked
worktree, it can share the primary checkout's ignored `.env` and creates an
ignored `.env.worktree` with a stable `WORKTREE_ID`.

Use these commands while making changes:

```sh
make check   # Fast, non-mutating lint, format, and type checks
make verify  # Full local CI suite: checks, tests, build, docs and doc examples
make linkcheck  # Check documentation links; needs the network, so not part of verify
make test-serial  # Debug tests without parallel workers
make test-parallel  # Use for the full, independent test suite
make doctest  # Run docstring examples for modules in tests/doctest_modules.txt
```

Use `make fix` or `make format` only when changes to source files are
intended. `make hooks` may also modify files.

Before committing, run the hook suite against all files:

```sh
uv run pre-commit run --all-files
```

Keep pull requests focused. Do not mix dependency upgrades, broad refactors,
generated artifacts, and product changes in one PR.

## Worktrees and Parallel Agents

- Edit only the current checkout. Never modify the primary checkout or sibling
  worktrees.
- Avoid broad clean, reset, or delete operations. Do not stop services that may
  be shared with another checkout or agent.
- Coordinate ownership of conflict-prone files such as lockfiles, schemas,
  and generated artifacts (`docs/_build*`, `htmlcov/`, `coverage.xml`).
- `pytest-xdist` runs tests in parallel, but it does not isolate external
  resources across worktrees. Give each worktree separate ports, caches, or
  containers when tests use them.

## Type Checking

Static types in `datawrapper/` and `scripts/` are checked with `ty` (`make type-check`), configured in
`[tool.ty]` in `pyproject.toml`. Prefer precise type hints over `Any`; add
`# ty: ignore[...]` comments only with a reason.

`make type-regression` (also part of `make test`) runs `ty` on tiny valid and
invalid programs in `tests/type_checking/` using the real `[tool.ty.rules]`, so
the rules cannot be silently weakened. It needs the `dev` group and skips when
`ty` is missing. Adding or removing a rule in `pyproject.toml` requires
updating those tests.

## Testing

- Put fast, isolated validation in `tests/unit/`.
- Put mocked multi-component behavior in `tests/integration/` or
  `tests/functional/`.
- The folder sets the `unit`/`integration`/`functional` marker automatically (a hook in
  `tests/conftest.py`). Do not add those markers by hand; collection fails for test files outside
  those folders or with a conflicting marker.
- Every test runs without `DATAWRAPPER_ACCESS_TOKEN` (an automatic fixture clears it, including the
  copy the client captures at import). Set one inside the test when needed.
- Assert real values or mock arguments, not `is not None`, `hasattr`, or bare `assert_called_once()`.
- Mark tests that require the real Datawrapper API with `@pytest.mark.api`
  and a `DATAWRAPPER_ACCESS_TOKEN` skip guard. The default local and CI test
  runs must pass without credentials.
- Prefer `responses`, `pytest-mock`, or `unittest.mock` over live HTTP calls
  for regression tests.
- Tests run in random order (`pytest-randomly`) and do not stop at the first
  failure. Tests must not depend on order; reproduce a failure with
  `--randomly-seed=<seed>`.
- Warnings are errors, except the library's own deprecated `Datawrapper`
  client method warnings. Do not add broader ignores.
- Docstring `>>>` examples are tested for modules listed in
  `tests/doctest_modules.txt` (`make doctest`). They must pass without network
  or credentials. Modules whose examples need the API are marked
  `# doctest: +SKIP` and listed in `tests/doctest_unverified_modules.txt`.
  `tests/unit/test_doctest_inventory.py` requires every source module with a
  `>>>` example to be in exactly one of the two lists. For new API-dependent
  examples, use `+SKIP` or a plain indented block without `>>>`.
- Chart classes are listed once, in `datawrapper/charts/registry.py`. A class added
  there is automatically held to the checks in
  `tests/unit/test_chart_class_contract.py` and `tests/unit/test_ratchets.py`; see
  "Checks every chart class must pass" in `docs/agents/design-notes.md`. Do not
  copy the list of classes into a test; read it from `tests/registry.py`.
- When fixing a bug, add a regression test that would fail before the fix.
- `make break-the-code FILES=<path>` makes small mistakes in a copy of the code, one at a
  time, and lists the ones no test notices. Run it by hand after adding a lot of logic; it
  is not part of `make check` or CI. A line it lists needs a test only if a user could see
  the difference.

## Documentation

Document the package's public behavior in the Sphinx source under `docs/`.
Update it with every user-facing API or behavior change, and build it with
`make docs-check`. Documentation is published by Read the Docs from
`.readthedocs.yaml`, not by a GitHub Actions deploy step — a push to `main`
triggers a Read the Docs build automatically.

The chart gallery is built from one Python file per chart,
`docs/gallery/examples/<folder>/<name>.py`, named after a sample in
`tests/samples/`. That file is the only copy of the code: the gallery pages, the
guide pages (with the `gallery-example` directive) and the tests all read it.
`docs/_ext/gallery_pages.py` writes the gallery pages during the docs build, so
do not edit or commit them. If you change an example, set `out_of_date` to `true`
for it in `docs/gallery/published.json`.

## Changelog

For user-facing behavior, compatibility, or security changes, add a concise
entry under the appropriate `Unreleased` category in `CHANGELOG.md`. Do not
add entries for internal-only changes. Maintainers move entries into versioned
release sections.

## Releases

Follow `RELEASING.md` for the full checklist. The routine order is: merge the
release PR, confirm the exact version tag resolves to its merge commit, publish
from that tag, then create a public GitHub Release from the existing tag with
concise changelog-based notes.

The maintainer has given agents permission to merge, tag and release, within
these limits (details in `RELEASING.md`, "Agent Boundaries"):

- **Merging.** An agent may merge a pull request when CI is green, there is no
  merge conflict, and every review thread is resolved. Use the repository's
  squash merge. Merge a stack from the top, one pull request at a time, and wait
  for CI after each.
- **Release candidates.** Once the maintainer has named the version, an agent may
  tag `X.Y.ZrcN` and run the TestPyPI workflow.
- **Final releases.** An agent may tag the final version, publish it and create the
  GitHub Release only after the maintainer has named that exact version in the
  conversation or on the tracking issue, and after a release candidate of it was
  installed from TestPyPI without problems. The agent never picks the version.
- **Never:** change repository settings, secrets or environments, force-push,
  move or delete a published tag, or yank a release. Stop and ask the maintainer
  if a step fails.

## Change Guidelines

- Keep production code, tests, package configuration, and documentation aligned.
- Add tests for new library behavior under `tests/`.
- Use the configured Ruff and ty checks; do not introduce duplicate tooling
  without a project need. If a check is too slow or flaky, document the
  evidence in the PR and choose the strongest practical alternative instead of
  disabling it silently.
- Limits only get stricter: test coverage must stay at 97% or more
  (`COVERAGE_FAIL_UNDER` in the `Makefile`), and no function may be more complicated
  than `max-complexity` in `pyproject.toml`. `make dead-code` finds unused code.
- Copy `.env.example` to `.env` or use `make bootstrap` in a linked worktree.
  Do not commit generated build output, virtual environments, `.env` files,
  `.env.worktree`, credentials, API tokens, or recordings of API responses
  containing private data.
- Do not edit `uv.lock` or dependency constraints unless the task is
  explicitly about dependency maintenance.
