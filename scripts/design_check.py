"""Check design-file prefixes, requirement and decision identifiers, and test tracing.

Checks `design/*.md`, `requirements/*.md` and `tests/` against the rules in the `dev-methodology`
Skill:
- every design file has a unique `Prefix: XXX` line (2-5 uppercase letters);
- every requirements file pairs with a design file of the same name and prefix;
- requirements are `### {PREFIX}-REQ-{NNNN}` headings, numbered 0001, 0002, ... with no gaps or
  repeats (retired entries stay, so identifiers are never reused);
- every requirement has a valid `**Status:**` line, and a statement with an RFC 2119 keyword in
  capitals (MUST, SHOULD, MAY, ...);
- every requirements file with an active requirement has its test file,
  `tests/requirements/test_<name_in_snake_case>.py`;
- design decisions are `### {PREFIX}-DES-{NNNN}. <Title>` headings, numbered the same way, and no
  old-style `D-n` labels remain;
- use cases are `- **{PREFIX}-USE-{NNNN}.** <Description>` list items, numbered the same way, and
  no old-style `UC-n` labels remain;
- every requirement, decision and use case identifier referenced in either directory exists;
- every active requirement is traced by at least one test (`@pytest.mark.requirement("<ID>")`),
  whether that test passes, fails, is skipped or is marked xfail; and no test traces to an
  unknown or retired requirement.
`design/SHORTHAND.md` (directive shorthand for selecting design projects) and
`design/SHORTHAND-LOCAL.md` (a project's own directives) aren't design files and are skipped as
such; their tables are checked instead, as one list: every directive and every design file named
is unique across both, and every named design file exists. A decision marked `*Superseded by <ID>.*` on its
own line must have every other paragraph of its body struck through (`~~...~~`); code blocks are
exempt, and the body ends at the next `##` heading. `TEMPLATE-MANIFEST.md`, when present, lists
files as `` - `<path>`: <purpose> `` items; no path may be listed twice. In the template itself
(where `README-TEMPLATE.md` is tracked by git), the listed paths must also be exactly the tracked
files. Tests are read statically and never imported or run. Exits 1 on any failure.
Run from the project root: `make design-check`.
"""

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "TEMPLATE-MANIFEST.md"
MANIFEST_ENTRY = re.compile(r"^- `([^`]+)`", re.MULTILINE)
TEMPLATE_MARKER = "README-TEMPLATE.md"
DESIGN = ROOT / "design"
REQUIREMENTS = ROOT / "requirements"
TESTS = ROOT / "tests"
NOT_DESIGN_FILES = {"SHORTHAND.md", "SHORTHAND-LOCAL.md"}
SHORTHAND = DESIGN / "SHORTHAND.md"
SHORTHAND_LOCAL = DESIGN / "SHORTHAND-LOCAL.md"
SUPERSEDED_LINE = re.compile(r"^\*Superseded by [A-Z]{2,5}-DES-\d{4}\.?\*$")

PREFIX_LINE = re.compile(r"^Prefix: (\S+)$", re.MULTILINE)
PREFIX_FORMAT = re.compile(r"^[A-Z]{2,5}$")
HEADING = re.compile(r"^### (\S+)\s*$", re.MULTILINE)
ID_FORMAT = re.compile(r"^([A-Z]{2,5})-REQ-(\d{4})$")
ID_LIKE = re.compile(r"\b[A-Z]{2,5}-REQ-\d+\b")
# Numbered entries in design files: kind -> (name, definition pattern, old-style label pattern).
DESIGN_KINDS = {
    "DES": (
        "decision",
        re.compile(r"^### ([A-Z]{2,5}-DES-\d+)\.", re.MULTILINE),
        re.compile(r"\bD-\d+\b"),
    ),
    "USE": (
        "use case",
        re.compile(r"^- \*\*([A-Z]{2,5}-USE-\d+)\.\*\*", re.MULTILINE),
        re.compile(r"\bUC-\d+\b"),
    ),
}
RFC_KEYWORD = re.compile(r"\b(MUST|SHALL|SHOULD|MAY|REQUIRED|RECOMMENDED|OPTIONAL)\b")
NOT_STATEMENT = ("**Status:**", "*Rationale:*", "*Supersedes:*")
STATUS = re.compile(
    r"^\*\*Status:\*\* (Active|Retired\. (Superseded by [A-Z]{2,5}-REQ-\d{4}|Removed: .+)\.?)$"
)


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def prefix_of(path: Path, errors: list[str]) -> str | None:
    found = PREFIX_LINE.findall(path.read_text(encoding="utf-8"))
    if len(found) != 1:
        errors.append(
            f"{rel(path)}: expected exactly one 'Prefix: XXX' line, found {len(found)}"
        )
        return None
    if not PREFIX_FORMAT.match(found[0]):
        errors.append(f"{rel(path)}: prefix {found[0]!r} isn't 2-5 uppercase letters")
        return None
    return found[0]


