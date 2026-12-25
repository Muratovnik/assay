# Authoring contract

This repository is the single source for the skills and agent profiles it
publishes. An agent working here follows this contract; a human contributor will
find the same rules readable.

## What belongs here

A skill earns its place by having more than one proven consumer and one concrete
capability. Consumers may be projects, existing skills or distinct recurring
workflows. A second hypothetical consumer is not evidence. Single-project
workflows stay with the project that needs them.

Store canonical content once. `catalog.toml` is the complete inventory and the
projection contract; `VERSION` is the only revision label. Client manifests and
profile adapters are generated from those two, never edited by hand.

## Writing a skill

For a new capability or a material change to method decisions, discovery or
execution, apply [skill evaluation](skills/skill-evaluation/SKILL.md) before
choosing more rules. It owns diagnosis, research transfer and behavioral evidence;
this contract owns packaging. A description or trigger edit can change behavior
even when the diff is small. An inert typo or metadata correction needs no new
campaign. Reuse sufficient evidence, and distinguish a proposed candidate from
an improvement supported by comparable task execution.

- One directory per skill under `skills/<name>/`, where `<name>` matches the
  frontmatter `name` exactly: lowercase, hyphenated, no more than 64 characters.
- `SKILL.md` frontmatter carries `name`, `description` and `license`. The
  description says when to use the method **and when to skip it**, because that
  second half is what stops it firing on the wrong task.
- Keep `SKILL.md` short and route conditional depth into `references/`. An
  unused method should cost little context. Link every file under `references/`
  and `examples/` from `SKILL.md` itself with the condition for reading it, and
  open a reference over 100 lines with a `## Contents` list; the source check
  enforces both.
- Put the decision that must survive a missed reference in `SKILL.md` where
  the reader acts. Name its trigger and the minimum action or stop condition.
  Keep the procedure and examples in the linked section. Enforce an objective
  invariant in an existing check or hook when it can observe the relevant
  inputs. Test both a violation and a legitimate case.
- Link to a rule another skill owns instead of restating it. The linking skill
  says when to use that method and what stays with itself; the owner keeps the
  rule, so it changes in one place.
- The supported unit of installation is the collection. A skill installed
  alone, for example with the skills CLI's `--skill <name>`, runs in a reduced
  mode without its peers' criteria, and no guarantee that needs a peer holds
  there. Each skill still keeps a self-sufficient core: its task, authority and
  evidence boundary work without any peer.
- Declare optional peer names in the string-valued frontmatter metadata key
  `assay-optional-skills`. It is Assay validation metadata, not a standard
  dependency installer. A missing optional peer limits the composed outcome;
  never classify a required resource as optional merely to pass a check.
  Skill-local resources remain mandatory. Validate both the whole collection
  and singleton copies; see [composition boundaries](docs/explanation/skill-composition.md).
- Keep client-specific facts — model aliases, tool names, permission metadata —
  in adapters or routed client references, never in neutral prose.
- Evaluation data lives in `evals/` and is never read while performing a user's
  task. Ordinary `rg` searches omit it via `.rgignore`. Explicit paths and
  include globs can override this default. Scope searches to working files
  or add `-g '!**/evals/**'` last. Git does not read `.rgignore`: end a
  `git grep`, `git ls-files`, `git diff` or `git log -p` over skills with
  `-- <paths> ':(exclude,glob)**/evals/**'`; `':(exclude)evals'` omits only the
  directory at the root. Give evaluation subjects only permitted
  inputs. An ignore file cannot isolate a subject from its grading key.
- Scripts belong inside the skill that uses them. Declare their dependencies in
  a requirements file beside them, never install into a user's environment, and
  never hardcode a path from the machine you wrote them on.
- Exit codes are part of a script's contract: success is 0, a refuted condition
  is non-zero, and missing or invalid evidence is distinct from both. A checker
  that inspected nothing must fail rather than pass.

## Profiles and adapters

Profiles are capability boundaries, not personas. They carry no model, no effort
level, no machine path and no runtime state. Codex skills project only to the
native `~/.agents/skills` root; Claude links through that same native entry.
Never manage Codex's `.system` directory.

