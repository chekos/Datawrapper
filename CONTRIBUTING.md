# How to contribute

Thanks for helping improve `datawrapper`. Please keep changes focused and easy to review.

## Dependencies

Clone the repository and move into it on your terminal.

Install the locked development dependencies with `uv`:

```sh
make bootstrap
```

Install pre-commit to run quick local guardrails before each commit:

```sh
uv run pre-commit install
```

You can also run the full hook suite manually:

```sh
uv run pre-commit run --all-files
```

## Tests and checks

Run the full local validation suite before opening a pull request:

```bash
make check   # ruff lint/format, ty, deptry, zizmor
make test    # pytest, in random order
make doctest # the >>> examples in docstrings
make build   # sdist and wheel
```

We enforce ruff for linting and formatting, and [ty](https://github.com/astral-sh/ty) for static
typing; both are handled via pre-commit (ty on push). You can run either manually:

```bash
uv run ruff check
uv run ty check
```

`make type-regression` runs `ty` on tiny good and bad programs (in `tests/type_checking/`) with the
real rules from `pyproject.toml`, so the rules can't be quietly weakened. It needs the `dev` group
and is skipped when `ty` isn't installed.

Tests run in random order (`pytest-randomly`) so hidden dependencies between tests show up, and a run
no longer stops at the first failure. To repeat an order that failed, pass the seed printed at the top
of the run: `uv run pytest -p randomly --randomly-seed=123`. Use `make test-parallel` for a faster run.

The `>>>` examples in docstrings are tested too. The modules checked are listed in
`tests/doctest_modules.txt`; add a module there once its examples pass. Examples that need the API or
credentials get `# doctest: +SKIP`, and their module is listed in `tests/doctest_unverified_modules.txt`
instead. A test fails if a module with `>>>` examples is in neither list.

Warnings are errors in tests, except for the library's own deprecated `Datawrapper` client methods,
which the functional tests call on purpose. Fix any other warning rather than ignoring it.

See `AGENTS.md` for the full set of `make` targets, including `make check` (fast, non-mutating
checks) and `make verify` (the full local CI suite).

For quicker iteration, run targeted tests first, then finish with the full suite:

```bash
uv run pytest tests/unit/test_flags.py
uv run pytest tests/functional/test_chart_factory.py -k unsupported
```

## Test strategy

- Add or update tests for behavior changes and bug fixes.
- Keep the default test suite deterministic and credential-free. Tests that call the live
  Datawrapper API must be marked `@pytest.mark.api` and skipped unless `DATAWRAPPER_ACCESS_TOKEN`
  is set.
- Prefer mocked HTTP tests with `responses`, `pytest-mock`, or `unittest.mock` for regression
  coverage.
- Put fast isolated tests in `tests/unit/`, mocked multi-component tests in `tests/integration/`
  or `tests/functional/`, and real API smoke tests behind the `api` marker.
- Do not add `@pytest.mark.unit`, `integration` or `functional` yourself. The folder decides: the
  marker is added automatically, and pytest stops with a clear message if a test file sits outside
  `tests/unit/`, `tests/integration/`, `tests/functional/` or `tests/type_checking/`, or if a test
  carries a layer marker that disagrees with its folder. Unknown markers are errors
  (`--strict-markers`).
- Every test starts without `DATAWRAPPER_ACCESS_TOKEN`, and the token the client read when it was
  imported is reset too (an automatic fixture in `tests/conftest.py`). Set a token inside the test
  (`monkeypatch.setenv` or the `env_with_token` fixture). Only tests marked `api` keep the real one.
- Check real output. Avoid `assert x is not None`, `hasattr` checks, and bare `assert_called_once()`;
  assert the value, or the arguments the mock received.

## Before submitting

Before submitting your code please do the following steps:

1. Keep the change scoped to one purpose.
2. Add tests for the new or changed behavior.
3. Update documentation when user-facing behavior, setup, or commands change.
4. Run the full validation suite listed above.
5. Confirm you did not commit generated artifacts such as `.venv/`, `.ruff_cache/`, `.pytest_cache/`,
   `.ty/`, `htmlcov/`, `coverage.xml`, or `dist/`.

## Guidance for AI agents

AI-assisted pull requests are welcome when they follow the same contribution rules. Agents should
also read `AGENTS.md` before editing. Do not weaken linting, type checks, tests, or CI to hide
failures; if a check is impractical, explain the evidence and choose the strongest practical
alternative.

Now you're ready to submit your pull request.
