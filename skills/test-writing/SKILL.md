---
name: test-writing
description: Write or repair automated tests for justified behavior and meaningful regression protection. Skip test execution alone, testing explanations, read-only audits and an update to an expected value the request names together with its check.
license: MIT
metadata:
  assay-optional-skills: "code-change product-flow-mapping"
---

# Test writing

Protect the intended contract without freezing accidental implementation.
Passing tests are evidence of the assertions exercised, not approval of the
requirements or proof that the whole product works.

Before changing a check, pick the old failure it must still expose. Could
that failure now select a different passing branch?
[Compare actions and observations](#implement-without-manufacturing-success).

## Establish the oracle and authority

Read the task, owner instructions, affected interface and existing test setup.
Identify the supported consumer, inputs/states, expected result and relevant
side effects. A consumer can be a person, another module or an external client;
testing behavior does not require moving every check to end-to-end level.

Justify non-obvious expectations from the requested behavior, an accepted
contract, a verified bug example or an independently checked reference. Where
possible establish these before studying the implementation. Existing code,
tests, generated documentation and model agreement are clues, not independent
authority for what should happen. Do not derive both actual and expected values
from the same production helper or reproduce an unverified algorithm as truth.
A simple reference expression independently justified by the contract is fine.

An imagined hidden test or grader expectation can suggest a case to investigate;
it is not a requirement source. Do not add speculative APIs, weaken a guarantee
or substitute formally matching but wrong data to satisfy that guess. Existing
tests, public interfaces and verified compatibility evidence remain legitimate
inputs to understanding the contract.

If intent is missing, separate observed behavior from proposed behavior. A
characterization test can preserve current compatibility without declaring it
correct. Label that purpose; do not silently turn a known defect into a desired
result. Resolve consequential ambiguity with the owner and continue unambiguous
in-scope work. Do not invent product rules to make an assertion possible.

Respect the requested write scope. Adding tests does not authorize production
repairs, a framework migration, dependency installation, delegation or live
data changes. Preflight test collection, imports, setup and teardown as well as
the command itself. Use task-owned fixtures and safe existing runners.

When a broad existing-product test task lacks a reliable scenario inventory,
use [product-flow-mapping](../product-flow-mapping/SKILL.md) to reconstruct scoped
paths and link goals, controls, states and source evidence. Consume an existing
map when sufficient; do not resurvey the product for a bounded test. Adopted
requirements and observations remain separate, and this skill still owns the
oracle, boundary and assertions. Neither a mapped bug nor a screenshot is an
expected result or execution receipt.

## Choose an informative set

Reuse the project's maintained framework, fixtures and relevant existing
coverage. Select the smallest and cheapest boundary that exposes the protected
result: in process before a separate process, a separate process before a
browser or a live service. Add higher-level checks when wiring, persistence, UI
composition or a real dependency is part of the guarantee; a mocked unit test
cannot establish those. Extend or parametrise an existing test before adding a
new one; a test written for one review round or one incident joins an existing
test rather than staying a file of its own.

For each material behavior, name a plausible defect the assertion would catch
and a legitimate implementation change it should tolerate. Cover relevant
partitions, boundaries, error outcomes and state transitions according to risk,
not a fixed number of tests or a requirement for one test per method. Several
assertions may describe one coherent result. Avoid duplicate coverage whose
only benefit is a larger count.

When consumers must agree on a rule, exercise them with the same distinguishing
inputs and independently justified expectations. Include a boundary where one
path could disagree and check any permitted difference separately. Two paths
that agree with each other can both be wrong.

For structural assertions, mocks, UI tests, snapshots, property tests or legacy
characterization, read [boundary choices](references/boundary-choices.md).
Use only the applicable techniques; none is a mandatory stack.

Prefer the observable effect at the chosen boundary. An internal helper call,
state field, DOM shape or text scan is insufficient for a runtime guarantee;
structural and interaction assertions are valid when the structure, protocol or
forbidden call itself is part of the contract. Use a real dependency when safe,
controllable and needed for the claim; use doubles to isolate nondeterminism,
expense or an error boundary. Identify the production behavior they remove and
check it separately where it matters. For agreement, exercise actual producer
output with the supported consumer and retain an independent semantic oracle.
For delivered packages, exercise the supported entry in a clean consumer when
missing files, ambient state or drift could invalidate the claim; reuse existing
delivery evidence when sufficient. For persistence, recovery or identity across
lifetimes, observe the supported read, reopen or retry path required by the
consumer. Require durable identifiers only when the consumer needs durable identity.

In UI tests choose stable user-facing roles/names or explicit test hooks and
observe application-driven state changes before helpers can repair them. Use
reviewed focused snapshots for representation; text or DOM snapshots cannot
establish rendered appearance and screenshots cannot establish behavior or
saved state. Use properties with independently justified invariants and verify
the generated inputs reach the intended domain. Keep a concrete example and a
minimized counterexample. Agreement between production components alone does
not establish external correctness. Characterization preserves observed
compatibility with the consumer and undecided intent explicitly recorded.

For generated or dynamically compiled harness code, installed API semantics or
staged runtime checks, use available code-change's
[runtime boundaries](../code-change/references/runtime-boundaries.md) for input,
compile and execution preflight. This method retains the independent consumer
expectation and assertions; a reached stage limits what the test can establish.

For shared mutable or slow setup, growing suites or relocated tests, read
[fixtures and suite maintenance](references/suite-maintenance.md).

## Implement without manufacturing success

Before repairing a failing check, compare the original action and observation
with the proposed ones. Would the same failure still be visible after changing
input, substituting a mock, adding a click, wait or retry, or narrowing the
sample? Setup can restore a missing precondition such as page access, but
signing in again hides a lost session. Check the effect before a step that
removes the obstacle or report the lost coverage. Keep an authorized change
of requirement explicit.

If expectations differ by path, establish the deciding condition independently
when the action occurs. A test of whether a preview opens on hover cannot use
its presence to decide whether to check it. Credit only paths observed. Verify
the expected state and destination before another action can hide a failure.
A second Escape could restore focus even if the first left it on the page body.

Make setup, the actual action and observations distinguishable. Setup must not
perform the behavior the application is supposed to provide. Await asynchronous
work and assertions, and verify that the intended test is discovered and runs.
For negative cases, check the required rejection and absence of prohibited
effects, not merely any exception or a missing control in one UI. Pair a check
that an element is absent with a control in which the same locator finds it
present, and before asserting that all or none of a collected set match, or its
minimum or maximum, assert the set's size against the fixture.

When identity matters, choose a fault that swaps a relationship while preserving
totals. Assert which objects reached which recipients and how often.
For competing click targets, consider a different receiver with
the same picture. Check the activated command and its effect on the intended
object. Preserve a required direct gesture even if a gradual approach
works. Check the two paths separately from the same starting state.

When fixing a reproducible bug, ordinarily demonstrate that the regression test
fails for that bug before the fix and passes afterward. If the fix already
exists, use a known bad revision or a narrowly altered disposable copy when
safe and authorized; keep such a copy in the workspace's ignored scratch
directory, never the system temporary directory. Never delete or revert valid
user work to recreate a test-first sequence. If no trustworthy failure control
is available, describe the narrower evidence instead of claiming demonstrated
regression protection.

Adding coverage to correct existing behavior may pass immediately. Examine its
assertions and a relevant fault control when warranted; do not manufacture a
production change just to satisfy a ritual. For tests-only requests, a valid
new failing test may expose a product defect outside write authority. Report
that state without weakening the test, fixing production silently, or calling
the requested green acceptance complete.

When an old test conflicts with the change, decide whether the code, test,
contract or environment is wrong. Preserve supported compatibility. Replace
accidental constraints with equivalent behavioral protection; update obsolete
expectations only for a justified behavior change. Do not bulk-refresh
snapshots, swallow failures, skip assertions or loosen tolerances merely to
obtain a green run. An intentional, reviewed baseline change remains valid.

## Check the tests and deliver evidence

Run focused tests, relevant integration checks and the gates the owner requires
of your role within scope. Where the project names check levels (its "Checks"
section), that is your role's level: a worker on one task runs `handoff`, and
the whole suite runs once on the integrated head, by whoever integrates. Check
assertion failures separately from collection/setup failures, skips and
retries. For timing, randomness or shared-state risk, use controlled
inputs and repeat/order checks as appropriate; retain the failing seed or
sequence. Passing after a retry does not invalidate the first failure.

For load-bearing checks, exercise a known-invalid control and a nearby valid
control when feasible; in a tests-only task with no failing run before a fix,
that control is what shows the test can fail. A mutation check of your own is
conditional. Skip it when the run before the fix already showed the test
failing for the defect. Otherwise one or two targeted mutants can help with
missing conditions or effects: apply them inside the test process, for example
by substituting the function under test, rather than copying the tree, and put
any unavoidable copy in the workspace's ignored scratch directory, never the
system temporary directory. Make one attempt; if the harness command is
refused, name the unverified gap instead of retrying another way. Inspect
whether the mutant changes supported behavior and whether the intended
assertion detects it. A timeout, build failure or equivalent mutant is not
clean proof of detection. Do not mutate the live subject or adopt a campaign
framework merely to use this skill.

Report the guarantees added or changed, the source of disputed expectations,
commands/results and any demonstrated failure-to-pass evidence. For each new
test, say what it adds to every later run: its level and rough time. Distinguish
executed checks from proposed ones and disclose missing required verification.
Coverage and mutation scores describe only their measured population; they do
not certify oracle correctness. Keep the handoff proportionate to the change.

Evaluation inputs and rubrics under `evals/` are coordinator data, not runtime
instructions and must not be read while performing the user's test task.
