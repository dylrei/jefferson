"""Tests for the `add-repo` skill's template command (JEF-REQ-0008, JEF-DES-0006)."""

import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "template_files", ROOT / "skills" / "add-repo" / "template_files.py"
)
template_files = importlib.util.module_from_spec(spec)
spec.loader.exec_module(template_files)

TEMPLATE_MAKEFILE = """.PHONY: check test test-gha

PYTHON = uv run python

## check: everything
check: test

## test: pytest
test:
\tuv run pytest

## test-gha: CI gate
test-gha:
\tuv sync --locked
\t$(PYTHON) -m pytest --runxfail
"""
REPO_MAKEFILE = """.PHONY: test

## test: our own tests
test:
\tpytest -q
"""


@pytest.fixture
def template(tmp_path):
    path = tmp_path / "template"
    for relative, text in {
        "README.md": "# Template\n",
        "AGENTS.md": "# AGENTS.md\n",
        ".github/workflows/test.yml": "on: push\n",
        "design/repo-template.md": "# Repository Template\n",
        "Makefile": TEMPLATE_MAKEFILE,
    }.items():
        (path / relative).parent.mkdir(parents=True, exist_ok=True)
        (path / relative).write_text(text, encoding="utf-8")
    (path / ".git").mkdir()
    (path / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path, monkeypatch):
    devroot = tmp_path / "devroot"
    path = devroot / "repos" / "tools"
    path.mkdir(parents=True)
    (devroot / "policy-council.yaml").write_text("agents: {}\n", encoding="utf-8")
    (path / "README.md").write_text("# Tools, our own\n", encoding="utf-8")
    (path / "Makefile").write_text(REPO_MAKEFILE, encoding="utf-8")
    monkeypatch.chdir(devroot)
    return path


def run(template, *args):
    return template_files.main(list(args), fetcher=lambda scratch: template)


@pytest.mark.requirement("JEF-REQ-0008")
def test_compare_lists_what_the_template_has_and_the_repository_lacks(template, repo, capsys):
    assert run(template, "compare", "tools") == 0
    out = capsys.readouterr().out
    files = out.split("missing files:")[1].split("missing make targets:")[0].split()
    assert files == [
        ".github/workflows/test.yml",
        "AGENTS.md",
        "design/repo-template.md",
    ]
    targets = out.split("missing make targets:")[1]
    assert "  check" in targets and "  test-gha (uses variables PYTHON)" in targets
    assert "  test\n" not in targets and "  test (" not in targets
    assert ".git/config" not in out
    assert "    | \tuv sync --locked" in out


@pytest.mark.requirement("JEF-REQ-0008")
def test_adds_missing_files_and_targets_and_changes_nothing_else(template, repo, capsys):
    readme = (repo / "README.md").read_text("utf-8")
    before = (repo / "Makefile").read_text("utf-8")
    args = ["add", "tools", "--file", "AGENTS.md", "--file", ".github/workflows/test.yml"]
    assert run(template, *args, "--make-target", "test-gha") == 0
    assert (repo / "AGENTS.md").read_text("utf-8") == "# AGENTS.md\n"
    assert (repo / ".github" / "workflows" / "test.yml").is_file()
    assert (repo / "README.md").read_text("utf-8") == readme
    makefile = (repo / "Makefile").read_text("utf-8")
    assert makefile.startswith(before), "the Makefile's own text must stay as it was"
    added = makefile[len(before) :]
    assert ".PHONY: test-gha" in added
    assert "## test-gha: CI gate\ntest-gha:\n\tuv sync --locked\n" in added
    assert "pytest\n" not in added.replace("-m pytest", ""), "only the asked-for target"
    assert not (repo / "design").exists(), "only the asked-for files"


@pytest.mark.requirement("JEF-REQ-0008")
def test_never_replaces_anything_and_adds_nothing_when_one_cant_be_added(template, repo, capsys):
    for args in (
        ["--file", "README.md"],
        ["--file", "Makefile"],
        ["--file", "AGENTS.md", "--file", "README.md"],
        ["--file", "AGENTS.md", "--make-target", "test"],
        ["--make-target", "missing"],
        ["--file", "not-in-template.md"],
        ["--file", "../outside.md"],
        ["--file", ".git/config"],
    ):
        assert run(template, "add", "tools", *args) == 1, args
    assert (repo / "README.md").read_text("utf-8") == "# Tools, our own\n"
    assert (repo / "Makefile").read_text("utf-8") == REPO_MAKEFILE
    assert not (repo / "AGENTS.md").exists()


@pytest.mark.requirement("JEF-REQ-0008")
def test_never_writes_through_a_link(template, repo, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, repo / "design")
    assert run(template, "add", "tools", "--file", "design/repo-template.md") == 1
    assert list(elsewhere.iterdir()) == []


@pytest.mark.requirement("JEF-REQ-0008")
def test_refuses_repositories_it_shouldnt_touch(template, repo):
    for name in ("primary", "framework", "../tools", ".hidden", "absent"):
        assert run(template, "compare", name) == 1, name


@pytest.mark.requirement("JEF-REQ-0008")
def test_fetches_the_template_shallowly_with_nothing_able_to_run_code(tmp_path):
    seen = {}

    def fake_run(command, env, cwd, check, stdout):
        seen.update(command=command, env=env)
        return subprocess.CompletedProcess(command, 0)

    path = template_files.fetch(tmp_path, run=fake_run)
    command = seen["command"]
    assert command[-3:] == ["--", template_files.TEMPLATE_URL, str(path)]
    assert "--depth=1" in command
    for setting in ("core.hooksPath=/dev/null", "credential.helper=", "protocol.allow=never"):
        assert setting in command
    assert seen["env"]["GIT_CONFIG_GLOBAL"] == "/dev/null"


@pytest.mark.requirement("JEF-REQ-0008")
def test_uses_only_the_standard_library():
    source = (ROOT / "skills" / "add-repo" / "template_files.py").read_text("utf-8")
    imports = {
        line.split()[1].split(".")[0]
        for line in source.splitlines()
        if line.startswith(("import ", "from "))
    }
    assert imports <= {
        "__future__",
        "importlib",
        "os",
        "re",
        "shutil",
        "stat",
        "subprocess",
        "sys",
        "tempfile",
        "pathlib",
    }
