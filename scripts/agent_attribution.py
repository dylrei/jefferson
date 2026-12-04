"""Attribute a council agent's commits to the agent and the model it ran on (PC-DES-0037, 0038).

Every commit a council agent makes ends with one git trailer:

    Agent-Attribution: <Agent>/<version>; <Model>/<version>

The agent is named by `POLICY_COUNCIL_AGENT`, which the launch targets set. Its version is the
highest semantic version tag that the current commit includes, without a leading `v` and not
counting pre-releases, or `unversioned`. Nothing here can tell which model ran, so the model is
checked only for its form.

Commands:
- `version`: print the agents' version (`make agent-version`).
- `check-message <file>`: check a commit message (the commit-msg hook). People's commits, made
  without `POLICY_COUNCIL_AGENT`, always pass.

Uses only the standard library.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

TRAILER = "Agent-Attribution"
FORM = f"{TRAILER}: <Agent>/<version>; <Model>/<version>"
VALUE = re.compile(r"(?P<agent>[^\s/;]+)/(?P<version>[^\s/;]+); [^\s/;][^/;]*/[^\s/;]+")
NUMBER = r"(0|[1-9]\d*)"
# A release, optionally with build metadata; a pre-release (`-rc.1`) doesn't match.
RELEASE = re.compile(rf"v?{NUMBER}\.{NUMBER}\.{NUMBER}(?:\+[0-9A-Za-z.-]+)?")


def highest_release(tags: list[str]) -> str:
    """The highest release among the tags, without a leading `v`, or `unversioned`."""
    releases = [
        (tuple(int(part) for part in match.groups()), tag.removeprefix("v"))
        for tag in tags
        if (match := RELEASE.fullmatch(tag))
    ]
    return max(releases)[1] if releases else "unversioned"


def agent_version() -> str:
    """The version from the tags that the current commit includes."""
    head = ["git", "rev-parse", "--verify", "--quiet", "HEAD"]
    if subprocess.run(head, capture_output=True, check=False).returncode != 0:
        return "unversioned"  # no commits yet
    tags = ["git", "tag", "--merged", "HEAD"]
    result = subprocess.run(tags, capture_output=True, text=True, check=True)
    return highest_release(result.stdout.split())


def problem(trailers: list[str], agent: str, version: str) -> str | None:
    """What's wrong with a commit message's trailers, if anything."""
    prefix = f"{TRAILER}: "
    values = [line.removeprefix(prefix) for line in trailers if line.startswith(prefix)]
    if len(values) != 1 or not trailers[-1].startswith(prefix):
        return f"end the message with one line: {FORM}"
    match = VALUE.fullmatch(values[0])
    if not match:
        return f"malformed line; use: {FORM}"
    if match["agent"].lower() != agent.lower():
        return f"the line names {match['agent']}, but this session is {agent}"
    if match["version"] != version:
        return f"the line gives version {match['version']}, but it's {version}"
    return None


def check_message(path: str) -> int:
    agent = os.environ.get("POLICY_COUNCIL_AGENT", "")
    if not agent:
        return 0
    parse = ["git", "interpret-trailers", "--parse", path]
    result = subprocess.run(parse, capture_output=True, text=True, check=True)
    found = problem(result.stdout.splitlines(), agent, agent_version())
    if found:
        print(f"agent-attribution: {found}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str]) -> int:
    if argv == ["version"]:
        print(agent_version())
        return 0
    if len(argv) == 2 and argv[0] == "check-message":
        return check_message(argv[1])
    print("usage: agent_attribution.py version | check-message <file>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
