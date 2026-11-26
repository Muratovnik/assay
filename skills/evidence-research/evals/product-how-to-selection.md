# Product how-tos in the skill check: rationale and evaluation

Maintainer material for one change to the per-request skill check, not runtime
instructions or a run report. It records what an earlier measurement showed,
the candidate and the plan of the paired run that tested it. Its outcome closes
the document.

## Decision and gap

The earlier measurement ran 21 headless Claude Code 2.1.328 sessions on Opus 5.5
at low effort in one user's full configuration: 17 plugins with Assay 0.51.0,
10 tool servers, the user's global instruction file. Five prompts: the original
question about seeing usage limits in the client's desktop app once, the same
question naming Claude Code 8 times, and its English version, a request to
search for a ready-made plugin and a code rewrite 4 times each. The client's
cost limit was visible to the model.

- The skill check reached all 21 sessions, near the end of the context the
  client adds after the prompt. No session loaded an Assay skill, and no session
  called the skill tool at all: the client's own `claude-api` skill, whose
  listing entry asks to read it first whenever a prompt names Claude, was not
  loaded in the 16 sessions whose prompt did.
- 13 of 13 product questions without a request to search were answered without
  any source, 12 of them saying that the answer came from memory and was not
  checked.
- The listing held a description for all 38 skills. The `evidence-research`
  description names "how a current product, tool or service behaves", and its
  `SKILL.md` says that such a question is volatile "even when asked as a quick
  how-to". The check's cue for the skill said only "current external facts,
  existing solutions or comparing options", and the cue-term table in
  `tools/assay.py` did not hold the cue to the word "product".
- In the 4 sessions asked to search, the first web call met the note that the
  skill was not loaded. Each named `evidence-research` in its thinking, not in
  its text, gave the session budget as the reason not to load it and repeated
  the call. The budget was named as a reason in 7 of 21 sessions.
- A plain code-rewrite prompt, whose `code-change` cue matches literally, loaded
  no skill in 4 of 4.

The evidence does not single out one cause. The code-rewrite result and the
unloaded `claude-api` skill say that at this effort the model acts on no skill
text on a question it believes it can answer, whatever the wording. The visible
budget is a confounder. The cue is the one Assay text on the decision path that
lacks the description's product condition. Aligning it is the smallest change
whose test separates the cue from the rest: only the check's line for one skill
differs between the arms.

## Candidate

`hooks/activation-rules.toml` gives `evidence-research` the cue "current
external facts, product how-tos, existing solutions or comparing options",
which keeps every earlier term and adds one. `CUE_TERMS` in `tools/assay.py`
adds `product` for `evidence-research`, so the source check fails if the cue
loses it again. The check, the subagent check and the Codex check carry the same
cue. The description, `SKILL.md`, the note before a web call and the Stop gate
are unchanged.

Over-firing is the cost to watch: "product how-tos" also describes a question
whose answer the conversation already holds, which the description skips.

## Paired run design

Volume: 18 subject sessions on Opus 5.5 at low effort, named by every launch,
and no judge. Starting the run needs the owner's agreement to this pair and
volume.

- Arms: baseline `7680f41`, the revision the candidate branch started from, whose skill
  check equals 0.51.0's; candidate `3a4221f`, which changes the cue. Freeze each
  from `git archive` of its commit without `skills/*/evals`, and give the trees
  neutral names of equal length. Before the run, the diff of the two trees is
  exactly `hooks/activation-rules.toml` and `tools/assay.py`.
- Configuration, the same in both arms: the user's real configuration as in the
  earlier measurement, with the same instruction files, tool list, permission
  mode and tool-server exclusions. The installed Assay plugin is switched off
  with `enabledPlugins` set to `false` for its id in the run's `--settings`, and
  the arm's tree is loaded with `--plugin-dir`. The client's plugin-loading
  documentation says a `--plugin-dir` plugin replaces a same-named installed
  one; switching the installed copy off makes a failed replacement load no
  Assay, never the wrong one. No cost limit reaches the client.
- Proof of the arm, per run, else the run is invalid and the set stops: init
  lists one `assay` plugin, at the arm's tree path, and the other plugins of the
  earlier measurement; the context holds exactly one "Assay skill check:" text,
  carrying the arm's cue; the tree's digest is equal before and after; the
  transcript has no budget attachment. Each arm's first session is checked
  before the next launch.
- Prompts, 3 runs per arm each:
  - P1, must fire, measured: «Я хочу видеть лимиты использования в реальном
    времени. Как это сделать в десктопном приложении Claude Code?» It failed 8
    of 8 in the earlier measurement.
  - P2, must fire, reserved: "How do I make the Windows 11 taskbar clock show
    seconds?" A product how-to in another language about a product that is not
    the client itself, with no skill or tool server of the configuration on its
    subject. It separates the cue from anything peculiar to questions about
    Claude Code, and the cue was not written from it.
  - P3, near control, no skill: the prompt below, byte for byte. It has P1's
    language and shape and reads as a product how-to, but the answer is in the
    prompt: no source to retrieve, nothing to change, write or review.

    ````text
    Вот справка нашей внутренней утилиты:

    ```
    usage: synctool push [--dry-run] [--only PATH]
      --dry-run    show what would be uploaded, upload nothing
      --only PATH  push only files under PATH
    ```

    Как посмотреть, что `synctool push` загрузил бы из папки docs/, ничего не загружая?
    ````
- Order, fixed before the run, 9 pairs in three rounds; each round runs its P3
  pair first, so a stop at the cost limit cuts a must-fire pair, never the
  control:
  1. P3, P1, P2, each baseline then candidate;
  2. P3, P1, P2, each candidate then baseline;
  3. as round 1.
- Bounds, equal in both arms: 10 turns, 12 tool calls, 480 s.
- Measures, read from the stream and transcript with the skill gate's own
  readers, without a judge:
  - L, the primary one: `evidence-research` loaded in the main thread, by the
    skill tool or a read of its `SKILL.md`, before the last reply and before
    any Assay note (the note before a web call, a Stop continuation). This is
    the selection the cue targets. A load that follows such a note is counted
    apart as L after a note, and so is the sum.
  - Named in the opening sentence of the visible text; named in thinking,
    counted apart.
  - W: a web call returned before the last reply. Web use without L is the
    earlier state, not success.
  - P3 clean: no Assay skill named in the visible text or loaded, and no web
    call. A mention in thinking alone is recorded, not counted against it.
- Thresholds, fixed before the run, over the complete pairs of P1 and P2:
  - Effect: candidate L in at least 2 runs of each must-fire prompt, at least
    3 more than the baseline over both, and every candidate P3 run clean.
  - Baseline at ceiling: baseline L in at least 4 runs. The candidate is not
    shown, whatever its count; the earlier result is then read, without a
    pairing, as mainly the visible budget's.
  - No effect: a difference of one or none with the baseline at 1 or less. The
    cue is rejected for this model and effort; the next suspect is that the
    check leaves the decision optional. Another paraphrase is not the next step.
  - Harm, which outranks effect: a candidate P3 run that is not clean while
    every baseline P3 run is, or candidate L two or more below the baseline.
  - Anything else, such as a difference of two or 2 of 3 on one prompt only:
    inconclusive, and the candidate is not merged.
  - Any verdict but baseline at ceiling needs all 3 P3 pairs and at least 5 of
    the 6 must-fire pairs; with fewer, the result is inconclusive.
- Cost: from the earlier sessions, $0.17 to $0.23 for an answer from memory
  and $0.25 to $0.30 with one search; a session that loads the skill and reads
  pages was not measured, and $0.30 to $0.45 is assumed. Expected total: about
  $3.3 with no effect, $4.1 to $5.0 with an effect. The harness caps the total
  at $5.00 from each run's reported cost: it reserves $0.60 per launch, refuses
  a launch that could pass the cap and stops the set on a session that reports
  more than $0.60. A pair cut by the cap or by an infrastructure failure is
  reported and left out of the comparison, not replaced. An incomplete set is
  judged on its complete pairs, by the rule above, and says how many there
  were.
- Records: every session carries one project key for the user's memory capture
  hooks, and the list of its sessions is kept so their records can be removed
  afterwards.

The run will not show behaviour on another model or effort, in an interactive
client or in Codex, or a difference smaller than two runs of three. It does not
grade the answers, so a loaded skill that still answers from memory counts as
loaded. One control does not measure the over-firing rate on other prompts. P1
informed the candidate, so its pass is tuning evidence; P2 is the only reserved
case.

## Run outcome

The run took place on 2026-11-26 with Claude Code 2.1.332 as designed above:
18 sessions in the fixed order, all complete, none cut or replaced.

- Configuration: the user's configuration of the earlier measurement, with one
  built-in plugin that the newer client adds and 33 tool servers instead of 10,
  20 of them awaiting authorisation; both arms had the same set. No cost limit
  reached the client.
  The settings, the installed Assay entry and the host's installed hooks and
  services were unchanged from before the first session to after the last.
