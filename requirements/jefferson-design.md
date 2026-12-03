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
**Status:** Retired: moved to the DevRoot Bootstrap project (ADR), since configuring a Primary Agent's permissions is a generic Learning Agent skill, not Jefferson's own.

Once a DevRoot's bootstrap is verified, Jefferson MUST offer to configure the Primary Agent's
privileges and guardrails.

*Rationale:* the bootstrap leaves the agent with default permissions, which rarely match the
person's preferences and can prompt often or leave gaps.

### JEF-REQ-0004
**Status:** Retired: moved to the DevRoot Bootstrap project (ADR), since configuring a Primary Agent's permissions is a generic Learning Agent skill, not Jefferson's own.

Configuring the Primary Agent's privileges and guardrails MUST cover the DevRoot's project settings,
the agent's grant file, sandboxing, and changes to the person's own user settings. Jefferson MUST
NOT write outside the DevRoot; for a change outside it, it MUST tell the person exactly what to
change.

*Rationale:* each of these can grant or remove permissions, and a grant file can turn off the
person's user settings; files outside the DevRoot are the person's.

### JEF-REQ-0005
**Status:** Retired: moved to the DevRoot Bootstrap project (ADR), since configuring a Primary Agent's permissions is a generic Learning Agent skill, not Jefferson's own.

Configuring the Primary Agent's privileges and guardrails MUST cover both Claude Code and Mistral
Vibe, and keep their permissions equivalent.

*Rationale:* both tools are approved, and the framework expects their permissions to match.
