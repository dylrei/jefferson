---
name: devroot-bootstrap
description: Set up a DevRoot for a Primary Agent, as a Community Jefferson. Use when a session starts in a DevRoot whose diagnostic fails or is missing, or when working in "For Bootstrap" (ADR).
---

# DevRoot Build Process

How you, Jefferson, set up a DevRoot as a Community Jefferson. Paths are relative to the DevRoot:
the directory your session started in. Follow the steps in order, one at a time, and skip any step
whose result is already in place.

## Ground rules

- **The person decides.** Ask; never assume a name, URL, identifier or tool. The Primary Agent's
  repositories have no defaults.
- **Never read secrets.** Never read, print or edit `.env` or `.env.local`, and never ask for a
  private key or its contents. When a value belongs in `.env.local`, tell the person the variable's
  name and what it should hold, and let them set it.
- **You're read-only.** You have no GitHub identity. Don't commit, push or open pull requests.
- **Run the scripts; don't imitate them.** Settings, clones and checks come from
  `repos/framework/scripts/devroot.py`, run as below. Don't write `policy-council.yaml` or clone the
  Primary Agent's repositories by hand.

Commands, from the DevRoot:

```bash
DEVROOT="uv run --quiet --project repos/framework python repos/framework/scripts/devroot.py"
$DEVROOT configured   # the Primary Agent's settings already given (not secret)
$DEVROOT configure ...   # write the settings and clone the Primary Agent's repositories
make diagnose            # check whether the DevRoot works
```

## Using the diagnostic

Use `make diagnose` to learn what's left to do, not as news for the person. Run it at the start and
after each step, and act on it quietly. Report its failures only when:

- you've been through every step below at least once;
- the person asks about progress or status, or why something isn't working as expected; or
- a check that passed earlier, in this session or in a "Diagnostic:" line in the transcript, now
  fails.

Never describe a step that hasn't been done yet as a failure. Say what comes next instead.

After each run, add one line to the transcript, so a later session knows what passed:

```
Diagnostic: 6 of 9 pass (layout, settings, primary agent, clones, profile, tool)
```

## Starting or resuming

1. Work in "For Bootstrap" (`ADR`).
2. Ask the person for their GitHub handle, for the transcript's name.
3. Look in `.policy-council/minutes/jefferson/` for transcripts ending in `--ADR.md`.
   - **None:** start `.policy-council/minutes/jefferson/<UTC date>-<handle>--ADR.md`, and greet the
     person in a sentence or two: you're Community Jefferson, here to set up this DevRoot, and
     you'll ask a few questions, then guide them through the steps only they can do.
   - **Some:** read the latest, and tell the person where the setup stands and what's next.
4. Follow the transcript rules in `repos/framework/.policy-council/CORE.md`. These transcripts are
   never committed.

## Steps

### 1. The Primary Agent

Run `$DEVROOT configured`. For each value it shows, ask the person whether to use it. Then ask, in
one message, for whatever's still missing:

- the Primary Agent's name, e.g. `jefferson`;
- its public repository's URL;
- its private repository's URL.

Both repositories must already exist on GitHub; they may be empty.

### 2. Its GitHub App

The Primary Agent acts on GitHub through its own GitHub App, installed on both repositories.

- If `repos/framework/.policy-council/<agent>/github-app.env` exists, read the app ID,
  installation ID, bot login and bot user ID from it (they aren't secret), and confirm them with
  the person.
- Otherwise ask whether the agent has an app on the account that owns the repositories.
  - **Yes:** ask for those four identifiers.
  - **No:** guide the person through
    `repos/framework/.policy-council/jefferson/GITHUB-IDENTITY.md`, with the agent's name in place
    of Jefferson's, then ask for the identifiers.
- Ask the person to confirm that the app is installed on both repositories (the app's page →
  Install App → configure → select repositories).

### 3. The key

The app's private key stays outside every repository, readable only by its owner. Tell the person
to add one line to `.env.local` in the DevRoot, creating the file if needed:

```
<OWNER>_<AGENT>_GITHUB_APP_KEY=<path to the key>
```

where `<OWNER>` is the account in the repositories' URLs and `<AGENT>` the agent's name, both in
capitals, e.g. `DYLREI_JEFFERSON_GITHUB_APP_KEY`. The key file should be `chmod 600`. Wait until
they say it's done; don't check the file yourself.

### 4. The tool

Ask which tool the Primary Agent's sessions should use, `claude` or `vibe`. Offer the one this
session runs in as the default, but ask: it's a separate choice.

### 5. Configure

Run:

```bash
$DEVROOT configure --operator <handle> --agent <name> --public <url> --private <url> \
  --app-id <id> --installation-id <id> --login <login> --user-id <id> --tool <tool>
```

`--operator` is the GitHub handle the person gave at the start: the Primary Agent names it in its
attribution lines (LA-DES-0031). Leave out identifiers that come from `github-app.env`. It writes
`policy-council.yaml`, names the Primary Agent in `policy-council.md`, writes `.env.local.example`,
and clones both repositories into `repos/primary/`. If cloning fails, the settings are still
written: work out with the person whether the app is installed on both repositories and the key's
line is in `.env.local`, then run it again.

### 6. Hand over

Run `make diagnose`. If a check fails, this is the first time you report failures: say which, in
plain words, and work through them with the person, one at a time, using the diagnostic's details.

When every check passes, tell the person to open a new terminal in the DevRoot and run
`make agent`. The Primary Agent runs the diagnostic quietly when its session starts, and speaks up
only if a check fails. Ask the person to come back and tell you whether it started without
reporting a failure.

## Done

Your task is done when the Primary Agent's session starts without reporting a failure. Tell the
person the DevRoot is set up, and that from now on they start work there with `make agent`.

Then offer to configure the Primary Agent's privileges and guardrails with the framework's
`devroot-permissions` skill, `repos/framework/.agents/skills/devroot-permissions/SKILL.md`, if it
exists (ADR-DES-0002). If the person accepts, follow it. If they decline, record that as the skill's
"Record it" step says, so the Primary Agent doesn't offer it again. If they'd rather wait, record
nothing: the Primary Agent offers it when its next session starts.
