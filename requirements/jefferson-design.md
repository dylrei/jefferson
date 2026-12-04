# Jefferson Design: requirements

Prefix: JEF

Formal requirements for the design project in `design/jefferson-design.md`. Identifiers are never
reused; a requirement that's removed or replaced stays here, marked retired.

### JEF-REQ-0001
**Status:** Active

Jefferson's capabilities MUST be implemented as agent skills.

*Rationale:* a skill packages a capability with its instructions, so it can be loaded only when it
applies, and maintained and reused on its own.

### JEF-REQ-0002
**Status:** Active

Jefferson's skills MUST NOT depend on a particular AI tool: where they're kept and how they're found
MUST work with any approved tool.

*Rationale:* Jefferson is defined by its profile and history, not by the tool it runs in, and the
tool can change between sessions.

### JEF-REQ-0003
**Status:** Retired. Removed: moved to ADR, as a generic Learning Agent skill.

Once a DevRoot's bootstrap is verified, Jefferson MUST offer to configure the Primary Agent's
privileges and guardrails.

*Rationale:* the bootstrap leaves the agent with default permissions, which rarely match the
person's preferences and can prompt often or leave gaps.

### JEF-REQ-0004
**Status:** Retired. Removed: moved to ADR, as a generic Learning Agent skill.

Configuring the Primary Agent's privileges and guardrails MUST cover the DevRoot's project settings,
the agent's grant file, sandboxing, and changes to the person's own user settings. Jefferson MUST
NOT write outside the DevRoot; for a change outside it, it MUST tell the person exactly what to
change.

*Rationale:* each of these can grant or remove permissions, and a grant file can turn off the
person's user settings; files outside the DevRoot are the person's.

### JEF-REQ-0005
**Status:** Retired. Removed: moved to ADR, as a generic Learning Agent skill.

Configuring the Primary Agent's privileges and guardrails MUST cover both Claude Code and Mistral
Vibe, and keep their permissions equivalent.

*Rationale:* both tools are approved, and the framework expects their permissions to match.

### JEF-REQ-0006
**Status:** Active

When a person asks, in a DevRoot, to add a repository, the Community Jefferson MUST ask for its
folder name, which is its name, its URL and the GitHub App to use, choosing one already configured
or guiding the person through creating one, and MUST record them in `policy-council.yaml` among the
Primary Agent's repositories, whichever agent that is. Only the Community Jefferson MAY do so.

*Rationale:* adding repositories comes up often, and the settings decide which repositories the
agent gets tokens for. Every DevRoot has the Community Jefferson, while its Primary Agent is rarely
Jefferson; provisioning DevRoots and repositories is the Community Jefferson's job.

### JEF-REQ-0007
**Status:** Active

The Community Jefferson MUST be able to clone a repository it adds into `repos/<name>` itself,
without the sandbox letting it write any repository's `.git/config` or `.git/hooks`, and without
being able to change the code that runs the clone outside its sandbox.

*Rationale:* cloning is part of adding a repository; git's hooks and configuration can run code
outside the sandbox, so only a fixed command, which the agent can't edit, may write them.

### JEF-REQ-0008
**Status:** Active

Once the Community Jefferson has added a repository, it MUST compare it with the project repository
template, `https://github.com/dylrei/council-repo-template`, and offer to add each file the template
has and the repository lacks, and each `make` target the template's Makefile has and the
repository's lacks. It MUST add only what the person agrees to, and MUST NOT replace or change any
file the repository already has, except to add the agreed targets to its Makefile.

*Rationale:* repositories added to a DevRoot often lack the files a council expects, such as
`AGENTS.md`, tool settings and a CI workflow; offering the template's brings them up to it, while
never touching what the repository's owners already wrote.
