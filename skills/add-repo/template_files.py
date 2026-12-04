"""Compare a DevRoot's repository with the project repository template, and add what it lacks.

For the Community Jefferson (JEF-DES-0006). Its grant file runs this one command outside its
sandbox, which denies it writes to `repos/`. Run it from the DevRoot, exactly as:

    /usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py compare <name>
    /usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py add <name> \
        [--file <path>]... [--make-target <target>]...

`compare` lists the files the template has and `repos/<name>` doesn't, and the make targets the
template's Makefile has and the repository's doesn't. `add` adds the files and targets it's given,
if they're still missing. It never replaces or changes a file the repository has, except to append
make targets to its Makefile.

Because it runs unsandboxed, nothing the agent can write may change what it does, as with
`clone_repo.py` (JEF-DES-0005), whose git settings it uses:

- It uses only Python's standard library, and `-I` keeps Python from reading the environment, the
  user's site packages or the current directory. It loads `clone_repo.py` from its own folder.
- Its files are in Jefferson's clone, which the Community Jefferson's grant file denies it writes.
- It fetches the template afresh each time, with git's hooks, configuration and credentials turned
  off, into a temporary folder it deletes afterwards.
- It writes only regular files, only inside `repos/<name>`, never into `.git/`, never through a
  link, and never over anything that exists.
"""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_URL = "https://github.com/dylrei/council-repo-template"
MAKEFILES = ("Makefile", "Makefile.local")
NAME = r"[A-Za-z0-9_][A-Za-z0-9_.-]*"
RULE = re.compile(rf"^({NAME}(?:[ \t]+{NAME})*)[ \t]*:(?![:=])")
ASSIGNMENT = re.compile(r"^(?:export[ \t]+|override[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*[:?+!]*=")
VARIABLE = re.compile(r"\$[({]([A-Za-z_][A-Za-z0-9_]*)[)}]")
BUILTIN_VARIABLES = {"MAKE", "MAKEFLAGS", "MAKECMDGOALS", "CURDIR", "SHELL", "MAKEFILE_LIST"}

_spec = importlib.util.spec_from_file_location(
    "clone_repo", Path(__file__).resolve().with_name("clone_repo.py")
)
clone_repo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(clone_repo)


class TemplateError(RuntimeError):
    """Something that won't be compared or added as asked."""


# The repository and the template


def repository(root: Path, name: str) -> Path:
    """`repos/<name>`, if it's an acceptable name for a real folder there."""
    if not (root / clone_repo.SETTINGS).is_file():
        raise TemplateError(f"no {clone_repo.SETTINGS} here: run this from the DevRoot")
    if not clone_repo.NAME.fullmatch(name) or name in clone_repo.RESERVED:
        raise TemplateError(f"{name!r} isn't a repository's folder name here")
    path = root / "repos" / name
    if path.is_symlink() or not path.is_dir():
        raise TemplateError(f"repos/{name} isn't a folder")
    return path


