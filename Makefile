.PHONY: check design-check md-check test-gha

PYTHON = uv run --no-project --python 3.14 python

## check: verification gate for agents and humans: design checks, then Markdown line length
check: design-check md-check

## design-check: design-file prefixes, requirement and decision identifiers, and test tracing
design-check:
	$(PYTHON) scripts/design_check.py

## md-check: Markdown lines at most 100 characters (frontmatter and URL lines exempt)
md-check:
	git ls-files -z '*.md' | xargs -0 $(PYTHON) scripts/md_line_length.py

## test-gha: CI gate for GitHub Actions, run by .github/workflows/test.yml
test-gha: check
