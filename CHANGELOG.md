# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Adopt the `palewire/python-open-source-template` development and agentic
  tooling: `AGENTS.md`, an expanded `Makefile`, PEP 735 `dependency-groups`,
  `ty` type checking, `deptry`, `zizmor`, `check-manifest`, and expanded
  pre-commit hooks (secrets/spelling/workflow-lint checks).
- Add CodeQL and OpenSSF Scorecard security-scanning workflows, issue/PR
  templates, and `CODEOWNERS`.

### Changed

- Replace `mypy` with [`ty`](https://github.com/astral-sh/ty) as the static
  type checker.

### Fixed

- Accept annotation numbers the Datawrapper editor stores as strings or
  decimals: `RangeAnnotation.opacity` (`"10"`) and `TextAnnotation.dx` and
  `dy` (`"3"`, `-29.5`). Charts with such annotations loaded with `get()` but
  failed validation when serialized again, so `update()` raised.
- Send each column's `number-format` in `ColumnFormatList`. The serializer
  dropped it along with the default values, so a column's number or date
  format was lost on create, and on every `update()` of a fetched chart.
- Map the `multiple-columns` API type to `MultipleColumnChart` in `get_chart()`.
  The factory keyed the class under `d3-bars-split`, so real multiple-column
  charts fell back to `BaseChart` and split-bar charts raised a chart type
  mismatch instead of falling back.

### Removed

- Remove the unused `rich` and `exceptiongroup` runtime dependencies.
- Remove the `mypy` optional dependency group (superseded by the `ty` entry
  in the `dev` dependency group).

### Security
