.DEFAULT_GOAL := help

UV ?= uv
UV_PYTHON ?=
PYTHON ?= python3
PACKAGE ?= datawrapper
COVERAGE_FAIL_UNDER ?= 97
WHEEL_DIR ?=
TEST_ARGS ?=
RUN = $(if $(UV_PYTHON),UV_PYTHON=$(UV_PYTHON)) $(UV) run

.PHONY: all help bootstrap install install-all install-dev install-test install-docs check verify diff-check lint format-check format fix type-check type-regression dead-code dependency-check workflow-check manifest-check test test-serial test-parallel doctest coverage build package-check package-verify docs docs-check linkcheck docs-examples live-credits live-smoke live-example schema-drift break-the-code agent-test-prepare agent-test-grade basemap-names live-strays build-docs serve-docs hooks clean

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "}; /^[a-zA-Z0-9_-]+:.*## / {printf "%-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

bootstrap: ## Prepare this checkout and install locked dependencies
	$(PYTHON) scripts/worktree_bootstrap.py --uv "$(UV)"

install: install-all ## Install all development dependencies

install-all: ## Install every dependency group
	$(UV) sync --all-groups --locked

install-dev: ## Install dependencies for static checks
	$(UV) sync --group dev --locked

install-test: ## Install dependencies for tests
	$(UV) sync --group test --locked $(if $(UV_PYTHON),--python $(UV_PYTHON))

install-docs: ## Install dependencies for documentation
	$(UV) sync --group docs --locked

all: verify ## Run the complete verification suite

check: diff-check lint format-check type-check dead-code dependency-check workflow-check ## Run fast, non-mutating code checks

verify: check test doctest manifest-check build docs-check docs-examples ## Run all local CI checks (not linkcheck, which needs the network)

diff-check: ## Check the diff for whitespace errors
	git diff --check

lint: ## Check code with Ruff
	$(RUN) ruff check

format-check: ## Check formatting with Ruff
	$(RUN) ruff format --check

format: ## Format code with Ruff
	$(RUN) ruff format

fix: ## Apply Ruff lint fixes and formatting
	$(RUN) ruff check --fix
	$(RUN) ruff format

type-check: ## Check static types with ty
	$(RUN) ty check

type-regression: ## Check that the ty rules still catch mistakes (needs the dev group)
	$(RUN) --group dev pytest tests/type_checking -m type_checking --no-cov -p no:randomly

dead-code: ## Find code that is never used with Vulture
	$(RUN) vulture

dependency-check: ## Check dependency declarations with Deptry
	$(RUN) deptry .

workflow-check: ## Audit GitHub Actions workflows with Zizmor
	$(RUN) zizmor .github/workflows

manifest-check: ## Check source distribution contents
	$(RUN) check-manifest

test: ## Run tests serially
	$(RUN) pytest $(TEST_ARGS)

test-serial: test ## Run tests without parallel workers

test-parallel: ## Run tests with parallel workers
	$(RUN) pytest -n auto $(TEST_ARGS)

doctest: ## Run the >>> examples in the modules listed in tests/doctest_modules.txt
	$(RUN) pytest --doctest-modules $$(grep -v '^\#' tests/doctest_modules.txt) -o addopts="" -p no:cacheprovider

coverage: ## Enforce coverage for PACKAGE
	@test -n "$(PACKAGE)" || { echo "Set PACKAGE to the library import name."; exit 2; }
	$(RUN) pytest $(TEST_ARGS) --cov="$(PACKAGE)" --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under="$(COVERAGE_FAIL_UNDER)"

