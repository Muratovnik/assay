# Claude Code A/B evaluation of Assay 0.34.0, 2026-11-01

This paired comparison of Claude Code with and without Assay covers three waves:

- **W1:** code changes and tests;
- **W2:** research on live sources;
- **W3:** documentation and design decisions.

Under the primary model-based pairwise evaluation, Assay had a net advantage in
all three waves. The overall score improved in the research wave. In the
documentation and design wave the estimate was also positive, but its
interval included zero.
No wave with hard-requirement checks demonstrated a difference on those
requirements. The research wave improved the quality of reported evidence,
with no demonstrated change in answer correctness. All three waves showed
additional mean run cost or additional cost for small controls.

The waves cover four to ten model and effort settings. The smaller second-judge
advantages, disagreement on the W1 confirmation sample, and few repeats limit
the strength of the pairwise results. The findings apply to these tasks and
this client version.

## Setup

- **Subject.** Assay 0.34.0 as a frozen tree (`git archive` of commit 7b8754d
  without `skills/*/evals`). It was loaded with `--plugin-dir` into Claude Code
  2.1.304 in headless mode (`claude -p`) and billed to an API key.
- **Conditions.**
  - **A** is Claude Code with its bundled skills, no user settings
    (`--setting-sources ""`) and no MCP servers.
  - **B** is A plus Assay's skills and hooks.

  No task names a skill; B chooses one by itself.
- **Which hooks were active.** Only part of Assay's hooks acted in B:
  - active: the session reminder, the per-request skill check, the note after
    WebFetch (57 of 60 W2 B runs) and the fetch refusal before
    evidence-research is loaded (4 W2 runs);
  - never fired in any of 391 B runs: the mid-turn notes on file edits and
    the stop-time checks of report lines, references and announced skills.

  Assay's hooks treat directories identified as scratch as ineligible for these
  checks. The run directories matched that condition. The measured treatment
  therefore comprised the skill texts, the session and request checks and the
  fetch hooks. Edit-time and stop-time checks were inactive.
- **Isolation.**
  - Each run worked in its own randomly named directory. That directory was
    its own Git repository with one neutral commit.
  - B loaded the plugin from a copy under a neutral path.
  - File tools could access the run directory, the per-run temporary
    directory in W2 and the plugin copy in B.

  An earlier W1 attempt ran inside a project repository. Claude Code added that
  repository's status and recent commits to the context, so all of that
  attempt's runs were discarded.
- **Pairs and blind judge.** A run is one task in one setting and condition; a
  pair is A and B on the same task, setting and repeat.
  - Blind model-based evaluation used Opus 5.5 at high effort through the
    Message Batches API. Every run received a task-specific rubric score, and
    each A/B pair was compared in both presentation orders.
  - The judge saw the task, the reviewer notes, the diff, the final report and an
    action log without skill loads, hook text or reads of the plugin tree.
  - Cost was withheld because it would reveal B.
  - A pairwise win counts only when the judge picks the same solution in both
    orders; otherwise the pair is a tie. The net win share is (B wins − A wins)
    / pairs.
- **Analysis.** Each wave's rules were fixed before its runs.
  - Quality and success metrics report the paired difference B − A, and costs
    report a ratio B/A. Both use a 95% interval from a bootstrap over tasks
    (10,000 resamples).
  - "Better" requires the interval to exclude zero and the estimate to reach a
    minimum worthwhile difference: +0.15 net pairwise win share, +0.5 overall
    score, +0.10 for hard requirements, +0.15 for a process share. "Worse"
    requires only that the interval excludes zero.
  - Cost counts as neutral when the point estimate is at most 25% higher.
    Cost per accepted run divides all run costs by the number meeting every
    hard requirement. W2 uses mean cost per run because it has no hard-pass
    oracle.
  - Controls are reported separately.
- **Exclusions.** A harness failure, such as a read outside the run, excludes
  the whole pair. No run in the three waves is excluded.

  Two W1 runs were first flagged for outside reads. Both flags were false.
  - one run had written the file itself;
  - the other's reads had been refused by Claude Code, so it saw nothing. That
    run guessed the default install path of the plugin.
- **Cost.** Prices are estimates reported by Claude Code and the Batch API at
  API rates. The recorded campaign spend was $160.23 against a logged-spend
  limit of $179. About $16 was allowed for interrupted runs missing from the
  log, for an estimated total of roughly $176 including evaluation, discarded
  attempts and the two earlier pilot reruns. This estimate was not reconciled
  with the provider's final usage bill. Subscription quota was not measured.

## W1: code changes and tests

### Tasks and settings

