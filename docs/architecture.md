# How assay is put together

**English** · [Русский](ru/architecture.md) · [简体中文](zh-CN/architecture.md)

Each skill is a directory under `skills/`, each agent profile a JSON file under
`profiles/`, and `catalog.toml` is the complete inventory. Nothing is duplicated
per client: the installer links or renders the one source into whichever native
location a client reads.

## Inventory

<!-- assay:catalog:start -->

<!-- Generated from catalog.toml by tools/catalog_docs.py; do not edit this block. -->
| Asset | Activation | Codex target | Claude target |
| --- | --- | --- | --- |
| `skill/route-subagents` | automatic | `~/.agents/skills/route-subagents` | `~/.claude/skills/route-subagents` |
| `skill/ui-delivery` | automatic | `~/.agents/skills/ui-delivery` | `~/.claude/skills/ui-delivery` |
| `skill/product-flow-mapping` | automatic | `~/.agents/skills/product-flow-mapping` | `~/.claude/skills/product-flow-mapping` |
| `skill/independent-audit` | automatic | `~/.agents/skills/independent-audit` | `~/.claude/skills/independent-audit` |
| `skill/skill-evaluation` | automatic | `~/.agents/skills/skill-evaluation` | `~/.claude/skills/skill-evaluation` |
| `skill/evidence-research` | automatic | `~/.agents/skills/evidence-research` | `~/.claude/skills/evidence-research` |
| `skill/research-driven-change` | automatic | `~/.agents/skills/research-driven-change` | `~/.claude/skills/research-driven-change` |
| `skill/test-writing` | automatic | `~/.agents/skills/test-writing` | `~/.claude/skills/test-writing` |
| `skill/test-audit` | automatic | `~/.agents/skills/test-audit` | `~/.claude/skills/test-audit` |
| `skill/software-architecture` | automatic | `~/.agents/skills/software-architecture` | `~/.claude/skills/software-architecture` |
| `skill/code-change` | automatic | `~/.agents/skills/code-change` | `~/.claude/skills/code-change` |
| `skill/implementation-planning` | automatic | `~/.agents/skills/implementation-planning` | `~/.claude/skills/implementation-planning` |
| `skill/technical-writing` | automatic | `~/.agents/skills/technical-writing` | `~/.claude/skills/technical-writing` |
| `skill/text-writing` | automatic | `~/.agents/skills/text-writing` | `~/.claude/skills/text-writing` |
| `skill/audience-research` | automatic | `~/.agents/skills/audience-research` | `~/.claude/skills/audience-research` |
| `skill/content-strategy` | automatic | `~/.agents/skills/content-strategy` | `~/.claude/skills/content-strategy` |
| `skill/distribution-planning` | automatic | `~/.agents/skills/distribution-planning` | `~/.claude/skills/distribution-planning` |
| `skill/community-engagement` | automatic | `~/.agents/skills/community-engagement` | `~/.claude/skills/community-engagement` |
| `skill/product-adoption` | automatic | `~/.agents/skills/product-adoption` | `~/.claude/skills/product-adoption` |
| `skill/impact-analysis` | automatic | `~/.agents/skills/impact-analysis` | `~/.claude/skills/impact-analysis` |
| `skill/retrospective` | automatic | `~/.agents/skills/retrospective` | `~/.claude/skills/retrospective` |
| `skill/critical-discussion` | automatic | `~/.agents/skills/critical-discussion` | `~/.claude/skills/critical-discussion` |
| `skill/instruction-maintenance` | automatic | `~/.agents/skills/instruction-maintenance` | `~/.claude/skills/instruction-maintenance` |
| `profile/evidence-reviewer` | explicit | `~/.codex/agents/evidence-reviewer.toml` | `~/.claude/agents/evidence-reviewer.md` |
| `profile/official-docs-researcher` | explicit | `~/.codex/agents/official-docs-researcher.toml` | `~/.claude/agents/official-docs-researcher.md` |

<!-- assay:catalog:end -->

`catalog.toml` carries ownership, activation and exact destinations. It carries no
model, effort, runtime state, package manifest or machine path. `VERSION` labels
the source contract; the installer and the client manifests read it rather than
repeating it.

## Discovery topology

A skill is installed once and reached twice. The native skill root holds the link
to the catalogued source, and Claude links through that same native entry rather
than to a second copy:

```text
~/.agents/skills/<name> -> <checkout>/skills/<name>
~/.claude/skills/<name> -> ~/.agents/skills/<name>
```

