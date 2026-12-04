"""Tests for the `add-repo` skill's command (JEF-REQ-0006, JEF-DES-0004)."""

import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "add_repo", ROOT / "skills" / "add-repo" / "add_repo.py"
)
add_repo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(add_repo)

SETTINGS = """# Settings for this council's scripts. Never secrets, only their variables' names.
agents:
  jefferson:
    affiliation: OWNED
    repositories:
      public:
        url: https://github.com/example/jefferson
        github_app: example-jefferson
      private:
        url: https://github.com/example/jefferson-private
        github_app: example-jefferson
primary_agent: jefferson
framework_repository:
  url: https://github.com/example/policy-council
  github_app: example-jefferson
github_apps:
  example-jefferson:
    app_id: 1
    installation_id: 2
    login: example-jefferson[bot]
    user_id: 3
    private_key_path_env: EXAMPLE_JEFFERSON_GITHUB_APP_KEY
"""
NEW_APP = [
    "--app-id",
    "10",
    "--installation-id",
    "20",
    "--login",
    "other[bot]",
    "--user-id",
    "30",
    "--private-key-path-env",
    "EXAMPLE_OTHER_GITHUB_APP_KEY",
]


@pytest.fixture
def devroot(tmp_path, monkeypatch):
    (tmp_path / "policy-council.yaml").write_text(SETTINGS, encoding="utf-8")
    (tmp_path / "repos").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("POLICY_COUNCIL_AGENT", "jefferson")
    monkeypatch.setenv("POLICY_COUNCIL_ROLE", "community")
    return tmp_path


def settings(devroot: Path) -> dict:
    return yaml.safe_load((devroot / "policy-council.yaml").read_text("utf-8"))


def run(*args: str) -> int:
    return add_repo.main(list(args))


@pytest.mark.requirement("JEF-REQ-0006")
def test_adds_a_repository_beside_public_and_private(devroot, capsys):
    url = "https://github.com/example/tools.git"
    assert run("apps") == 0
    assert "example-jefferson\texample-jefferson[bot]\t1" in capsys.readouterr().out
    # A dry run shows the change and writes nothing.
    assert (
        run(
            "add",
            "--name",
            "tools",
            "--url",
            url,
            "--app",
            "example-jefferson",
            "--dry-run",
        )
        == 0
    )
    assert "tools:" in capsys.readouterr().out
    assert "tools" not in settings(devroot)["agents"]["jefferson"]["repositories"]
    assert (
        run("add", "--name", "tools", "--url", url, "--app", "example-jefferson") == 0
    )
    repositories = settings(devroot)["agents"]["jefferson"]["repositories"]
    assert list(repositories) == ["public", "private", "tools"]
    assert repositories["tools"] == {"url": url, "github_app": "example-jefferson"}
    text = (devroot / "policy-council.yaml").read_text("utf-8")
    assert text.startswith("# Settings for this council's scripts.")


@pytest.mark.requirement("JEF-REQ-0006")
def test_adds_a_new_app_with_all_its_identifiers(devroot):
    url = "https://github.com/other/tools"
    assert (
        run("add", "--name", "tools", "--url", url, "--app", "other", *NEW_APP[:4]) == 1
    )
    assert run("add", "--name", "tools", "--url", url, "--app", "other", *NEW_APP) == 0
    data = settings(devroot)
    assert data["github_apps"]["other"]["app_id"] == 10
    assert data["agents"]["jefferson"]["repositories"]["tools"]["github_app"] == "other"


@pytest.mark.requirement("JEF-REQ-0006")
def test_refuses_what_it_cant_add(devroot):
    good = ["--url", "https://github.com/example/tools", "--app", "example-jefferson"]
    for name in ("primary", "framework", "public", "../up", ".hidden"):
        assert run("add", "--name", name, *good) == 1, name
    # A URL already set, under any name; an unknown app; a folder already there.
    taken = [
        "--url",
        "https://github.com/Example/jefferson.git",
        "--app",
        "example-jefferson",
    ]
    assert run("add", "--name", "again", *taken) == 1
    unknown = ["--url", "https://github.com/example/tools", "--app", "nope"]
    assert run("add", "--name", "tools", *unknown) == 1
    assert (
        run(
            "add",
            "--name",
            "tools",
            "--url",
            "git@github.com:example/tools",
            "--app",
            "example-jefferson",
        )
        == 1
    )
    (devroot / "repos" / "tools").mkdir()
    assert run("add", "--name", "tools", *good) == 1
    assert "tools" not in settings(devroot)["agents"]["jefferson"]["repositories"]


@pytest.mark.requirement("JEF-REQ-0006")
def test_only_the_community_jefferson_adds_for_any_primary_agent(devroot, monkeypatch):
    good = ["--url", "https://github.com/example/tools", "--app", "example-jefferson"]
    # Not the Community Jefferson: the Primary Agent, even when it's Jefferson, or another agent.
    monkeypatch.delenv("POLICY_COUNCIL_ROLE")
    assert run("add", "--name", "tools", *good) == 1
    monkeypatch.setenv("POLICY_COUNCIL_ROLE", "community")
    monkeypatch.setenv("POLICY_COUNCIL_AGENT", "hamilton")
    assert run("add", "--name", "tools", *good) == 1
    # Any Primary Agent's repositories.
    monkeypatch.setenv("POLICY_COUNCIL_AGENT", "jefferson")
    path = devroot / "policy-council.yaml"
    other = SETTINGS.replace(
        "  jefferson:\n    affiliation", "  madison:\n    affiliation"
    )
    path.write_text(
        other.replace("primary_agent: jefferson", "primary_agent: madison"), "utf-8"
    )
    assert run("add", "--name", "tools", *good) == 0
    assert "tools" in settings(devroot)["agents"]["madison"]["repositories"]
    profile = (ROOT / "PROFILE.md").read_text("utf-8")
    assert "`add-repo` skill" in profile and "make jefferson" in profile
