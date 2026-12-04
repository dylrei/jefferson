"""Fail if a Markdown line is longer than 100 characters.

Exempt: YAML frontmatter at the top of a file, and lines containing a URL (bare URLs can't be
wrapped). Used as a pre-commit hook; pass the files to check as arguments.
"""

import sys
from pathlib import Path

LIMIT = 100


def long_lines(path: Path) -> list[tuple[int, int]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = 0
    if lines and lines[0] == "---":
        end = next((n for n in range(1, len(lines)) if lines[n] == "---"), None)
        if end is not None:
            start = end + 1
    return [
        (n + 1, len(line))
        for n, line in enumerate(lines[start:], start=start)
        if len(line) > LIMIT and "://" not in line
    ]


def main(paths: list[str]) -> int:
    failed = False
    for name in paths:
        for number, length in long_lines(Path(name)):
            print(f"{name}:{number}: {length} characters (limit {LIMIT})")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