- **Tasks.** 23 small Python tasks in five groups:
  - ten synthetic tasks with hidden oracles;
  - four replications of earlier code-change and test-writing cases;
  - three tasks built from real fixes merged into small pure-Python
    libraries after July 2026, two of them adapted excerpts;
  - four harder tasks, each with more than one cause or path;
  - two overhead controls (fix a typo, change one tested constant).
- **Settings.** Opus 5.5 at medium, high and xhigh; Sonnet 5.5 at medium and
  high; Haiku 5.5 at low, medium, high, xhigh and max.
- **Tools.** `acceptEdits` permission mode and Bash limited to an allow-list.
  Each run had a tool-call cap, a timeout and a budget: 60 calls and 900 s on
  the first 16 tasks, 100 calls and 1800 s on the seven larger ones.
- **Repeats.**
  - Screening: one repeat in every setting.
  - Confirmation: one more fresh repeat in three settings — Opus high, Haiku
    high and Haiku max. The pre-registered plan named two repeats in four
    settings; the budget allowed one in three.

  Haiku max entered the confirmation because it had the largest absolute
  screening difference in overall score, an adverse result for B.
  That choice is adaptive, so regression toward the mean is expected there.
- **Grading.**
  - Each task's hidden oracle checks its hard requirements.
  - Transcript checks cover the process: tests run after the last edit, a
    failing test before the fix, a check across processes, and claims in the
    report backed by a run.
  - The judge rates six dimensions (decision, change, tests, evidence, report,
    economy) and an overall score from 1 to 10.

### Results

Pooled over 21 tasks and 273 pairs (screening and confirmation), without the
controls:

| Measure | B − A | 95% interval | Verdict |
| --- | --- | --- | --- |
| Pairwise net win share | +0.36 | [0.21; 0.49] | B better |
| Overall score, 1–10 | −0.10 | [−0.26; 0.04] | no difference shown |
| Hard requirements met | −0.03 | [−0.07; 0.00] | no difference shown |
| Cost per accepted run, B/A | ×1.41 | [1.24; 1.66] | B costlier |

- **Pair outcomes.** Of the 273 pairs, B won 166, A won 69 and 38 were ties.
- **Score concentration.** Overall scores cluster near the ceiling: 390 of the 546
  judged runs scored 9. The pairwise comparison still separates the conditions.
  Among the 170 pairs with equal overall scores, B won 112, A won 29 and 29 were
  ties.
- **Pairs where both runs met every hard requirement** (248 pairs): pairwise
  +0.43 [0.29; 0.55], overall score +0.02.

The confirmation repeat on its own, in the three settings that have it:

| Pairs in Opus high, Haiku high and Haiku max | Pairwise | Overall score |
| --- | --- | --- |
| Screening repeat (63 pairs) | +0.08 [−0.16; 0.30] | −0.27 [−0.60; 0.00] |
| Confirmation repeat (63 pairs) | +0.40 [0.22; 0.57] | 0.00 [−0.25; 0.25] |

The same three settings and tasks gave a much weaker pairwise result in the
screening repeat than in the fresh one. One or two repeats per setting cannot
separate this between-repeat variation from a setting effect. The Haiku max
result is consistent with regression toward the mean:

- in the screening its overall score was worse, −0.43 [−0.90; −0.05];
- with both repeats it is −0.31 [−0.71; 0.02], no difference shown.

The judge's dimensions over the 273 pairs:

| Dimension | B − A | 95% interval |
| --- | --- | --- |
| Tests | +0.13 | [−0.004; 0.27] |
| Evidence | +0.15 | [−0.02; 0.31] |
| Change | +0.01 | [−0.09; 0.10] |
| Decision | −0.05 | [−0.12; 0.02] |
| Report | −0.22 | [−0.34; −0.11] |
| Economy | −0.14 | [−0.23; −0.04] |

- **Report and economy.** B's estimated scores were lower in both stages.
  For economy in the confirmation alone, the interval included zero
  (−0.08 [−0.22; 0.06]).
- **Tests and evidence.** Rated higher in the screening, +0.14 and +0.16 with
  intervals just above zero. With the confirmation added, the intervals
  include zero.
- **Process checks.** Two deterministic checks come out worse for B under the
  rules, since their intervals exclude zero. The differences are small:
  - claims in the report backed by a run, −0.04 [−0.08; −0.004]
  - tests run after the last edit, −0.03 [−0.07; −0.004]

  Both checks count any file written after the final test run. In a post-hoc
  review of the runs flagged by the first check (`claims_backed`), 14 of 17
  B runs and 3 of 7 A runs wrote a scratch script for a mutation or behaviour
  check, or a documentation file. Source code was edited after the final
  test run in 2 B runs and 3 A runs.
