# Jefferson Design

Prefix: JEF

Jefferson's own design: the agent, its capabilities and its skills.

## Scope

Covers Jefferson's capabilities and how they're packaged as agent skills: where the skills live,
how a session finds them, and the skills themselves, starting with setting up a DevRoot. Doesn't
cover skills any Learning Agent could use, such as configuring a Primary Agent's permissions, which
belong to the DevRoot Bootstrap project (ADR).

## Requirements

Stated in `requirements/jefferson-design.md`. The decisions below rely on JEF-REQ-0001,
JEF-REQ-0002 and JEF-REQ-0006. JEF-REQ-0003, JEF-REQ-0004 and JEF-REQ-0005 are retired.

## Use cases

## Decisions

### JEF-DES-0001. Skills live in a top-level `skills/` directory, found by path

Each of Jefferson's skills is a directory `skills/<name>/` at the top of its public repository,
holding a `SKILL.md` with `name` and `description` frontmatter. `PROFILE.md` names each skill and
tells the session to read its `SKILL.md` when it applies. No tool-specific directory or link is
needed, so any approved tool can use the skills.

Considered and rejected: `.agents/skills/` with a `.claude/skills` link, as the framework does,
which leans toward particular tools; a `.claude/skills` link in the DevRoot, which needs a change to
the framework's DevRoot template; passing the repository to the tool with `--add-dir`, which is
specific to Claude Code. Basis: JEF-REQ-0001, JEF-REQ-0002.

### JEF-DES-0002. `BUILD-PROCESS.md` becomes the `devroot-bootstrap` skill

The DevRoot build process moves, with its text unchanged, to `skills/devroot-bootstrap/SKILL.md`,
and `BUILD-PROCESS.md` is removed. `PROFILE.md` points to the skill. Basis: JEF-REQ-0001.

### JEF-DES-0003. ~~Jefferson offers `devroot-permissions` once the bootstrap is verified~~

Retired: moved to ADR.

A `devroot-permissions` skill guides the person in setting the Primary Agent's privileges and
guardrails to match their preferences. It runs after the bootstrap, not as one of its steps:
Jefferson offers it once the bootstrap is verified. It covers the DevRoot's project settings, the
agent's grant file, sandboxing, and changes to the person's own user settings, for both Claude Code
and Mistral Vibe. Basis: JEF-REQ-0003, JEF-REQ-0004, JEF-REQ-0005.

### JEF-DES-0004. An `add-repo` skill, with its own command, adds a repository

The Community Jefferson's `add-repo` skill asks for the repository's folder name, URL and GitHub
App, one at a time, and records them with `skills/add-repo/add_repo.py`, which writes the repository
under the Primary Agent's `repositories`, beside `public` and `private`, whichever agent that is,
and a new app under `github_apps`. The command lives in Jefferson's repository, not the framework's,
since only the Community Jefferson provisions repositories, in every DevRoot; it refuses unless
it's run in a Community Jefferson's session (`POLICY_COUNCIL_ROLE=community`, set by
`make jefferson` and `make setup`), which is a reminder, not a guardrail: the Primary Agent's
own settings deny it the file (ADR). It checks the name and URL against
those already used, checks the whole file with the framework's settings module when it's there,
and shows the change with `--dry-run` before writing. It never clones or reads keys: the skill
clones afterwards, or gives the person the command when the sandbox stops it. Basis: JEF-REQ-0006.

Considered and rejected: a top-level `repositories:` section, which `agent-gh` and the diagnostic
wouldn't read; writing the file by hand; a command in the framework's `devroot.py`, which every
Primary Agent would have.

## Open questions
