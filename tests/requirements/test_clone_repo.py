"""Tests for the `add-repo` skill's clone command (JEF-REQ-0007, JEF-DES-0005)."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "clone_repo", ROOT / "skills" / "add-repo" / "clone_repo.py"
)
clone_repo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clone_repo)
URL = "https://github.com/example/tools.git"


@pytest.fixture
def devroot(tmp_path):
    (tmp_path / "policy-council.yaml").write_text("agents: {}\n", encoding="utf-8")
    (tmp_path / "repos").mkdir()
    return tmp_path


@pytest.mark.requirement("JEF-REQ-0007")
def test_clones_with_nothing_from_the_devroot_able_to_run_code(devroot):
    seen = {}

    def run(command, env, cwd, check):
        template = Path(command[command.index("clone") + 1].split("=", 1)[1])
        seen.update(command=command, env=env, template=list(template.iterdir()))
        return subprocess.CompletedProcess(command, 0)

    path = clone_repo.clone(devroot, "tools", URL, run=run)
    assert path == devroot / "repos" / "tools"
    command, env = seen["command"], seen["env"]
    assert command[-3:] == ["--", URL, str(path)]
    for setting in (
        "core.hooksPath=/dev/null",
        "credential.helper=",
        "protocol.allow=never",
        "protocol.https.allow=always",
    ):
        assert setting in command
    assert "--no-recurse-submodules" in command
    assert seen["template"] == [], "the template must be empty"
    # Nothing inherited: no configuration files, no prompts, a fixed PATH.
    assert set(env) == {
        "PATH",
        "HOME",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_CONFIG_GLOBAL",
        "GIT_TERMINAL_PROMPT",
    }
    assert env["PATH"] == clone_repo.SAFE_PATH
    assert not str(devroot) in env["HOME"]


@pytest.mark.requirement("JEF-REQ-0007")
def test_refuses_what_it_shouldnt_clone(devroot):
    def run(*args, **kwargs):
        raise AssertionError("git shouldn't run")

    for name, url in (
        ("primary", URL),
        ("../up", URL),
        (".hidden", URL),
        ("tools", "git@github.com:example/tools.git"),
        ("tools", "https://example.com/example/tools.git"),
        ("tools", "file:///tmp/x"),
        ("tools", "https://github.com/example/tools; rm -rf /"),
    ):
        with pytest.raises(clone_repo.CloneError):
            clone_repo.clone(devroot, name, url, run=run)
    (devroot / "repos" / "tools").mkdir()
    with pytest.raises(clone_repo.CloneError, match="already exists"):
        clone_repo.clone(devroot, "tools", URL, run=run)
    (devroot / "policy-council.yaml").unlink()
    with pytest.raises(clone_repo.CloneError, match="from the DevRoot"):
        clone_repo.clone(devroot, "other", URL, run=run)


@pytest.mark.requirement("JEF-REQ-0007")
def test_uses_only_the_standard_library():
    source = (ROOT / "skills" / "add-repo" / "clone_repo.py").read_text("utf-8")
    imports = {
        line.split()[1].split(".")[0]
        for line in source.splitlines()
        if line.startswith(("import ", "from "))
    }
    assert imports <= {
        "__future__",
        "re",
        "shutil",
        "subprocess",
        "sys",
        "tempfile",
        "pathlib",
    }
