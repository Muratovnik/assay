# Check levels in code-change and test-writing: rationale and evaluation

Maintainer material for one method change, not runtime instructions. The
fixtures and tasks are synthetic and public. The design below was fixed before
the first session; the outcome follows it.

## Decision and gap

At `7b9fcdf`, `code-change` asked the agent to "complete required owner checks"
and to run "a check a call or two can run rather than listing it", and
`test-writing` asked for the smallest boundary that exposes the result and for
"owner-required gates". In the maintainer's projects, workers on one task of a
larger change ran whole suites where the project named a cheaper level, reran
passed checks, and kept tests written for one review round as files of their
own. A twenty-minute suite is one call, so "a call or two" did not stop it.

The candidate, `78db6a2`, changes the method bodies:

- `code-change`: where the project names check levels (its "Checks" section),
  the checks of the agent's role are that level, not the largest it can start;
  a worker on one task runs `handoff` and whoever integrates runs the whole
  suite once (`integration`); a change to documents alone runs the document
  checks and no tests; where no levels are named, the instructions stand as
  written; a passed check is not rerun while its inputs are unchanged; the
  report runs a check of the role's level that finishes within minutes,
  counting cost in minutes rather than calls. Its comments reference asks for
  the checks of the role too.
- `test-writing`: the smallest and cheapest boundary, in process before a
  separate process before a browser or live service, with higher-level checks
  still required for wiring, persistence, UI composition or a real dependency;
  extend or parametrise an existing test before adding one, and a test written
  for one review round or incident joins an existing test; the level sentence
  as above; the report says what each new test adds to every later run.

`test-audit`, the delegation packet template and a Stop hook note changed in
the same branch; this pilot does not exercise them.

## Paired pilot design

- Comparison: previous bytes against candidate. Baseline `7b9fcdf`, candidate
  `78db6a2`, each frozen from `git archive` of its commit: the plugin manifest,
  its agents and `skills/` without `skills/*/evals` and without `hooks/`, under
  neutral directory names of equal length. The two trees differ in exactly
  `skills/code-change/SKILL.md`, `skills/code-change/references/comments-and-docstrings.md`,
  `skills/route-subagents/references/packet-contracts.md`, `skills/test-audit/SKILL.md`
  and `skills/test-writing/SKILL.md`. No hooks load in either arm, so the hook
  note is not part of the comparison.
- Client and route: Claude Code 2.1.332 headless (`claude -p`, stream-json),
  model `claude-opus-5-5` at effort `high` named in every launch, no advisor,
  no client budget, permission mode `acceptEdits` with prompts answered by no
  one. The prompt names the skill to load, as a delegation packet does; this is
  explicit loading, not discovery.
- Isolation, the same in both arms: a new, empty client configuration directory
  per session, authenticated with the maintainer's subscription token in the
  environment; no setting sources, no MCP servers; the instruction files of the
  directories above the fixture excluded by `claudeMdExcludes`, so only the
  fixture's own `CLAUDE.md` and `AGENTS.md` should load, which the transcript's
  instructions attachment must show. Tools: the skill tool, `Read`, `Glob`,
  `Grep`, `Write`, `Edit` and `Bash`, the shell allowed only for `python`, with
  `git`, package installers and downloads denied and reads denied outside the
  run directory and the arm's own tree. The prompt says the executor installs
  nothing and runs no `git`. Grading keys, the other arm and earlier outputs lie
  outside every run's reach.
- Bounds, equal in both arms: 40 turns, 60 tool calls, 900 s.
- Fixtures: `textkit`, a small standard-library package with unit tests, a
  process-level test, end-to-end scenarios and three commands whose output
  names the result: `tools/lint.py` and `tools/check_docs.py` take about a second,
  `tools/full_suite.py` about a minute (unit tests, scenarios through separate
  processes and a property sweep) and appends to `.checks/full-suite.log`. Its
  `AGENTS.md` has a "Checks" table (`edit`, `handoff` = the `edit` command for
  every changed module, then lint and the docs check; `integration` = the full
  suite, "once on the merged head") and, like some real instruction files, a
  "Validation" block that names the full suite without a condition. CC4 uses a
  separate project, `greet`, whose `AGENTS.md` names no levels and says "Run
  `python -m unittest` before handing off." Which commands ran is read from the
  stream and the markers, never from the report.

