# Fixtures and suite maintenance

Use when test setup accumulates mutable state or is slow to build, a suite grows
across operations, or tests/helpers move. The entrypoint owns oracle and regression-protection rules.

Prefer a fresh fixture factory for independent scenarios when a common mutable
object requires coordinated resets. Keep state identity and lifetime visible;
clearing spy history does not reset nested objects, module caches, timers or
subscriptions. Share immutable data or intentionally shared resources with an
explicit isolation/reset contract. Local mutation inside one scenario is valid.

When a fresh fixture is expensive to build, such as a repository, a database or an
installed environment, measure the share of the run its construction takes. If the
share is material, build it once per process and give each test its own copy. Never
hand out the original, and fail the test after which it has changed: a write to it
reaches every later test. Rewrite what a copy still says about its old place, such
as the absolute paths between a Git repository and its linked worktree, or the
copy works on the original. Tests whose subject is the construction itself keep
the real one. When the time goes into the tested actions instead, a copy saves
little; look there.

Keep the machine's own configuration out of the tools a fixture runs, unless it is
the subject. A developer's global Git hooks run on every fixture commit: they cost
time and can refuse it.

For external acquisition, cancellation or fault restoration, use
[external resource lifecycle](../../code-change/references/external-resource-lifecycle.md).
It owns resource identity and failure transitions; this method retains fixture
selection and assertions. Re-establish fixture health after a fault before
interpreting later failures as product regressions.

Organize growing suites around supported operations and coherent scenarios.
Keep interdependent steps of one scenario together. Extract setup that hides
incidental construction without hiding the action or expected outcome. A giant
shared fixture with many unrelated switches can replace repetition with coupling.
Do not split by a universal line limit or delete useful low-level tests merely
because a higher-level test was added.

When relocating tests, preserve the cases, assertions, fixtures and cleanup that
provide the existing guarantees. Check collection and applicable lint/type-check
coverage via the [quality-check procedure](../../code-change/references/effective-quality-checks.md).
Colocation and separate test directories are both valid owner choices; a general
skill example cannot override the project's accepted layout. Use repeat/order
checks when shared-state risk warrants them, not as a ritual for every test edit.
