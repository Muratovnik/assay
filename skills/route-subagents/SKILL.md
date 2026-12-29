---
name: route-subagents
description: Prepare and route bounded Codex or Claude subagent packets after the user or an explicitly invoked workflow has already authorized delegation. Select client-native routes, ownership, isolation, return contracts, and oracles; parallelism alone is never permission to spawn.
license: MIT
metadata:
  assay-optional-skills: "code-change implementation-planning independent-audit skill-evaluation ui-delivery"
---

# Route subagents

Keep the primary session's model and effort unchanged. Select each child's
model and reasoning effort for its task and quota budget. A semantic profile
defines a capability boundary; it does not choose the child model or effort.

## Confirm authorization

This skill does not grant permission to delegate. Continue only when the user
explicitly requested subagents, delegation, or parallel agent work, granted a
standing authorization in the user's own instructions that apply across
projects, or explicitly invoked a workflow whose contract delegates work. A
standing authorization covers only the work its stated conditions describe. A
project instruction may narrow that authority but must not infer or broaden it.

Independent packets, multiple repositories, possible speedup, specialized
tools, and context isolation are decision inputs, not authorization. When the
request does not authorize delegation, keep the work in the primary task and do
not spawn.

Only the primary/root agent may spawn subagents. Every worker packet must say
that the worker must not spawn additional agents. The primary spawns any
reviewer, replacement, or repair worker directly; delegation is one level deep.
The primary holds the user's authorization, the route choice and acceptance; a
child launched by a worker would skip all three and inherit its launcher's
settings, and every extra layer adds cost and unchecked errors. A worker that
needs another agent names that step in its report. Some clients allow nesting
by default; the client references say how to stop it.

## Select a useful packet

Decide what to delegate and when before selecting its model. For an explicit
request to use subagents, or unclear work boundaries, read
[delegation planning](references/delegation-planning.md) before substantial solo
work. Do not leave useful delegation until the primary has already solved it.

Within already-authorized delegation:

1. Identify a checkable outcome and how the primary will use it, not a persona,
   file count or an arbitrary fraction of the task. The primary retains
   acceptance, shared decisions and integration. Before dividing a rendered
   view, settle the [shared outcome](references/packet-contracts.md#packets-for-interface-work).
   Before splitting, match the role's tools, file access, browser, language,
   limits and independence to the task. For images or audio check actual
   receipt on this route and client. Give a restricted reader the authorized
   text with its source and scope. Credit only what it received. If independent
   access to the original is required, verify that separately within the role.
   If unknown, start with the smallest useful part of the authorized work
   and confirm access before assigning the rest. On failure keep that part
   on a capable authorized path or mark it blocked. Never silently switch
   models or start a separate probe. For long recordings see
   [handling segments](references/packet-contracts.md#recordings).
2. Compare the benefit of independent progress, specialist evidence, context
   isolation or independent verification with briefing, coordination and repair.
   A sequential worker can be useful; parallelism is a separate decision.
3. Choose `local`, `delegate_now`, `delegate_after` with a concrete readiness
   trigger, or `blocked` with the missing capability. Use the existing plan when
   a record is needed; these are decision labels, not a new runtime schema.
4. Before dispatch, verify each material readiness trigger against its current
   source and consumer, using [delegation planning](references/delegation-planning.md).
   Prepare ready packets before doing their work locally. State what the primary
   retains while they run. Respect actual dependency, shared-state and budget
   limits; do not invent a fixed worker count or repeat the worker's assignment.
   A document that states facts for several workers, such as a product profile
   or a summary of earlier findings, is such a trigger: each of them copies its
   errors. Before the first launch check against the primary source the facts
   their conclusions will rest on, every "it has no such thing" first. Name it
   in each packet as a secondary source: its "absent" stays unverified until
   the worker searches the primary one. A shared brief that only gives
   instructions needs no such check.
5. Reconsider at newly ready dependencies, changed scope or evidence, an
   unexpected failure, and material verification. Do not replan after every tool
   call. Integrate and check results rather than counting launches as delivery.

An explicit request to use subagents calls for useful delegation when feasible,
not merely permission to consider it. Explain a genuine no-benefit or capability
limit instead of a ceremonial launch. If delegation is required, a later local
fallback in this skill does not override that requirement.

Read owner instructions and target state first. Give the outcome, sourced
premises, revision, minimum read scope, write ownership, dependencies and
exclusions. Preserve each distinct outcome's check through handoff.
Put the decision that cannot wait in the packet, with its source. For a review
of advice, include prior decisions that could change the recommendation, even
those the draft omits. For long reads check the actual returned sections and
recover only gaps. If a gap persists, change the slice or delivery method
before continuing.
Ask for source locations for independent observations, including limits on
successful results. A worker returns anything outside its ownership to the primary.
Name the skills the work needs, and for one outside Assay the absolute path of
its `SKILL.md` as your own skill list gives it now. The worker loads them before
the work and announces them once in its first message unless the packet fixes an
exact format. See [packet examples](references/packet-contracts.md).
Include failure and escalation conditions when relevant. For a long run name
what shows its end and its deadline. Do not compose the way to wait: the start
hook gives it, and without the hook you copy
[the client's line](references/packet-contracts.md#waiting-for-a-long-run). Each
event a worker waits through can wake the primary. A verified no-op may be
useful; distinguish it from an unperformed required change.

Keep shared decisions stable while dependents run. A local reversible choice
belongs to its worker; a change to another packet's interface, ownership,
source assumptions or external effects returns to the primary for replanning.
Workers must not spawn additional agents. The primary coordinates any repair
or reviewer directly within the existing authorization.

## Name each child

Name each child launched in the session by the subject of its task, in one to
three words, so the user and the primary can refer to it by a short handle that
says what it works on: `VS Code link`, `route report`. Name the subject, not the
action, which the class and the purpose already give. Words from a fixed list
told nothing about the task, and look-alike words such as `alfi` and `alfi2` read
as related work. No two launches of the session share a name: when two tasks
share a subject, add the aspect that tells them apart (`parser errors`,
`parser tests`). A name holds no comma and no dash set off by spaces: they
separate the names of a review's `REVIEWED` line and the name from the purpose.
A new launch, such as a reviewer or a replacement, takes a name of its own; a
child resumed for a correction keeps its name.

Put the name and the child's purpose in the spawn call's short label field, after
the class when a route table applies:
[Claude Code](references/claude-code-routing.md#route-table-launches),
[Codex](references/codex-routing.md#route-table-launches). Write the name and the
purpose in the user's language where the field allows it. Call the child by that
name whenever you speak of it to the user, and when the user names it, map the
name to the client's own agent identifier.

The name is a handle for one session. It says nothing about ability, model or
authority, which stay with the class and the profile. Another session may give the
same name to other work, so a record that outlives the session names the work
instead.

## Choose model and effort for the task

Preserve a model or effort the user explicitly chose for a child; with a route
table, the [route table reference](references/route-table.md#using-the-table)
says how to launch it. The primary's
settings are not an implicit choice for its children, and a profile remains a
capability boundary, not a model selection. `routing_status` reports the
configured route table and `pipeline.mode`.

### Route table (default)

When the owner configured a [route table](references/route-table.md), each child
launches with the model and effort of its task class. First decide whether
delegating beats doing the work locally: one dependent chain that fits the
primary's context is usually cheaper done there. Then:

1. Read the classes from `routing_status`, or from a refusal that lists them.
2. Choose the class whose description fits the packet's work, not the class
   whose pair you already chose. A stronger class chosen "to be safe" is the
   inheritance the table exists to remove; when two classes fit, take the less
   demanding one. When no class fits, keep the work local or ask the owner for
   a class.
3. Pass that class's model and effort in the spawn call itself and declare the
   class in the call's label field, as the client reference describes. Never
   rely on inherited or default settings.

The Assay hook refuses a launch that does not follow its declared class, or
whose pair inheritance or an environment override would replace. Correct the
class or the pair; do not route around a refusal through another tool, provider
or local fallback presented as delegation.

Without a table, name both a model and an effort in every launch, chosen for the
task and the quota budget, and state the reason in one line; the Claude hook
refuses a launch that does not name both. Suggest that the owner configure a table.
Do not average unrelated benchmark scores, borrow another test's costs or treat
API prices as subscription quota.

If routing is rejected, unavailable or fails, or a subscription or rate limit
stops a worker, read
[routing failure](references/routing-failure.md) before any launch. A failure
does not justify inheriting the primary's model or maximum effort. Respect the
denied operation.

The [benchmark evidence service](references/benchmark-routing.md) keeps
`get_routing_context` and source refresh for building and reviewing the table.

### Record the outcome

Record the class and its pair with the launch, and the task-based reason for the
class. Distinguish the requested pair, admission and what ran. Match runtime
evidence to this worker's first turn. Leave unobserved settings unknown even
when another launch resolved the same alias. If the client cannot express the pair, use a supported
route or keep the work local and disclose the limitation. Setup failure is not
automatic model escalation. Include coordination, verification and retries in
completed-task cost. Keep the primary's model and global client configuration
unchanged.

When a child's result needed rework at a stronger pair, say so in the outcome;
repeated rework in one class is the owner's signal to review that class. Before
dispatching an evidence-reviewer, give its packet the review inputs that
[review and continuity](references/review-and-continuity.md) requires; a
suitable pair does not make the assignment ready.

## Use the native client

Read only the matching mechanics when needed:

- [Codex](references/codex-routing.md): route-table launches, context
  inheritance, role selection and waits.
- [Claude Code](references/claude-code-routing.md): route-table launches, native
  agents, isolation and observed alias resolutions.

Use only roles, model names, effort levels and isolation modes exposed by the
active client. A profile defines permissions and purpose; its name does not
prove which model, context or sandbox actually ran. A routed launch names both
its model and its effort; with a route table the Assay hook checks Claude and
Codex launches against their declared class.

## Match detail to the boundary

| Boundary | Read when needed |
| --- | --- |
| Delegated writes, shared state or integration across roots | [Writing and integration](references/writing-and-integration.md) |
| Acceptance, decision or premise review, or finding repair | [Review and continuity](references/review-and-continuity.md) |
| Complex packet, multiple dependencies or a durable handoff | [Packet examples](references/packet-contracts.md) |
| A packet that changes or reviews a rendered interface | [Interface packets](references/packet-contracts.md#packets-for-interface-work); for its review also [Review and continuity](references/review-and-continuity.md#review-an-interface-change) |
| Completion, no-op, failure or repair classification | [Outcomes](references/outcome-and-repair-contracts.md) |
| An unfamiliar split of the work | The relevant pattern in [delegation patterns](references/delegation-patterns.md) |
| A model or client upgrade changes a routing assumption, or vendor advice conflicts across routes | [Model guidance](references/model-guidance.md) |
| A model missing from routing evidence, publisher names unlike native IDs, or a source adapter to maintain | [Benchmark refresh](references/benchmark-refresh.md) |

A simple advisory question needs its question, evidence boundary, authority and
useful return; no repository-wide inventory, interface-version ceremony or
full delivery review is implied. References add only the relevant guarantees.

## Verify and finish

Before the **first dependent action**, compare the original requirement and
updates, the worker's reply with its caveats, and the actual version the
recipient will use. Check permissions and evidence for that action. Treat
early messages as provisional. Inspect a draft while checks run, but defer
any decision that needs their result. For a finite job obtain completion,
failure or explicit handoff to a named owner. For a service verify readiness.

Pass these limits along with the result. Check which version the recipient
used and what they did next. On correction identify the superseded version,
notify affected recipients and recheck dependent decisions already taken.
After cancellation, resumption or a change of client,
[recover the exact work](references/review-and-continuity.md#resume-the-exact-work)
before relying on earlier results.

Before shortening returns or sending a repair, the primary
[matches inputs to decisions](../implementation-planning/references/reconcile-inputs.md).
Compare every available original reply with the handoff, including caveats under
`ship` and outside required fixes. Keep unmatched effects open even if the
review chain is complete.

Where writers touched different paths to the same decision, compare the
integrated implementations even after a clean merge. Resolve repeated policy
or check required agreement across independent implementations. The primary
does this once across packets.

Inspect the returned artifact and decisive evidence. A fluent response, process
exit or task launch does not establish delivery. Recheck affected acceptance
conditions in the integrated result. Reuse valid receipts; run stateful full
gates in the owning primary task, once per stable candidate unless changes
invalidate coverage. A reviewer follows its declared stricter tool boundary.

Use event-driven waits and stable task identities. Send a focused repair delta
for new evidence; do not repeatedly poll unchanged state, restart a silent
worker or repeat an identical prompt to obtain a preferred verdict. Keep logs
addressable outside the main context and return material deltas with pointers.

Before the final handoff, reconcile the requested result, owned changes,
unresolved evidence and live workers/resources. Release only task-owned
resources whose identity is known, after preserving needed work and evidence.
For a restart, record a compact checkpoint in the existing owner task/memory
system; a normal run needs no extra ledger or orchestration runtime.

The retired `orchestrated-delivery` entry point's integration and review
guarantees live in these conditional references. Its old name is historical;
loading this skill or quoting the old workflow does not authorize delegation.
Evaluation inputs under `evals/` are for method maintenance, not live task input.