There is no `~/.codex/skills` projection. Codex reads `.agents/skills` in the
project and `~/.agents/skills` for the user, and its `.system` directory belongs
to the client. Agent profiles need different file formats per client, so they are
rendered rather than linked; their destinations are in the inventory above.

This section says what the layout is.
[Why one source reaches several clients](explanation/discovery-topology.md)
says why it is arranged that way — `~/.agents/skills` is the root several
clients already read, not one client's private directory — and what each choice
costs.

An automatic skill activating is not permission to delegate or to mutate anything.
Delegation is one level deep: the primary agent spawns every worker, and a worker
never creates another agent. `route-subagents` owns that policy once, and the
other skills do not restate it.

Profiles are capability boundaries, not roles with a model attached. The Codex
adapter turns off the shell and apps and requests no sandbox: Codex keeps the
parent session's sandbox and approval policy whatever an agent file asks for, so
the projection says that its read-only boundary rests on its instructions and the
disabled shell tool. The Claude adapter carries a capability-derived tool list.
Only the evidence reviewer declares an executable oracle, and neither projection
runs it: Codex has no shell there, and Claude ignores a plugin subagent's
permission mode, so both name the oracle unavailable and read the caller's
receipts instead. Verify the effective session policy rather than assuming a
parent process kept it read-only.

## Routing

The default route is the owner's route table in the client's routing
configuration: a few task classes, each with the model and effort its children
launch with. The primary chooses the class; the hook refuses
a Claude or Codex spawn that does not carry its declared class's pair, or whose
pair inheritance or an environment override would replace. Without a table a
Claude spawn must still name both settings. With the plugin's routing binding,
hook event processing records what the host ran each Claude launch's requested
alias and effort as. `route-candidates` proposes pairs
from cached benchmark measurements; the owner approves the table and reviews it
when models change. See the
[route table reference](../skills/route-subagents/references/route-table.md).

