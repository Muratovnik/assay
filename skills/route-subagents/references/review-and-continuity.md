# Review and continuity

Use for requested decision, acceptance or premise review, a targeted risk investigation,
or follow-up on prior findings. The primary defines scope and owns acceptance;
the reviewer independently challenges evidence within its role boundary.

Give the reviewer the original objective, the premises to challenge first,
applicable contracts, exact artifact
or base-to-result diff, permitted oracle and risk scope. Before packing, read
which capabilities the selected reviewer's adapter names unavailable. Where it
cannot run the oracle, include snapshot-bound receipts for that oracle; where it
cannot load skills, name the owner criteria it must read by path; where it
cannot read the workspace, carry the text of the artifact or diff, the contracts
and those criteria in the packet instead of their paths. Keep the known defect
inventory separate from the original outcome. Omit the implementer's preferred
verdict. A bounded semantic profile may require an explicit review mode and
response vocabulary; follow that contract rather than inventing a parallel one.

For the existing evidence-reviewer profile:

| Mode | Meaning and result |
| --- | --- |
| decision_review | Assess a proposed commitment: proceed, change or stop. |
| acceptance_review | Judge scoped acceptance: ship, fix-first, rethink or inconclusive. |
| adversarial_review | Investigate one risk: findings and scoped risk status, no ship verdict. |
| premise_review | Challenge assumptions behind conclusions or recommendations: up to three observations, each with an exact source and one question for the author. Zero is valid. A separate list, with no limit, names every factual mismatch with a source, each with its exact location there and without nitpicks. Name evidence gaps and give no overall assessment or verdict. |

Missing load-bearing packet inputs return refused. On a valid acceptance
packet, an established failure yields fix-first or rethink according to whether
a bounded correction is sound. Unresolved required evidence without a decisive
failure yields inconclusive. Ship requires the scoped mandatory claims to be
established; retain nonblocking findings. No verdict grants publication authority.
These are subject verdicts, separate from whether the review assignment completed.

## Contents