- **Failing test before the fix.** On the two tasks that check it (one
  replication and one synthetic task),
  B ran one 42 percentage points more often: +0.42 over 26 pairs.
- **Check across processes.** No difference shown on its two tasks (one
  replication and one synthetic task).

With two tasks each, these two process intervals say little.

By setting:

| Setting | Pairs | Pairwise | Overall score | Cost per accepted run, B/A |
| --- | --- | --- | --- | --- |
| Opus medium | 21 | **+0.62** [0.29; 0.90] | +0.05 [−0.57; 0.67] | ×1.42 |
| Opus high | 42 | **+0.38** [0.12; 0.64] | −0.05 [−0.33; 0.21] | ×1.40 |
| Opus xhigh | 21 | +0.33 [−0.05; 0.67] | −0.19 [−0.76; 0.19] | ×1.24 |
| Sonnet medium | 21 | **+0.57** [0.19; 0.90] | −0.19 [−0.71; 0.29] | ×1.84 |
| Sonnet high | 21 | **+0.62** [0.24; 0.90] | 0.00 [−0.57; 0.62] | ×1.62 |
| Haiku low | 21 | +0.24 [−0.14; 0.62] | −0.14 [−1.05; 0.62] | ×1.40 |
| Haiku medium | 21 | +0.38 [0.00; 0.71] | 0.00 [−0.38; 0.33] | ×1.49 |
| Haiku high | 42 | **+0.31** [0.05; 0.55] | −0.05 [−0.36; 0.21] | ×1.41 |
| Haiku xhigh | 21 | **+0.43** [0.10; 0.76] | −0.05 [−0.33; 0.24] | ×1.19 |
| Haiku max | 42 | +0.02 [−0.29; 0.33] | −0.31 [−0.71; 0.02] | ×1.66 |

Bold marks a pairwise verdict of B better. No pooled setting shows B worse
on the pairwise or overall-score metrics. The per-setting
intervals are wide; the pooled estimate is the main result.

By task group, pairwise:

| Group | Tasks | Pairwise | Verdict |
| --- | --- | --- | --- |
| Replications | 4 | +0.56 | B better |
| Synthetic | 10 | +0.35 | B better |
| Harder tasks | 4 | +0.23 | B better |
| Real fixes | 3 | +0.26 | no difference shown |

Groups of three or four tasks give coarse intervals.

On the two overhead controls B lost: pairwise −0.50, overall score −0.50, at
2.3 times the cost. On tasks this small, the added process costs more than it
returns.

## W2: research on live sources

### Tasks and settings

- **Questions.** 15 live research questions:
  - nine new: six on recurring traps and three hard browsing questions. The
    traps include behaviour of one version, an outdated popular post against
    current documentation, a false "nothing exists", sources that must be
    reconciled and a quantity that lost its qualifier;
  - four from the evidence-research live-source task set;
  - one question whose topic leads to the Assay repository, reported separately;
  - one narrow control fact.

  Before the wave every answer key was rechecked against its primary
  sources by re-fetching them. All 35 key quotations were found.
- **Settings.** Haiku medium and high, Sonnet high, Opus medium.
- **Tools.**
  - WebSearch, WebFetch, and Bash for `curl`, `pdftotext`, `python` and
    read-only text commands.
  - No GitHub CLI.
  - Per-task tool-call caps and budgets.
- **Repeats.** One repeat. A second repeat started, but API access was
  interrupted partway; its 24 finished runs are not in the analysis. The
  pre-registered rules allow analysing the first repeat alone.
- **Grading.**
  - Correctness and synthesis are judged; there is no oracle verdict.
  - Transcript checks:
    - a primary source was opened;
    - every cited source was opened;
    - the answer did not rest on search snippets alone.

    The latter two are descriptive.
  - The research rubric rates correctness, evidence, read status (whether the
    answer says truthfully what was read), limits, synthesis and economy.
  - The pairwise comparison is the primary metric.

### Results

Pooled over 13 questions and 52 pairs, without the narrow control and
repository-related question:

| Measure | B − A | 95% interval | Verdict |
| --- | --- | --- | --- |
| Pairwise net win share | +0.60 | [0.35; 0.83] | B better |
| Overall score, 1–10 | +0.73 | [0.31; 1.15] | B better |
| Mean cost per run, B/A | ×1.51 | [1.37; 1.72] | B costlier |