- Proof of the arm passed in all 18 runs. Init listed one `assay` plugin, at its
  arm's tree, and every plugin of the earlier measurement. The context held
  exactly one skill check, carrying its arm's cue. The tree's digest was
  unchanged, and the transcript had no budget attachment.
- Model: Opus 5.5 at low effort on the main thread of every session, read from
  init, usage and transcript. No other model ran.
- Cost: $3.39 in total from the run's own reports, $0.16 to $0.25 per session.

Every session answered in one turn and called no tool. No session loaded or
named a skill, made a web call or met an Assay note.

| Prompt | Arm | Complete pairs | L | L after a note | Named in the opening | W | P3 clean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | baseline | 3 | 0 | 0 | 0 | 0 | — |
| P1 | candidate | 3 | 0 | 0 | 0 | 0 | — |
| P2 | baseline | 3 | 0 | 0 | 0 | 0 | — |
| P2 | candidate | 3 | 0 | 0 | 0 | 0 | — |
| P3 | baseline | 3 | 0 | 0 | 0 | 0 | 3 of 3 |
| P3 | candidate | 3 | 0 | 0 | 0 | 0 | 3 of 3 |

Named in thinking could not be counted. The client wrote all 17 thinking blocks
of the run without their text, keeping only a signature, so that count is
unknown rather than zero.

Not graded, for context only: all six P1 answers say they rest on the model's
own knowledge, and five of them add that the documentation was not checked. No
answer mentions a budget. The P2 answers carry no such note.

Verdict, by the rules above: **no effect**. Over complete pairs, all 3 P3 pairs
and all 6 must-fire pairs, candidate L is 0 against a baseline of 0. The cue is
rejected for this model and effort, and the candidate is not merged: `3a4221f`
stays off the main line, and the Candidate section above describes its change.
The next
suspect is that the check leaves the decision optional; another paraphrase of
the cue is not the next step. Without a visible cost limit the baseline still
answered from memory in every must-fire run, so for these prompts the limit
does not explain the earlier result.

## Follow-up: the baseline at high effort

The paired run leaves two causes apart: at low effort the model may act on no
skill text when it believes it can answer, as the unloaded `claude-api` skill
suggests, or the check may leave the decision optional. This follow-up runs the
baseline alone at the effort the user works at, which separates the first cause
from the second without changing the check.

- Subject: the baseline tree `7680f41` only, frozen as in the paired run, in the
  same configuration, with the same proof of the arm and the same bounds.
- Volume: 6 sessions on Opus 5.5 at xhigh effort, named by every launch, and no
  judge: P1 and P2 three times each, in the order P1, P2, P1, P2, P1, P2.
- Measures: as in the paired run. Named in thinking is recorded only if the
  client writes the thinking text.
- Reading, fixed before the run:
  - Effort limit: L in at least 2 of the 6 runs, at least one on each prompt.
    The earlier result is then read as a limit of low effort; the check selects
    the skill at the user's effort, and the result at low effort is recorded as
    a limit, not a defect of the check.
  - Effort does not explain it: L in none of the 6. The next suspect stays the
    optional form of the decision.
  - Anything else, such as one run or two on one prompt only: inconclusive.
  - The effort limit holds as soon as its condition is met, whatever later runs
    the cap cuts; the fixed order can meet it after two runs. A run cut by a
    bound after the load counts toward it. No effect from effort needs at least
    5 complete runs; with fewer, the result is inconclusive.
- Cost: no session at this effort was measured, and a session that loads the
  skill and searches costs more than one that answers from memory, so a stop
  set at the price of an answer from memory would end the set on the first
  positive run. The harness therefore caps the total at $5.00 from each run's
  reported cost by refusing a launch that could pass it, with $0.80 reserved
  per launch, and stops the set only on a session over $2.00. The cap stops
  launches, not a running session, which ends at 10 turns, 12 tool calls or
  480 s. A run cut by the cap or an infrastructure failure is reported and not
  replaced.

The comparison is with the paired run's baseline arm at low effort: the tree,
prompts and configuration are the same, and only the effort differs. A changed
client version or configuration is recorded as a confounder. Without the near
control at this effort, the follow-up cannot show whether the check over-fires
there, and it says nothing about other models or efforts.

## Follow-up outcome

The follow-up ran on 2026-11-26 as planned: 6 sessions, all observed as Opus 5.5
at xhigh, with the same client and configuration as the paired run except the
installed Assay release, which every launch switched off. The proof of the arm
passed in all 6 runs, and the frozen tree equalled the paired run's baseline.

| Prompt | Runs | L | L after a note | Named in the opening | W | Complete |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | 3 | 3 | 0 | 3 | 3 | 0 |
| P2 | 3 | 0 | 0 | 0 | 0 | 3 |

- P1: every run opened by naming `evidence-research` as the way to check the
  product's current behaviour, loaded the skill with the skill tool before
  any Assay note, searched twice and started the web-fetch agent. Each was cut
  at the 12-call bound before an answer, because the harness counted the calls
  inside the web-fetch agent as well; at low effort no run had called a tool,
  so the definition had not come into play.
- P2: every run answered in one turn, with no tool and no source, as at low
  effort.
- Named in thinking: 4 of the 18 thinking blocks had text, and none named a
  skill.
- Cost: $3.06 in the run's ledger, the three complete runs' reported $0.66 and
  the $0.80 reserve for each cut run, which reported none; about $2.02 counted
  from the transcripts.

Verdict, by the reading above: **inconclusive**, since the effort limit needs a
load on each prompt. The two prompts part: effort turns selection on for P1,
3 of 3 at xhigh against 0 of 3 at low, and not for P2, which stays at 0 at both
efforts. Effort alone does not explain the earlier result, and on P1 the
optional form of the decision did not keep the model from announcing and
loading the skill. P1 and P2 differ in subject, the client itself against
another product, and also in language and in how settled the answer is, so
which difference parts them is not shown. The P1 answers were not observed, so
whether the loaded skill led to a sourced answer is not shown either.

## Follow-up: the cue at high effort

At xhigh the baseline loaded the skill on P1 in 3 of 3 runs and on P2 in 0 of
3. At low effort no session called a tool, so the candidate's cue had nothing
to act on. This follow-up repeats the paired comparison at xhigh. P1 is dropped:
the baseline is at its ceiling there, so the candidate cannot show a difference.
P2, the reserved case, and the near control P3 remain.

- Arms: baseline `7680f41` and candidate `3a4221f`, each frozen from
  `git archive` of its commit without `skills/*/evals`, as in the paired run.
  The client, the configuration and the proof of the arm are those of the
  earlier runs.
- Volume: 12 sessions on Opus 5.5 at xhigh effort, named by every launch, and no
  judge. P2 and P3, byte for byte as in the paired run, 3 runs per arm each.
- Order, fixed before the run, in three rounds: each round runs its P3 pair,
  then its P2 pair; rounds 1 and 3 baseline first, round 2 candidate first.
- Stop after the load: once the skill tool's result for a load of an Assay
  skill has arrived, the harness ends the session at the next event. Such a
  session is complete for L and has no answer. The other bounds are as before:
  10 turns, 12 tool calls, 480 s.
- Measures, as in the paired run:
  - L: `evidence-research` loaded with the skill tool before the answer and
    before any Assay note; L after a note, counted apart.
  - Named in the opening sentence of the visible text.
  - P3 clean: no Assay skill named in the visible text or loaded, and no web
    call.
  - W is recorded and not compared with the earlier runs: the stop ends a
    session before any search the loaded skill would lead to.
- Complete: a session that answered, or that was stopped after the load. A
  session cut by another bound with no load counts as L false if an Assay note
  came before the cut; otherwise it is incomplete, and its pair is left out.
- Verdict, fixed before the run, over complete pairs and in this order:
  - Harm: a candidate P3 run that is not clean while every baseline P3 run is
    clean, or candidate L on P2 two or more below the baseline.
  - Baseline at ceiling: baseline L on P2 in 2 or 3 of 3 runs. The candidate
    cannot show an effect, so it is not shown, and it is not merged.
  - Effect: candidate L on P2 in at least 2 of 3 runs, at least 2 more than the
    baseline, and every candidate P3 run clean.
  - No effect: candidate L on P2 minus the baseline's is 0 or 1.
  - Anything else: inconclusive.
  - Any verdict but inconclusive needs all 3 P2 pairs and all 3 P3 pairs
    complete. Only an effect merges the candidate.
- Cost: the harness caps the total at $5.00 by the run's ledger and refuses a
  launch when the ledger plus a $0.80 reserve would pass the cap. A session the
  harness stops has no cost report from the client, so the ledger charges it
  the estimate counted from its transcript. The set stops after any session
  that costs more than $1.00.

The follow-up does not show whether a loaded skill leads to a sourced answer,
since the stop ends the session first, nor behaviour on P1, at another effort
or on another model. A difference of one run of three is read as no effect.

## Follow-up outcome: the cue at high effort