def check_requirements(path: Path, prefix: str, errors: list[str]) -> dict[str, bool]:
    """Check one requirements file; return {identifier: is_active} for what it defines."""
    text = path.read_text(encoding="utf-8")
    sections = HEADING.split(text)[1:]
    defined: dict[str, bool] = {}
    order: list[str] = []
    for heading, body in zip(sections[0::2], sections[1::2]):
        match = ID_FORMAT.match(heading)
        if not match:
            errors.append(
                f"{rel(path)}: heading {heading!r} isn't a requirement identifier"
            )
            continue
        if match.group(1) != prefix:
            errors.append(
                f"{rel(path)}: {heading} doesn't use the file's prefix {prefix}"
            )
        order.append(heading)
        status = [line for line in body.splitlines() if line.startswith("**Status:**")]
        if len(status) != 1 or not STATUS.match(status[0]):
            errors.append(
                f"{rel(path)}: {heading} needs one '**Status:** Active' or "
                "'**Status:** Retired. Superseded by <ID>.' / 'Retired. Removed: <reason>.' line"
            )
            defined[heading] = True
        else:
            defined[heading] = status[0] == "**Status:** Active"
        statement = "\n".join(
            line for line in body.splitlines() if not line.startswith(NOT_STATEMENT)
        )
        if not RFC_KEYWORD.search(statement):
            errors.append(
                f"{rel(path)}: {heading} has no RFC 2119 keyword in capitals "
                "(MUST, SHOULD, MAY, ...)"
            )
    expected = [f"{prefix}-REQ-{n:04d}" for n in range(1, len(order) + 1)]
    if order != expected:
        errors.append(
            f"{rel(path)}: identifiers must run {prefix}-REQ-0001 upward in order, with no gaps or "
            f"repeats; found {', '.join(order) or 'none'}"
        )
    return defined


def check_design_entries(
    path: Path, prefix: str, kind: str, errors: list[str]
) -> set[str]:
    """Check one design file's entries of one kind; return the identifiers it defines."""
    name, definition, old_style = DESIGN_KINDS[kind]
    text = path.read_text(encoding="utf-8")
    fmt = re.compile(rf"^([A-Z]{{2,5}})-{kind}-(\d{{4}})$")
    order = definition.findall(text)
    for ident in order:
        match = fmt.match(ident)
        if not match:
            errors.append(f"{rel(path)}: {ident} isn't zero-padded to four digits")
        elif match.group(1) != prefix:
            errors.append(
                f"{rel(path)}: {ident} doesn't use the file's prefix {prefix}"
            )
    expected = [f"{prefix}-{kind}-{n:04d}" for n in range(1, len(order) + 1)]
    if order != expected:
        errors.append(
            f"{rel(path)}: {name} identifiers must run {prefix}-{kind}-0001 upward in order, "
            f"with no gaps or repeats; found {', '.join(order)}"
        )
    for old in sorted(set(old_style.findall(text))):
        errors.append(
            f"{rel(path)}: old-style {name} label {old}; use {prefix}-{kind}-NNNN"
        )
    return set(order)


