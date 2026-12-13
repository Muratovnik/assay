# Installing assay

Which route you take depends on your client, and on whether you want the agent
profiles as well as the skills. All of them install the same source.

**English** · [Русский](ru/install.md) · [简体中文](zh-CN/install.md)

## What is verified and what is not

Earlier installation observations do not verify this revision's discovery,
hooks or behavior. The matrix below states shipped surfaces from manifests and
installer code. Claim a successful native run only with a receipt identifying
client/version, package revision, route and observed event. Metadata eligibility,
loader invocation, followed criteria and outcome quality are different claims.

## Installation surfaces

| Route | Skills | Profiles | Reminders | Requirements and evidence boundary |
| --- | --- | --- | --- | --- |
| Claude Code plugin | Collection | Both Claude adapters | Packaged hooks | Client plus Python 3.11+ as `python`; the routing guard needs Claude Code 2.1.292+; manifest/handler checks are not a current native-run receipt |
| Codex plugin | Collection | Not installed into native agents directory | Packaged hooks, subject to client trust | Client plus Python 3.11+ as `python`; no discovery guarantee from packaging |
| Third-party skills CLI, including Cursor selection | Selected directories | No | No | Node/npx and compatible client; inspect the reported destination and selected files |
| Gemini skills installation | Skills | No Assay profile installation | No Assay plugin reminders | Gemini CLI; check its reported skill root and discovery |
| `install-links` | Linked collection | Selected Codex/Claude adapters | No | Python 3.11+, `requirements-tools.txt`, symlink support; exact filesystem checks are not behavior evidence |

The supported unit is the collection, which preserves relative peer links. A
skill installed alone runs in a reduced mode: it supplies its bounded core, not
the criteria its peers own, and nothing that needs a peer is promised there.
`metadata.assay-optional-skills` records optional collaborators for Assay
checks; no client is expected to install dependencies from this field. The source gate copies the collection and each
singleton into temporary layouts to check Markdown resource boundaries; it does
not simulate a third-party installer. See [composition](explanation/skill-composition.md).

Hook-backed features — the per-request skill check, the session reminder and the
routing guard — exist only where
`hooks/runtime` and `skills/route-subagents/scripts` are present: the two plugin
routes and a full checkout. On a skills-only route, invoke a method explicitly in
the client's usual way; nothing else needs installing to continue.

## Check what a session can use

- **Which copy is active.** Compare the skills the client itself lists with the
  catalogue. A name listed twice means two installed copies; Codex keeps both,
  so do not assume which one a session selects. Remove or disable the copy you
  do not intend to use, through its owning route.
- **Hooks.** `python -I -B hooks/runtime/cli.py doctor --client claude` (or
  `codex`) reports the hook configuration it can read, not trust, permissions or
  native execution. For the full Codex plugin, also
  [check the client's hook inventory](how-to/hooks.md#check-the-codex-plugin-after-installation).
- **Missing peers.** A link to a skill that is not installed marks that part of a
  method as unavailable. Continue with the available part and say what is
  missing; do not install a peer in the middle of a task.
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

## Claude Code

```text
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

The slash equivalents are `/plugin marketplace add Muratovnik/assay` and
`/plugin install assay@assay`. Add `--scope project` to install for one
repository instead of your user account, and pin a release by adding a tag to the
marketplace: `Muratovnik/assay@v0.2.0`.

Start a new session afterwards. Skills appear under their own names, and the two
agent profiles arrive with the plugin.

## Codex

```text
codex plugin marketplace add Muratovnik/assay
```

Then open `/plugins` in the CLI and install assay from that marketplace. Restart
Codex afterwards.

Codex reads skills from `.agents/skills` in the project, walking up to the
repository root, and from `$HOME/.agents/skills` for your user account. Its agent
definitions live in `~/.codex/agents/*.toml`, which the plugin route does not
write, because a Codex plugin cannot carry agent definitions. Add the two
profiles with the symlink installer below, limited to them so that Codex does
not list every skill twice:

```text
python tools/assay.py install-links --client codex --kind profile
```

Codex shows the model an initial list of skill names and descriptions within a
budget of about 2% of the context window, or 8,000 characters when the window is
unknown. Past that budget it shortens descriptions first and then omits skills
with a warning; a selected skill still loads its full `SKILL.md` (checked against
[Codex skills documentation](https://developers.openai.com/codex/skills) on
2026-10-06). Assay's fourteen descriptions take about 3,900 characters and state
when to use a skill before when to skip it.

## Any agent, through the skills CLI

```text
npx skills add Muratovnik/assay
```

Add `-a claude-code` or `-a codex` to target a client and `-g` for global scope.
Use `--skill '*'` to select the full collection, the supported unit.
`--skill <name>` installs one skill in a reduced mode: its core works, but the
CLI does not install the peers it links to, so their criteria are missing.
Check the destination shown by the installed CLI version against your client's
current skill roots. If discovery misses, use a supported project installation
or the explicit native link layout below; do not create guessed aliases.

## Gemini CLI

```text
gemini skills install https://github.com/Muratovnik/assay.git --consent
```

Gemini reads `~/.agents/skills` and `.agents/skills` as aliases of its own skill
roots, so the symlink installer works there too.

## Cursor

```text
npx skills add Muratovnik/assay -a cursor
```

Cursor keeps personal skills in `~/.cursor/skills/`, and the skills CLI knows that
path. Cursor's own repository import lives in the Dashboard under team
marketplaces and is meant for a team administrator rather than a single install.

## The symlink installer

Use this when you want the agent profiles, or when you are editing a checkout and
want your changes live immediately.

```text
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m pip install -r requirements-tools.txt
python tools/assay.py plan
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

```text
python tools/assay.py uninstall-links
```

It removes only entries whose link target or rendered bytes still exactly match
the current plan. Anything you changed by hand is left alone and reported, so an
uninstall cannot quietly discard your edit. Unrelated Markdown-format or
render-drift errors do not block removal; the catalog, exact target ownership,
profile identity and safe-parent checks still apply.

For the plugin routes, use your client's own uninstall: `claude plugin uninstall
assay@assay`, or the client's plugin manager.

## Upgrading

On the Claude Code plugin route, refresh the marketplace's listing, then update
the plugin. The new version loads in your next session, or after `/reload-plugins`
in a running one.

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