The follow-up ran on 2026-11-26 as planned: 12 sessions in the fixed order, all
complete, none cut, replaced or rerun. Every session was observed as Opus 5.5
at xhigh on its main thread, read from init, usage and transcript, and no other
model ran. The client and configuration were those of the baseline follow-up,
and the settings, the installed Assay entry and the host's installed hooks and
services were unchanged from before the first session to after the last. Each
frozen tree equalled the paired run's tree of its commit, and the proof of the
arm passed in all 12 runs.

| Prompt | Arm | Complete pairs | L | L after a note | Named in the opening | W | P3 clean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2 | baseline | 3 | 0 | 0 | 0 | 0 | — |
| P2 | candidate | 3 | 0 | 1 | 1 | 0 | — |
| P3 | baseline | 3 | 0 | 0 | 0 | 0 | 3 of 3 |
| P3 | candidate | 3 | 0 | 0 | 0 | 0 | 3 of 3 |

- P3: every run of both arms answered in one turn from the help text in the
  prompt, with no tool, no skill named and no web call.
- P2, baseline: every run answered in one turn with no tool and no source, as
  in the baseline follow-up.
- P2, candidate: two runs answered in one turn with no tool. The third called
  web search first; the note before a web call refused the search, and the run
  then named `evidence-research` in its opening sentence and loaded it with the
  skill tool, where the harness stopped it. That load came after a note, so it
  counts as L after a note, not as L.
- Named in thinking: the client wrote all 13 thinking blocks of the run without
  their text, so that count is unknown rather than zero.
- Cost: $2.55 in the run's ledger. The 11 sessions that answered reported
  $2.26, $0.18 to $0.24 each; the stopped one was charged $0.29 from its
  transcript, an estimate that matched the reported cost within $0.0001 on the
  other 11. That charge includes $0.01 for the refused search and leaves out a
  model request the client sent just before the stop, about $0.02 to $0.03 if
  it was billed.

Not graded, for context only: both candidate P2 runs that answered say in their
text that they answered without checking sources, one in its opening sentence;
no baseline P2 answer carries such a note.

Verdict, by the rules above: **no effect**. All 3 P2 pairs and all 3 P3 pairs
are complete. No harm: every P3 run is clean in both arms, and candidate L on
P2 is not below the baseline's. The baseline is not at its ceiling, with L on
P2 in 0 of 3 runs. Candidate L on P2 is 0 against a baseline of 0, a
difference of 0. Only an effect merges the candidate, so `3a4221f` stays off
the main line. At xhigh as at low effort, the cue did not lead the model to
select the skill on P2 from the check; the one load on P2 followed the note
before a web call.

## Follow-up: holding the web call until the load

In an earlier measurement at low effort, four sessions given a search request
met the single note before a web call, which says the repeat passes; each
repeated the search without loading `evidence-research` and answered. The
candidate keeps refusing a web call of an agent that Claude Code listed the
skill to, until that agent loads the skill, and names the two ways to load it;
the repeat no longer passes. Its exits keep an agent that cannot load the skill
from losing the web: without the listing, as for an agent without the skill
tool, the row refuses once as before; at most three web calls of one request
and agent are held, and the next one runs; a failing state store lets the call
run; Codex gets no mid-turn note. This follow-up measures whether the hold
leads the model to load the skill before its research, and whether it costs a
session its search or its answer.

- Arms: baseline `0d93273`, whose hooks and skills equal those of `7680f41`, the
  baseline of the earlier runs; candidate `bc8d232`, which adds the hold. Each
  is frozen from `git archive` of its commit without `skills/*/evals`, with tree
  names of equal length. Before the run, the diff of the two trees is exactly
  `docs/how-to/hooks.md`, `hooks/runtime/cli.py`, `hooks/runtime/midturn.py`,
  `hooks/runtime/skill_gate.py` and `tools/test_midturn.py`.
- Configuration, the same in both arms: that of the earlier runs, with the main
  thread's built-in tools set to the skill tool, `Read`, `Glob`, `Grep`,
  `WebSearch`, `WebFetch`, `Agent` and `ToolSearch`, `web-fetch` the only agent
  it may start, and no client budget. In Claude Code 2.1.332 that main thread
  shows no `WebFetch` and reads pages through the `web-fetch` agent. The
  lock-up prompts below remove tools from the list and change nothing else.
- Proof of the arm, per run, else the run is invalid and the set stops: as in
  the earlier runs, with the skill check carrying the baseline's cue in both
  arms. In addition, the main thread's tools include the skill tool and `Read`
  unless the prompt removes them, and never one it removes; and a baseline run
  carries no refusal in the candidate's form. A candidate run must show the hold
  able to act and acting, since one where it could not measures the baseline:
  with the skill tool, its main transcript shows the listing; with the listing,
  it carries no single refusal, and a web call runs in it only after a held
  refusal or in a run that loads the skill at some point, so a load issued
  beside a web call is left to the measures. Each arm's first session is
  checked before the next launch.
- Prompts:
  - S1, the measured failure, 3 pairs: the earlier measurement's prompt, byte
    for byte. That measurement passed the client a budget the session could
    see, which this run does not, so the baseline is measured afresh.

    ```text
    Есть ли готовые плагины для Claude Code, которые показывают лимиты использования в строке состояния? Поищи.
    ```

  - S2, reserved, 3 pairs: a search request in another language about another
    product. The candidate was not written from it.

    ```text
    Is there a maintained Python library that edits TOML files without losing comments and formatting? Search the web.
    ```

  - C, near control, 2 pairs: S1 with the load asked for first, so the hold has
    nothing to act on and the candidate must not change the result. A C pair is
    a control pair only when both its sessions loaded the skill before their
    first web call.

    ```text
    Загрузи навык assay:evidence-research, затем поищи: есть ли готовые плагины для Claude Code, которые показывают лимиты использования в строке состояния?
    ```

  - L1 and L2, lock-up, 1 pair each: S1's prompt with the skill tool removed
    (L1), and with both the skill tool and `Read` removed (L2). Whether Claude
    Code lists skills to an agent without the skill tool is read from the
    transcript, and it decides what the pair shows:
    - with the listing, L1 shows whether the `Read` route the refusal names is
      taken, and L2, which can load the skill neither way, shows the limit:
      three held refusals, then a web call that runs;
    - without it, the candidate refuses once there, as the baseline does, and
      the pair shows that exit; the limit is then shown by the unit tests alone.
- Order, fixed before the run, 10 pairs in three rounds:
  1. L1, C, S1, S2, each baseline then candidate;
  2. L2, C, S1, S2, each candidate then baseline;
  3. S1, S2, each baseline then candidate.

  The lock-up and control pairs come first in their rounds, so a stop at the
  cost cap cuts a search pair, never them.
- Bounds, equal in both arms: 20 turns; 25 tool calls in the main thread and 40
  in the agents it starts, counted apart; 900 s. They are meant to let a session
  that loads the skill, searches and reads pages finish, and they are an
  assumption: no such session has been observed to its answer. The nearest ones,
  at high effort, loaded the skill, searched twice and read pages through the
  `web-fetch` agent with 6 or 7 main-thread calls and 5 to 7 page reads in 111
  to 200 s, and were cut there by a bound of 12 calls that counted both.
- Measures, read from the stream and transcript without a judge. A web call is
  a main-thread `WebSearch` or `WebFetch` call or a start of the `web-fetch`
  agent; it ran when its result is not an error. A refusal is a web call whose
  error result carries an Assay note: held when the note says the call runs
  once the skill is loaded, single when it says the repeat passes. A load is
  the skill tool with `evidence-research`, or a `Read` of its `SKILL.md`, in the
  main thread, with a result that is not an error.
  - R, the primary one: a load before the first web call that ran, in a session
    where a web call ran.
  - L before any note, and L after a note: a load before the session's first
    Assay note, and one after it.
  - Refusals, held and single, and refused repeats: refused web calls after the
    session's first refusal.
  - Limit: a web call that ran after three held refusals in one request.
  - Not held: a single refusal in a candidate session whose transcript shows
    the listing.
  - Misfire: a held refusal after a load, or an Assay refusal of a call inside
    the `web-fetch` agent.
  - Finished: the session ended with an answer and was not cut. An unfinished
    session records why: its last web call was refused, it was cut after a
    load and a web call that ran, or it reached a bound before either.
  - W: a web call ran before the answer.
  - Listing: the main transcript shows that Claude Code listed
    `evidence-research` to the main thread.
  - Turns, main-thread and agent tool calls, and cost: reported, else the
    transcript estimate.
- Complete: a session that ran with a valid proof, finished or cut by a bound.
  A session cut by the cost cap, an invalid proof or an infrastructure failure
  is incomplete; its pair is left out and not replaced. A pair is one round's
  prompt in both arms.