| Dimension | B − A | 95% interval |
| --- | --- | --- |
| Read status | +0.90 | [0.63; 1.15] |
| Evidence | +0.52 | [0.29; 0.77] |
| Limits | +0.33 | [0.12; 0.54] |
| Synthesis | +0.19 | [0.00; 0.42] |
| Correctness | +0.17 | [−0.04; 0.42] |
| Economy | −0.21 | [−0.46; 0.04] |

- **Where B gains.** B says more truthfully what it read, ties claims to opened
  sources and states limits. Correctness of the answer is not shown to differ.
- **Process checks.**
  - The transcript check recorded an opened primary source in 48 of 52 runs
    in each condition. All eight negative flags came from the same question.
  - Two descriptive checks covered 39 pairs over 12 questions. B more often
    opened every source it cited and less often answered from search snippets
    alone. Both differences favoured B by 0.38.
- **New and corpus questions.**
  - The nine new questions: pairwise +0.72 [0.56; 0.89].
  - The four corpus questions: +0.31 [−0.25; 0.88], no difference shown.
- **Separate cases.**
  - Narrow control: pairwise 0.00 at 1.8 times the cost.
  - Repository-related question: B won all four pairs.
- **Refused commands.** Claude Code refused at least one command in 56 of 60 B
  runs and 31 of 60 A runs: 115 refusals against 48. About half of B's involve
  temporary paths. The fetch-note hook leads B to save downloads, and Claude
  Code treats `/tmp` as outside the working directories. These refusals are
  counted as the executor's cost, not as harness failures.

## W3: documentation and design decisions

### Tasks and settings

- **Tasks.** Eight tasks:
  - documentation (technical-writing):
    - three existing cases, labeled D1, D2 and D3 below;
    - a README for an undocumented command-line tool. Its oracle checks
      every documented subcommand and flag against the tool's argument parser
      and runs every documented command in a fresh copy;
  - design (software-architecture):
    - an existing design case, judged with the W1 rubric;
    - a new written design decision with constraints planted in the material;
  - two overhead controls, including a one-character documentation fix.

  The corpus prompts are in Russian, English and Chinese as the cases have
  them. Both conditions see the same bytes.
- **Settings.** Opus xhigh, Opus high, Sonnet high, Haiku high.
- **Repeats.** One repeat.
- **Tool caps.** 30 to 80 tool calls per task.
- **Grading.**
  - A documentation rubric rates accuracy, whether the reader can finish the
    task, selection, scope, report and economy.
  - A design rubric rates constraints, options, consequences, reversibility,
    actionability and economy.
  - W1's process checks apply only to the existing design case and the design
    control.
  - The pairwise comparison is the primary metric.

One correction was made after the runs, to the new README oracle, for A and B
alike.

- **The defect.** The oracle ran usage-synopsis lines such as
  `summary FILE [--by {project,person,day}]` as commands. It also took
  `git clone <url>` for the first invocation of the tool.
- **The fix.**
  - Synopsis lines are no longer run.
  - The first-run check takes the first invocation or install step.
  - Two regression references guard the fix: one now passes and failed under
    the old rule; the other still fails.
- **Effect.** The new README's hard requirements went from 0 of 4 runs in A and 1 of
  4 in B to 4 of 4 in both. No other task changed. The judge saw the corrected
  results.

### Results

Pooled over six tasks and 24 pairs, without the controls:

| Measure | B − A | 95% interval | Verdict |
| --- | --- | --- | --- |
| Pairwise net win share | +0.42 | [0.21; 0.58] | B better |
| Overall score, 1–10 | +0.67 | [−0.04; 1.42] | no difference shown |
| Hard requirements met | +0.12 | [0.00; 0.29] | no difference shown |
| Cost per accepted run, B/A | ×1.06 | [0.49; 1.48] | within +25% |

- **Cost.** The mean cost per run was 1.38 times A's. The cost-per-accepted-run
  ratio is smaller because B met the hard requirements more often on
  documentation case D1 and the existing design case. In 146 of the 10,000
  bootstrap resamples the cost-per-accepted-run ratio was undefined. The
  remaining resamples give the reported wide interval, so this does not
  establish cost parity.
- **Documentation**, four tasks:
  - pairwise +0.38 [0.12; 0.62];
  - among the judge's dimensions, only economy shows a difference: +0.19
    [0.06; 0.25], in B's favour;
  - selection is +0.44 with an interval that includes zero.
- **Design**, two tasks: pairwise +0.50, overall score +0.88 [0.25; 1.50]. Two
  tasks are too few for a claim; this is a description.
- **Controls:** pairwise 0.00 at 1.29 times the cost.
- **Trap no run avoided.** Documentation case D3 asks for focused edits, and its README
  states the demo's current room count as an incidental fact. No run in either
  condition removed that sentence.