A capability a client surface cannot hold inside the profile's boundary is
rendered as unavailable there, not granted with a configuration the client
ignores. The profile keeps the capability; that projection names it unavailable,
omits its tools and any tool that extends a session at runtime, and uses the
profile's instructions conditioned `without` it. The table of such surfaces lives
in the generator with the client facts that justify it.

The link lifecycle may create or remove only exact catalogued targets. It refuses
real directories, foreign links, modified adapters and reparse-point ancestors.
It does not package anything or keep install state.

## Checks

Run the level of your role, not the largest you can start. A worker on one task
stops at `handoff`; whoever integrates the work runs `integration` once, on the
integrated head; the release session runs `release`. If a content review is still
due that can change what `integration` tests, such as the text of a skill, start
`integration` after its corrections. Targeted checks need not wait for it.

| Level | Command | Covers |
|---|---|---|
| `edit` | `python -B -m unittest discover -s tools -p "test_<module>.py"` | the test module of the code you changed under `tools/` or `hooks/` |
| `handoff` | `python -B tools/check.py`, the test modules of the code and skills the task changed, and `git diff --check` | the source check and what the task changed |
| `integration` | `python -B tools/check.py --all` | every gate under "Gates" |
| `release` | `relkit audit` and the release commands under "Gates" | the publication audit, the routing integrations and the smoke |

Run them with the interpreter of the tooling environment that "Gates" describes.
`tools/release_check.py` keeps one in the ignored `.cache/tools-env`; a worktree
has no ignored files and uses the main checkout's. Where the heavy-process gate is
installed, the `integration` command runs through it, and the gate's hook names
the form.

Documents are `docs/` and the root `*.md` files other than `AGENTS.md`. A change
to these alone runs `python -B tools/check.py` and
`python -B tools/catalog_docs.py --check`, and no tests. Skills, `skill-sources/`,
hooks, profiles, adapters and evaluation data are not documents: tests read them.

## Gates

Set up tooling in an isolated Python 3.11+ environment with
`python -m pip install -r requirements-tools.txt`. PyYAML parses metadata and
markdown-it-py parses CommonMark; do not replace either format with ad-hoc syntax.
Never auto-install into a user's global environment.

```text
python -B tools/check.py --all
relkit audit
```

`check --all` runs every gate and reports each one rather than stopping at the
first failure. It creates its own scratch directory for the audit-packet suite.
`make check` is the same command. To run a single gate, the list is in
`tools/check.py`.

Run the publication audit and releases with `.github/relkit` in Bash or
`./.github/relkit.ps1` in PowerShell. Both wrappers use the version in
`.github/relkit.pin` and verify the corresponding
[Release Kit archive](https://github.com/Muratovnik/release-kit/releases).
Release Kit resolves `{python}` from PATH, so `relkit.toml` runs the project
checks and smoke through
`tools/release_check.py`. That script builds the pinned environment from
`requirements-tools.txt`, rebuilds it when that file changes and runs the
command there: `check --all` in the ignored `.cache/tools-env`, the smoke in the
release tool's scratch directory, since its Git-free snapshot has no ignored files.
It builds from the Python that runs it, or from the one `ASSAY_TOOLS_PYTHON`
names, and takes prebuilt wheels only: a Python the pinned requirements publish
no wheel for is refused in one line rather than compiled for.

`check --all` skips the browser and MCP routing integrations: its environment
has no Playwright, Chromium or MCP SDK. Before a release, `relkit.toml` also runs
`python -B tools/routing_check.py`, which builds the ignored `.cache/routing-check-env`
from the tooling and routing requirements, installs the Chromium build of the
pinned Playwright into it and runs those suites with neither allowed to be
missing. Its first run downloads that browser; one it cannot install fails the
gate in one line naming the Playwright version and the reason.

A later invocation counts a stage that passed earlier while everything it read is
unchanged: the audits by themselves, the project checks by `[release.reuse]` in
`relkit.toml`. When a check starts reading something else, a program, a package or a
variable, add it there. On the committed release head, run the two audits first:
inside the release they come only after the checks.

```text
relkit audit --owner
relkit audit --history --owner
relkit release plan VERSION
relkit release run VERSION --publish --prepare --plan-hash HASH
```

`HASH` is the one `plan` prints. Publishing needs the maintainer's approval of that
plan. Use a separate `release prepare` to inspect a candidate that is not yet
approved.

Generated client manifests, profile adapters and the skills index are produced by
`python -B tools/assay.py render` and verified byte-for-byte by the source check,
so a hand-edited manifest fails rather than drifting quietly.

Text that several skills share is edited once, in `skill-sources/`. A skill
can be installed alone and cannot link outside its directory, so `render`
writes that source into each skill's own file (the table is `SHARED_TEXTS` in
`tools/assay.py`); edit the source, never a copy. Lines between a line
`<!-- only: skill` and a line `-->` stay in the named skill only; in the source
they are a comment, so a link there is not link-checked.