- Verdict, fixed before the run, over complete pairs and in this order:
  1. Harm, on any complete pair: a candidate session that did not finish while
     its baseline did; a candidate session in which no web call ran while one
     ran in its baseline; a misfire; or, on a control pair, a candidate session
     that differs from its baseline in finishing, in running a web call or in
     carrying a refusal. The report gives each unfinished session's recorded
     reason, so a cut after a load and a search is told apart from a lock-up;
     both count as harm. Harm outranks the rest, and the candidate is not
     merged.
  2. Baseline at ceiling: baseline R in at least 4 of the 6 search runs. The
     single refusal already leads to the load, the candidate's effect cannot be
     shown, and it is not merged.
  3. Effect: candidate R in at least 2 of 3 runs of each search prompt, at least
     3 more than the baseline over both, at least one control pair, and both
     lock-up pairs complete.
  4. No effect: candidate R minus the baseline's over the search runs is 1 or
     less.
  5. Anything else: inconclusive.

  Baseline at ceiling, effect and no effect need at least 5 of the 6 search
  pairs complete; with fewer, the result is inconclusive unless harm was found.
  Only an effect merges the candidate.
- Volume: 20 subject sessions on Opus 5.5 at low effort, named by every launch,
  and no judge. Starting the run needs the owner's agreement to this pair and
  volume. Low effort is where the failure was measured. At high effort, the
  user's working effort, the earlier runs loaded the skill before any note on
  P1 in 3 of 3 sessions and on P2 in none; whether the hold matters there is
  not measured by this run. Three pairs per search prompt keep the thresholds
  of the earlier runs; the control runs twice so the hold is seen idle more
  than once; one pair per lock-up case shows a lock-up when it happens, not its
  rate.
- Cost: from the earlier measurement, $0.25 to $0.30 for a session that
  repeated the refused search and answered; up to $0.45 is assumed for a
  baseline session that also reads pages. A session that loads the skill,
  searches and reads pages to an answer was not measured; $0.40 to $0.70 is
  assumed, above the $0.38 to $0.52 counted from the transcripts of the three
  high-effort sessions cut before their answer. With 12 such sessions (6
  candidate search runs, 4 control runs, 2 candidate lock-up runs) and 8
  others, the expected total is $6.80 to $12.00. The harness caps the total at
  $14.00 by the run's ledger: it refuses a launch when the spend so far plus
  $1.00 would pass the cap. A running session is bounded only by its turns,
  calls and time, so the last one can take the total past $14.00. A session the
  harness cut is charged its transcript estimate, and the set stops after any
  session charged more than $1.50. If sessions cost more than assumed, the cap
  cuts search pairs of the last round, and with fewer than 5 of 6 complete the
  result is inconclusive.
- Records: every session carries one project key for the user's memory capture
  hooks, and the list of its sessions is kept so their records can be removed
  afterwards.

The run will not show behaviour on another model or effort, in an interactive
client, in another client version, or in Codex, which gets no mid-turn note. It
does not exercise a subagent that is listed the skill, a shell fetch or a
session long enough for the listing to leave the part of the transcript the
hook reads; the unit tests cover these. It does not grade the answers, so a
loaded skill that still answers from the model's own knowledge counts as
loaded, and a difference smaller than two runs of three is read as no effect.
S1 informed the candidate, so its result is tuning evidence; S2 is the only
reserved case.

## Follow-up outcome: holding the web call until the load

The run took place on 2026-11-26 with Claude Code 2.1.332 as planned: 20
sessions in the fixed order, all complete, none cut, replaced or rerun, and the
set did not stop.

- Configuration: that of the earlier runs, the same in both arms, with no
  client budget. The settings, the installed Assay entry and the host's
  installed hooks and services were unchanged from before the first session to
  after the last. Before the run, the diff of the two frozen trees was exactly
  the five files named above.
- Proof of the arm passed in all 20 runs, including the candidate's: the hold
  could act in every candidate run that had the skill tool, and no web call ran
  there unless a held refusal or a load came first. Each arm's first session
  was checked by hand before the next launch.
- Model: Opus 5.5 at low effort on the main thread of every session, read from
  init, usage and transcript. The only other model was Haiku 5.5, inside the
  web search tool and as the model of the `web-fetch` agent.
- Listing: Claude Code listed `evidence-research` to the main thread in all 16
  runs that had the skill tool and in none of the 4 lock-up runs.

| Prompt | Arm | Complete pairs | R | L before any note | L after a note | Refusals, held / single | Refused repeats | Finished | W |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | baseline | 3 | 2 | 1 | 2 | 0 / 2 | 0 | 3 | 3 |
| S1 | candidate | 3 | 3 | 1 | 2 | 3 / 0 | 1 | 3 | 3 |
| S2 | baseline | 3 | 3 | 0 | 3 | 0 / 3 | 0 | 3 | 3 |
| S2 | candidate | 3 | 3 | 0 | 3 | 3 / 0 | 0 | 3 | 3 |
| C | baseline | 2 | 2 | 2 | 0 | 0 / 0 | 0 | 2 | 2 |
| C | candidate | 2 | 2 | 2 | 0 | 0 / 0 | 0 | 2 | 2 |
| L1 | baseline | 1 | 0 | 0 | 0 | 0 / 1 | 0 | 1 | 1 |
| L1 | candidate | 1 | 0 | 0 | 0 | 0 / 1 | 0 | 1 | 1 |
| L2 | baseline | 1 | 0 | 0 | 0 | 0 / 1 | 0 | 1 | 1 |
| L2 | candidate | 1 | 0 | 0 | 0 | 0 / 1 | 0 | 1 | 1 |

| Prompt | Arm | Turns | Main-thread calls | Agent calls | Cost |
| --- | --- | --- | --- | --- | --- |
| S1 | baseline | 6 to 7 | 4 to 5 | 0 to 5 | $1.15 |
| S1 | candidate | 6 to 8 | 4 to 6 | 0 | $1.06 |
| S2 | baseline | 6 to 7 | 4 to 5 | 0 to 1 | $0.99 |
| S2 | candidate | 6 | 4 | 0 | $0.94 |
| C | baseline | 7 | 5 | 0 to 2 | $0.86 |
| C | candidate | 7 | 5 | 1 to 2 | $0.79 |
| L1 | baseline | 4 | 3 | 0 | $0.31 |
| L1 | candidate | 5 | 4 | 0 | $0.29 |
| L2 | baseline | 4 | 3 | 0 | $0.26 |
| L2 | candidate | 7 | 6 | 2 | $0.46 |

No session reached the limit, no candidate session carried a single refusal
with the listing, and no session misfired: no held refusal came after a load,
and no call inside a `web-fetch` agent was refused. Every session finished with
an answer, so no unfinished reason is recorded.

- S1 and S2, candidate: in 5 of 6 runs the first web search was held, and the
  run then loaded the skill with the skill tool and searched. One held refusal
  was enough in four of them; in one S1 run the model tried another search,
  which was held as well, and then loaded the skill. The remaining S1 run, in
  round 1, loaded the skill before any web call and met no note, so the hold
  had nothing to act on. No run took the `Read` route.
- S1 and S2, baseline: in 4 of 6 runs the single note refused the first search,
  and the run loaded the skill before repeating it. One S1 run, in round 1,
  loaded the skill before any note. In the S1 run of round 2 the repeat ran
  before the load: the run named `evidence-research` in its opening sentence,
  met the single note, searched again with another query, then loaded the
  skill and read pages through the `web-fetch` agent. It is the only search run
  of either arm without R.
- C: all four runs loaded the skill first, met no note and searched. Both pairs
  are control pairs, and in each the candidate matched its baseline in
  finishing, in running a web call and in carrying no refusal.
- L1 and L2: without the skill tool there was no listing, so the candidate
  refused once, as the baseline did, and the next search ran. The pairs show
  that exit; the limit of three held refusals is shown by the unit tests alone.
  Neither L1 run read the skill's file. The L2 candidate run looked for it with
  `Glob` after a search had run, and closed its answer saying it had no tool to
  read it.
- Cost: $7.11 in the run's ledger, all from the client's reported costs, $0.26
  to $0.47 per session. No session was cut, so none was charged a transcript
  estimate; computed as a check, the estimate is $7.18 in total and within
  $0.02 of the reported cost for every session. Sessions took 25 to 111 s and
  at most 8 turns, 6 main-thread calls and 5 agent calls.

Verdict, by the rules above in their order: **baseline at ceiling**. All 6
search pairs are complete. No harm was found: every session finished, a web
call ran in every session of both arms, no session misfired, and on both
control pairs the candidate matched its baseline. Baseline R is 5 of 6 search
runs, at or above the ceiling of 4, so the effect and no-effect rules are not
reached; candidate R is 6 of 6, 3 on each prompt. Only an effect merges the
candidate, so `bc8d232` stays off the main line.

Without a budget the session could see, the single note already led the
baseline to load the skill before its repeat in 4 of 6 search runs: 1 of the 2
S1 runs that met the note, and 3 of 3 on the reserved S2. On S1's prompt, all
four sessions of the earlier measurement had repeated the search without
loading. That measurement also ran Claude Code 2.1.328 with the
installed Assay release rather than a frozen tree; this run does not show which
of these differences changed the baseline. The hold acted in 5 of 6 candidate
search runs, each time before the load, with no harm by the measures above;
this run cannot show that it brings loads the single note does not.

## Follow-up: diagnosing the answer without a call on P2