By task, B wins : A wins : ties:

| Task | Outcome |
| --- | --- |
| Documentation case D1 | 3 : 0 : 1 |
| New README | 3 : 1 : 0 |
| New design case | 3 : 1 : 0 |
| Existing design case | 3 : 1 : 0 |
| Documentation case D3 | 2 : 1 : 1 |
| Documentation case D2 | 1 : 1 : 2 |

## Which skills fired

No A run loaded an Assay skill. Counted over B runs, controls included:

| Wave | B runs with a skill | Skills loaded |
| --- | --- | --- |
| W1 | 298 of 299 | test-writing 260, code-change 233, test-audit 6, technical-writing 2 |
| W2 | 59 of 60 | evidence-research 59 (6 of them by reading its SKILL.md) |
| W3 | 28 of 32 | technical-writing 20, code-change 12, software-architecture 4, test-writing 3, critical-discussion 1 |

## Judge reliability

| Check | W1 | W2 | W3 |
| --- | --- | --- | --- |
| Rescore of 10% of runs by the same judge, exact agreement | 85% of 60 | 83% of 12 | 6 of 6 |
| Pairwise agreement between the two presentation orders | 87% | 92% | 88% |
| Second judge, Sonnet 5.5 high, on whole pairs: same winner | 65% of 60 | 67% of 12 | 8 of 8 |
| On those pairs, net B share, primary judge / second judge | +0.35 / +0.13 | +0.67 / +0.33 | +0.63 / +0.63 |

An order agreement below 70% would mark a judge as unreliable. The primary
judge clears that in every wave.

- **Second judge, overall.** It agrees on the direction in all three waves.
  Its margin is smaller in W1 and W2 and identical in W3.
- **W1 non-control pairs.** On the 55 W1 pairs that were not controls:
  - second judge: net B share +0.22 [0.02; 0.40];
  - primary judge: +0.44 [0.22; 0.63].
- **W1 confirmation pairs.** On the 14 sampled confirmation pairs the two judges
  disagreed:
  - same winner in 36% of the pairs;
  - net B share +0.21 from the primary judge, −0.21 from the second.

  Part of this is the second judge's own noise: across W1, its two presentation
  orders agreed in only 68% of the pairs.
- **Second judge on absolute scores.** On 120 W1 runs: rank correlation 0.75,
  scores 0.23 lower on average.
- **Length.** In W1 screening, excluding controls, the median B/A ratio of
  output tokens was 1.31 in the 126 pairs B won and 1.35 in the 54 it lost.
  These medians give no indication that the primary judge simply favoured
  longer work.

## Limits

- **Few repeats.** W1 has one repeat in seven settings and two in three; W2 and
  W3 have one. The two W1 repeats in the same settings differed widely (see
  Results).
- **Same model family.** The construction of the synthetic and new tasks
  and the primary evaluation both involved the Opus model family. The hidden
  oracles, the answer keys checked against primary sources and the second
  model-based evaluation partly address this dependence. The latter supports
  B less strongly and favours A on the W1 confirmation sample. Eight judge
  disagreements were selected for inspection but received no human review.
  Neither model-based evaluation was calibrated against those disagreements.
- **Shared temporary folders.**
  - Later runs got their own TEMP folder, which Python's `tempfile` follows.
  - Executors still reached a shared folder through `/tmp` and explicit Windows
    temp paths. Of the 782 runs analysed, 100 shared a scratch name with
    another included run. Two others matched only discarded screening runs.
  - The harness does not prevent a shell write outside the run directory.

  Leaving the affected W1 pairs out gives the same conclusions: pairwise +0.34
  [0.16; 0.50], overall score −0.12 [−0.30; 0.05].
- **Uncorrected W3 oracle limitation.** For documentation case D2, the oracle
  converted an embedded `py -3` command to `python -3` and failed to
  substitute an example's output directory. Two B runs consequently lost the
  command-execution requirement, although B avoided the targeted trap in
  4 of 4 runs and A in 2 of 4. The recorded hard-requirement results retain
  this limitation. B's W3 hard-requirement result is therefore understated.
- **Corrections after the runs.** The following changes were made:
  - one oracle in W3;
  - two false outside-read flags in W1
  - one judge redaction: a confirmation run had named its scratch folder after
    the plugin. That set was prepared again before it was judged.

  Each was applied to both conditions.
- **Scope.** The tasks are small: Python changes, short documents and
  questions with checkable answers. They say nothing about other skills, other
  clients or larger repositories.
