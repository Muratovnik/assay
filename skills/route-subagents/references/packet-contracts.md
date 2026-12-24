# Assignment packet examples

These examples describe the assignment sent by the primary to a worker. Their
layout is optional: use the fields that control the actual boundary. An advisory
question can be a short paragraph; complex writers and reviews benefit from an
explicit record. The worker's final result follows the separate
[required result template](outcome-and-repair-contracts.md#required-result-packet).

## Contents

- [Fields](#fields)
- [Skills and authority](#skills-and-authority)
- [Recordings](#recordings)
- [Returns](#returns)
- [Waiting for a long run](#waiting-for-a-long-run)
- [Resumed, review and repair packets](#resumed-review-and-repair-packets)
- [Packets for interface work](#packets-for-interface-work)

## Fields

```text
Outcome / question and original objective:
Premises the work stands on, each with file:line or marked inferred:
Delegation purpose and expected use of the result:
Why delegate now; dependency or reconsideration trigger when deferred:
Primary-owned work while this runs (or why sequential isolation is useful):
Expected effect: change_required | no_change_acceptable | read_only_finding
Relevant root, base or snapshot, owned dirty inputs:
Project rule files to follow, by path; limits added beyond them, with reasons:
Selected model and reasoning effort, brief task/quota rationale:
Assay skills the work needs (or none), loaded before the work:
Read scope, owned paths/hunks and runtime write set:
Shared decisions, dependencies and reserved generated outputs:
Acceptance evidence and the check level the worker runs:
Excluded actions and escalation conditions:
Useful return and evidence pointers:
Return budget, where details and long command output go:
```

These are assignment/plan notes, not additional routing API parameters. Follow
[delegation planning](delegation-planning.md) when the split or timing is unclear.
Finalize relevant notes in the execution prompt before preparing the route;
never append them to an already authorized immutable launch input.

A premise is what the packet states as fact and the work depends on: what the
product or component is for, which behaviour is intended, what an earlier step
established. Give each its source, a file and line, or mark it `inferred`. A
worker does not question the packet's facts, so a wrong one is copied into the
work and into every later packet: in one project a wrong statement of the
product's purpose went into 11 packets. A document an agent wrote for the task
is no such source by itself: name what its facts were checked against, or mark
them `inferred`.

Name the project's rule files the work follows, such as the repository's
`AGENTS.md` or a shared brief, by path, and do not retell their commands or
limits: a retelling drifts from its source, and the worker acts on the
retelling. In one project five packets in two days restated a rule wrongly,
among them an older interpreter version, a lock the rule had lifted for a
targeted run and a commit of generated output the rule excludes. A limit the
packet adds beyond a rule is stated as an override the packet chose, with the
reason. The worker does not read this skill, so the packet also says that where
it and a named rule file still disagree, the rule file wins and the worker names
the disagreement in its report.

Name the check level the worker runs by the project's "Checks" section, usually
`handoff`, and the evidence that accepts the work, not a list of checks it may
run. The primary runs `integration` once, on the integrated result.

## Skills and authority

Name the Assay skills by the packet's own work, not the primary's: a code
worker gets `code-change`, a reviewer `independent-audit`, a test writer
`test-writing`, an interface worker `ui-delivery` with the procedures
[below](#packets-for-interface-work). A worker starts with none of the
primary's loaded skills or its per-request skill check, so a packet without them
leaves the method to chance.
The worker loads the named skills and any others its assignment needs. Where
the start hook is absent, give the worker the same instruction in the packet.
Give a skill from any other source by the absolute path of its `SKILL.md`,
copied from the primary's skill list with its root alias expanded, when the
packet is written: a version in the path goes stale with the next update. A
worker given only the name tried folders that did not hold the skill in each of
three recorded cases. Do not paste the skill's text instead: it costs its length
in every packet and leaves out the references it links to.
Open the first message with one sentence such as “Using `assay:code-change`
to patch the parser.” Omit it for an exact output format or when no skill
applies. Do not repeat it in the report.

Record model and effort with the launch even when inheritance implements the
selection; no model matrix is needed. Explain ordered implementation steps only
when their order matters.
Distinguish decisions the worker must preserve from local choices it can make.
The worker must not spawn additional agents or change task/memory coordination
state; the primary owns those decisions. Write ownership alone grants no
publication, installation or external-action authority.

Name a scratch directory of its own for every worker that may create files, a
read-only one included: downloaded sources and probe scripts are files too. Put
the child's name in the path, such as `tmp/<task>/<child name>/`, and have the
worker remove only that directory. Two workers left to choose picked the same
path, and the first to finish deleted the other's files.

## Recordings

Split at changes of subject and overlap the transition. Return time ranges,
key moments, disputed passages and any holes. Check joins and match speech
to the action on the same object. Treat times as approximate. A nearby
frame from another record cannot establish the target. Preserve retractions,
qualifications and criticism within praise. Resolve a dispute with the
smallest passage that includes the decision and what followed.

## Returns

Use the result template to report the typed outcome, delivery evidence,
executed checks, source identity and unresolved issues.
Report incidental effects instead of asserting unchanged state from final
file hashes alone. A stopped process and a successful assignment are different.

Keep returns compact enough for their named consumer: result, changed boundary,
decisive evidence pointers, unresolved assumptions and next dependency. Retain
large logs in the permitted evidence location instead of forwarding them through
every packet. The worker does not read this skill, so the packet states the
budget: by default about 1,500 tokens for the final message, which carries the
findings, with longer detail in a file in the permitted evidence location that
the return names. The packet has that file named for its content, not as a report
or summary, because some clients refuse a worker's file named that way; see
[Claude Code](claude-code-routing.md#files-a-subagent-writes). The primary
reads that file only when a decision needs it, and asks for a longer return when
the decision depends on it.

The packet names the report's language as well, English unless its consumer needs
another. What the worker
delivers for people, such as documents, UI text, commits or translations, keeps
its readers' language. Where the Assay hooks run, every worker is told both
defaults at its start, so a packet names a language or a budget only to set
another.

The packet also tells the worker to send long command output, such as a build,
test run or log read, to a file and keep only the lines it acts on: a worker
re-reads everything in its context on every call.

## Waiting for a long run

When the worker will wait for a long run, such as a build, a test round or a
benchmark, the packet tells it how to wait. Some clients wake the primary every
time a background worker stops while its own work still runs, so each event the
worker waits through costs a primary turn. The worker therefore waits for the
events it acts on: the run's end, whether success, failure or a deadline, and
not a stream of progress lines. A worker that acts on each event, for example by
stopping a run at its first failure, keeps a stream filtered to those events. It
hands back only when the work is done. Where the client lets a worker wait
inside its own turn, the packet gives that wait, its limit and what the worker
does past it; a periodic wake costs a primary turn each time. The worker does
not read this skill, so the packet states the
instruction; the line to copy, the client mechanics and the cache trade-off are
in [Claude Code](claude-code-routing.md#waiting-inside-a-background-worker).

## Resumed, review and repair packets

For an interrupted or resumed assignment, use
[planning continuation](../../implementation-planning/references/continuation.md)
to reconcile current bytes, completed effects and present authority before replay.

For review add the role-required mode, original brief, frozen contracts,
candidate identity, scoped risk and receipts for primary-owned stateful gates,
and ask for the files, hunks and receipts the reviewer actually read; the
[result rules](outcome-and-repair-contracts.md#required-result-packet) say how a
no-finding return without them counts. Repeat the premises of the judged work
and ask, as the review's first item, which of them are wrong, unsupported by
their source or only inferred, and which of its conclusions rest on one that
fails. Do not supply the preferred verdict. For
an acceptance review also ask for the
[verdict lines](review-and-continuity.md#state-the-verdict-on-its-own-lines), and
name in the packet the launches whose work is judged and, when it reviews a
repair, the earlier review. For a finding repair send its location,
observed/required behavior, affected diff and named control, preserving the
unchanged authority and contracts.

## Packets for interface work

Before assigning separate parts, the primary walks one task through the
[combined view](../../ui-delivery/references/workspace-consistency.md#follow-consumers-and-entry-paths).
Give affected implementers the same outcome across the boundary, including
what each action leaves unchanged. The primary checks it on the assembled
result. For a reviewer, hold the expected answer and known examples until
after the [first reading](review-and-continuity.md#review-an-interface-change).

A packet that changes a rendered interface names `ui-delivery` and fills in
every key below. Quote reported symptoms verbatim. Keep each distinct
[outcome and example](../../ui-delivery/references/user-remarks.md#preserve-the-observation)
with its check, even when assigning a group. For new work, start from the
user's task. Include the relevant evidence or a precise accessible pointer.

```text
UI check:
- procedures: <rows of the ui-delivery routing table this work needs>
- matrix: <path to the product's measurement matrix file> | widths <…>; states <…>; data <worst-case source>
- class: <defect class and the consumers it reaches> | new screen
- outcome: <state, what the user must distinguish, how a partial fix would fail>
```

- `procedures`: the
  [routing table](../../ui-delivery/SKILL.md#select-a-thematic-procedure) rows
  of the task and of each symptom the complaint names, such as a hanging second
  line, a ring left after a click or a list that blinks on refresh. The worker may
  open others its work needs.
- `matrix`: the product's
  [measurement matrix](../../ui-delivery/references/browser-checks.md#walk-the-measurement-matrix),
  in whose cells the worker
  [measures](../../ui-delivery/references/visual-judgment.md#measure-alignment-instead-of-judging-a-screenshot)
  values per width and state; its self-judged screenshot establishes no
  alignment.
- `class`: as the skill's
  [class closure](../../ui-delivery/references/user-remarks.md#close-the-defect-class) closes one.
  For a shared component or layout rule, list its consumers and have the worker
  compare base and result across the variants a reviewer will try, not only the
  named ones: the widths between them, each locale, pointer and keyboard,
  long and short content.

- `outcome`: repeat for distinct outcomes. For example, staying within the
  viewport can pass while a warning appears to describe the wrong row.

The worker's regression test must fail on the base. In one owner's week, 12 of 21
failed first reviews rested on a defect the worker's own check could not see;
the failing share was 13 of 18 before packets asked for such a test and 8 of 27
after: an uncontrolled association, not a measured effect.

A packet without an interface follows only the rules above. For an interface
review put the task questions and whole view first. Supply answer-bearing
evidence for the second reading as described in
[review and continuity](review-and-continuity.md#review-an-interface-change).
