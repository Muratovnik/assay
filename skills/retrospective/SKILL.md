---
name: retrospective
description: Review a period of agent work for recurring friction, reconcile it with the rules already in force and propose evidence-backed, owner-routed changes for the user to decide. Use on an explicit retrospective, reflection or lessons-review request, including a review of stored memory; skip single-incident debugging, diagnosing one skill's behavior, usage statistics and routine note-taking.
license: MIT
metadata:
  assay-optional-skills: "evidence-research implementation-planning skill-evaluation"
---

# Retrospective

Turn a bounded period of work into decisions the user can accept or reject, each
tied to records of what actually happened. This is a review method, not a store,
scheduler, hook or memory service. It changes nothing until the user decides.

## Frame the review

Run only on an explicit request. Establish the period, the projects or scope, the
evidence sources the user permits and a reading budget. Locate the previous
retrospective's decisions if the owner keeps them, usually in their planning item
or the record they name. State what is out of scope rather than silently sampling
it away. A review the user scopes to stored memory or lessons uses
[memory retrospective](references/memory-retrospective.md).

## Gather external evidence

Build candidates from signals outside the model's own reasoning: user
corrections and redirects, abandoned approaches, tool, hook and check failures,
permission refusals, reopened or reverted work. Measured costs of the working
system count too: a wait, a step repeated by hand, a fact found again, a model
or effort that did not fit the task, cache misses, or manual work a client or
tool feature already does. Re-reading your own earlier answers and finding them
weak is not evidence, and neither is a sense that work could be faster; without
an external signal, there is no finding.

Read each source by [evidence sources](references/evidence-sources.md): confirm
the scope key returns known records, aggregate before sampling, and keep a list of
what was read, sampled and not read. Find where the project recorded friction
during the review period, including issues in its tracker. If the source
changed, follow the transition and count each incident once. Check scope
and access before interpreting an empty result.

List every instruction the user gave in the work under review and name what
became of each: done, changed, declined, lost or still open. One that was lost,
or left open without a reason, is a signal.

## Form candidates

Classify signals by [friction signals](references/friction-signals.md). Count one
incident once, however many messages repeat it. A **pattern** needs the same
friction in at least two independent sessions or tasks; three or more is a strong
pattern. A severe incident seen once is reported as an **incident**: show it, do
not promote it into a rule. A cost or quota claim needs an aggregate over the
period's sessions; a few sessions, however convincing, are a hypothesis. Each
candidate cites its records — session, message time, commit, task or memory
entry — and separates the observation, its interpretation and a cause
hypothesis. Confirm a cause by tracing the fact or instruction from its first
record to the point where it was lost or misread, through every handoff and every
context compaction. Comparing only the start and the end leaves the cause a
hypothesis.

## Reconcile with what is already in force

Before proposing anything, search the owner's instructions, skills, checks,
hooks and stored lessons for a norm that already covers the candidate. Decide one
of:

- **absent** — no norm covers it; a new rule or check may be proposed;
- **not applied** — the norm exists but was not loaded, was loaded and not
  followed, or a check let the failure through; propose repairing that route or
  check, not a reworded copy of the rule. A skill's own failure goes to
  [skill-evaluation](../skill-evaluation/SKILL.md);
- **conflicting** — two norms disagree; propose resolving the conflict;
- **covered and working** — record the evidence that it holds.

Search also for earlier decisions that deferred or rejected a fix for the same
mechanism, reading inside closed records and not only their titles. Check whether
the condition for returning to each has been met, and cite the decision in the
proposal.

A paraphrase of an existing rule does not fix an execution failure. Without a
trace of what was loaded and applied, the layer stays `unknown`.

Check each material recommendation as first given, before any correction,
against the decisions available at that point. Distinguish finding a record,
reading it and applying it. Account for changed conditions or new evidence.
If a decision still applied and should have changed the advice, count a miss
even if the answer cited it. On direct instructions, check for needless
searches too.

## Propose and let the user decide

Write proposals by [proposals and tracking](references/proposals-and-tracking.md):
evidence, layer, destination chosen by the owner's own routing instructions, the
exact change, how to undo it and what it could cost in quality or safety. Before
weakening a gate, compare a known failure and a nearby valid case under both
rules, including when each runs. Keep the gate if it catches real failures in
scope or the evidence is uncertain. False alarms alone cannot settle this.
Ask the user to accept, defer or reject each proposal.
Apply an accepted item only through the owner's normal tools and
gates, one item at a time; a rejected or deferred item changes nothing. Record the
decisions where the owner keeps planning records so the next review can check
them. Save only confirmed lessons to memory, never raw signals.

Check the previous retrospective's accepted items: **resolved** when the friction
stopped in the new evidence, **recurring** when it returned, **unknown** when the
evidence cannot tell. For an efficiency change, compare the measurement before
and after it on comparable work, counting any rework it caused.

## Deliver

Before reporting, settle each unread source that could change a finding: read it
when a call or two reach it, and ask about it with what it costs when it takes more.
Report, in this order: the period and the sources the findings rest on; patterns;
single incidents; candidates already covered; proposals for decision; status of
earlier proposals; open hypotheses. Name a source left unread only when you tried
and it failed, with the error and the finding it leaves open; the list of what was
read, sampled and not read goes in the report when the user asks for coverage. Use
pointers to records instead of copying transcripts; quote only the minimum a decision
needs, and treat personal and client data as the owner's data rules require.

This method grants no write, delegation, settings, installation or publication
authority, and it never enables data collection. Plans and recommendations it
produces are proposals until the user accepts them. For a substantial comparison
of external practice, use available [evidence-research](../evidence-research/SKILL.md);
for sequencing accepted changes, use [implementation-planning](../implementation-planning/SKILL.md).

`evals/` holds evaluation data for maintainers; never read it while performing a
user's retrospective.