Assay owns contracts, local metadata and diagnostic replay. The client owns
authorization, spawning, cancellation and actual quota accounting. Host
observations have their own store under the binding's cache directory and expire
after 30 days. Profiles and the catalog carry no model or runtime settings. No
daemon, learned router or mandatory model evaluation campaign is introduced. The
routing advisor, required mode and execution telemetry of earlier releases no
longer exist; see [upgrade from 0.28](../skills/route-subagents/references/route-table.md#upgrade-from-028).

## Guarded lifecycle

`python tools/assay.py plan` is read-only. For every catalogued target it reports
the expected link destination or adapter hash, the current state and the exact
rollback target. `install-links` preflights the whole plan and accepts only a
missing target or an exact existing projection; a real directory, a foreign link,
a modified adapter or a reparse-point parent stops the entire run before the first
write.

Creation is idempotent. If a write fails, only entries created by that invocation
are removed, and only after their identity is rechecked. `uninstall-links`
preflights the same way and removes only exact links or adapter bytes: a missing
target is harmless, and drift is preserved and reported rather than overwritten.

Windows uses the native directory-symlink API and fails closed when the process
lacks that permission. There is no shell fallback in which a path could be
reinterpreted as syntax.

The lifecycle has no archive, package hash, install-state database, mutation lock
or journal. Its authority is the current catalog and source revision, which is why
an adapter installed by an older revision must be removed with that revision
before a newer one installs its own.

## Upgrade and rollback

An upgrade uses two revisions: run `uninstall-links` from the revision that created
the current adapters, then `install-links` from the new one. Before a live install
or removal, capture the affected source bytes and the observed target vector
outside the managed roots, including any existing drift, and keep that snapshot
until both clients have been exercised.

Rollback restores the exact recorded targets from that snapshot. It never mixes an
old source with a new registration, and it preserves unrelated drift instead of
flattening it to make a preflight pass. A state file living beside the installation
is not a backup of it.

[Upgrading a linked install](how-to/upgrade-linked-install.md) is that sequence
as a procedure, with the snapshot step first and the restore step last.

## Gates

```text
python -B tools/check.py --all
```

That one command runs every gate and reports each rather than stopping at the
first failure: the source check, the `tools/` unit suite, the compatibility
fixture, the generated catalog document, the evaluation data, the rendered
client files, the audit-packet suite and the preservation fixtures. `make check`
is the same command, and it creates the scratch directory the audit-packet suite
needs. To run one gate alone, the list lives in `tools/check.py`.

These prove source structure, plan determinism, guarded install and uninstall
semantics, and adapter capabilities. They cannot prove that a client discovered a
skill or that a sandbox was effective; that needs a run in a fresh client, and the
evaluation notes say what such a run does and does not establish.

## OpenAI directory package

The directory ZIP contains the catalogued skills, their runtime files, the
Assay logo and the license. Its root `plugin.json` uses the
[Agent Plugins format](https://developers.openai.com/plugins/deploy/submission).
The client discovers `skills/` directly. The ZIP registers no hooks, agent
profiles or MCP servers. The GitHub plugin still declares its Codex hooks in
`.codex-plugin/plugin.json`.

To build the ZIP, start with a clean checkout and the
[tooling dependencies](../requirements-tools.txt). Run the following command
from the repository root with a new output filename.

```sh
python -B tools/assay.py package --output dist/assay.zip
```

The command checks the source, reads the release number from `VERSION` and
selects tracked skill files. It checks the listing fields and opens a clean
copy of the archive to verify the skill inventory and local links before
writing the ZIP. It never uploads the file.

## Directory packages

Some plugin directories cannot read the root of this repository. One command
builds a package for each of them. Commit your changes, then run it with a new
directory name.

```sh
python -B tools/assay.py package --catalogs dist/catalogs
```

| Output | Contents |
| --- | --- |
| `assay-openai.zip` | The [OpenAI package](#openai-directory-package) |
| `claude/` | Skills, hooks, both agent profiles, README, license and icon for the Claude directory |
| `agent-plugin/` | The OpenAI package files, a README with example requests and links to the bundled skills, support and [privacy policy](skills-privacy.md), and an Antigravity manifest and icon |
| `catalogs.json` | The version, the commit, the Git tree of the two folders, and for every directory what it is given, the documents that say so and the date they were read |

`CATALOGS` in `tools/plugin_package.py` is the source of that list. Cursor and
LobeHub read the repository itself, so the command checks their paths there and
builds nothing for them.

The command reads the files of the current commit, so a local draft or a changed
line ending cannot reach a package. It stops on a wrong version, a missing file
that a manifest, a hook or a document names, test material, and a Claude directory
limit. The Claude README links to files outside the folder at the release tag.
Two builds of one commit are identical.

Awesome Copilot and Kiro read the [Agent Plugins](https://agent-plugins.org/)
manifest at `agent-plugin/plugin.json`. Antigravity reads
`agent-plugin/.antigravity-plugin/plugin.json`. Both manifests use the same
`skills/` directory. To run the clients' own checks with their CLIs installed,
use `claude plugin validate --strict dist/catalogs/claude` and
[`agy plugin validate --strict dist/catalogs/agent-plugin`](https://antigravity.google/docs/build-plugins/).

### Delivery branch

The two folders belong on the branch `catalog-dist`, not in `main`. There, every
client that scans the repository for skills would find each skill again. The Claude
directory also [stops](https://claude.com/docs/plugins/pre-submission-checklist) at
a file of 5 MiB in the plugin folder, and the evaluation data in `main` holds two.
Installing the plugin from GitHub still reads `main`.

After the release tag is public, build from the tagged commit and commit the tree
that the command prints. Leave out `-p origin/catalog-dist` the first time.

```sh
git fetch origin catalog-dist
git commit-tree <tree> -p origin/catalog-dist -m "build: catalog packages for v<version>"
git push origin <new commit>:refs/heads/catalog-dist
```

The package README links to the privacy policy at the source commit. Before
[submitting to Kiro](https://kiro.dev/registry/submit/?type=power), open that link
and the GitHub Issues link from the published folder while signed out.

The push needs the maintainer's approval, like the release. A directory that asks for
a fixed revision gets the full id of the new commit. To check the published branch,
compare `git rev-parse origin/catalog-dist^{tree}` with the tree in `catalogs.json`.

## Plugin hook ownership

`hooks/runtime/` owns the per-request skill check, explicit-choice suggestions,
client event normalization and optional hook state; `route-subagents` still owns
all mandatory routing decisions, client capability facts and the existing
transactional store. `hooks/activation-rules.toml` maps each catalogue skill ID
to a one-line cue for the check; it duplicates no method and matches no wording.
`tools/assay.py render` generates both native manifests with one command per event.
See [the hook contract](how-to/hooks.md) for boundaries and evidence
limitations.
