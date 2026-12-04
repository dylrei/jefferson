"""Clone a repository into a DevRoot's `repos/<name>`, for the Community Jefferson (JEF-DES-0005).

The Community Jefferson's grant file runs this one command outside its sandbox, which protects
`.git/config` and `.git/hooks` and so stops `git clone`. Run it from the DevRoot, exactly as:

    /usr/bin/python3 -I repos/community/jefferson/skills/add-repo/clone_repo.py <name> <url>

Because it runs unsandboxed, nothing the agent can write may change what it does:

- It uses only Python's standard library, and `-I` keeps Python from reading the environment, the
  user's site packages or the current directory.
- Its own file is in Jefferson's clone, which the Community Jefferson's grant file denies it writes.
- git gets a fixed `PATH`, an empty home, no system or global configuration, an empty template it
  makes itself, no hooks, no credentials and HTTPS only, so no file in the DevRoot affects it.

It clones only a public `https://github.com/` repository into `repos/<name>`, where nothing is yet.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SETTINGS = "policy-council.yaml"
RESERVED = {"framework", "primary", "community"}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
URL = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?(?:\.git)?/?")
SAFE_PATH = "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"


class CloneError(RuntimeError):
    """A clone that won't be made as asked."""


def target(root: Path, name: str, url: str) -> Path:
    """Where the clone goes, if the name and URL are acceptable and nothing is there yet."""
    if not (root / SETTINGS).is_file():
        raise CloneError(f"no {SETTINGS} here: run this from the DevRoot")
    if not NAME.fullmatch(name) or name in RESERVED:
        raise CloneError(f"{name!r} can't be a repository's folder name here")
    if not URL.fullmatch(url):
        raise CloneError(f"not a GitHub repository's HTTPS URL: {url}")
    path = root / "repos" / name
    if path.exists() or path.is_symlink():
        raise CloneError(f"repos/{name} already exists")
    return path


def git_command(git: str, template: Path, url: str, path: Path) -> list[str]:
    """`git clone`, with everything that could run code or use credentials turned off."""
    settings = {
        "core.hooksPath": "/dev/null",
        "credential.helper": "",
        "protocol.allow": "never",
        "protocol.https.allow": "always",
        "core.fsmonitor": "false",
    }
    command = [git]
    for key, value in settings.items():
        command += ["-c", f"{key}={value}"]
    command += ["clone", f"--template={template}", "--no-recurse-submodules"]
    return command + ["--", url, str(path)]


def git_environment(home: Path) -> dict[str, str]:
    """A bare environment: nothing inherited, no configuration files, no prompts."""
    return {
        "PATH": SAFE_PATH,
        "HOME": str(home),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_TERMINAL_PROMPT": "0",
    }


def clone(root: Path, name: str, url: str, run=subprocess.run) -> Path:
    path = target(root, name, url)
    git = shutil.which("git", path=SAFE_PATH)
    if git is None:
        raise CloneError("git isn't installed where this looks for it")
    with tempfile.TemporaryDirectory() as scratch:
        template, home = Path(scratch) / "template", Path(scratch) / "home"
        template.mkdir()
        home.mkdir()
        result = run(
            git_command(git, template, url, path),
            env=git_environment(home),
            cwd=root,
            check=False,
        )
    if result.returncode != 0:
        raise CloneError(f"git clone failed for {url}")
    return path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: clone_repo.py <name> <url>", file=sys.stderr)
        return 2
    try:
        path = clone(Path.cwd().resolve(), args[0], args[1])
    except CloneError as error:
        print(f"clone-repo: {error}", file=sys.stderr)
        return 1
    print(f"clone-repo: cloned {args[1]} into {path.relative_to(Path.cwd().resolve())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