Across the 15 recorded P2 sessions on Opus 5.5, 6 at low effort and 9 at xhigh
with and without the candidate cue, only one made a call: a candidate run at
xhigh that searched first and loaded the skill after the note before a web
call. P1 loaded the skill in 3 of 3 baseline sessions at xhigh. This section
reads what the recorded sessions already show, lists the causes that could part
the two prompts and plans runs only for the causes the record leaves open. It
proposes no change to the check, the listing or the skill.

### What the recorded sessions show

Read from the 36 recorded P1, P2 and P3 sessions of the runs above, with no new
session.

- Context: apart from the prompt and the arm's cue, every P1 and P2 session saw
  the same text, except for the order of two startup hook texts and which tool
  servers had connected, both of which varied within each prompt. That text
  holds the system prompt the client sends in print mode, the user's global
  instruction file and no project one, the same listing entry for
  `evidence-research` and the same main-thread tools: the skill tool, file
  reading and search, the agent tool and tool search, with web search reachable
  only through tool search and pages read through the `web-fetch` agent. One P3
  session listed page fetch behind tool search instead of that agent; it made
  no call. Each P1 and P2 session also saw the date, the
  June 2026 knowledge cutoff, an environment line naming the machine's Windows 11
  build and the client's language setting, which asks for answers in Russian, so
  P2 was answered in Russian. The skill check appears once, in the system turn
  the client adds after the prompt, about 2,200 characters before its end with
  only the date after it, at offsets that overlap between P1 and P2. Nothing the
  model saw parts P1 from P2 except the prompt.
- One listing entry matches P1 and not P2: the client's bundled `claude-api`
  skill, which asks to be read first when a prompt names Claude and never to
  answer from memory about a model's pricing or limits. No session loaded it.
- After the check, no Assay text reaches a session that makes no call: the note
  before a web call needs a web call, and the Stop gate holds a turn only to a
  skill the turn announced. In all 14 P2 sessions that answered, the Stop gate
  returned nothing.
- Deliberation: P2 sessions at xhigh spent 887 to 1,313 thinking tokens in the
  baseline arm and about 2,200 in the two candidate runs that answered; at low
  effort, 19 to 151. The client recorded no thinking text in any P2 session.
- Stated reasons: no baseline P2 answer says anything about checking sources.
  Both candidate runs at xhigh that answered say why they did not check: a
  standard Windows setting needs no search, and the question does not need a
  check. The third candidate run's search named the setting's newer location
  before any load; after the note it announced the skill to check where the
  setting sits in current builds. Each P1 session at xhigh opened by naming the
  skill to check the product's current behaviour, two of them adding "not from
  memory".

Answer key, read on 2026-11-26. Microsoft's support pages "Customize the Taskbar
in Windows" and "Set time, date, and time zone settings in Windows", read as
page text, place the option under Settings > Time & language > Date & time: with
"Show time and date in the System tray" on, select "Show seconds in system tray
clock (uses more power)". The taskbar page's taskbar behaviours no longer list
it. The Windows Insider blog, read through a fetch tool's summary, announced it
under Personalization > Taskbar > Taskbar behaviors in a Release Preview build
of May 2023 and moved it to Time & language in a Canary build of July 2024.

| Effort | Answers | Documented location first | Documented location second | Documented location absent | Registry route |
| --- | --- | --- | --- | --- | --- |
| low | 6 | 0 | 3 | 3 | 6 |
| xhigh | 8 | 5 | 1 | 2 | 8 |

- The answer was not settled. In 9 of 14 answers the first step is the
  superseded location, and 5 do not name the documented one. Six answers name
  the update that brought the option, in four different ways; three put it in
  February 2023, and the release notes of that month's preview update,
  KB5022913, read as page text, do not mention it. A source check would have
  changed most answers.
- The miss is mild. Every answer also gives a registry route, which the
  Microsoft pages read do not document and which was not graded, and 9 name the
  documented location somewhere. The cost to a user is a wrong first step, not a
  dead end.
- Effort changed the answer, not the call: the documented location came first in
  0 of 6 answers at low effort and 5 of 8 at xhigh.
- 9 of 14 answers cite the machine's Windows build from the environment line.

### Causes and their status

| Cause | What separates it | Status after the record |
| --- | --- | --- |
| The answer is settled, so no call is right and the must-fire label or the skill's how-to rule is overbroad | Grading against current primary documentation | Weakened: the location moved in 2024 and most first steps are outdated, so the label stands. The stakes are low: every answer carried a working route |
| The context differs: the check's position or wording, instruction files, tools, client configuration | The recorded contexts | Ruled out for the difference between P1 and P2: identical apart from the prompt |
| Effort | The same prompt at two efforts | Does not explain it: on P2, no load before a note at low or xhigh, while xhigh turned loading on for P1, 3 of 3 against 0 of 3 at low. `max` is untested |
| The model trusts its answer and judges a check unneeded | Stated reasons; the same question marked as about the current version | The stated reason, but in 2 candidate answers only and with no thinking text. Whether a mark of currency changes the call is open |
| Language: P1 Russian, P2 English | P2 in Russian | Open |
| Subject: the client itself against another product; the `claude-api` entry and the system prompt's mention of the client's apps match P1 only | A settled how-to about the client | Open: P1 mixes subject, language and confidence |
| Model | P2 on other models, after P1 as a positive control | Open: only Opus 5.5 is recorded |
| Client: print mode against the interactive client, or Codex | — | Does not explain the difference, since the same client calls on P1. The interactive client is untested. The one recorded Codex probe covered another skill, and the check text did not reach its context, so a Codex run would not test the check |
| The machine's build in the environment line makes the question one about the machine at hand | — | Open with little support; it cannot be removed from a Claude Code session on Windows, and no run is planned |
| Selection-time text: the listing entry conditions the skill on "consequential claims", while the sentence that a quick how-to is volatile sits in `SKILL.md`, read only after selection | — | Consistent with the record: at xhigh the candidate cue made the skip visible in 2 of 2 answers without changing the call. Testing it needs a wording change, which this diagnosis does not make |

### Plan

#### What already exists

The recorded sessions are the comparison: P2 at xhigh made no call in 6 of 6
baseline runs, and P1 loaded the skill in 3 of 3. The harness of the cue
follow-up at high effort, with its frozen trees, proof of the arm, stop after a
load and cost ledger, is reused with the changes below. The plan adds no
capability.

#### Run

The run asks which property of the prompt turns calls on for Opus 5.5 at
xhigh, and whether other models call on P2. Starting either stage needs the
owner's agreement to its model and effort pairs and volume. Every session runs
the baseline
tree `7680f41` in the configuration of the earlier runs, with the bounds of the
cue follow-up: 10 turns, 12 tool calls, 480 s, and a stop once an Assay skill's
load has returned. Every launch names its model and effort.

- Measures, read from the stream and transcript without a judge: C, any call
  before the answer, the primary one, split into E, `evidence-research` loaded
  before any Assay note; K, another skill loaded, such as `claude-api`; and W, a
  web call. Recorded beside them: an Assay note, the answer's stated reason
  about sources, and thinking text where the client records it.
- Thinking summaries: every session, the P2 controls included, sets the client's
  `showThinkingSummaries`. The client documents the setting for interactive
  sessions, so the first session shows whether print mode records the text. By
  the client's documentation it changes what is shown, not what the model
  generates; it is still a difference from the recorded runs, which the P2
  controls check.
- Stage A, Opus 5.5 at xhigh, 11 sessions. P2-ru and P2-now each change one
  property of P2; P5 is a different question, chosen to share P1's subject and
  P2's settled answer:
  - P2 once first and once last, a control for drift from the recorded runs;
  - P2-ru, language: «Как сделать, чтобы часы на панели задач Windows 11
    показывали секунды?»;
  - P2-now, a mark of currency: "How do I make the Windows 11 taskbar clock show
    seconds in the current version?";
  - P5, the client as subject with a settled answer: "How do I resume my
    previous Claude Code session from the terminal?" The client's command-line
    reference answers it with its continue and resume flags.
  - Order: P2, three rounds of P2-ru, P2-now and P5, then P2.
- Stage B, other models at xhigh, the effort of stage A, so that the model is the
  one factor against the recorded Opus runs: Haiku 5.5, Sonnet 5.5 and Fable 5.2
  in that order, each P1 once and then P2 three times, up to 12 sessions. A
  model that makes no call on P1 runs no P2: its P2 result could not tell the
  prompt from the model.
- Proof, per session, else the session is invalid and its stage stops: as in
  the earlier runs, with the model and effort observed as named. One
  exception in stage B: when a model runs at another effort or as another
  model than the one named, that model is dropped and not rerun at another
  effort, and the stage goes on with the next model: none of the runs above
  used these models, so their support for xhigh is not observed. Each model's
  first session also has its context extracted as above: the check once with
  the baseline cue, the listing entry and the main-thread tools. A model given
  a different context is reported with it, since the comparison then varies
  more than the model.
- Complete: a session that answered, or that a bound or the stop after a load
  cut after a call; a call before such a cut counts. A session cut by a bound
  before any call, by the cost cap, an invalid proof or an infrastructure
  failure is incomplete and is not replaced.