def check_superseded(path: Path, errors: list[str]) -> None:
    """A wholly superseded decision keeps its heading and pointer, with its body struck through."""
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"^### ", text, flags=re.MULTILINE)[1:]
    for section in sections:
        heading, _, body = section.partition("\n")
        ident = heading.split(".")[0]
        # A decision's body ends at the next level-2 heading (e.g. "## Open questions").
        body = re.split(r"^## ", body, maxsplit=1, flags=re.MULTILINE)[0]
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        if not any(SUPERSEDED_LINE.match(p) for p in paragraphs):
            continue
        for paragraph in paragraphs:
            if SUPERSEDED_LINE.match(paragraph) or paragraph.startswith("```"):
                continue
            if not (paragraph.startswith("~~") and paragraph.endswith("~~")):
                errors.append(
                    f"{rel(path)}: {ident} is superseded, but a paragraph of it isn't struck "
                    "through (wrap each paragraph in ~~...~~)"
                )
                break


def check_shorthand(errors: list[str]) -> None:
    """Check the directive tables in design/SHORTHAND.md and design/SHORTHAND-LOCAL.md.

    The two files are read as one list: directives, and the design files they name, are unique
    across both.
    """
    seen_directives: set[str] = set()
    seen_files: set[str] = set()
    for path in (SHORTHAND, SHORTHAND_LOCAL):
        if not path.is_file():
            continue
        rows = [
            [cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("|") and not set(line) <= set("|-: ")
        ][1:]
        for row in rows:
            if len(row) < 2:
                errors.append(
                    f"{rel(path)}: row {row!r} needs a directive and a design file"
                )
                continue
            directive, name = row[0], row[1].strip("`")
            if directive in seen_directives:
                errors.append(
                    f"{rel(path)}: directive {directive} appears more than once"
                )
            if name in seen_files:
                errors.append(
                    f"{rel(path)}: {name} is named by more than one directive"
                )
            seen_directives.add(directive)
            seen_files.add(name)
            if name in NOT_DESIGN_FILES or not (DESIGN / name).is_file():
                errors.append(
                    f"{rel(path)}: {directive} names design/{name}, which doesn't exist"
                )


def check_manifest(errors: list[str]) -> int:
    """Check TEMPLATE-MANIFEST.md; return the number of files it lists."""
    if not MANIFEST.is_file():
        return 0
    listed = MANIFEST_ENTRY.findall(MANIFEST.read_text(encoding="utf-8"))
    seen: set[str] = set()
    for path in listed:
        if path in seen:
            errors.append(f"{rel(MANIFEST)}: {path} is listed more than once")
        seen.add(path)
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return len(seen)
    tracked = {name for name in result.stdout.split("\0") if name}
    if TEMPLATE_MARKER not in tracked:
        return len(seen)  # a downstream project: its own files needn't be listed
    for path in sorted(tracked - seen):
        errors.append(f"{rel(MANIFEST)}: tracked file {path} isn't listed")
    for path in sorted(seen - tracked):
        errors.append(f"{rel(MANIFEST)}: {path} is listed but isn't tracked")
    return len(seen)


def traced_requirements(errors: list[str]) -> dict[str, list[str]]:
    """Return {identifier: [test locations]} from `@pytest.mark.requirement("<ID>")` markers."""
    traces: dict[str, list[str]] = {}
    if not TESTS.is_dir():
        return traces
    for path in sorted(TESTS.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            errors.append(f"{rel(path)}: can't parse ({exc.msg}, line {exc.lineno})")
            continue
        for node in ast.walk(tree):
            if not isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                continue
            for decorator in node.decorator_list:
                if not (
                    isinstance(decorator, ast.Call)
                    and isinstance(decorator.func, ast.Attribute)
                    and decorator.func.attr == "requirement"
                    and isinstance(decorator.func.value, ast.Attribute)
                    and decorator.func.value.attr == "mark"
                ):
                    continue
                where = f"{rel(path)}::{node.name}"
                args = decorator.args
                if len(args) != 1 or not (
                    isinstance(args[0], ast.Constant) and isinstance(args[0].value, str)
                ):
                    errors.append(
                        f"{where}: requirement marker needs one identifier string"
                    )
                    continue
                traces.setdefault(args[0].value, []).append(where)
    return traces


def main() -> int:
    errors: list[str] = []
    designs = (
        sorted(p for p in DESIGN.glob("*.md") if p.name not in NOT_DESIGN_FILES)
        if DESIGN.is_dir()
        else []
    )
    requirements = sorted(REQUIREMENTS.glob("*.md")) if REQUIREMENTS.is_dir() else []
    traces = traced_requirements(errors)
    manifest_files = check_manifest(errors)
    if not designs and not requirements and not traces and not errors:
        print("PASS  no design files, requirements or traced tests yet")
        return 0

    prefixes: dict[str, str] = {}
    entries: dict[str, set[str]] = {kind: set() for kind in DESIGN_KINDS}
    for path in designs:
        prefix = prefix_of(path, errors)
        if prefix is None:
            continue
        if prefix in prefixes.values():
            errors.append(
                f"{rel(path)}: prefix {prefix} is already used by another design file"
            )
        prefixes[path.stem] = prefix
        check_superseded(path, errors)
        for kind in DESIGN_KINDS:
            entries[kind] |= check_design_entries(path, prefix, kind, errors)

    check_shorthand(errors)

    defined: dict[str, bool] = {}
    for path in requirements:
        if path.stem not in prefixes:
            if not (DESIGN / path.name).exists():
                errors.append(f"{rel(path)}: no matching design/{path.name}")
            continue
        prefix = prefix_of(path, errors)
        if prefix is None:
            continue
        if prefix != prefixes[path.stem]:
            errors.append(
                f"{rel(path)}: prefix {prefix} doesn't match design/{path.name} "
                f"({prefixes[path.stem]})"
            )
        found = check_requirements(path, prefixes[path.stem], errors)
        defined |= found
        test_file = TESTS / "requirements" / f"test_{path.stem.replace('-', '_')}.py"
        if any(found.values()) and not test_file.is_file():
            errors.append(
                f"{rel(path)}: has active requirements but no {rel(test_file)}"
            )

    referenced = 0
    for path in designs + requirements:
        text = path.read_text(encoding="utf-8")
        idents = ID_LIKE.findall(text)
        referenced += len(idents)
        for ident in sorted(set(idents)):
            if not ID_FORMAT.match(ident):
                errors.append(f"{rel(path)}: {ident} isn't zero-padded to four digits")
            elif ident not in defined:
                errors.append(
                    f"{rel(path)}: {ident} isn't defined in any requirements file"
                )
        for kind in DESIGN_KINDS:
            found = re.findall(rf"\b[A-Z]{{2,5}}-{kind}-\d+\b", text)
            referenced += len(found)
            for ident in sorted(set(found)):
                if re.fullmatch(rf"[A-Z]{{2,5}}-{kind}-\d{{4}}", ident) and (
                    ident not in entries[kind]
                ):
                    errors.append(
                        f"{rel(path)}: {ident} isn't defined in any design file"
                    )

    for ident, where in sorted(traces.items()):
        if ident not in defined:
            errors.append(
                f"{where[0]}: traces to {ident}, which isn't a defined requirement"
            )
        elif not defined[ident]:
            errors.append(f"{where[0]}: traces to {ident}, which is retired")
    for ident, active in sorted(defined.items()):
        if active and ident not in traces:
            errors.append(f"{ident} is active but no test traces to it")

    for error in errors:
        print(f"FAIL  {error}")
    if errors:
        return 1
    tests = sum(len(where) for where in traces.values())
    print(
        f"PASS  {len(prefixes)} design file(s), {len(entries['DES'])} decision(s), "
        f"{len(entries['USE'])} use case(s), "
        f"{len(defined)} requirement(s), "
        f"{referenced} reference(s), {tests} traced test(s), "
        f"{manifest_files} manifest entr{'y' if manifest_files == 1 else 'ies'}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
