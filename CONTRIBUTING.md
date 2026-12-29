# How to contribute

Thanks for helping improve `datawrapper`. Please keep changes focused and easy to review.

## Set up

Clone the repository, move into it and install the locked development dependencies:

```sh
make bootstrap
uv run pre-commit install   # run the quick checks before each commit
```

## Check your work

```sh
make check    # lint, format and type checks (fast, changes nothing)
make test     # the test suite, in random order
make doctest  # the >>> examples in docstrings
make verify   # everything CI runs
```

`AGENTS.md` lists every `make` target and the testing rules: where tests go, how to
mock the network, and how to repeat a failing random order. Warnings are errors in
tests, so fix them instead of ignoring them.

## Before submitting

1. Keep the change to one purpose.
2. Add tests for new or changed behavior, and a test that fails without the fix for a bug.
3. Update the documentation when user-facing behavior, setup or commands change, and add
   a line to `CHANGELOG.md` under `Unreleased`.
4. Run the checks above.
5. Do not commit generated files such as `.venv/`, `htmlcov/`, `coverage.xml` or `dist/`.

## AI assistants

AI-assisted pull requests are welcome under the same rules. Read `AGENTS.md` first. Do
not weaken linting, type checks, tests or CI to hide a failure; if a check is
impractical, explain why and choose the strongest practical alternative.
