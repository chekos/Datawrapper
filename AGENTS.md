# Agent Guide

This repository is a lightweight Python wrapper for the Datawrapper API. It
ships a single importable package, `datawrapper/`, with an object-oriented
chart API (`datawrapper.charts`) and a lower-level legacy client
(`datawrapper.Datawrapper`).

For the library's internal design conventions (the object-oriented chart API,
reading and writing patterns, annotation mixins, serializer helpers), see
`docs/user-guide/design-notes.md`. This file covers repository structure and the
development/CI workflow instead.

To add a chart type (a new chart class, or new settings on an existing one), follow
`docs/user-guide/new-chart-types.md`. The `new-chart-type` skill in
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

Static types are checked with `ty` (`make type-check`), configured in
`[tool.ty]` in `pyproject.toml`. Prefer precise type hints over `Any`; add
`# ty: ignore[...]` comments only with a reason.

`make type-regression` (also part of `make check`) runs `ty` on tiny valid and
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
  "Checks every chart class must pass" in `docs/user-guide/design-notes.md`. Do not
  copy the list of classes into a test; read it from `tests/registry.py`.
- When fixing a bug, add a regression test that would fail before the fix.

## Documentation

Document the package's public behavior in the Sphinx source under `docs/`.
Update it with every user-facing API or behavior change, and build it with
`make docs-check`. Documentation is published by Read the Docs from
`.readthedocs.yaml`, not by a GitHub Actions deploy step — a push to `main`
triggers a Read the Docs build automatically.

## Changelog

For user-facing behavior, compatibility, or security changes, add a concise
entry under the appropriate `Unreleased` category in `CHANGELOG.md`. Do not
add entries for internal-only changes. Maintainers move entries into versioned
release sections.

## Releases

Follow `RELEASING.md` for the full checklist. The routine order is: merge the
approved release PR, confirm the exact version tag resolves to its merge
commit, obtain explicit approval for the tag-triggered package publication,
then create a public GitHub Release from that existing tag with concise
changelog-based notes. Agents may prepare release notes and validate a
release, but must not create tags, releases, or package publications without
explicit human approval. Agents also must not merge pull requests or change
repository settings.

## Change Guidelines

- Keep production code, tests, package configuration, and documentation aligned.
- Add tests for new library behavior under `tests/`.
- Use the configured Ruff and ty checks; do not introduce duplicate tooling
  without a project need. If a check is too slow or flaky, document the
  evidence in the PR and choose the strongest practical alternative instead of
  disabling it silently.
- Copy `.env.example` to `.env` or use `make bootstrap` in a linked worktree.
  Do not commit generated build output, virtual environments, `.env` files,
  `.env.worktree`, credentials, API tokens, or recordings of API responses
  containing private data.
- Do not edit `uv.lock` or dependency constraints unless the task is
  explicitly about dependency maintenance.