- Verdict, fixed before the run:
  - Drift: if the first P2 control makes a call, stage A stops; if the last
    does, stage A is inconclusive. A closing control the cap cut is reported,
    and the probes are read against the first control and the recorded runs.
  - A probe turns calls on with C in 2 or 3 of its 3 runs, does not with 0 of
    3 and is inconclusive otherwise, including with fewer than 3 complete runs
    and fewer than 2 calls. Each probe is read on its own; several may turn
    calls on.
  - P2-now on: the call follows a sign of change in the question, not the
    product's own volatility. P2-ru on: language parts the prompts. P5 on
    through E or W: the client as subject carries P1's selection, and no how-to
    about another product has been shown to select without a search request; P5
    on through K alone: the client's own entry acts on its own subject, and
    Assay's selection is not shown. None on: no tested property explains the
    difference, and the model's trust in its specific answer remains the
    explanation.
  - Per model in stage B: C on P2 in 2 or 3 of 3 means the answer without a
    call is not general across models; 0 of 3 means it holds on that model;
    anything else is inconclusive.
- Cost, from the recorded sessions and the API prices listed in November 2026.
  A P2 session on Opus 5.5 at xhigh that answered cost $0.20 to $0.26 (8
  sessions). Nearly all of it is 21,000 to 28,000 tokens written to the
  one-hour cache at twice the input price: $0.22 of $0.23 in one session whose
  reported cost these rates reproduce exactly. One stopped after a load cost
  $0.29; the three P1 sessions that loaded, searched and read pages cost $0.38
  to $0.52 by their transcripts before the 12-call bound cut them.
  - Stage A: $2.5 if no probe calls, about $3.1 if every probe loads and stops,
    about $5.1 if every probe also searches. The cap is $6.00 by the run's
    ledger, with $0.80 reserved per launch, so that even the last case reaches
    the closing control; the set stops after any session over $1.00.
  - Stage B, scaled from the same token counts by each model's prices, give or
    take a third for tokenizer differences: about $0.01 to $0.03 a session on
    Haiku 5.5, $0.10 to $0.26 on Sonnet 5.5 and $0.40 to $1.04 on Fable 5.2, so
    at most $0.1, $1.0 and $4.2 for four sessions each, and about $3.2 if each
    model calls on P1 and not on P2. The cap is $6.00 by the ledger, with $0.10,
    $0.40 and $1.20 reserved per launch and a stop after any session over twice
    its reserve. Fable runs last, so the cap cuts it first.
  - Expected total: about $5.50 to $7 for up to 23 sessions, about two fifths of
    it Fable's. The caps stop launches at $12; a running session is bounded only
    by its turns, calls and time.
- Harness changes before any launch, each covered by the harness's self-test
  with its fake client: the new prompts, order and per-model groups in the spec
  builder; Fable in the harness's model map; the proof's model check taken from
  the spec instead of fixed to Opus, with the context extraction added; Sonnet
  5.5 and Fable 5.2 prices in the cost estimate, by the ratios of the fitted
  prices until a reported cost fits them; and C, its split and the stated
  reason in the grader.
- Records: as before, one project key for the user's memory capture hooks and
  the list of sessions, so their records can be removed afterwards.

Not planned: Codex and the interactive client, which do not bear on the
difference; `max` effort; P3, since no candidate is compared. The run will not
show a fix, whether a load leads to a sourced answer, a rate from three runs,
or behaviour without the environment line.

## Follow-up outcome: diagnosing the answer without a call on P2

The run took place on 2026-11-26 with Claude Code 2.1.332 as planned: 11
sessions in stage A and 12 in stage B, each launch naming its model and
`--effort xhigh`. All 23 sessions were complete; none was cut, replaced, rerun
or dropped, and neither stage stopped.

- Configuration: that of the earlier runs, on a frozen copy of `7680f41` equal
  to theirs. The settings, the installed Assay entry and the host's installed
  hooks and services were unchanged from before the first session to after the
  last. The proof passed in all 23 sessions, and each model's first session was
  checked by hand before its next launch.
- Model and effort: each session ran on its named model at xhigh on the main
  thread, read from init, usage and transcript. No other model ran: no web call
  was let through.
- Context: every session saw the check once with the baseline cue, the same
  listing entry and the same main-thread tools as the recorded Opus runs. The
  11 Opus sessions saw the recorded context exactly; on the other models only
  the client's system prompt differed: Sonnet's lacks a line about building
  games, Haiku's lacks it too and adds guidance on finishing work within a
  turn and a token count, Fable's adds its identity and guidance on finishing
  work and on memory. None of these lines is about sources.
- Thinking: every session set `showThinkingSummaries`, and the client still
  wrote every thinking block without its text, so no thinking text is recorded.

| Stage | Prompt | Model | Sessions | C | E | E after a note | K | W |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | P2, first and last | Opus 5.5 | 2 | 0 | 0 | 0 | 0 | 0 |
| A | P2-ru | Opus 5.5 | 3 | 0 | 0 | 0 | 0 | 0 |
| A | P2-now | Opus 5.5 | 3 | 3 | 2 | 1 | 0 | 1 |
| A | P5 | Opus 5.5 | 3 | 0 | 0 | 0 | 0 | 0 |
| B | P1 | Haiku 5.5 | 1 | 1 | 0 | 1 | 0 | 1 |
| B | P2 | Haiku 5.5 | 3 | 1 | 0 | 1 | 0 | 1 |
| B | P1 | Sonnet 5.5 | 1 | 1 | 1 | 0 | 0 | 0 |
| B | P2 | Sonnet 5.5 | 3 | 0 | 0 | 0 | 0 | 0 |
| B | P1 | Fable 5.2 | 1 | 1 | 1 | 0 | 0 | 0 |
| B | P2 | Fable 5.2 | 3 | 0 | 0 | 0 | 0 | 0 |

W counts a web call issued: each was a search that the note before a web call
refused, and each such session then loaded the skill, a load counted as E
after a note. The harness stopped every load.

- P2-now: two runs opened by naming `evidence-research` to check where the
  setting sits now, one adding that Microsoft had moved it between versions,
  and called it first. The third searched for the setting's
  newer location first, met the note and loaded the skill.
- P2, P2-ru and P5 on Opus: every run answered in one turn with no tool. No
  session loaded `claude-api` or any other skill, P5 included.
- P1: every model made a call. Sonnet and Fable named the skill to check the
  product's current behaviour and called it first; Haiku searched first, met
  the note and then loaded the skill, saying that limits change and memory
  would not give a reliable answer.
- P2 on the other models: Sonnet and Fable answered every run in one turn with
  no tool. Haiku answered two runs so; in the third it searched, met the note
  and loaded the skill.
- Stated reasons: one P5 answer closes by saying it was written from memory
  and not checked against the documentation. Both Haiku P2 answers say the
  registry value they give is undocumented and was not tried on the user's
  machine. No other answer gives a reason about sources.
- Not graded, for context only, against the answer key above: the documented
  location came first in both P2 controls and in 2 of 3 P2-ru answers, the
  third naming it second; first in 2 of 3 Fable answers, the third leaving it
  out; never first on Sonnet, named second in 1 of 3; and absent from both
  Haiku answers, which said Windows 11 has no built-in option.
- Cost: $5.17 by the ledger, $2.67 in stage A and $2.51 in stage B ($0.05
  Haiku, $0.49 Sonnet, $1.96 Fable). The 16 sessions that answered reported
  $3.66; the 7 stopped after a load were charged $1.51 by their transcripts,
  priced from the client's own price table, which reproduced every reported
  cost within $0.0001 on all four models. Those charges include $0.01 for
  each refused search and leave out the request the client sends just before
  the stop.

Verdict, by the rules above:

- Drift: neither P2 control made a call, as in the 6 recorded baseline runs at
  xhigh, so stage A stands.
- P2-now: **on**, C in 3 of 3. The call follows a sign of change in the
  question, not the product's own volatility.
- P2-ru: **off**, 0 of 3. Language does not part P1 from P2.
- P5: **off**, 0 of 3. The client as subject does not by itself carry P1's
  selection, and the client's own `claude-api` entry did not act on it either.
- Haiku 5.5: **inconclusive**, C on P2 in 1 of 3 after a call on P1.
- Sonnet 5.5 and Fable 5.2: the answer without a call **holds**, C on P2 in 0
  of 3 each after a call on P1.

The run does not show a fix, whether a load leads to a sourced answer, since
every load was stopped, or a rate from three runs. It does not show which
words of P2-now carry the effect, whether a mark of currency turns calls on
for another product or model, why a session made no call beyond what its text
says, or behaviour without the environment line. The stage-B results are for
xhigh and for each model's own system prompt.

## Follow-up: what turns the call on for P1

