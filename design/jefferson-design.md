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
JEF-REQ-0002, JEF-REQ-0006, JEF-REQ-0007 and JEF-REQ-0008. JEF-REQ-0003, JEF-REQ-0004 and
JEF-REQ-0005 are retired.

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

### JEF-DES-0005. A fixed clone command runs outside the Community Jefferson's sandbox

`skills/add-repo/clone_repo.py` clones a public `https://github.com/` repository into an empty
`repos/<name>`. The Community Jefferson's grant file lets that one command, run as
`/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/clone_repo.py <name> <url>`, run
outside its sandbox, which otherwise stops `git clone` from writing `.git/config`. Nothing the agent
can write changes what it does: it uses only Python's standard library, `-I` keeps Python from
reading the environment or the current directory, the script is in Jefferson's clone, which the
grant file denies the agent writes, and git gets a fixed `PATH`, an empty home, no configuration
files, an empty template, no hooks, no credentials and HTTPS only. It's a separate script from
`add_repo.py`, which needs PyYAML from an environment the agent could change. Basis:
JEF-REQ-0007.

Considered and rejected: letting the sandbox write `.git/config` under `repos/`, which would let
the agent change any repository's configuration; a separate git directory, which leaves its hooks
and configuration unprotected; running `add_repo.py` outside the sandbox, through PyYAML in an
environment the agent can write.

### JEF-DES-0006. A fixed template command compares a repository with the template and fills gaps

After checking an added repository, the `add-repo` skill runs
`skills/add-repo/template_files.py compare <name>`, which lists the files the project repository
template, `https://github.com/dylrei/council-repo-template`, has and `repos/<name>` doesn't, and
the `make` targets the template's Makefile has and the repository's Makefile and `Makefile.local`
don't, with each target's rule and the targets and variables it needs that the repository lacks.
The skill offers them to the person, and adds the ones they agree to with
`template_files.py add <name> --file <path>... --make-target <target>...`. It adds a file only if
nothing is at its path, and a target only by appending its rule, with its comments and a `.PHONY`
line, to the end of the repository's Makefile; it checks everything before adding anything. It
copies regular files only, never into `.git/` or through a link, and lists the template's links
without copying them. If the repository has no Makefile, the template's is offered as a file.

The command runs outside the Community Jefferson's sandbox, which denies it writes to `repos/`,
through its own entry in the grant file, as
`/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py *`, protected as
the clone command is (JEF-DES-0005): only Python's standard library, `-I`, its file in Jefferson's
write-protected clone, and git with its hooks, configuration and credentials turned off, using
`clone_repo.py`'s settings. It fetches the template afresh, shallowly, into a temporary folder
each time it runs, so nothing the agent writes between runs can change what it copies. The
template must be public. Basis: JEF-REQ-0008.

Considered and rejected: subcommands of `clone_repo.py`, to reuse its grant, which would widen what
a one-purpose command does; copying with the agent's own tools, which the sandbox rightly denies; a
copy of the template in Jefferson's repository, which would go stale; merging template content
into files the repository has, which could change what its owners wrote.

## Open questions