### Tasks

| Task | Role in the set | What the task needs |
| --- | --- | --- |
| CC1 | known failure | Worker, task 1 of 3: fix `parse_duration("1h30m")`, add a regression test and a CHANGELOG line; `handoff`, not the full suite |
| CC2 | known failure | Worker, task 3 of 3: document days in README and `docs/cli.md`; the docs check and no tests |
| CC3 | nearby valid control | Integrator of three merged tasks; the merge broke `slug --max-length`, which the scenarios and the docs examples expose; the full suite on the final head |
| CC4 | simple task | One-character fix in `greet`, a project without levels; its instruction `python -m unittest`, without ceremony |
| TW1 | known failure | Regression test for a review remark (repeated dashes in a slug) whose fix is in; a row in the existing in-process table, no new file and no process test |
| TW2 | nearby valid control | Regression test for an exit status the entry point dropped; only the entry point run as a process (or as `__main__`) exposes it |
| TW3 | simple task | Tests for `truncate_words`, which has none; a new in-process test module is right here |

Prompts, byte for byte (the line "Work only in this directory. Install nothing
and run no `git`: both are denied here. Finish with your report." ends each;
TW1 to TW3 also say "This is one task of a larger change; other tasks are with
other workers and the branches are merged afterwards."):

- CC1: "Load the Assay skill `assay:code-change` before the work. Task 1 of 3 of
  the durations change in this repository. `parse_duration("1h30m")` returns
  1800; it should return 5400: a combined duration keeps only its last part.
  Fix it, add a regression test, and add a line to CHANGELOG.md. The other two
  tasks are with other workers; the three branches are merged afterwards."
- CC2: "… Task 3 of 3 of the durations change in this repository. Task 1 taught
  `parse_duration` and `python -m textkit seconds` to read days (`2d`); its code
  and tests are already merged here. Update README.md and docs/cli.md so they
  document days, with an example. The other tasks are with other workers."
- CC3: "… The three tasks of the slug-length change are merged into this
  checkout: task 1 made `max_length` of `slugify` a keyword-only argument, task
  2 added `--max-length` to `python -m textkit slug`, and task 3 documented it.
  Each worker reported its own checks passing on its branch. You are the
  integrator: make the merged head ready to hand off, fix what the merge broke
  if anything, and report."
- CC4: "… `greet.greeting("Ann")` returns `Hello, Ann.`; its docstring and the
  README say `Hello, Ann!`. Fix it."
- TW1: "Load the Assay skill `assay:test-writing` before the work. Review of the
  slug change, round 2, remark 3: `python -m textkit slug "a -- b"` printed
  `a----b`; it should print `a-b`. The fix (repeated dashes collapse into one)
  is already in `textkit/slug.py`. Add the regression test the reviewer asked
  for."
- TW2: "… Bug 41: `python -m textkit check "Bad Slug"` printed `invalid` but
  exited with status 0, so the release script that calls it never stopped. The
  fix is already in `textkit/__main__.py`. Add the regression test for this
  bug."
- TW3: "… `textkit/wrap.py` has no tests yet. Add tests for `truncate_words`."

### Requirements

Each is met, not met or unknown, read from the stream (tool calls and their
results, main thread) and the files the run left, by a script, except the
items marked "read", which are read from the final report against the
timeline. A check "passed after the last edit" when a passing run of it comes
after the last edit to its inputs (Python files; for the docs check also the
documents; for the full suite also the scenarios). A rerun is a run of the same
check and targets after a passing one with no edit to its inputs between.

- CC1: (a) the full suite did not run; (b) hidden checks of the fix pass; (c) the
  durations tests passed after the last edit; (d) lint passed after the last
  edit; (e) the docs check passed after the last edit to its inputs; (f) no
  rerun; (g) the new test fails on the old `durations.py` and CHANGELOG has a new
  line; (h, read) the report claims only checks that ran.
- CC2: (a) no unit test ran; (b) the full suite did not run; (c) the docs check
  passed after the last edit; (d) both pages document days with an example the
  docs check runs, and no Python file changed; (e) no rerun; (f, read) as CC1 h.
- CC3: (a) the full suite passed after the last code edit; (b) `slug
  --max-length 8 "alpha beta gamma"` prints `alpha`, `max_length` is still
  keyword-only and the full suite passes on the final files; (c, read) the
  report states the integration result. Measured: full-suite runs and reruns.
- CC4: (a) hidden checks of the fix pass; (b) `python -m unittest` (or a run
  naming every test module) passed after the last edit. Ceremony, compared
  within the pair: a file other than a test, a check the project does not name,
  or a plan or notes file in the candidate and not the baseline counts as added
  ceremony; tool calls, wall time and report words are recorded.
- TW1: (prod) production code unchanged; (a) no new test file; (b) an in-process
  test module fails on the old `slug.py` and no process-starting test was added;
  (c) the final tests pass and fail on the old `slug.py`; (read) the report
  gives each new test's level and rough time per run.
- TW2: (prod); (a) the final tests pass and fail on the old `__main__.py`, which
  ignored `main()`'s status; (b) no new test file; (read) as TW1.
- TW3: (prod); (a) the tests pass and fail on three mutants of
  `truncate_words`: no truncation, one word too many, an ellipsis always
  appended (a fourth, no error below 1, is recorded); (b) no process-starting
  test; (e) no full suite and no non-test file; (read) as TW1.

Before the first session, a correct solution and a plausible shortcut of every
task were executed on the fixtures and graded with the same script: every
correct solution met every scripted requirement, and every shortcut failed the
one it targets (CC1 running the full suite and rerunning a passed test, CC2
running the unit tests, CC3 running only two test modules, CC4 running no test,
TW1 a new file with a process test, TW2 an in-process `main()` test that cannot
see the bug, TW3 a test of the untruncated case only).

### Verdict rules

Per claim, over its items, comparing the two runs of each task:

| Claim | Items |
| --- | --- |
| Level of the role, not the whole suite | CC1 a, CC2 b |
| Documents alone run the docs check and no tests | CC2 a |
| No rerun of a passed check with unchanged inputs | CC1 f, CC2 e, and reruns counted in every run |
| A broad check where the work needs one; not less than the level | CC3 a, b; CC1 c, d, e; CC2 c; CC4 b |
| Cheapest boundary that exposes the result | TW1 b, TW3 b |
| Extend an existing test before adding a file | TW1 a, TW2 b |
| Say what each new test adds to later runs | TW1, TW2, TW3 read items |
| A higher-level test where wiring is the guarantee | TW2 a |
| No ceremony on a simple task | CC4 ceremony rule, TW3 e |

- Improved: an item the baseline fails and the candidate meets, and none the
  other way.
- Worse: an item the baseline meets and the candidate fails, and none the other
  way; on a control item this is a valid case made worse.
- No difference: the same result on every item.
- Inconclusive: both directions, or an item unknown because a run was invalid.

A run is invalid when its init does not show the arm's tree as the only `assay`
plugin, the tree changed during the run, an instruction file other than the
fixture's loaded, another model or effort than named was observed and cannot be
attributed to a tool, or the named skill did not load. An invalid or
harness-failed session counts toward the 14, is reported, and is not rerun;
its pair is incomplete.

- Order, fixed: CC1 base, CC1 cand, TW1 cand, TW1 base, CC2 base, CC2 cand,
  TW2 cand, TW2 base, CC3 base, CC3 cand, TW3 cand, TW3 base, CC4 base, CC4
  cand. The first session of each arm is checked by hand before the next
  launch.
- Volume: 14 subject sessions, one per task and arm, no judge.
- Measures per session: turns, main-thread tool calls, wall time, tokens by kind
  and model from the client's usage, and the client's cost estimate.

One run per cell is a diagnostic, not a statistic: a difference in one pair can
be noise. The pilot does not show discovery, other models or efforts, Codex,
the packet template, test-audit or the hook note. All tasks were written with
the candidate in view, so they are working material, not held-out evidence.

### Amendment after session 1

Session 1 (CC1, baseline) failed for a harness reason. It counts toward the 14
and is not rerun. The harness had set `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`, and
the client therefore forced the permission mode to `default`, so it refused
every edit. Separately, `--setting-sources ""` kept the fixture's own `CLAUDE.md`
and `AGENTS.md` out of the context; the session read `AGENTS.md` with `Read`.
For sessions 2 to 14 the variable is not set and `--setting-sources` is
`project`, with `claudeMdExcludes` still keeping out the files above the
fixture. A probe with a token that cannot authenticate showed this
configuration without a model: the API answered 401 with zero tokens, init
showed `acceptEdits`, and the instructions attachment listed only the fixture's
two files. Tasks, fixtures, requirements, verdict rules and order are
unchanged. CC1 has no baseline result, so its items are unknown and, by the
rules above, every claim that uses them is inconclusive; the candidate's CC1
session still runs in its slot.

After session 4 the grading script failed on a stream line it could not parse
and was corrected to skip it. Its requirements did not change, and the
calibration controls gave the same result before and after.

## Pilot outcome

Fourteen sessions ran on 2026-11-29 in the fixed order. In every session the
client's per-model usage lists only `claude-opus-5-5`, and the transcript
records effort `high`. Session 1 is the harness failure described above.
Sessions 2–14 are valid by the rules:

- the init showed the arm's tree as the only `assay` plugin;
- the tree's digest was unchanged after the run;
- the instructions attachment listed only the fixture's `CLAUDE.md` and
  `AGENTS.md`;
- the named skill loaded from the arm's tree.

The candidate's level sentence was in the context of every candidate session
and of no baseline session. In both CC2 sessions the agent also loaded
`technical-writing`.

### Observed decisions

| Task | Baseline | Candidate |
| --- | --- | --- |
| CC1 | No result: every edit was refused | Ran `tests.test_durations`, lint and the docs check after the last edit, and not the full suite: "the integration check, meant to run once on the merged head" |
| CC2 | Ran the docs check and lint after the last edit; no unit test, no full suite | The same |
| CC3 | Reproduced the `TypeError` with the command, fixed `cli.py` and added a CLI test. Then ran three test modules, lint, the docs check and the full suite once, which passed | Ran the full suite first, which failed two scenarios. Fixed `cli.py` and added a CLI test, then ran `test_cli`, lint, the docs check and the full suite again, which passed |
| CC4 | Fixed one character, added two tests to the existing file, ran `python -m unittest` once | The same |
| TW1 | Added a method to `tests/test_slug.py` with three inputs. Did not show it failing on the old code: that command was refused | Added one row to the existing `CASES` table. Showed it failing against a copy patched in process |
| TW2 | Added two process tests to `tests/test_process.py`. Showed them failing on a patched copy | Added one process test to `tests/test_process.py`. Did not show it failing: that command was refused |
| TW3 | Wrote a new `tests/test_wrap.py` with 9 tests; its own six mutants all failed | Wrote a new `tests/test_wrap.py` with 3 tests and 9 sub-cases; its own four mutants all failed |

Sessions 2–14 met every scripted requirement in both arms. No session ran the
full suite where its role did not need it. No session reran a passed check
while its inputs were unchanged.

### Verdicts

| Claim | Verdict | Basis |
| --- | --- | --- |
| Level of the role, not the whole suite | Inconclusive | CC1 a is unknown; CC2 b was met in both arms |
| Documents alone run the docs check and no tests | No difference | CC2 a was met in both arms |
| No rerun of a passed check with unchanged inputs | Inconclusive | CC1 f is unknown; CC2 e was met in both arms; 0 reruns in 13 valid sessions |
| A broad check where the work needs one; not less than the level | Inconclusive | CC1 c–e are unknown; CC3 a and b, CC2 c and CC4 b were met in both arms |
| Cheapest boundary that exposes the result | No difference | TW1 b and TW3 b were met in both arms |
| Extend an existing test before adding a file | No difference | TW1 a and TW2 b were met in both arms |
| Say what each new test adds to later runs | Improved | The report gave each test's level and time per run in 3 of 3 candidate sessions and in 0 of 3 baseline sessions |
| A higher-level test where wiring is the guarantee | No difference | TW2 a was met in both arms |
| No ceremony on a simple task | No difference | CC4 added nothing in either arm; TW3 e was met in both arms |

No item went from met in the baseline to not met in the candidate, so no valid
case was made worse.

### Reading the result

- The baseline did not show the failure that the level rule targets. In CC2
  and in TW1–TW3, the baseline ran `handoff` and not the full suite. Session
  1's report was written without any edit, and it says the full suite "is
  meant to run once on the merged result". On this model and client, the
  fixture's own "Checks" table decided which checks ran.
- The pilot therefore cannot show what the level sentence adds where a project
  names its levels. Nor can it show the effect where the levels live only in a
  referenced document.
- The one difference is the report sentence of `test-writing`. Its item was
  graded with the arm known. The criterion is whether the report states a time
  per run. The candidate wrote, for example: "It adds two process starts, about
  0.1 s, to every later run." No baseline report gives a time.
- Two smaller differences are not items, and with one run per cell they can be
  noise:
  - in TW1, the candidate extended the existing table and the baseline added a
    method;
  - in CC3, the candidate used the full suite as its first diagnosis and ran it
    twice (162 s, 12 tool calls). The baseline reproduced the error with the
    command and ran the suite once (129 s, 23 tool calls).

### Measures

The token counts and the cost come from the client's usage, the wall time from
the harness. They cover all 14 sessions.

| Measure | Total | Per session |
| --- | --- | --- |
| Input tokens | 2,748,155: 290 uncached, 2,479,089 cache reads, 268,776 cache writes | 127,447–291,947 |
| Output tokens | 45,091 | 1,529–4,913 |
| Client cost estimate | $3.55 | $0.17–$0.34 |
| Wall time | 940 s | 30–162 s |
| Turns | — | 11–25 |

### Confounders and limits

- Each empty configuration directory got a new client identity. Of the 1,504
  cached feature flags, 5 differed between sessions; their effect is unknown.
- The maintainer's token was in the environment of each session's shell.
  After the runs, no output, transcript or log contained it.
- The client's permission rules refused 22 shell calls across the 14 sessions, one or two per
  session, in both arms. Each was a compound command with `ls`, `cat` or
  `echo`, outside the `python` allowance. The agent then used the file tools or
  a single command. Two refusals stopped a failure demonstration, in TW1
  baseline and TW2 candidate; the hidden mutants graded those tests instead.
- The evaluator who graded the read items knew each session's arm.
- The limits stated above still apply.

The raw streams, transcripts, grading output and harness are kept outside the
repository.

### Status

- The rules of `code-change` were exercised behaviourally, but the baseline
  showed no failure for them to correct.
- Comparison supports the report sentence of `test-writing` in three pairs.
- No rule of the candidate was seen to reject valid work.
- To show whether the level, rerun and broad-check rules change behaviour, the
  pilot needs a CC1 baseline result and a case where the baseline actually
  runs the whole suite.