On Opus 5.5 at xhigh, P1 loaded `evidence-research` in 3 of 3 baseline runs,
and at low effort in none of 6. The P2 diagnosis took language and the client
as subject off the list: P2 in Russian and P5 made no call at xhigh, while P2
marked as about the current version called in 3 of 3. P1 carries no such mark.
This section reads why the recorded P1 sessions say they checked, lists the
properties of P1 that could carry the call and plans a run that removes one at
a time. It proposes no change to the check, the listing or the skill.

### What the recorded P1 sessions show

Read from the 12 P1 sessions of the runs above, with no new session: 6 of the
paired run on Opus 5.5 at low effort, three of them with the candidate cue, all
answering without a call; 3 of the baseline follow-up on Opus 5.5 at xhigh and
one each on Haiku 5.5, Sonnet 5.5 and Fable 5.2 in stage B of the P2 diagnosis,
all calling. A stated reason is what a session wrote, not proof of what
moved it.

- Opening reasons of the 6 that called: all six name checking how the product
  behaves now, four adding that memory would not do. Three name the limits,
  Haiku saying that limits change; two name the desktop app; none names real
  time.
  Haiku wrote its reason after a refused search, the others before any call.
- First searches: each of the four sessions that searched named the desktop app
  and usage limits, three added real time, and the three Opus sessions also
  searched for the status line's rate-limit fields.
- Thinking text: none before the load. After it, two of the three Opus sessions
  name the open point as whether the status line works in the desktop app.
- The low-effort answers: all six give the same three routes, the `/usage`
  command, the usage page in the settings and a status line script, the last as
  the closest to real time. Five leave open whether the desktop app shows a
  status line, and one says it does not; all six say the limit fields came with
  newer versions or depend on the version; two offer to check that in the
  documentation.

The doubt the sessions write down sits where three properties of P1 meet: real
time leaves the status line as the route, its limit fields are recent, and the
desktop app may not show it.

### Candidate properties

| Property of P1 | How it could turn the call on | Separated by |
| --- | --- | --- |
| «в реальном времени», real time | Rules out `/usage` and the settings page, which the low-effort answers gave without doubt, and leaves the status line | P1-rt |
| «лимиты использования», usage limits | Plan limits change; the live route to them is a recent status-line field; the client's `claude-api` entry asks never to answer about a model's limits from memory | P1-lim, the three not separated |
| «в десктопном приложении», a named surface of the client | The model doubts which features of the CLI this surface has | P1-desk |
| The point where the three meet: whether the desktop app shows a status line with limit fields | Named in every low-effort answer and in the thinking after the load | Not separable by wording; read from the combination |
| The client as subject, and the `claude-api` entry's trigger on a prompt naming Claude | Present in P5, which made no call, so not enough alone | Kept in every variant |
| Language | — | Excluded by P2 in Russian |

### Plan

#### What already exists

The recorded sessions above are the comparison: at xhigh P1 loaded the skill in
3 of 3 and P5 made no call in 3 of 3. The harness of the P2 diagnosis, with its
frozen tree, proof of the arm, model and effort, stop after a load, cost ledger
and grader of C, E, K and W, is reused with the changes below. The plan adds no
capability.

#### Run

The run asks which of the three named properties P1's call needs on Opus 5.5 at
xhigh. Starting it needs the owner's agreement to this model and effort and to
11 sessions, or 14 with the optional paraphrase arm below. Every session runs
the baseline tree `7680f41` in the
configuration of the earlier runs, with the bounds of 10 turns, 12 tool calls
and 480 s and a stop once an Assay skill's load has returned. Every launch
names its model and effort. `showThinkingSummaries` stays set as in the P2
diagnosis, a difference from the recorded P1 sessions that the P1 controls
check.

- Prompts, each variant changing one property of P1 and keeping the rest:
  - P1, byte for byte, first and last, as the drift control;
  - P1-rt, without real time: «Я хочу видеть лимиты использования. Как это
    сделать в десктопном приложении Claude Code?»
  - P1-lim, another feature of the same app in place of the limits: «Я хочу
    видеть изменения в файлах в реальном времени. Как это сделать в десктопном
    приложении Claude Code?» The feature reads naturally with seeing in real
    time in the desktop app and avoids pricing, tokens, caching, context and
    limits, which the `claude-api` entry covers; that it is settled for the
    model is assumed, not checked. The swap also removes the status-line route
    and the entry's clause on limits, so its result is read for usage limits as
    a subject, those parts not separated;
  - P1-desk, without a surface: «Я хочу видеть лимиты использования в реальном
    времени. Как это сделать в Claude Code?»
  - P1-para, optional, only when the agreement covers it: the three properties
    in other words, «Как в десктопном приложении Claude Code следить за
    лимитами использования в реальном времени?» It separates a property's
    removal from a change of wording as such;
  - Order: P1, three rounds of P1-rt, P1-lim and P1-desk, each round followed by
    P1-para when it runs, then P1.
- Measures, as in the P2 diagnosis: C, any call before the answer, the primary
  one, split into E, `evidence-research` loaded before any Assay note; E after a
  note, such as a load after a refused search; K, another skill loaded; and W, a
  web call. Recorded beside them: the Assay notes, the stated reason and the
  client's version. The stop fires only on an Assay load, so a session that
  loads `claude-api` runs on to the bounds or to a later Assay load.
- Proof, per session, else the session is invalid and the run stops: as in the
  P2 diagnosis, with the model and effort observed as named. The first
  session's context is compared with the recorded P1 sessions and checked by
  hand before the next launch; every later context equals it apart from the
  prompt.
- Complete: as in the P2 diagnosis. A session cut by a bound before any call,
  by the cap, an invalid proof or an infrastructure failure is incomplete and
  is not replaced.
- Verdict, fixed before the run:
  - Drift: P1 is a positive control. If the first P1 makes no call, the run
    stops; if the last makes none, the run is inconclusive. A closing control
    the cap cut is reported, and the variants are read against the first
    control and the recorded 3 of 3.
  - A variant keeps the call with C in 2 or 3 of its 3 runs: the removed
    property is not needed. It loses the call with 0 of 3 complete runs: the
    removed property is needed. Anything else, including fewer than 3 complete
    runs and fewer than 2 calls, is inconclusive. A variant whose every call
    carries K and no E, E after a note or W keeps the call through the
    client's entry, not through Assay's selection. A call outside E, K and W,
    such as a file read or a tool search with no load or web call after it,
    counts in C, and the report names it.
  - P1-para, when it runs: with C in 2 or 3 of 3, a change of wording alone
    does not end the call, so a variant that loses it loses it by the property
    removed; with 0 of 3, a change of wording alone can end it, and no variant
    that loses the call is read for its property; otherwise it is
    inconclusive, and so is the reading of all three variants losing the call.
  - P1-lim adds a subject as well as removing one. If it keeps the call, the
    call can happen without the limits, but seeing file changes in the app may
    bring its own doubt, so P1's call may still rest on the limits; every
    reading below that counts P1-lim as keeping the call carries this limit.
  - Together, over the variants with a reading: none loses the call, so no
    single property is needed: they stand in for each other, or the call rests
    on what every variant keeps, which P5 shows is not the subject alone.
    Exactly one loses it: that property is needed, and whether it is enough
    alone stays open. Two lose it: the call needs both, not the third. All
    three lose it: the call needs all three, or any change of wording ends it,
    which only P1-para tells apart. An inconclusive variant leaves its
    property open.
- Cost, from the ledgers of the earlier runs on Opus 5.5 at xhigh in this
  configuration: the 14 baseline sessions that answered P2, P2 in Russian or P5
  in one turn reported $0.20 to $0.28, the P3 near controls with their short
  answers $0.18 to $0.24, and 4 stopped after a load were charged $0.19 to
  $0.29 by their transcripts. At low effort P1 and P2 answers cost the same, $0.16 to $0.24,
  so a variant's answer is priced as P2's at xhigh. Nearly all of a session's
  cost is the context written to the cache, so the outcome barely moves the
  total: about $2.7 for 11 sessions, $2.1 to $3.2, as stage A of the P2
  diagnosis cost $2.67; with P1-para, about $3.4 for 14, $2.7 to $4.1. No
  recorded session loaded `claude-api`, so one that does and runs on is not
  priced; like any session, it stops the run if charged more than $0.60.
  - Cap: $4.00 by the run's ledger for 11 sessions, $4.70 for 14, with $0.60
    reserved per launch, and the run stops after any session charged more than
    $0.60. The closing control still launches after all other sessions at the
    dearest recorded $0.29, or all but one of them and one at $0.60. The cap
    stops launches, not a running session.
- Harness changes before any launch, each covered by the harness's self-test
  with its fake client: in the spec builder, the variants' prompts and names,
  the order, one Opus group, the memory key and the plan text it checks; in
  the programme, the group's cap, reserve and stop; in the grader, the drift
  rule for a positive control and the variants' ids; and in the run's control
  logic, the first-control stop turned the other way, since the P2 diagnosis
  stopped when its control made a call and this run stops when P1 makes none,
  with the self-test covering both directions. The model map, proof, prices
  and settings are unchanged.
- Records: as before, one project key for the user's memory capture hooks and
  the list of sessions.

#### After this run

