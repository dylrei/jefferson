"""Add a repository to a DevRoot's `policy-council.yaml`, for its Primary Agent (JEF-DES-0004).

The Community Jefferson, started with `make jefferson`, runs it from the DevRoot, in the framework's
environment, for PyYAML:

    uv run --quiet --project repos/framework python \\
        repos/community/jefferson/skills/add-repo/add_repo.py <command> ...

Commands:
- `apps`: the GitHub Apps already in the settings, one per line: name, login and app ID.
- `add --name <folder> --url <url> --app <app> [new app's identifiers] [--dry-run]`: record the
  repository under the Primary Agent's `repositories`, beside `public` and `private`, and a new
  app under `github_apps` when its identifiers are given. `--dry-run` prints the settings it would
  write and writes nothing.

It only writes the settings: it doesn't clone, and it never reads `.env` files or keys. When the
framework's `council_settings.py` is there, it checks the whole file with it before writing.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import sys
from pathlib import Path

FILE = "policy-council.yaml"
PROVISIONER = "jefferson"
# Set by the DevRoot's launch target for a Community agent (`make jefferson`, `make setup`).
AGENT_VARIABLE = "POLICY_COUNCIL_AGENT"
ROLE_VARIABLE = "POLICY_COUNCIL_ROLE"
# Folder names the DevRoot already uses in `repos/`, and the Primary Agent's own repositories.
RESERVED = {"framework", "primary", "community", "public", "private"}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
GITHUB = re.compile(
    r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?"
)
VARIABLE = re.compile(r"[A-Z_][A-Z0-9_]*")
APP_KEYS = ("app_id", "installation_id", "login", "user_id", "private_key_path_env")


class AddRepoError(RuntimeError):
    """A repository that can't be added as given."""


def slug(url: str) -> str:
    match = GITHUB.fullmatch(url.strip())
    if not match:
        raise AddRepoError(f"not a GitHub repository's HTTPS URL: {url}")
    return f"{match[1]}/{match[2]}".lower()


def every_url(data: dict) -> dict[str, str]:
    """Each repository URL in the settings, by slug, with where it's set."""
    found = {slug_or_none(data.get("framework_repository", {})): "framework_repository"}
    for agent, settings in data.get("agents", {}).items():
        for key, repository in settings.get("repositories", {}).items():
            found[slug_or_none(repository)] = f"agents.{agent}.repositories.{key}"
    found.pop(None, None)
    return found


def slug_or_none(repository: object) -> str | None:
    try:
        return slug(repository["url"])
    except AddRepoError, KeyError, TypeError:
        return None


def new_app(options: argparse.Namespace) -> dict | None:
    """A new app's settings, when any of its identifiers are given; all of them are needed."""
    given = {key: getattr(options, key) for key in APP_KEYS}
    if not any(given.values()):
        return None
    missing = [key for key, value in given.items() if value in (None, "")]
    if missing:
        flags = ", ".join("--" + key.replace("_", "-") for key in missing)
        raise AddRepoError(f"a new app needs {flags} too")
    if not VARIABLE.fullmatch(given["private_key_path_env"]):
        raise AddRepoError("--private-key-path-env must name an environment variable")
    for key in ("app_id", "installation_id", "user_id"):
        if not str(given[key]).isdigit():
            raise AddRepoError(f"--{key.replace('_', '-')} must be a number")
        given[key] = int(given[key])
    return given


def community_jefferson(environ: dict[str, str]) -> None:
    """Refuse unless this is the Community Jefferson, which provisions DevRoots (JEF-DES-0004)."""
    agent = environ.get(AGENT_VARIABLE, "").lower()
    if agent != PROVISIONER or environ.get(ROLE_VARIABLE) != "community":
        raise AddRepoError(
            "only the Community Jefferson adds repositories: start it with `make jefferson`"
        )


def add(data: dict, root: Path, options: argparse.Namespace) -> dict:
    """The settings with the repository added, or an AddRepoError saying why it can't be."""
    primary = str(data.get("primary_agent", "")).lower()
    if primary not in data.get("agents", {}):
        raise AddRepoError("the settings name no Primary Agent")
    name, url, app = options.name, options.url.strip(), options.app
    if not NAME.fullmatch(name) or name in RESERVED:
        raise AddRepoError(f"{name!r} can't be a repository's folder name here")
    repositories = data["agents"][primary]["repositories"]
    if name in repositories:
        raise AddRepoError(f"{name} is already one of {primary}'s repositories")
    if (root / "repos" / name).exists():
        raise AddRepoError(f"repos/{name} already exists")
    where = every_url(data).get(slug(url))
    if where:
        raise AddRepoError(f"{slug(url)} is already in the settings, as {where}")
    apps = data.setdefault("github_apps", {})
    details = new_app(options)
    if details is None and app not in apps:
        known = ", ".join(apps) or "none"
        raise AddRepoError(f"{app} isn't in github_apps (known: {known})")
    if details is not None:
        if app in apps:
            raise AddRepoError(f"{app} is already in github_apps")
        apps[app] = details
    repositories[name] = {"url": url, "github_app": app}
    return data


def framework_validate(root: Path, data: dict) -> None:
    """Check the whole file with the framework's settings module, when it's there."""
    module = root / "repos" / "framework" / "scripts" / "council_settings.py"
    if not module.is_file():
        return
    spec = importlib.util.spec_from_file_location("council_settings", module)
    council_settings = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(council_settings)
    try:
        council_settings.validate(data)
    except council_settings.SettingsError as error:
        raise AddRepoError(f"the settings wouldn't be valid: {error}") from error


def find_root(start: Path) -> Path:
    for directory in (start, *start.parents):
        if (directory / FILE).is_file():
            return directory
    raise AddRepoError(f"no {FILE} here or above: run this from the DevRoot")


def header(text: str) -> str:
    """The comment lines at the top of the file, kept when it's rewritten."""
    lines = []
    for line in text.splitlines(keepends=True):
        if not line.startswith("#"):
            break
        lines.append(line)
    return "".join(lines)


def main(argv: list[str] | None = None) -> int:
    import yaml

    parser = argparse.ArgumentParser(description="Add a repository to a DevRoot.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("apps", help="list the GitHub Apps in the settings")
    adding = commands.add_parser("add", help="record a repository in the settings")
    adding.add_argument("--name", required=True, help="its folder name in repos/")
    adding.add_argument("--url", required=True, help="its HTTPS URL on GitHub")
    adding.add_argument("--app", required=True, help="the GitHub App's name")
    for key in APP_KEYS:
        adding.add_argument("--" + key.replace("_", "-"), help="for a new app")
    adding.add_argument("--dry-run", action="store_true", help="print, don't write")
    options = parser.parse_args(argv)
    try:
        root = find_root(Path.cwd().resolve())
        path = root / FILE
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        if options.command == "apps":
            for name, app in (data.get("github_apps") or {}).items():
                print(f"{name}\t{app.get('login', '')}\t{app.get('app_id', '')}")
            return 0
        community_jefferson(dict(os.environ))
        data = add(data, root, options)
        framework_validate(root, data)
    except AddRepoError as error:
        print(f"add-repo: {error}", file=sys.stderr)
        return 1
    written = header(text) + yaml.safe_dump(data, sort_keys=False)
    if options.dry_run:
        print(written, end="")
        return 0
    path.write_text(written, encoding="utf-8")
    print(
        f"add-repo: recorded {options.name} in {FILE}; clone it into repos/{options.name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
