# Installing Assay

**English** · [Русский](ru/install.md) · [简体中文](zh-CN/install.md)

## Installation surfaces

Choose one method for each client. Review [what the scripts can do](../SECURITY.md)
and check for existing copies before installing.

| What you want | Method | What it adds |
| --- | --- | --- |
| Automatic reminders and checks before delegation | [Codex](#codex) or [Claude Code](#claude-code) plugin from GitHub | All skills and hooks. Claude Code also gets both agent profiles. |
| Skills for one project or for your account | [Skills CLI](#skills-cli) with Node.js or [Gemini CLI](#gemini-cli) | Skill folders without plugin hooks or profiles |
| One skill for use in chat | [Gemini on the web or Mac, or Claude.ai](#import-a-single-skill) | One skill with its reference files |
| A specific release without a package manager | [Manual installation](#manual-installation) | Skill folders you copy and update yourself |
| Live edits or just the Codex agent profiles | [Link a checkout](#the-symlink-installer) | Skill links or generated profiles, with no hooks |

Install the full collection to keep [links between skills](explanation/skill-composition.md)
working. A single skill can run its own checks. Other skills named in
`metadata.assay-optional-skills` are optional and aren't installed automatically.

Plugin hooks require Python 3.11+ as `python`. They can block subagent launches
that don't follow your [routing rules](#route-table). The Claude Code routing
guard needs Claude Code 2.1.292+. See [hook setup](how-to/hooks.md) for
dependencies and trust settings. The [OpenAI directory ZIP](architecture.md#openai-directory-package)
contains skills and their supporting files only.

## Codex

Run both commands in a terminal.

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

For the menu instead, run only the first command. Open `/plugins` in Codex CLI,
or select the **Assay** source in the desktop app's [Plugins Directory](https://developers.openai.com/plugins/build/plugins).
Choose **Assay** and select **Install**. Use this path if `codex plugin --help`
doesn't list `add`. Restart Codex.

```sh
codex plugin list --marketplace assay
```

Look for `assay@assay` marked installed and enabled. Type `$` in a new session
and look for `test-audit`. [Check the hook definitions and permissions](how-to/hooks.md#check-the-codex-plugin-after-installation)
separately. For the two agent profiles in `~/.codex/agents/`, follow the
[profile-only steps](#the-symlink-installer).

### Check that Codex installed from GitHub

Codex downloads the marketplace and installs the plugin from that copy. The source
it shows for Assay is therefore a local path, `.codex/.tmp/marketplaces/assay` in
your home directory, even when the marketplace is on GitHub. To see the origin, run

```sh
codex plugin list --marketplace assay --json
```

| Field of `assay@assay` | GitHub marketplace | Your own checkout |
|---|---|---|
| `marketplaceSource.sourceType` | `git` | `local` |
| `marketplaceSource.source` | `https://github.com/Muratovnik/assay.git` | path of the checkout |
| `source.url` | path of the downloaded copy | path of the checkout |

A GitHub address does not tell you which commit is installed, and neither does the
version. [Compare the installed files with a release](how-to/hooks.md#check-the-codex-plugin-after-installation)
to confirm that.

## Claude Code

By default, the plugin is available across your projects. Add `--scope local` to
the install command to enable it for yourself in this repository. Use
`--scope project` for a shared settings entry. Each collaborator still installs
the plugin in their clone. To pin the marketplace, append `#` and a
[release tag](https://github.com/Muratovnik/assay/releases) to the source,
for example `Muratovnik/assay#v0.58.0`. See [Claude Code plugin settings](https://code.claude.com/docs/en/plugins/install).

Run these commands in a terminal.

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

Or enter these lines one at a time in a Claude Code session.

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

Start a new session or run `/reload-plugins`. Open `/plugin` and check the
installed tab for **Assay**. The plugin includes `evidence-reviewer` for checking
a fixed set of materials and `official-docs-researcher` for primary-source research.

## Skills CLI

Run the [skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
from your project with Node.js and `npx`. Preview the available names first.

```sh
npx skills add Muratovnik/assay --list
```

Choose a client when prompted and confirm the destination.

```sh
npx skills add Muratovnik/assay --skill "*"
```

Add `-g` for a personal install.

### One skill

To try just the [quick start](../README.md#quick-start), select one skill.

```sh
npx skills add Muratovnik/assay --skill test-audit
```

### Google Antigravity

If your project already contains Assay in `.agents/skills/`, [Antigravity](https://antigravity.google/docs/skills/?tab=ide) can use that copy. Otherwise, run this in the project root.

```sh
npx skills add Muratovnik/assay -a antigravity --skill "*"
```

Check with `npx skills list`.

### Cursor

Run from your project with Node.js and `npx`. Add `-g` for a personal install.

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

Verify with `npx skills list` (or `npx skills list -g` for a personal install).

### OpenCode

Run from your project with Node.js and `npx`. Add `-g` for a personal install.

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

Verify with `npx skills list` (or `npx skills list -g` for a personal install).

### GitHub Copilot

With Node.js and `npx`, install for your account on this machine. For a shared
VS Code project, use [manual installation](#manual-installation).

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

Run `npx skills list -g` and check for `test-audit` in `~/.copilot/skills/`.
See [other clients and installation paths](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).

## Gemini CLI

Run `/skills list` in Gemini CLI first. Gemini, Codex, Cursor, Antigravity and
OpenCode can share `.agents/skills/`. If Assay is already listed, skip installation.

**For your account** · The [built-in installer](https://geminicli.com/docs/cli/skills/)
reads the skill folders under `skills/`. Add `--scope workspace` for a project install.

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

**For the current project** · Alternatively, run this from the project root with Node.js.

```sh
npx skills add Muratovnik/assay -a gemini-cli --skill "*"
```

After either method, run `/skills reload` and `/skills list` in Gemini CLI. Look for `test-audit`.

## Import a single skill

Download **Source code (zip)** from an [Assay release](https://github.com/Muratovnik/assay/releases/latest)
and extract it. For the [quick start](../README.md#quick-start), create a new folder
named `test-audit` and copy these two files from `skills/test-audit/`, keeping
the `references/` subfolder.

```text
test-audit/
  SKILL.md
  references/
    discriminating-probes.md
```

This gives the skill its instructions and local examples. Checks that link to
other Assay skills require those skills separately.

### Gemini Apps

In [Gemini](https://gemini.google.com/) on the web or in the Mac app, open
**Customize → Skills → Create → Upload**. Select the prepared `test-audit` folder
with `SKILL.md` at its root. Choose **Upload**, review the name and select **Create**.
Check that `test-audit` appears under **Skills**. To replace reference files,
[upload the updated folder again](https://support.google.com/gemini/answer/17094296?hl=en).
Google lists [file and script restrictions](https://support.google.com/gemini/answer/18977944?hl=en)
for other skills.

### Claude.ai

Compress the prepared `test-audit` folder so the ZIP contains `test-audit/SKILL.md`
and `test-audit/references/discriminating-probes.md`. In [Plugins](https://claude.ai/plugins),
choose **Add → Upload plugin**, select the ZIP, then check **Your plugins**.
[Claude requires code execution for skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## Manual installation

1. Download **Source code (zip)** from an [Assay release](https://github.com/Muratovnik/assay/releases/latest)
   and extract it. Open the `skills/` folder.
2. Copy the individual skill folders into **one** project directory below.
   Keep the files beside each `SKILL.md` and the subfolders it uses. You can
   omit `evals/`, which contains test cases. Stop if a target name already exists.
3. Reopen the project and check for `test-audit` in your client's skill list.

| Client | Destination in the project |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/), Gemini CLI, Google Antigravity, Cursor, [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` |
| GitHub Copilot in VS Code | `.github/skills/` |
| Claude Code | `.claude/skills/` |

For example, the Codex project should contain this file.

```text
.agents/skills/test-audit/SKILL.md
```

In VS Code, select the intended agent, then run **Chat: Open Customizations**
from the Command Palette and choose **Skills**. Check the [locations for that agent](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)
if a skill is missing.

## What is verified and what is not

The table describes what each installer provides. Assay's repository checks
validate links in the full collection and in isolated skills. To confirm a
particular installation, record the client version, Assay revision, installation
method and what appeared in a fresh session. Seeing a skill listed doesn't
show that the agent used it.

## Check what a session can use

Open a new session and [try the example](../README.md#quick-start).

- **Which copy is active.** Compare the skills the client itself lists with the
  [catalogue](../skills/README.md). Codex can show two copies of the same skill,
  so do not assume which one a session selects. Remove or disable the copy you
  do not intend to use, through its owning route.
- **Plugin hooks only.** From the installed plugin root or a matching Assay
  checkout, run `python -I -B hooks/runtime/cli.py doctor --client codex` or
  replace `codex` with `claude`. This reports the configuration the command can
  read. Verify trust and execution in the client. In Codex, also
  [check the client's hook inventory](how-to/hooks.md#check-the-codex-plugin-after-installation).
- **Missing peers.** A link to a skill that is not installed marks that part of a
  method as unavailable. Continue with the available part and say what is
  missing. Leave installation decisions until the task is over.
- **Evidence levels.** An explicit invocation shows that the method can run on
  that route, not that the client would select it automatically.

## Automatic skill reminders

The full plugin ships separate generated manifests for Claude Code
([`hooks/hooks.json`](../hooks/hooks.json)) and Codex
([`hooks/codex.json`](../hooks/codex.json)). `UserPromptSubmit` adds a short
[skill check](how-to/hooks.md#the-skill-check) to every request: the agent judges
which Assay skills apply, in any language, loads them and names them in one
sentence when it starts using them. Session
and delegation reminders remain available. None of this authorizes
edits/delegation or proves compliance.

Python 3.11+ must be available as `python`. Recognizing an explicit skill choice
additionally uses `hooks/requirements.txt` in that interpreter's isolated
environment; no dependency is installed automatically. Hooks make no model/network
calls. The strict Claude routing guard does not depend on the prompt parser and
takes precedence over the check.

With many installed skills, Claude Code drops the descriptions of the least-used
ones from its skill listing to fit a
[character budget](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short),
and a skill without its description is rarely chosen. If `/context` or the
listing shows Assay skills without descriptions, set rarely used skills from
other plugins to `"name-only"` in `skillOverrides`, disable plugins you do not
use, or raise `skillListingBudgetFraction`. The skill check names every Assay
skill either way, but the descriptions carry when to use and when to skip each one.

Enable the full plugin and review its native hook/trust diagnostics after updates.
Skills CLI and `install-links` do not register hooks or edit personal AGENTS.md.

See [hook configuration, doctor, client limits and offline replay](how-to/hooks.md).
The guide separates installed/configured/observed evidence, explains optional state,
rollback and overlapping hooks, and documents the custom-effort constraints.

## The symlink installer

Use a checkout you will keep, with Git and Python 3.11+. If you already have
a checkout, run just the last line of this block from its root.

```sh
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m venv .cache/assay-tools
```

Activate the environment in the same terminal. Use `. .cache/assay-tools/bin/activate`
on macOS/Linux or `.\.cache\assay-tools\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install -r requirements-tools.txt
```

**With the Codex plugin**, preview only the two profiles. This avoids duplicate
skills. The Claude Code plugin already includes both profiles.

```sh
python tools/assay.py plan --client codex --kind profile
```

If you see `FOREIGN`, an existing file differs from what Assay would write.
Stop and [check the existing profiles](how-to/upgrade-linked-install.md).
Otherwise, apply the same selection once you have reviewed the paths.

```sh
python tools/assay.py install-links --client codex --kind profile
```

**Without either plugin**, preview the skills and profiles for both clients.

```sh
python tools/assay.py plan
```

Review the paths first. If you see `FOREIGN`, preserve the existing files and
[check how to upgrade](how-to/upgrade-linked-install.md) before proceeding.

```sh
python tools/assay.py install-links
```

`plan` writes nothing. It prints, for every target, what it would create and what
the exact rollback target would be; `--json` gives the same as structured output,
and `--home` points the whole plan at an isolated directory for a dry run.

`install-links` then creates:

```text
~/.agents/skills/<name>   -> <checkout>/skills/<name>
~/.claude/skills/<name>   -> ~/.agents/skills/<name>
~/.codex/agents/<profile>.toml    rendered from profiles/<profile>.json
~/.claude/agents/<profile>.md     rendered from profiles/<profile>.json
```

It preflights the whole plan first. A real directory, a foreign link, a modified
adapter or a reparse-point parent stops the run before anything is written.

**On Windows** creating a directory symlink requires that permission, normally
Developer Mode or an elevated terminal. The installer fails closed if it is
missing; it will not fall back to a shell command.

With the Claude Code plugin installed, the plugin already supplies the skills and
both profiles, so the Claude entries would show every skill twice. Add
`--client codex` to `plan`, `install-links` and `uninstall-links` to handle only
the Codex entries, or `--client claude` for only the Claude ones. A Claude skill
link resolves through the Codex one, so installing Claude alone needs the Codex
links in place, and removing Codex alone is refused while Claude links remain. To
drop the Claude entries from an existing install, run
`python tools/assay.py uninstall-links --client claude`.

`--kind profile` or `--kind skill` narrows the same three commands to one asset
kind. With the Codex plugin installed, use `--client codex --kind profile`: the
plugin supplies the skills, and only the profiles need the installer. To move an
existing Codex link install onto the plugin, remove the skill links and keep the
profiles with `python tools/assay.py uninstall-links --client codex --kind skill`.

## Route table

To route subagents, add a `routes` table to the client's routing configuration
(schema 5): a few task classes with the model and effort each launches with.
With the plugin hooks enabled, they then refuse Claude and Codex
spawns that do not follow it. `route-candidates` proposes pairs from the cached
benchmarks; see the [route table reference](../skills/route-subagents/references/route-table.md).
The hooks find the configuration through `ASSAY_ROUTING_CONFIG` or the plugin's
`routing.json` binding, and an older setup needs the
[upgrade from 0.28](../skills/route-subagents/references/route-table.md#upgrade-from-028).
Confirm one refusal in a fresh session of each client after installing, because
an untrusted hook is skipped without an error.

## Uninstalling

Use the method and scope you installed with.

- **Codex** · `codex plugin remove assay@assay` or remove Assay in `/plugins`.
- **Claude Code** · `claude plugin uninstall assay@assay`.
- **Skills CLI** · `npx skills remove Muratovnik/assay`. Add `-g` for a personal install.
- **Gemini CLI** · `gemini skills uninstall test-audit` removes one skill.
  Repeat with the other installed names and the original scope.
- **Manual copy** · remove only the folders you copied.
- **Linked checkout** · from the original revision, repeat any `--client`
  and `--kind` options on this command.

```text
python tools/assay.py uninstall-links
```

It removes only entries whose link target or rendered bytes still exactly match
the current plan. Anything you changed by hand is left alone and reported, so an
uninstall cannot quietly discard your edit. Unrelated Markdown-format or
render-drift errors do not block removal; the catalog, exact target ownership,
profile identity and safe-parent checks still apply.

## Upgrading

For **Codex**, refresh the GitHub marketplace with `codex plugin marketplace upgrade assay`.
Open `/plugins` to apply any available update, restart Codex and recheck hook trust.
For the **skills CLI**, run `npx skills update test-audit` with the names you
installed and the original scope. For **Gemini CLI** or a **manual copy**, back up
local edits, remove the old copies and repeat the installation.

If a running Codex session still points to a removed version, run
`python -B tools/check_codex_hooks.py --cwd <project> --skill-path code-change`
from the updated checkout, substituting the skill name and using `--codex` for the
target executable. This prints the skill file beside the trusted plugin hooks
reported by that client. Read it again and resolve its references from there.
On failure, restart and check plugin trust. Never pick the highest cache version.

On the Claude Code plugin route, refresh the marketplace's listing, then update
the plugin. The new version loads in your next session, or after `/reload-plugins`
in a running one.

Before updating, save a private copy of `~/.claude/plugins/installed_plugins.json`
(use your configured Claude directory if different). Immediately after the update,
from the Assay checkout run
`python -B tools/check_claude_update.py <saved-copy> <current-file>`.
It compares the v2 registry outside `assay@assay`. If it reports changed fields
(exit 1) or cannot check the files (exit 2), stop and preserve both copies.
Inspect concurrent updates before restoring anything.

```text
claude plugin marketplace update assay
claude plugin update assay@assay
```

Cloning or refreshing a marketplace gets 120 seconds by default. If it fails on a
large repository or a slow connection, for example with
`Git clone timed out after 120s`, set `CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS` to a
longer limit in milliseconds, such as `300000`, and retry in the same shell (checked
against [Claude Code's plugin troubleshooting](https://code.claude.com/docs/en/plugins/troubleshooting#git-clone-timed-out-after-120s)
on 2026-11-05).

With the symlink installer, pull the new revision and re-run it, keeping the same
`--client` and `--kind` selection on every step. If the profile adapters changed
between revisions, the upgrade is two steps in order:

```text
# from the revision that created the current adapters
python tools/assay.py uninstall-links
# then, from the new revision
python tools/assay.py install-links
```

This matters because uninstall only removes bytes it recognises. Running it from
the new revision after the adapters changed leaves the old ones in place, and you
would have to remove them by hand.

Before either step, keep a copy of the existing adapter bytes and link
destinations somewhere outside the managed roots. That external snapshot is the
rollback path; a state file beside the installation is not one.

[Upgrading a linked install](how-to/upgrade-linked-install.md) walks through the
same upgrade step by step, including what to save first and how to undo it.