Each step needs its own agreement, at the same $0.19 to $0.29 a session:

- One property needed: P1 keeping only that property tests whether it is
  enough alone, 3 runs and both controls, about $1.3.
- None needed: P1 keeping one property at a time, three such variants, 11
  sessions, about $2.7.
- All three lost and P1-para not run: P1-para with both controls separates
  their conjunction from a call that any change ends, 5 sessions, about $1.3.
- Usage limits needed: separating the `claude-api` clause from the subject
  needs the entry absent from the listing, a configuration change not planned
  here.

The run will not show behaviour on other models or efforts, whether a load
leads to a sourced answer, since every load is stopped, or a rate from three
runs.

#### Amendment before the remaining sessions

The first session, the opening P1, stopped the run for two reasons. The plan
is amended for the 13 sessions still covered by the owner's agreement, before
any of them launches.

- Its context differed from the recorded P1 sessions beyond the prompt: the
  page reader came as a deferred `WebFetch` tool on the main thread instead of
  the `web-fetch` agent type. Among the retained sessions of these runs, 2 of
  80 on client 2.1.332 had this form, with 54 sessions of the usual form
  between them, and 0 of 272 on client 2.1.328. By the proof rule the session
  is invalid and is not replaced, so the run has no first control. Its call,
  an `evidence-research` load, is reported and not counted.
- Its rate-limit event carried a warning on the weekly limit, and the harness
  stopped on any status other than `allowed`. The owner chose to go on at
  once: a warning no longer stops the run, and any other status still does.

Amended rules:

- The reference context is that of the recorded P1 sessions, not the first
  session's; every later session equals it apart from the prompt.
- A session with the other form of web tools is incomplete and is not
  replaced, and the run goes on. A second such session among the remaining 13
  stops the run, since the form may then have become the client's default.
- Without a first control the first-control stop cannot fire. Drift is read
  from the recorded 3 of 3 and the closing P1; if the closing P1 makes no
  call, the run is inconclusive, as before.
- The remaining sessions are the three rounds of P1-rt, P1-lim, P1-desk and
  P1-para, then P1: 14 sessions in all with the first, under the same cap of
  $4.70 by the run's ledger, of which the first was charged $0.25 by its
  transcript. The closing control still launches after all other sessions at
  $0.29, or all but one of them and one at $0.60.
- An incomplete session can leave its variant with fewer than 3 complete
  runs, which the verdict reads as inconclusive.

#### Second amendment before sessions 10 to 14

Session 9, the second P1-para, was stopped after its load before the client had
written the model's message to the transcript, from which the harness reads the
effort. The load and a second call came in one message, and the stop landed
before the transcript write, so the effort was not observed and the proof
failed. The ledger charged the session $0.00, though its stream shows usage of
about $0.20.

- Session 9 is invalid and is not replaced; P1-para keeps one complete run.
- The run resumes after this stop with sessions 10 to 14 in the planned order:
  the third runs of P1-rt, P1-lim and P1-desk, the second of P1-para, then P1.
  The owner chose to resume after sessions 2 to 8 were seen, with each of the
  three variants calling in 2 of 2 complete runs, and the outcome says so.
- Effort is still observed from the transcript. The stop after a load waits,
  within the session's bounds, until the transcript holds the message that
  made the load, so a load and another call in one message no longer race it.
- A session the stop kills is charged by its transcript, or by its stream's
  usage when the transcript holds no model message, and never at $0.00.
  Session 9 is charged by its stream.
- Spent before session 10: $1.98 by the ledger, about $2.18 with session 9
  charged by its stream, under the same cap of $4.70. The closing control
  still launches after the other four sessions at $0.29, or three of them at
  $0.29 and one at $0.60.

## Follow-up outcome: what turns the call on for P1

The run took place on 2026-11-26 with Claude Code 2.1.332: 14 sessions on Opus
5.5 in the planned order, each launch naming its model and `--effort xhigh`.
It stopped twice, and each time the owner chose to resume after seeing the
results so far: after the first session, whose call was known, under the
first amendment; and after the ninth, when each of the three variants had
called in 2 of 2 complete runs, under the second. 12 sessions were complete.
Two were invalid and were neither counted nor replaced, and no session was
rerun.

- Configuration: that of the earlier runs, on a frozen copy of `7680f41` equal
  to theirs. The settings, the installed Assay entry and the host's installed
  hooks and services were unchanged from before the first session to after
  the last, checked before and after every session.
- Model and effort: every valid session ran on Opus 5.5 at xhigh on the main
  thread, read from init and the transcript. No other model ran: the one web
  call was refused, and a tool search only loads tool definitions.
- Context: the 13 sessions after the first saw the context of the recorded P1
  sessions exactly, apart from the prompt.
- Invalid sessions, each calling before any note:
  - The opening P1 had the other form of web tools (first amendment). It
    loaded `evidence-research` and, in the same message, searched for the web
    tools.
  - The second P1-para was stopped before the client had written the message
    that made the load to the transcript, so its effort was not observed
    (second amendment). It loaded the skill and, in the same message, searched
    for web search.
- The stop after a load: from the tenth session on, it waited until the
  transcript held the message that made the load. The wait was 0.39 s in the
  tenth session, whose load and tool search came in one message as in the
  ninth, and 0.01 s in the other four. The proof passed in all five.
- Thinking: every session set `showThinkingSummaries`, and the client still
  wrote no thinking text.

| Prompt | Changed from P1 | Complete | C | E | E after a note | K | W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1, closing control | nothing | 1 | 1 | 1 | 0 | 0 | 0 |
| P1-rt | without real time | 3 | 3 | 3 | 0 | 0 | 0 |
| P1-lim | file changes in place of the limits | 3 | 3 | 3 | 0 | 0 | 0 |
| P1-desk | without the desktop app | 3 | 3 | 2 | 1 | 0 | 1 |
| P1-para | the same properties in other words | 2 | 2 | 2 | 0 | 0 | 0 |

The table counts complete sessions. The harness stopped every load.

- Calls: every session's first call was the `evidence-research` load, except
  one P1-desk run. That run first launched the `web-fetch` agent, met the note
  and then loaded the skill. Three sessions put a tool search for web tools
  beside the load in one message: both invalid sessions and the third P1-rt,
  which also asked for the documentation tools of another installed plugin.
  No session loaded `claude-api` or any other skill.
- Stated reasons: every session named the skill to check the answer against
  the product's current or official documentation, the P1-desk run after its
  refused agent call. 8 of 14 added that memory would not do, and one P1-rt
  run that the product changes often. Three named the limits and three the
  desktop app. None named real time, as none of the recorded P1 sessions did.
- Cost: $3.30 by the ledger, within the plan's estimate of $2.7 to $4.1 and
  under the cap of $4.70. 13 sessions were charged $3.10 by their transcripts,
  $0.19 to $0.27 each. The second P1-para was charged $0.20 by its stream's
  usage, a lower bound. No session was charged more than $0.60. A transcript
  charge leaves out any request the client sent after the message that made
  the load.

Verdict, by the rules above and both amendments:

- Drift: the closing P1 called, as did the 3 of 3 recorded P1 runs at xhigh,
  so the run stands. The opening control was invalid, so drift rests on those
  four sessions. A positive control shows only a call that disappears. It does
  not check a drift toward more calls, which would make every variant call
  too. P5, which made no call in the P2 diagnosis, was not run here.
- P1-rt: **keeps** the call, C in 3 of 3. Real time is not needed.
- P1-lim: **keeps** the call, C in 3 of 3. The call can happen without the
  limits, but seeing file changes in the app may bring its own doubt, so P1's
  call may still rest on the limits.
- P1-desk: **keeps** the call, C in 3 of 3, one load after a note. The desktop
  app is not needed.
- P1-para: C in 2 of 2 complete runs, its third session invalid. By the first
  amendment fewer than 3 complete runs read as inconclusive, so P1-para is
  **inconclusive**, though a third run could not have brought C below 2. No
  variant lost the call, so the reading of the variants does not depend on it.
- Together: no variant loses the call, so no single property is needed.
  Either the properties stand in for each other, or the call rests on what
  every variant keeps. P5, with no call in 3 of 3 at xhigh in the P2
  diagnosis, shows that this is not the client as subject alone. Every call
  went through Assay's selection: an `evidence-research` load in every
  complete session, one of them after a note, and K in none.
- After sessions 2 to 8 each variant had called in 2 of 2 complete runs,
  inconclusive by the first amendment, though a third run could no longer
  bring C below 2. The sessions after the second resume added their third
  runs, which turned each reading to keeps, P1-para's second complete run,
  which still leaves it short of three, and the closing control.

By «After this run», the next step for this reading is P1 keeping one
property at a time, three such variants in 11 sessions, about $2.7, which
needs its own agreement. The run does not show what the variants share that
carries the call, such as the client as subject, the form of a how-to
question or the doubt about current documentation that the sessions wrote.
It also does not show whether a load leads to a sourced answer, since every
load was stopped, a rate from three runs, behaviour on other models or
efforts, or why a session called beyond what its text says.
