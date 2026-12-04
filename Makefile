.PHONY: check design-check md-check test test-gha

PYTHON = uv run --no-project --python 3.14 python

## check: verification gate for agents and humans: design checks, Markdown line length, then tests
check: design-check md-check test

## design-check: design-file prefixes, requirement and decision identifiers, and test tracing
design-check:
	$(PYTHON) scripts/design_check.py

## md-check: Markdown lines at most 100 characters (frontmatter and URL lines exempt)
md-check:
	git ls-files -z '*.md' | xargs -0 $(PYTHON) scripts/md_line_length.py

## test: pytest on tests/
test:
	uv run pytest

## test-gha: CI gate for GitHub Actions, run by .github/workflows/test.yml: syncs from the lock
## file, and fails on unimplemented requirement tests
test-gha: design-check md-check
	uv sync --locked
	uv run pytest --runxfail