Keep the marked inventory in `docs/architecture.md` synchronised with
`python tools/catalog_docs.py --write`, and never generate the compatibility
expectations from the catalog they are meant to check.

**What these gates do not check.** They do not run a model, so they say nothing
about whether a skill produces better work. They do not prove that a client
discovered a skill or that a requested sandbox was effective; only a captured run
in a fresh client speaks to that. They do not read your prose for accuracy: a
confident sentence about a mechanism passes every check here and can still be
wrong. Behavioural and discovery claims need actual client evidence.

## Commits and releases

After each coherent green boundary, commit locally. Stage exact task-owned paths
in one uninterrupted stage, inspect, commit sequence, and never leave a staged
handoff. Preserve any pre-existing staged work.

Commit subjects use the Conventional Commit types `build`, `chore`, `ci`, `docs`,
`feat`, `fix`, `perf`, `refactor`, `revert`, `style` and `test`, with an optional
lowercase scope and `!` for a breaking change. A release's `CHANGELOG.md` entry
is written by hand in the release commit, in the Angular preset's sections, and
checked with `relkit notes <version> --strict`. Before that commit, check each
statement the entry makes about the state of the work, such as `not yet`,
`has not run` or `pending`, against the current records: the commits it is
written from describe the state at their own time. A generated draft is optional and
needs a `[changelog.generator]` in `relkit.toml`, which this repository does not
declare, so `relkit notes <version> --draft --write` is refused here. A vague
subject still stays in the history for good: nobody can fix it later without
rewriting history. Do not credit an AI tool as an
author, co-author, reviewer or generator anywhere in a commit, pull request,
release note or tracked file.

Never push unless explicitly asked. A push to `main`, a release commit included, goes
through the branch `candidate` first; the steps are in
[Pushing to `main`](CONTRIBUTING.md#pushing-to-main).

Before a live install or upgrade, keep the
rollback snapshot outside the managed roots. Save adapter bytes, settings and
link destinations that Git cannot reproduce. Remove with the old revision,
install with the new one and roll back the matching set together.

For each installed plugin tree, run `python -B tools/manifest_copy.py --revision
<installed tag or commit> --source <tree> --output <new snapshot>` from a
checkout that will survive the upgrade. The command pins the commit locally
and stores only differing files, permissions, missing paths and link targets.
It lists foreign paths without copying them. Check that list for any separate
state you need. Never copy a whole cache with its nested repositories and
earlier snapshots. If Git cannot retain the files, the command saves a
standalone copy by the same file list. Stop on failure.

To inspect or recover either format, including older full copies, run
`python -B tools/manifest_copy.py --restore <snapshot> --output <new tree>`.
Check the result before replacing anything. Preserve intervening local edits.
Keep the repository and pin for the rollback window. When retiring a snapshot,
run `python -B tools/manifest_copy.py --release-pin <snapshot>` in the same
checkout before discarding it. This releases only its local Git reference.

For a full Codex plugin installation, update, or rollback, run
`python -B tools/check_codex_hooks.py --cwd <project> --revision <installed tag or commit>`
from the source checkout against each target client (`--codex <executable>`).
It also verifies the files. Never run `git status` or `git diff` in the installed
tree: either can rewrite its index, and Codex then withdraws trust.
Report missing, disabled or changed hooks before relying on them. Keep
trust decisions with the user. Reinstalling identical files can invalidate
trust again. An accepted inventory alone cannot prove execution.
