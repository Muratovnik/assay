# Contributing

**English** · [Русский](CONTRIBUTING.ru.md) · [简体中文](CONTRIBUTING.zh-CN.md)

Thanks for looking. This is a set of methods one person maintains and published
because they might be useful to your agent too. Issues and pull requests are
welcome; replies are best-effort, not same-day.

## Before you write

**Open an issue first for a new skill.** The bar is a capability with more than
one proven consumer, and it is cheaper to hear that a proposed method is already
covered by an existing one than to find out in review. Consolidating two skills
into one is a normal outcome here.

**Small fixes need no ceremony.** A wrong instruction, a broken link, a
description that fires on the wrong task: send the pull request.

For a material method or discovery change, use the existing
[skill-evaluation method](skills/skill-evaluation/SKILL.md) before drafting a
replacement. Separate missing knowledge, a missed route, an ignored instruction
and an insufficient acceptance check. A trigger/description correction can need
a focused discovery comparison without needing a large campaign. Inert spelling
and packaging changes do not need behavioral runs.

Inspect actual task artifacts when claiming better execution, not only answers
about what an agent should do. The [small execution comparison](skills/skill-evaluation/evals/workflow-execution.md)
provides input-only examples and a bounded protocol. Existing adequate evidence
can be reused. Report an unmeasured candidate as such; authored cases and green
source checks are not a measured improvement or a claim of quota savings.

## Setting up

```text
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m pip install -r requirements-tools.txt
```

Use an isolated environment. Nothing in this repository installs into a global
one, and nothing should start.

## The gates

Run them before sending a change. They take a few minutes.

```text
python -B tools/check.py --all
```

That runs every gate, prints each one's result as soon as it finishes, with the
number of tests a test suite ran, and keeps going rather than stopping at the
first failure. `make check` is the same command, and it creates the scratch
directory the audit-packet suite needs, so there is nothing to set up first.

To run one gate on its own, the list lives in `tools/check.py`. Continuous
integration runs these gates on Linux and Windows, then the publication audit
with its history check, and on Linux it also validates the Claude plugin
manifests with `claude plugin validate .`.

What the gates do **not** check is written down in [AGENTS.md](AGENTS.md); read
that before trusting a green run.

### Checking a candidate from an accepted revision

The workflow uses the pull request's base commit or, for a push to
`candidate`, the fetched `origin/main`. It runs that revision's
`tools/integration.py` against the exact commit GitHub checked out. The
runner compares the gate programs, tests and tooling requirements before
launch. It runs each gate once and checks the reported native links against
the accepted inventory. A mismatch exits 1. An unavailable observation or
changed checkout exits 2. Only a completed run with exit 0 and the right
pair of commit IDs confirms the candidate. A cancelled run or a different
commit needs its own result.

To reproduce the check in Bash, start at the root of a clean disposable
clone with the tooling environment above. Use an isolated machine without
secrets or write access to the accepted repository. The gates execute code
from the candidate. The runner itself provides no sandbox.

```bash
set -eu
base=$(git rev-parse --verify 'refs/remotes/origin/main^{commit}')
candidate=$(git rev-parse --verify HEAD)
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
git show "$base:tools/integration.py" > "$runner"
python -I -B "$runner" "$base" "$candidate"
```

For the first adoption, a base without the runner gives only the ordinary
`check --all` result. Review the initial gate list against the previous
checks before adopting it. For a deliberate change to the checks or their
expectations, compare both versions on the same faulty and valid inputs.
After accepting the change, a maintainer can set the repository variable
`ASSAY_APPROVED_CHECKS` to the full reviewed commit ID and start a fresh run
for that commit. Clear it after adoption. It has no effect on a different
commit. Verify the workflow itself separately if the candidate can change
it. A green run of a replacement workflow cannot establish independent
acceptance or demonstrate that GitHub prevents a merge.

## Pushing to `main`

This section is for the maintainer. People install Assay straight from `main`, so a commit
gets there only after GitHub checked that same commit on Linux and Windows. Push it to the
branch `candidate`, wait about five minutes for the checks, then push it to `main`:

```text
git push --force origin HEAD:candidate
gh run list --workflow check.yml --branch candidate --limit 1
gh run watch RUN_ID --exit-status
git push origin HEAD:main
git push origin --delete candidate
```

`RUN_ID` is the number `gh run list` prints. Check that its commit is yours: the run appears
a few seconds after the push. The checks that must pass are `check (ubuntu-latest)` and
`check (windows-latest)`.

- The result belongs to the commit. After an amend, a rebase or a merge, push the new commit
  to `candidate` again. The push to `main` starts no second run.
- There is one `candidate`, and a new push to it cancels the run before it. If someone
  else's check is still running there, wait for it.
- If a check fails, `main` stays as it was. Fix the commit and push it to `candidate` again.
- A release commit takes the same path before its tag; `relkit release run` does it itself.
- To land a pull request, merge it locally and check the merge commit this way. The merge
  button makes a commit without checks of its own.

## Adding a skill

1. Create `skills/<name>/SKILL.md` with `name` (matching the directory),
   `description` and `license: MIT` in the frontmatter.
2. Write the description as a pair: when to use the method, and when to skip it.
   The second half is what keeps it from firing on unrelated work.
3. Keep `SKILL.md` short. Conditional depth goes in `references/`, loaded only
   when a task needs it.
4. Add `agents/openai.yaml` with the Codex interface strings, in English.
5. Add `evals/` with cases and a separate rubric. Inputs and grading criteria stay
   apart, and neither is read while the skill is doing a user's task.
6. Register the asset in `catalog.toml`, give it one cue in
   `hooks/activation-rules.toml`, add its entry to `CUE_TERMS` in `tools/assay.py`
   (stems that the cue and the description's `Use when` clause, or its first
   sentence when it has none, must both contain), add a row to the skill tables
   of `README.md`, `README.ru.md` and `README.zh-CN.md`, list it in the
   hand-kept inventories of `tools/compatibility_fixture.py` and
   `tools/test_assay.py` and, for paired evaluation data, in `PAIRED_SKILLS` of
   `tools/eval_assets.py`. Then run
   `python -B tools/catalog_docs.py --write` and `python -B tools/assay.py render`
   to refresh the generated inventory, the client manifests and the skills index.
   The gate compares those bytes, so a forgotten render fails the build.

Scripts, if the skill needs them, live inside the skill directory with their own
requirements file. They take explicit paths, never hardcode one from your machine,
and distinguish success, a refuted condition and missing evidence in their exit
codes.

## Commits

Conventional Commits, with the closed type set `build`, `chore`, `ci`, `docs`,
`feat`, `fix`, `perf`, `refactor`, `revert`, `style`, `test`. A scope is optional
and lowercase; `!` marks a breaking change.

Say what changed and why it was worth changing. A commit message that only
restates the diff costs a reader the same time it saved you.

`CHANGELOG.md` follows the Angular preset of Conventional Commits: `feat` and
`fix` commits get its entries, an optional scope becomes the bold prefix, and
a `BREAKING CHANGE` footer becomes its own section. The entry is written by hand
at release from your subject, and the subject stays in the history as you wrote
it, so write it for someone reading the release rather than the diff.

**Do not credit an AI tool as an author, co-author, reviewer or generator** in a
commit, pull request, release note or tracked file. Use your own identity.

## Reporting a problem

A good report for a skill says what you asked, which skill activated or failed
to, and what it produced. Include the client and its version: activation
behaviour differs between them, and a method that misfires in one may be correct
in another.

For anything security-related, use [SECURITY.md](SECURITY.md) instead of a public
issue.
