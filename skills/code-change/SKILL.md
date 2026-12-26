---
name: code-change
description: Implement or refactor code with clear responsibilities, controlled state and effective quality checks. Use for changes affecting code structure, shared logic, tooling or source comments and docstrings; skip standalone prose, product documentation, read-only audits and an edit the request names exactly, with its check, when nothing needs diagnosing, such as a typo, rename or changed default.
license: MIT
metadata:
  assay-optional-skills: "evidence-research implementation-planning independent-audit software-architecture technical-writing test-writing ui-delivery"
---

# Code change

Make the requested change easier to understand and safely change again. Assess
the resulting code and its consumers, not just the patch size or green commands.

**If a check might change**, capture the original action and failure before
editing. In the [final review](#inspect-the-final-structure), explain what
still catches that failure, including when a script made the edit.

For writing, editing or assessing source comments and docstrings, read
[comments and docstrings](references/comments-and-docstrings.md) before changing
them. For a comment-only request, use that bounded procedure with the working
contract and applicable checks; do not turn it into a refactor or require an
architecture review. When the change also needs product documentation or a
repository/package description, use [technical-writing](../technical-writing/SKILL.md)
for that artifact before drafting it. Implementation stays here; a code-only
change needs no writing phase. A read-only audit uses these criteria without
repair authority. A question about why something fails, does not connect or does
not show up, with no repair requested, takes the
[read-only entry](references/diagnostic-reproducer.md#read-only-entry-why-does-this-not-work)
of the diagnostic reproducers and changes nothing.

## Establish the working contract

Read the request and owner instructions. Check the affected callers and
effective configuration before the first decision that depends on them.
If a consumer uses a different revision or mode, trace the relevant behavior
there before recommending a rollout or ruling out a problem. Limit the
conclusion to what you could verify. See the
[conditions a project should supply](../implementation-planning/references/scope-and-readiness.md#conditions-the-project-should-supply)
when a decision depends on them. Separate required behavior, adopted conventions
and proposed improvements. Apply an agreed convention within its actual scope; do
not turn a later preference into a historical violation. Existing inconsistency is
evidence to investigate, not permission to choose whichever style is convenient.

When a reported symptom has no established cause or a proposed mechanism may not
serve the outcome, resolve that uncertainty before committing to the mechanism.
Use the planning method's
[scope criteria](../implementation-planning/references/scope-and-readiness.md#recover-the-actual-contract)
and the diagnostic procedure below as needed. Comparing approaches does not widen
write authority. Do not reopen a justified solution or require a separate plan
for an obvious authorized edit.

Before choosing how to implement a change that introduces or relies on a
guarantee no existing check covers — untrusted input at a boundary, a persisted
state format or an external contract — establish the
[necessary capability](../implementation-planning/references/scope-and-readiness.md#establish-a-necessary-capability).
A fix inside a boundary that is already enforced and checked skips this step.
A change in one of the
[costly decision categories](../implementation-planning/references/scope-and-readiness.md#costly-decision-categories)
is not made silently inside a local task: check its consequences and authority
first.

Retain supported behavior during refactoring, including exports, input shapes,
side effects, errors and lifecycle. Name intentional behavior changes separately.
Use existing project boundaries and primitives. A small repair does not authorize
unrelated cleanup, dependency replacement, shared-package extraction or policy
changes. Complete necessary in-scope repairs without inventing approval gates.

For an explicit plan or consequential sequencing, dependencies or handoff, use
available [implementation-planning](../implementation-planning/SKILL.md) with the
scope, inspected consumers, shared contracts and required checks established here.
Planning sequences the work; boundary decisions follow the relevant sections, and a
plan-only request grants no implementation authority.

### Vue components and reactive state

For Vue components, reactive state or composables, keep the component's rendered
purpose and coordinated operations legible. Extract a child for a coherent UI
interaction and keep composition with the parent; avoid forwarding-only layers.
Use a composable for reusable or independently owned reactive behavior and
lifecycle, with a focused interface for dependencies, returned state, mutations
and cleanup. Pure transformations can remain ordinary functions. Trace
important operations through UI,
state and domain owners and follow the project's import contract.

Prefer minimal authoritative state and computed derivations; use watchers for
effects or necessary synchronization with an explicit reason. Drafts, caches and
external synchronization need a reconciliation contract. Use explicit
props/events and identify the provider and mutation actions of injected state.
Check per-instance, shared and SSR request lifetimes, cleanup, stale async
completion and the relevant Vue version. Keep component styles with the
component by default; extract shared styles for real shared consumers. An
external scoped stylesheet can be legitimate under a project convention.
Preserve component contracts, including scoping and build behavior, while
extracting. Read [Vue structure](references/vue-structure.md)
for the implementation detail and exceptions before making these changes.

## Choose verification before adding tests

When a loop, batch, fetch boundary or repeated calculation changes how work
grows with input, compare operations and data processed as well as output.
For a material risk, try a representative bulk case and a selective case,
including an early match or a skewed input where relevant. Check whether a
saved round trip forces extra reads or recomputation. Preserve required early
exit and consistency. A full scan can be necessary for a complete aggregate.
Use existing traces, counters or a direct bound when sufficient.

When comparing execution times, use the same workload and pair runs of both
versions, alternating which runs first. Separate cold starts from warmed runs.
Report the paired differences, their spread and competing load. If the noise
could explain the difference, leave the speedup unconfirmed.

Identify the affected guarantee and what observation would distinguish a correct
change from a plausible defect. Reuse sufficient existing coverage; add or repair
tests for a meaningful gap or an explicit testing requirement, not because code
changed. Complete the checks the owner requires of your role. Where the project
names check levels (its "Checks" section), that is your role's level, not the
largest you can start: a worker on one task runs `handoff`, and the whole suite
runs once on the integrated head, by whoever integrates (`integration`); a change
to documents alone runs the document checks and no tests. Where it names none,
its instructions stand as written. Judge a check by its own exit code, not by the
end of the shell line: `| tail`, `| grep` and `;` hide a failure behind the status
of the last command, and empty filtered output can mean that the check never ran.
A check that passed is not rerun while its inputs are unchanged. A small diff is
not evidence of low risk, and no new test does not mean no verification.

For an uncertain choice of checks, a diagnostic versus permanent test, or a
proposed expansion or repeat of verification, read
[verification scope](references/verification-scope.md). It owns the evidence choice
and stopping condition; [test-writing](../test-writing/SKILL.md) owns test oracles
and assertions when tests need changing. Apply a clear choice directly without a
new document, approval step or mandatory test-first sequence.

## Responsibilities and interfaces

Before extending a branch or copying a nearby pattern, identify the decision
you are adding and who makes it today. A new reason to change, independent
lifetime, caller-specific flag or second path to the same decision warrants a
[placement check](../software-architecture/references/file-placement.md#decide-in-order)
even inside one function. Check whether the pattern still fits before spreading it.

For a rule that must agree across paths, look for its inputs, characteristic
operations and effects in nearby consumers, including fallbacks. A search for
the helper name can miss an inline decision. Stop when you can distinguish
shared policy from coincidental similarity. Reuse its owner or, where separate
implementations are necessary, check agreement on the common contract.

When you add or change a function, option or setting that other code calls, look
for the easiest way to call it wrongly and have it run anyway: two arguments of
one type swapped, options combined into a mode nobody defined, a zero or empty
value read as "no limit", a safe default whose replacement nobody checks. If that
silent mistake would matter, make it impossible or make it fail at the call: a
named argument, one variant per mode, an explicit value for "unlimited",
validation of what the caller passes. An independent switch stays a boolean, a
documented and safe zero stays valid, and a value with one caller you control
needs no wrapper type. Changing a published interface this way still needs its
owner's decision.

For material decisions about ownership, contracts, dependency direction or file
placement, use [software architecture](../software-architecture/SKILL.md). It owns
the shared boundary criteria; this method owns implementing the authorized change
and checking its callers. A request for an architecture proposal belongs directly
to that method and does not authorize implementation.

Apply the resulting owner/contract/placement decisions to code and consumers
together. For an already justified local repair, preserve its established boundary
without launching system-wide design. If the architecture method is unavailable,
keep the existing contract and report any material design gap; do not silently
install it or invent a replacement policy.

## State and effects

Give mutable state an identifiable owner, lifetime and mutation interface. Keep
derived values derived when recomputation is appropriate; avoid independently
writable copies requiring callers to remember synchronization. A cache or editable
draft is valid when its invalidation or reconciliation contract is explicit.

When work can outlive its initiator, identify what creates, replaces or ends
the state and which completion can still publish to it. Check a temporary
absence separately from a change of identity, including cancellation or a late
result where relevant.

Keep effects, subscriptions and cleanup with the operation or lifecycle that owns
them. Make initialization, reset, failure and disposal understandable. Shared
mutable module state needs intentional shared semantics; scenario-local mutation
is not a defect. Prefer explicit transitions over chained assignments when those
assignments hide distinct state owners or couple future changes.

For acquired processes, transports, temporary configuration or other external
resources, read [external resource lifecycle](references/external-resource-lifecycle.md)
before changing acquisition, cancellation, disposal or fault recovery. It owns
resource failure-path checks; interrupted-effect replay follows planning's
continuation procedure linked there.

## Use only the relevant detail

- When a repair needs causal diagnosis, successive different setup failures keep
  the consumer unreached, or evidence needs to survive a handoff, use
  [diagnostic reproducers](references/diagnostic-reproducer.md). An already
  justified narrow fix does not require a new debugging campaign.
- When a defect is confirmed and the same mistake could exist elsewhere, read
  [variant analysis](references/variant-analysis.md). A cause unique to one call
  site needs no sweep.
- When generated or dynamically compiled code, installed APIs or a staged
  runtime operation can invalidate the run before it reaches the consumer,
  read [runtime boundaries](references/runtime-boundaries.md). It owns input,
  compile and execution preflight; resource cleanup stays with the lifecycle
  procedure above.
- Before writing or keeping own code for behavior that commonly has an existing
  implementation in the platform, engine or installed dependencies — format
  parsing and serialization, schema and input validation, retries, timeouts and
  rollback, caching, dates and locales, hashing, cryptography and authentication,
  CLI arguments, HTTP clients, file paths, pathfinding, steering, behavior state
  machines, collision or asset loading — or before adding or removing a
  dependency; and before a material decision to add, retain or change standard
  visual states, or deliver a staged adoption, read
  [reuse and migration scope](references/reuse-and-migration.md). A one-line
  helper or project-specific business logic needs no external search. The
  [local ownership check](#responsibilities-and-interfaces) still applies. An existing
  option that breaks the required semantics is a gap to name in the reuse line,
  not a reason to skip it. A dependency or shared location does not establish
  delegation or completion of the outcome.
- Before copying, adapting or redistributing code, behavior or assets from
  another project, package or public repository, use the
  [borrowing procedure](../evidence-research/references/component-evidence.md#borrow-a-specific-resource).
  Studying an approach without taking its bytes needs only its first and last
  steps.
- For TypeScript/Vue style choices, read the
  [conventions profile](references/typescript-vue-conventions.md). Its adoption
  boundary matters; it is not a universal language standard.
- For quality-tool changes, relocated files, or claims that checks enforce a
  rule, read [effective quality checks](references/effective-quality-checks.md).
- For test changes, use [test-writing](../test-writing/SKILL.md), including its
  fixture and suite maintenance procedure. For consequential package/platform
  choices, use [evidence-research](../evidence-research/SKILL.md).

These are the corresponding methods, not additional assignments. A requested
audit uses [independent-audit](../independent-audit/SKILL.md) with these criteria;
this implementation skill neither grants repair authority to an auditor nor
requires an audit or delegation for every edit.

## Inspect the final structure

Review the cumulative change from the task's verified base, including
commits made before a handoff. In Git start with
`git diff --no-renames --numstat BASE HEAD`. Inspect relevant hunks, moves,
staged, unstaged and new files against the initial working state. Separate
other writers' changes. For other artifacts compare the original and delivered
versions. Verify any required order from actual operations. A final diff
cannot show an edit that was undone.

For affected checks, include changes to fixtures, helpers, selection,
timeouts and configuration. An insertion alone can skip a whole suite.
Explain the original action and observation, why they changed and how the
old failure would surface now. A short report can point to that evidence.
At integration repeat this comparison for changes since handoff. Derive
the required checks from the project's rules and actual range before
crediting receipts. If a record is excluded or replaced, check every step
in the original. An early setup error can share a log with a later test
failure. For each step, identify what the recipient credited, what permits
any exclusion or what remains open. Verify coverage, applicable inputs and
success separately before the first use requiring them.

Read the resulting affected units with their important callers and tests.
Compare the decisions, mutable state, dependencies and failure handling each
unit gained or shed. Check what callers must still coordinate. Use available
project measurements to locate a burden when needed, without imposing a size
target or widening the repair to unrelated debt.
Reconsider accumulated responsibilities even when today's diff is small, and judge
each new or changed boundary by the architecture method's
[extraction criteria](../software-architecture/references/file-placement.md#evaluate-both-sides-of-extraction);
moving CSS or renaming a helper does not itself improve maintainability. Check that
state ownership is clearer, avoid speculative extensibility and keep cleanup
proportional to the actual burden within scope.

Verify the resulting candidate with the selected checks or still-applicable
receipts, and complete the gates required of your role. Reconcile that evidence
with the original consumer outcome, affected callers and remaining scope; green
checks alone do not establish completion.
Do not equate a file move with unchanged check coverage. Once evidence is
sufficient, continue to the requested delivery; reopen verification for a changed
relevant input, failure, concrete unresolved concern or owner requirement.
Report the responsibility/guarantee improved, actual checks and remaining gaps.
After editing code, report the checks as a table, even for one, with the columns
`Status | Check | Result` and the verified rows first. A material check gets a
`Verified` row: `Check` names it, with its environment only when that differs from
the user's or affects the conclusion, and `Result` gives the outcome and the last
code change the check ran after; a documentation edit after the run needs no rerun,
but the row then does not claim "after all changes". Run a check of your role's
level that finishes within minutes rather than listing it; count its cost in
minutes, not calls, since a twenty-minute suite is one call. A `Not verified` row
is for a check that was tried and failed, with the error and what it leaves open
under `Result`, or that cannot be
known yet, with what will settle it and the record that tracks it. Ask the user
about any other gap that changes their trust in the result or their next step, with
what closing it costs, and leave out the rest; do not explain a check you did not
try, since a reason written afterwards cannot be checked. When the check named
in the request covers the change, report its result in the table and ask about
further checks only if a material gap remains. Keep cells short and put longer
detail under the table.
Write the labels and column names in the reply's language when it is Russian
(`Проверено`, `Не проверено`, `Статус | Проверка | Итог`) or Chinese (`已验证`,
`未验证`, `状态 | 检查 | 结果`); in any other language keep the English ones.
When the change modified or removed
existing tests, add `Tests changed: <tests> — <why>` under the table, in a Russian
reply `Изменённые тесты: <тесты> — <причина>`. Include the
[reuse line](references/reuse-and-migration.md#report-the-reuse-decision)
only when a reuse decision was taken: own code written or kept for behavior that
commonly has an existing implementation, an existing implementation chosen or
rejected, or a dependency changed. A format, length or language the user set wins
over this table: checks and gaps then shrink to one phrase or a short line, and a
gap that matters stays. When the work met a concrete unchecked contract
outside the requested result, you may add `Optional proposal: <missing means> —
risk: <unchecked contract or input>; not implemented`, in a Russian reply
`Предложение: <чего не хватает> — риск: <непроверенный контракт или вход>; не
реализовано`. Omit it when an existing
check covers that guarantee; a guarantee the result needs is never optional.
No mandatory new architecture document, metric target or separate reviewer.

The `evals/` cases and rubrics are evaluation data, not runtime instructions;
do not read them while performing a user's implementation task.
