.PHONY: check design-check pre-commit test test-gha

PYTHON = uv run --no-project --python 3.14 python

## check: verification gate for agents and humans: design checks, pre-commit hooks (ruff and
## Markdown line length), then tests
check: design-check pre-commit test

## design-check: design-file prefixes, requirement and decision identifiers, and test tracing
design-check:
	$(PYTHON) scripts/design_check.py

## pre-commit: the hooks in .pre-commit-config.yaml, on every file
pre-commit:
	uv run pre-commit run --all-files

## test: pytest on tests/
test:
	uv run pytest

## test-gha: CI gate for GitHub Actions, run by .github/workflows/test.yml: syncs from the lock
## file, and fails on unimplemented requirement tests
test-gha:
	uv sync --locked
	$(MAKE) design-check
	uv run pre-commit run --all-files
	uv run pytest --runxfail
