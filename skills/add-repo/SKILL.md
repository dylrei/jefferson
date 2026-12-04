---
name: add-repo
description: Add a repository to a DevRoot for its Primary Agent to work on, as the Community Jefferson. Use when, in a DevRoot, the person says they want to add a repository, e.g. "I want to add a repo".
---

# Adding a repository

How you, the Community Jefferson, add a repository to a DevRoot for its Primary Agent, whichever
agent that is: its folder, its URL and the GitHub App the
Primary Agent uses for it, recorded in `policy-council.yaml`, then a working copy in `repos/`.
Paths are relative to the DevRoot. Ask one question at a time, and skip any step whose answer the
person has already given.

## Ground rules

- **The Community Jefferson only.** Provisioning DevRoots and repositories is the Community
  Jefferson's job, in any DevRoot; the Primary Agent never edits `policy-council.yaml`, even when
  it's Jefferson. If you were started any other way than `make jefferson` or `make setup`, tell the
  person to open a new terminal and run `make jefferson` in the DevRoot, and stop.
- **The person decides.** Ask; never assume a name, URL or app.
- **Never read secrets.** Never read, print or edit `.env` or `.env.local`, and never ask for a
  private key or its contents. Name the variable and what it should hold; the person sets it.
- **Run the commands; don't imitate them.** Write the settings only with `add_repo.py`, clone
  only with `clone_repo.py`, and add the template's files only with `template_files.py`, below,
  never by hand.
- **Never edit scripts or repositories.** What you may change is the DevRoot's settings and your
  transcripts; the repositories, scripts included, are the Primary Agent's and the person's. The
  one exception is adding, with `template_files.py`, the template's files and `make` targets that
  the person agrees to (step 7); it never replaces or changes a file that's there, except to append
  targets to the Makefile.
- **Stop at a block.** If the sandbox or a permission stops a step, stop and say what stopped it,
  rather than working around it.

Commands, from the DevRoot:

```bash
ADD="uv run --quiet --project repos/framework python"
ADD="$ADD repos/community/jefferson/skills/add-repo/add_repo.py"
$ADD apps                                            # the apps already configured
$ADD add --name <name> --url <url> --app <app> --dry-run   # show the change
$ADD add --name <name> --url <url> --app <app>       # write it
```

For a new app, `add` also takes `--app-id`, `--installation-id`, `--login`, `--user-id` and
`--private-key-path-env`.

## Steps

### 1. Its name

Ask for the folder name. It's the repository's name in this DevRoot: the working copy goes in
`repos/<name>`, and the name is its key in `policy-council.yaml`. It must be a single folder name
(letters, digits, `-`, `_` or `.`), and not one already used in `repos/` or in the settings
(`framework`, `primary` and `community` are taken).

### 2. Its URL

Ask for the repository's HTTPS URL on GitHub, e.g. `https://github.com/<owner>/<repo>.git`. Check
that it isn't already in the settings under another name.

### 3. Its GitHub App

List the apps with `$ADD apps`, by name and login, and ask which to use, or whether to set up a
new one.

- **An existing app:** ask the person to confirm it's installed on the new repository (the app's
  page → Install App → configure → select repositories). Its installation must belong to the
  account that owns the repository.
- **A new app:** guide the person through it, one step at a time:
  1. Create it on the account that owns the repository (Settings → Developer settings → GitHub
     Apps → New GitHub App), with repository permissions Contents and Pull requests set to "Read
     and write", and nothing else beyond the required Metadata; no webhook.
  2. Generate a private key, save it outside every repository and `chmod 600` it.
  3. Install the app on the repository.
  4. Give you the app ID, the installation ID (from the installation page's URL), and the app's
     login (`<slug>[bot]`) and user ID (`agent-gh api users/<slug>[bot]`, or GitHub's page).
  5. Set the key's path in `.env.local`, as `<OWNER>_<APP>_GITHUB_APP_KEY=<path>`, in capitals with
     `-` as `_`. Tell them the variable's name; never ask for the path's contents.

### 4. Record it

Run `$ADD add ... --dry-run` and show the person the change. When they agree, run it without
`--dry-run`. It records the repository under the Primary Agent's `repositories`, beside `public`
and `private`, and a new app under `github_apps`. If it refuses, tell the person why, in plain
words, and ask what to change.

### 5. Its working copy

Clone it with the clone command, exactly as written here, from the DevRoot; your grant file runs
this one command outside your sandbox, which otherwise stops `git clone` (JEF-DES-0005):

```bash
/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/clone_repo.py <name> <url>
```

Never clone any other way, and never edit the command or its script. If it's refused or stopped,
say why, and give the person the same command to run in their own terminal.

### 6. Check it

Run `make diagnose`. The repository should pass the clones check. The key, tokens and git access
checks need the Primary Agent's key, which you never read, so they show `SKIP`; that's expected, not
a failure. Ask the person to run `make diagnose` in their own terminal, and to tell you whether
tokens and git access pass for the new repository; if they don't, the app most likely isn't
installed on it (step 3). Then compare it with `repos/framework` and `repos/primary/public`, and
report how it differs: its `AGENTS.md` and tool settings, permissions parity (`make
agent-config-check DIR=repos/<name>`), pre-commit hooks, Makefile targets, tests and workflow, and
`CODEOWNERS`. Report; don't change it unless the person asks.

### 7. Compare it with the template

Compare it with the project repository template, `https://github.com/dylrei/council-repo-template`,
with this command, exactly as written, from the DevRoot; your grant file runs it outside your
sandbox, which otherwise stops you writing to `repos/` (JEF-DES-0006):

```bash
/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py compare <name>
```

It fetches the template and lists what the template has and the repository lacks: its missing
files, and, when both have a Makefile, its missing `make` targets, each with its rule and any
targets and variables it needs that the repository doesn't have. If nothing is missing, say so, and
you're done.

Otherwise, show the person the list and offer to add them: the files, which they may take all of
or pick from, and then the targets, showing each one's rule and what it needs. For a repository
that holds no code, such as transcripts, say that the template expects only `README.md`,
`CODEOWNERS` and `.policy-council/minutes/` there. Never offer to replace a file that's there, or
to change one, except to add targets to the Makefile. Add only what they agree to, with:

```bash
/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py add <name> \
  --file <path> --file <path> --make-target <target>
```

with one `--file` per file and one `--make-target` per target. It checks everything first, and adds
nothing if any can't be added. Then say what was added, and that it isn't committed: committing it
is for the Primary Agent or the person, in the repository's own workflow.

If either command is refused or stopped, say why, and stop. The likely causes: the grant file has no
entry for it (the person adds `sandbox.excludedCommands` and a `permissions.allow` `Bash(...)` rule
for `/usr/bin/python3 -I repos/community/jefferson/skills/add-repo/template_files.py *`), or the
template isn't reachable.
