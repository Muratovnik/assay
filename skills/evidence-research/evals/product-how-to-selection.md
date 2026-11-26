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