def fetch(scratch: Path, run=subprocess.run) -> Path:
    """A shallow clone of the template in `scratch`, made as safely as `clone_repo.py`'s."""
    git = shutil.which("git", path=clone_repo.SAFE_PATH)
    if git is None:
        raise TemplateError("git isn't installed where this looks for it")
    template, home, path = scratch / "git-template", scratch / "home", scratch / "template"
    template.mkdir()
    home.mkdir()
    command = clone_repo.git_command(git, template, TEMPLATE_URL, path)
    command.insert(command.index("clone") + 1, "--depth=1")
    result = run(
        command,
        env=clone_repo.git_environment(home),
        cwd=scratch,
        check=False,
        stdout=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        raise TemplateError(f"couldn't fetch the template, {TEMPLATE_URL}")
    return path


def template_files(template: Path) -> tuple[list[str], list[str]]:
    """The template's regular files and its links, as POSIX paths, leaving out `.git/`."""
    files, links = [], []
    for directory, subdirectories, names in os.walk(template):
        here = Path(directory)
        if here == template and ".git" in subdirectories:
            subdirectories.remove(".git")
        for subdirectory in list(subdirectories):
            if (here / subdirectory).is_symlink():
                subdirectories.remove(subdirectory)
                links.append((here / subdirectory).relative_to(template).as_posix())
        for name in names:
            path = here / name
            relative = path.relative_to(template).as_posix()
            if path.is_symlink():
                links.append(relative)
            elif path.is_file():
                files.append(relative)
    return sorted(files), sorted(links)


def lexists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


# Make targets


def makefile_rules(text: str) -> tuple[dict[str, str], set[str], set[str]]:
    """A Makefile's targets, each with its rule and the comments just above it; its phony targets;
    and the variables it assigns."""
    lines = text.splitlines()
    rules: dict[str, str] = {}
    phony: set[str] = set()
    variables: set[str] = set()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith(".PHONY"):
            names = line.split(":", 1)[1]
            while names.endswith("\\") and index + 1 < len(lines):
                index += 1
                names = names[:-1] + " " + lines[index]
            phony.update(names.split())
        elif assignment := ASSIGNMENT.match(line):
            variables.add(assignment.group(1))
        elif not line.startswith("\t") and (rule := RULE.match(line)):
            start = index
            while start > 0 and lines[start - 1].startswith("#"):
                start -= 1
            end = index + 1
            while end < len(lines) and (
                lines[end].startswith("\t") or lines[end - 1].endswith("\\")
            ):
                end += 1
            block = "\n".join(lines[start:end]) + "\n"
            for target in rule.group(1).split():
                rules.setdefault(target, block)
            index = end - 1
        index += 1
    return rules, phony, variables


def repository_make(path: Path) -> tuple[set[str], set[str]]:
    """The targets and variables of a repository's Makefile and `Makefile.local`."""
    targets: set[str] = set()
    variables: set[str] = set()
    for name in MAKEFILES:
        makefile = path / name
        if makefile.is_file() and not makefile.is_symlink():
            rules, _, assigned = makefile_rules(makefile.read_text("utf-8"))
            targets |= set(rules)
            variables |= assigned
    return targets, variables


def prerequisites(block: str, target: str) -> list[str]:
    for line in block.splitlines():
        rule = RULE.match(line)
        if rule and target in rule.group(1).split():
            return line[rule.end() :].split("#", 1)[0].split()
    return []


# Comparing


def compare(template: Path, path: Path) -> dict:
    """What the template has and the repository lacks."""
    files, links = template_files(template)
    report = {
        "files": [f for f in files if not lexists(path / f)],
        "links": [link for link in links if not lexists(path / link)],
        "targets": {},
        "makefiles": False,
    }
    makefile = template / "Makefile"
    if makefile.is_file() and lexists(path / "Makefile"):
        report["makefiles"] = True
        rules, _, _ = makefile_rules(makefile.read_text("utf-8"))
        targets, variables = repository_make(path)
        for target, block in rules.items():
            if target in targets:
                continue
            needs = [p for p in prerequisites(block, target) if p not in targets]
            uses = sorted(
                {v for v in VARIABLE.findall(block)} - variables - BUILTIN_VARIABLES
            )
            report["targets"][target] = {"block": block, "needs": needs, "uses": uses}
    return report


def format_report(report: dict, name: str) -> str:
    out = [f"template: {TEMPLATE_URL}", f"repository: repos/{name}"]
    out.append("missing files:" + ("" if report["files"] else " none"))
    out += [f"  {f}" for f in report["files"]]
    if report["links"]:
        out.append("links in the template, not copied:")
        out += [f"  {link}" for link in report["links"]]
    if report["targets"]:
        out.append("missing make targets:")
        for target, details in report["targets"].items():
            notes = []
            if details["needs"]:
                notes.append("needs targets " + ", ".join(details["needs"]))
            if details["uses"]:
                notes.append("uses variables " + ", ".join(details["uses"]))
            out.append(f"  {target}" + (f" ({'; '.join(notes)})" if notes else ""))
            out += [f"    | {line}" for line in details["block"].splitlines()]
    elif report["makefiles"]:
        out.append("missing make targets: none")
    return "\n".join(out) + "\n"


# Adding


def safe_target(path: Path, relative: str) -> Path:
    """Where a template file goes in the repository: a new file, inside it, not through a link."""
    parts = Path(relative).parts
    if not parts or Path(relative).is_absolute() or ".." in parts or parts[0] == ".git":
        raise TemplateError(f"{relative} can't be added")
    here = path
    for part in parts[:-1]:
        here = here / part
        if here.is_symlink() or (here.exists() and not here.is_dir()):
            folder = here.relative_to(path).as_posix()
            raise TemplateError(f"{relative} can't be added: {folder} isn't a folder")
    target = path.joinpath(*parts)
    if lexists(target):
        raise TemplateError(f"{relative} already exists; it's never replaced")
    return target


def add_file(template: Path, path: Path, relative: str) -> None:
    source = template / relative
    target = safe_target(path, relative)
    here = path
    for part in Path(relative).parts[:-1]:
        here = here / part
        if not here.exists():
            here.mkdir()
    mode = stat.S_IMODE(source.stat().st_mode) & 0o755
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(target, flags, mode)
    with os.fdopen(descriptor, "wb") as out:
        out.write(source.read_bytes())


def target_blocks(template: Path, path: Path, targets: list[str]) -> tuple[list[str], list[str]]:
    """The template's rules for targets the repository's Makefile lacks, and the phony ones."""
    makefile = path / "Makefile"
    if makefile.is_symlink() or not makefile.is_file():
        raise TemplateError("the repository has no Makefile: add the template's file instead")
    rules, phony, _ = makefile_rules((template / "Makefile").read_text("utf-8"))
    present, _ = repository_make(path)
    blocks = []
    for target in targets:
        if target not in rules:
            raise TemplateError(f"the template's Makefile has no {target} target")
        if target in present:
            raise TemplateError(f"the repository's Makefile already has a {target} target")
        if rules[target] not in blocks:
            blocks.append(rules[target])
    return blocks, [t for t in targets if t in phony]


def append_targets(path: Path, blocks: list[str], phonies: list[str]) -> None:
    makefile = path / "Makefile"
    text = makefile.read_text("utf-8")
    addition = "" if text.endswith("\n") or not text else "\n"
    addition += "\n# Added from the project repository template\n"
    if phonies:
        addition += ".PHONY: " + " ".join(phonies) + "\n"
    addition += "\n" + "\n".join(blocks)
    with makefile.open("a", encoding="utf-8") as out:
        out.write(addition)


def add(template: Path, path: Path, files: list[str], targets: list[str]) -> list[str]:
    """Add the files and targets, checking them all first, so nothing is added if any can't be."""
    available, _ = template_files(template)
    for relative in files:
        if relative not in available:
            raise TemplateError(f"the template has no file {relative}")
        safe_target(path, relative)
    if "Makefile" in files and targets:
        raise TemplateError("add the Makefile or its targets, not both")
    blocks, phonies = target_blocks(template, path, targets) if targets else ([], [])
    done = []
    for relative in files:
        add_file(template, path, relative)
        done.append(f"added {relative}")
    if targets:
        append_targets(path, blocks, phonies)
        done += [f"added make target {t}" for t in targets]
    return done


# The command


def parse(args: list[str]) -> tuple[str, str, list[str], list[str]]:
    usage = (
        "usage: template_files.py compare <name>"
        " | add <name> [--file F]... [--make-target T]..."
    )
    if len(args) < 2 or args[0] not in ("compare", "add"):
        raise TemplateError(usage)
    command, name, rest = args[0], args[1], args[2:]
    files, targets = [], []
    if command == "compare" and rest:
        raise TemplateError(usage)
    while rest:
        if len(rest) < 2 or rest[0] not in ("--file", "--make-target"):
            raise TemplateError(usage)
        (files if rest[0] == "--file" else targets).append(rest[1])
        rest = rest[2:]
    if command == "add" and not (files or targets):
        raise TemplateError("nothing to add")
    return command, name, files, targets


def main(argv: list[str] | None = None, fetcher=fetch) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        command, name, files, targets = parse(args)
        path = repository(Path.cwd().resolve(), name)
        with tempfile.TemporaryDirectory() as scratch:
            template = fetcher(Path(scratch))
            if command == "compare":
                print(format_report(compare(template, path), name), end="")
            else:
                for line in add(template, path, files, targets):
                    print(f"template-files: {line}")
    except TemplateError as error:
        print(f"template-files: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