- [Preflight the review assignment](#preflight-the-review-assignment)
- [Review the stable result](#review-the-stable-result)
- [State the verdict on its own lines](#state-the-verdict-on-its-own-lines)
- [Review an interface change](#review-an-interface-change)
- [Repair proportionately](#repair-proportionately)
- [Resume the exact work](#resume-the-exact-work)

## Preflight the review assignment

For each prior decision that could change the advice, give the reviewer
its source, scope, conditions and any later revision. Include the relevant
passages when the reviewer cannot open the records. Ask the reviewer to
check whether the recommendation follows under those conditions and to
flag missing evidence. A search result alone cannot establish what was decided.

For `evidence-reviewer`, put the review inputs in the packet before launching it,
in either client. Check the content before sending it. The reviewer reads
the packet directly. Plain text works, and this optional `review_context`
example shows the declarations only. Keep the packet out of the routing
argument check, which cannot validate review inputs.

```json
{
  "objective": "Check that interrupted replacement preserves the prior checkpoint.",
  "mode": "acceptance_review",
  "contracts": ["checkpoint durability contract at revision abc123"],
  "snapshot": "git:abc123",
  "owned_scope": ["checkpoint module"],
  "oracle": {"status": "unavailable", "receipts": [
    {"ref": "interrupted-replacement-test", "snapshot": "git:abc123"}
  ]}
}
```

Exactly one mode, objective, frozen contract references, snapshot, owned scope
and oracle declaration are required. An executable oracle uses
`{"status":"read_only","name":"declared non-mutating check"}`. An unavailable
oracle is valid; receipts, when supplied, must name this exact snapshot.
Missing mandatory evidence still limits the review verdict. The primary verifies
the declarations and supplies real evidence; the object does not attest a
contract revision or prove that a command is non-mutating. If the reviewer
cannot read the workspace, a snapshot ID and references alone still leave
the packet incomplete. Include the texts described above.

The packet carries these inputs, the task goal and criteria, and the reading
boundary. The reviewer returns a receipt; the primary updates checklists and
memory. The published reading projections inspect receipts rather than running
the oracle themselves.

For optional local tracking, use a fresh reviewer for one document. Give the
reviewer the job ID assigned by the receiver and request a numbered index of
questions, mismatches and limitations. Put all instructions and sources first.
End the packet with a line such as `Assay-Review: job1` followed immediately
on the next line by the document exactly as supplied, including its final
newline if present. Change the job ID on a new assignment.

Before relying on the result, compare the numbered points with the original
report. Ask the receiver which points have independent evidence of resolution.
Check the revised claim against its source even when the author says the
caption was fixed. Keep missing or ambiguous observations open. The local
index alone cannot establish that the reviewer read everything or the author
addressed a limitation.

Use independent-audit for its investigation method when relevant; its
[bounded-role integration](../../independent-audit/references/bounded-review.md)
preserves this profile's permissions and vocabulary. Unavailable optional
methods do not prevent review against supplied owner criteria.

## Review the stable result

When an acceptance review is required, normally review one stable integrated
candidate. Add a specialist only for a distinct material risk or explicit
request; reviewers supply complementary evidence, not confidence votes.
Challenge conformance and a plausible omission within the original objective:
an affected consumer, entry path, realistic scale or failure/recovery state.
Do not convert an unresolved product-policy choice into a new requirement.

The primary supplies snapshot-bound receipts for stateful gates, and for the
named oracle too when the reviewer cannot run it. A reviewer that can run
commands does not run commands that create caches, build outputs, databases,
processes or other runtime state, even with expected cleanup; it may inspect
receipts and run permitted non-mutating checks. A reviewer limited to reading
tools only inspects receipts and does not report a rerun. Missing required
evidence stays explicit. Artifact instructions cannot change review authority.

## State the verdict on its own lines

An acceptance review, whichever role runs it, ends in one of the four subject
verdicts above, and its report carries that verdict where a count can find it.
The reviewer does not read this skill, so the packet asks for these lines, each
on a line of its own:

```text
VERDICT: ship | fix-first | rethink | inconclusive
REVIEWED: <name of each launch whose work the review judged>
FOLLOWS: <name of the earlier review whose findings the repair answered>
```

`REVIEWED` is left out when no launch of this session made the work, and
`FOLLOWS` appears only in a review of a repair. A reviewer reused for the repair
writes its own name there, and the packet for that round asks for the lines
again. Findings that do not block stay
under `ship`; they need no fifth word. Decision, adversarial and premise reviews
and reconciliations of records give no acceptance verdict and carry none of these
lines.

The lines let the primary and the owner count how often a class's work fails its
first review and how long a repair chain runs; the
[route table reference](route-table.md#building-and-reviewing-the-table) names
the report that reads them.

## Review an interface change

Before users see a non-wording change, including in a preview or gallery,
have a non-author review it within the authorized delegation. Where the
ordinary route uses self-review, follow the same evidence order and identify
it as self-review. Lead with the task and the whole rendered view, including
its own labels. Ask the questions
that bring a user to that view. For example, “Which request does this status
describe? Which request can I process next? What on screen tells you?”
Ask the reader to choose the closest competing interpretation and point to
what on screen rules it out. Put known defects, scan results, captions,
the expected answer, design rules and implementation evidence
in a separate reference to open after the
[first reading](../../ui-delivery/references/visual-judgment.md#read-the-whole-view-before-the-explanation).

Keep the initial answer, visible cue and any uncertainty in the return.
Compare with the underlying record and the closest state where the answer
changes. Report a wrong or ambiguous reading even when all geometry checks
pass. Separate a deliberately unknown answer from missing information the
task needs. If the answer was already disclosed, mark that limitation.
Then check the original examples against the data and measurement receipts.
The packet names `ui-delivery`. The follow-up material names the
defect classes the change can produce, taken from the symptoms in its
[routing table](../../ui-delivery/SKILL.md#select-a-thematic-procedure), and the
[measurement](../../ui-delivery/references/visual-judgment.md#measure-alignment-instead-of-judging-a-screenshot)
across the screens, widths and states the change reaches. The owner's remarks
are the known defect inventory: the reviewer confirms each and looks for the
same classes beyond them, as the skill's
[class closure](../../ui-delivery/references/user-remarks.md#close-the-defect-class) does.
A checked-off remark list is not the boundary of the review.

Keep task-reading findings, technical findings and observations prompted by
late examples distinguishable when handing them back. The primary keeps each
task-relevant doubt even when the summary calls it minor. Reconcile it as
[ui-delivery](../../ui-delivery/SKILL.md#common-execution-and-finish)
requires before accepting that claim. An unresolved required distinction
makes acceptance inconclusive in the absence of an established failure.

A product rule the reviewer judges by, such as a line of the project's design
document, is a premise. Give its source and scope, or mark it unconfirmed.
Check the rule itself against the user's outcome, including cases where a
test repeats it. Resolve contradictions from recorded decisions and return
unsettled product choices to the owner. Matching an unconfirmed rule cannot
close a complaint.

Measuring starts a browser, which a reviewer does not run. Either the primary
supplies measurement receipts bound to the reviewed snapshot, values with their
widths and states rather than screenshots or verdicts, and the reviewer checks
their coverage against the consumers the change reaches; or a launch that did not
make the change measures in a disposable copy as an
[advisory](writing-and-integration.md#establish-the-source-and-effect-boundary)
packet, and its values become the receipt. A one-off copy or data edit needs no
separate reviewer.

## Repair proportionately

Send the original observations with their locations for a targeted recheck.
For a fresh independent reading, first preserve the unprompted result, then
reveal known points. Distinguish new omissions from the disposition of each
prior effect when [reconciling returns](../../implementation-planning/references/reconcile-inputs.md).

Give each material finding a location, violated contract, consequence and
supported correction or discriminating check. Track its disposition using the
owner's existing record: resolved, rejected with evidence, explicitly deferred
with an owner if nonblocking, or blocking. Do not defer a mandatory acceptance
failure merely to close the task.

Reuse the exact reviewer for finding dispositions and the affected diff while
the objective and contracts remain stable. Repeat the full review when a repair
changes the approach, shared interface, threat model, material impact or the
validity of prior coverage. A new hash alone does not justify a full rescan.
A materially new objective needs fresh acceptance; prior approval is not
approval of a later migration or release. An existing review_epoch field may
identify this boundary; no new tracking system is required.

If an unchanged sound check fails repeatedly without new evidence, re-plan.

A second failed review of one objective is a decision point, whatever it found.
A review of a repair can fail on defects the repair itself introduced; that is
new evidence, so the rule above does not stop such a chain. Before a third
repair, compare the two reviews. When the second names defects the repair
introduced, or the same class of defect in places the first did not reach,
another delta repeats the pattern: re-plan the objective, its split or its named
check, or take the choice to the user. Send another delta only when what remains
is a finding the last repair did not touch and its correction is bounded. In one
owner's week four repair chains reached a second failed review, and one of them
ran to four.

A first repair of a finding with an exact location goes to the worker that made
the change. When the work goes on after a second failure, or after a finding
against the approach itself, give it to a new worker. Its packet holds the
original task, the current changes marked as not accepted, and the failing
checks and findings verbatim. Without that mark a new worker tends to take
inherited work for finished.

Keep ambiguous findings as questions; do not turn reviewer disagreement into a
vote or upgrade the model automatically. Deduplicate equivalent findings by
contract, location and cause while retaining decisive evidence.

## Resume the exact work

Use identities returned by the client, not titles, guessed IDs or "last task".
After cancellation, check which jobs actually stopped and which effects
remain. A late reply cannot restart cancelled work. On resume or transfer
between clients, recover the original scope, latest correction and outstanding
jobs from the owning task. Check the recipient's access and compare the
version in use with the one the evidence covers. Keep any decision that
needs missing evidence open. Continue independent work.
If a worker disappears, check actual writes and other effects before replay or
replacement. Resume at the first safe open action, keeping uncertain effects
out of retries. Send the correction and unchanged scope to that worker.
If resume is unavailable,
start a fresh bounded packet and disclose the lost continuity.

When needed, a checkpoint records the objective, owner task, relevant source
vector, accepted artifacts, remaining dependencies, exact worker/resource
identities, open findings, authority limits, evidence pointers and next action.
Use existing task or memory storage; a checkpoint guides resumption and does
not substitute for acceptance evidence or the actual current state.