build: ## Build source and wheel distributions
	rm -rf dist
	$(UV) build --sdist --wheel
	$(RUN) twine check dist/*

package-check: ## Install and import PACKAGE in an isolated environment (builds a wheel unless WHEEL_DIR is set)
	@test -n "$(PACKAGE)" || { echo "Set PACKAGE to the library import name."; exit 2; }
	@set -e; temp_dir=$$(mktemp -d); trap 'rm -rf "$$temp_dir"' EXIT; \
	wheel_dir="$(WHEEL_DIR)"; \
	if [ -z "$$wheel_dir" ]; then wheel_dir="$$temp_dir/dist"; $(UV) build --wheel --out-dir "$$wheel_dir"; fi; \
	$(RUN) check-wheel-contents "$$wheel_dir"/*.whl; \
	$(UV) venv --no-project "$$temp_dir/venv"; \
	$(UV) pip install --python "$$temp_dir/venv/bin/python" "$$wheel_dir"/*.whl; \
	cd "$$temp_dir" && "$$temp_dir/venv/bin/python" -c 'import importlib; importlib.import_module("$(PACKAGE)")'

package-verify: package-check coverage ## Run package import and coverage checks

docs: ## Build HTML documentation
	$(RUN) sphinx-build -M html docs docs/_build

docs-check: ## Build documentation and fail on warnings
	$(RUN) sphinx-build -M html docs docs/_build -W --keep-going

docs-examples: ## Run the chart-building Python examples in the docs with the network blocked (no token needed)
	$(RUN) python scripts/check_doc_examples.py

break-the-code: ## Break the code in small ways and list what no test notices: make break-the-code FILES=datawrapper/charts/checks.py (add BREAK_ARGS="--limit 300")
	$(RUN) python scripts/break_the_code.py $(FILES) $(BREAK_ARGS)

agent-test-prepare: ## Make ten chart requests for AI agents to answer: make agent-test-prepare FOLDER=/tmp/agents (add AGENT_ARGS="--testpypi VERSION" for a release candidate)
	$(RUN) python scripts/agent_test.py prepare "$(FOLDER)" $(AGENT_ARGS)

agent-test-grade: ## Grade the answers: make agent-test-grade FOLDER=/tmp/agents
	$(RUN) python scripts/agent_test.py grade "$(FOLDER)"

basemap-names: ## Refresh the list of base maps that chart.check() uses (needs the network)
	curl -fsS https://api.datawrapper.de/v3/basemaps | jq -r '.[].id' | LC_ALL=C sort -u > datawrapper/charts/basemap_names.txt.new
	test -s datawrapper/charts/basemap_names.txt.new && mv datawrapper/charts/basemap_names.txt.new datawrapper/charts/basemap_names.txt

linkcheck: ## Check documentation links and fail on warnings (needs the network, so it is not part of verify)
	$(RUN) sphinx-build -M linkcheck docs docs/_build -W --keep-going

build-docs: docs ## Build HTML documentation

serve-docs: ## Serve documentation with live reload
	$(RUN) sphinx-autobuild -b html docs docs/_build/html

live-credits: ## Check the Datawrapper account still has API credits (needs DATAWRAPPER_ACCESS_TOKEN; uses API credits)
	$(RUN) python scripts/live_check_credits.py --yes

live-smoke: ## Run one chart through create, update, read back, publish and delete on the real service (needs DATAWRAPPER_ACCESS_TOKEN; uses API credits; not part of check, verify or test)
	$(RUN) python scripts/live_smoke.py --yes $(LIVE_ARGS)

live-example: ## Run a docs page's example on the real service, publish it, save the PNG and print the embed code: make live-example LIVE_ARGS="range-plots" (add --reuse-id ID to update a chart; needs DATAWRAPPER_ACCESS_TOKEN; uses API credits; not part of check, verify or test)
	$(RUN) python scripts/make_example_chart.py --yes $(LIVE_ARGS)

schema-drift: ## Compare Datawrapper's published settings list with what each chart class supports (needs the network, no token or credits; not part of check, verify or test)
	$(RUN) python scripts/check_schema_drift.py $(DRIFT_ARGS)

live-strays: ## List throwaway "(safe to delete)" charts; add LIVE_ARGS="--delete --yes" to remove them (needs DATAWRAPPER_ACCESS_TOKEN)
	$(RUN) python scripts/live_find_strays.py $(LIVE_ARGS)

hooks: ## Run all pre-commit hooks (may modify files)
	$(RUN) pre-commit run --all-files

clean: ## Remove generated files and caches
	rm -rf build dist docs/_build docs/_build_html .coverage htmlcov .pytest_cache .ruff_cache .ty coverage.xml
	find . -maxdepth 1 -type d -name "*.egg-info" -prune -exec rm -rf {} +
	find . -path ./.venv -prune -o -type d -name __pycache__ -prune -exec rm -rf {} +
