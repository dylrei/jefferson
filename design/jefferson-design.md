# Jefferson Design

Prefix: JEF

Jefferson's own design: the agent, its capabilities and its skills.

## Scope

Covers Jefferson's capabilities and how they're packaged as agent skills: where the skills live,
how a session finds them, and the skills themselves, starting with setting up a DevRoot. Doesn't
cover skills any Learning Agent could use, such as configuring a Primary Agent's permissions, which
belong to the DevRoot Bootstrap project (ADR).

## Requirements

Stated in `requirements/jefferson-design.md`. The decisions below rely on JEF-REQ-0001 and
JEF-REQ-0002. JEF-REQ-0003, JEF-REQ-0004 and JEF-REQ-0005 are retired.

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

## Open questions
