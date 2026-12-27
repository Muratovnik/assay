---
name: research-driven-change
description: Coordinate research-backed changes across requested stages, from comparing existing solutions and choosing an approach to planning, implementation, review and delivery. Use for multi-stage research-to-change work or resuming that cycle; skip idea-only discussion (critical-discussion), isolated research, routine edits and standalone skill assessments or read-only audits.
license: MIT
metadata:
  assay-optional-skills: "code-change critical-discussion evidence-research implementation-planning independent-audit route-subagents skill-evaluation software-architecture technical-writing test-audit test-writing text-writing ui-delivery"
---

# Research-driven change

Carry the requested outcome across methods without losing why a change is needed,
what supports it or what was actually delivered. Own the transitions and the
end-to-end account, not another research method, planner, executor or task store.
A stage can conclude that retaining the existing solution is justified.

## Locate this request in the work

Recover the selected subject, outcome, constraints, available prior decisions and
requested endpoint: decision, plan, local change, published proposal or checked
revision. Enter at the first unresolved dependency, not always at research. A
plan-only request stops at its plan; a request for implementation and a pull
request does not end with research or an intention to publish. Discussing an
idea before any change is requested belongs to
[critical discussion](../critical-discussion/SKILL.md).

Use the existing owning plan, issue or authorized notes. A short task can keep its
account in chat. For interrupted work, changed subjects or authority, the
[planning continuation method](../implementation-planning/references/continuation.md#reconcile-before-continuing)
reconciles the record with the current artifact and decides which prior evidence
still applies; enter at what then remains unresolved.

Distinguish readiness, authorization and available capability. This skill supplies
no permission to write, delegate, install, publish, merge or release. Apply the
current request and owner rules; do not add approval gates to already authorized
work. An explicitly selected workflow remains in charge: contribute missing
criteria inside it rather than starting a competing process.

## Connect results, not ritual stages

Before reducing feedback, revising a scenario, changing stages or delivering,
the recipient [checks original inputs against decisions](../implementation-planning/references/reconcile-inputs.md).
Reuse that comparison while current, including which messages the request covers.
Even working alone, keep an observed obstacle open if a new path only bypasses
it. Carry limits on favorable evidence into the delivered claim.

At each transition carry the decision, evidence pointer, remaining gap and
authorized next effect. Reuse an accepted result while its inputs and scope
hold. Recheck affected claims and any checks the owner requires. Consult the
matching [stage handoff](references/stage-handoffs.md) for an unclear transition
and [evidence to change](references/evidence-to-change.md) when tracing a
decision through implementation and delivery.

Select only methods whose decisions matter:

| Decision within the active work | Criteria owner |
| --- | --- |
| Unresolved substantive comparison, sources or research sufficiency | [Evidence research](../evidence-research/SKILL.md) |
| Plan, dependencies, acceptance, contract changes or continuation | [Implementation planning](../implementation-planning/SKILL.md) |
| System boundaries, contracts or placement | [Software architecture](../software-architecture/SKILL.md) |
| Authorized changes to executable code or tooling | [Code change](../code-change/SKILL.md) |
| A skill's behavior, transfer or comparative evaluation | [Skill evaluation](../skill-evaluation/SKILL.md) |
| Documentation, README or repository/package descriptions produced during the work | [Technical writing](../technical-writing/SKILL.md), before composing or reviewing that artifact |
| Ordinary messages, articles or other prose requested within the work | [Text writing](../text-writing/SKILL.md) |
| UI behavior or design artifacts | [UI delivery](../ui-delivery/SKILL.md) |
| Test design or a claim about an existing check | [Test writing](../test-writing/SKILL.md) / [test audit](../test-audit/SKILL.md) |
| A requested audit conclusion | [Independent audit](../independent-audit/SKILL.md) |

Use the relevant section once for the pending decision. A link alone starts
no new workflow. Reuse unchanged criteria in context. A prose edit in a Git
repository can stay a prose edit.
Delegation is optional; only after it is authorized use the existing
[route-subagents](../route-subagents/SKILL.md) policy and available client tools.
An unavailable optional method is an evidence limit, not permission to install it.

## Review, deliver and close the actual request

For feedback, verification drift or publication use
[review and delivery](references/review-and-delivery.md). Validate a finding and
return to the responsible decision, implementation or check. Do not restart every
stage or accept review advice mechanically.

Report the attained endpoint against the request, its exact subject/revision,
applicable evidence and remaining work. Changed, checked, published, CI-complete,
reviewed and merged are different claims. A blocked effect leaves that part open;
continue useful authorized work without silently substituting a different outcome.
No mandatory learning document or new global rule follows from a completed task.

`evals/` contains evaluator inputs, grading criteria and the maintainers' research
provenance; never read it while executing a user's change.
