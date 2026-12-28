---
name: ui-delivery
description: Design, build, transfer, edit or review UI and its design artifacts, from operational screens to mockups, component libraries and their code. With a supplied screen, record a concrete first choice from the image before opening product source. Covers actions, shared states, components, editability and visual clarity. Skip backend-only work, tool installation and illustration without UI.
license: MIT
metadata:
  assay-optional-skills: "code-change evidence-research implementation-planning independent-audit product-flow-mapping route-subagents skill-evaluation"
---

# UI delivery

Make the next action apparent and its effect predictable. Preserve the product's
language, supported journeys and authoritative state through the last write.

**Start from a decision.** With a supplied screen, use the first normal
update or test note to name a specific choice, the visible clue and the
effect you expect. Open product source separately, after that observation.
If already briefed, say so. If the screen doesn't exist yet, choose
a user decision the change must make possible
and a plausible wrong result that would still look successful.

**When writing the browser check**, assert the user's result in a check
that can run even if a layout assertion fails. Would it still pass after
a permitted reflow? Keep required visual checks separate. When focus or order could
redirect the action, [vary one condition](assets/playwright/README.md#vary-one-condition)
and verify which object changed on each path.
When changing a form action, choose the starting focus from the user's task.
For [keyboard submission](references/forms-and-input.md), Enter on an already
focused button tests that button alone. Compare the resulting records.

Leave room for a follow-up you can choose only after seeing the result.
For a consequential path, pick a plausible wrong outcome that could pass
the current check. Which ordinary change of conditions would expose it?
Try that route while the clue is still observable. Distinguish reaching
it on your own from replaying a supplied path.
With JS Playwright, import the helpers
from [layout.mjs](assets/playwright/layout.mjs) relative to this skill.
After your own first look, read the [initial view](references/browser-checks.md#choose-checks-from-the-rendered-surface).
Use short, nonempty labels. Keep each question's full record when filtering output.

```js
const show = view => {
  const { context, viewport, omitted } = view;
  const questions = reviewSurface(view).inconclusive;
  for (const value of [...questions, { omitted }])
    console.log(JSON.stringify({ label: context.state, width: viewport.width, value }));
};
const context = { build, scenario, state, data };
show(await readSurface(page, { context }));
```

When a same-page change can move or reveal the next action, put the
planned safe step in `advance` and [read its result](assets/playwright/README.md#check-the-next-press)
with `show(await readSurfaceAfter(page, { context: next }, advance))`.
Use the resulting state for `next`. This runs the step once. With other
tools compare the same point before and after the change. Inspect the
result before another action can move it. On a keyboard path, read the
stop reached by Tab before a click or scroll can reveal a hidden command.

**Once the results come back**, look at the actual questions and screen.
Find the most consequential choice your assertions left open, including
one the scan missed. Use the next browser action to challenge it on safe
data. For example, try the [point a user sees](assets/playwright/README.md#read-the-first-view)
before automatic scrolling, then compare the effect with a nearby safe
case. If you already have both observations, use them. Fix and retest a
confirmed error within scope. An unanswered question stays open.

If a step fails or lands elsewhere, keep the action, target, receiver and
visible result before a retry, wait, dismissal or change of aim. A view
comparison cannot tell you who received a click. Mark gaps unknown.
[Check what the new attempt proves](../implementation-planning/references/reconcile-inputs.md#check-known-points).
A precise click can establish a destination while leaving the first path open.

**When designing a workflow**, start with what the person knows. If the route
is open, compare two ways to finish the same job on the same difficult data,
including the current route where one exists. Trace the intended object through
a wrong turn or failure and back. Which route avoids a search, a decision from
memory or repeated input without hiding the scope of a write? What would reverse
the choice? For a fixed design or local repair, check the agreed step instead.

**Before splitting work across parts of one view**, walk one task through the
assembled view or a rough sketch. When a component changes context, compare
the actions, navigation and feedback it brings with those already there.
Which can the user do without? Agree what each affects and what stays put
[across the boundary](references/workspace-consistency.md#follow-consumers-and-entry-paths).

**Rendered review, including your own work.** Follow access and setup rules.
Read the whole view before explanations, known issues and detector results.
Search separately at two scales. Keep uncertainty even if a later path works.

- Across regions, trace one object from the choice through the summary to
  the effect. Where could the scope, owner or current state disagree?
- Inside each affected region, including secondary controls and content
  beyond the first frame, pick the closest alternatives. What is the only
  clue separating them? Cover that clue mentally or on a disposable copy.
  Can you still tell which to use without color, hover or remembering a
  previous screen? Check the original for a second cue and a valid reason
  for repetition. A lost clue is a question, not yet a defect.

Try to disprove the first choice. Find a neighboring case that requires
a different decision. Read the actual words and marks in both. Show the
consequence for the task before prescribing a change. For text-heavy images see
[local repeat candidates](references/visual-judgment.md#read-the-whole-view-before-the-explanation).

If a cue recurs across screens, predict the action it suggests after using
the other screen. Compare that expectation with the actual interaction and
its keyboard path. A working alternative can leave the cue misleading.
Only a reader who has yet to see the answer can supply a fresh first choice.
Keep prompted reproduction separate from independent discovery.

For an action, predict the target, scope and what must stay unchanged. Compare
the visible result and actual data during the change, at completion and on return.
When a moving copy gives way to the real item, [compare their visible positions
at the switch](references/motion-and-transitions.md#inspect-motion-between-its-endpoints).
Verify the settled result separately for each direction and mode you report.
Try a relevant interruption or recovery on safe data. Where the product
rule allows it, [vary one condition](references/scenario-testing.md#choose-distinguishing-checks)
such as a late reply. Compare equivalent exits
with changed input. Reopen the same item and read it **before typing again**.
Check selection and focus where they matter. With images alone leave behavior open.

Challenge the check itself. If the data were right but the displayed clue
vanished or stayed on the previous object, would this check fail? A class,
internal flag or successful call can stay correct through that fault. Verify
the visible result separately, including on the finished implementation.

To [capture the choice and outcome](assets/playwright/README.md#check-a-choice-before-revealing-hints)
in one run, reveal candidates only after the first choice. Use `probeMasks: true`
on isolated, scroll-safe fixtures. Account for each question and your own
doubts with [reviewSurface](assets/playwright/README.md#account-for-the-first-reading)
or the existing report. Look beyond the samples even when none appear.

## Scope and mode

The mode sets what establishes quality and which check applies:

| Mode | Quality source and distinguishing check |
| --- | --- |
| Review/audit | Apply the same criteria to the available evidence; keep the artifact unchanged and mark missing evidence as unverified. |
| Repair / local edit | The changed contract, its dependencies and affected consumers; a shared base widens the check to its uses. |
| New design / redesign | [Set the intended hierarchy](references/visual-judgment.md#set-the-intended-hierarchy) from the task, constraints and agreed system. Check required states and adaptation. Do not demand similarity to the old screen when change is allowed. |
| Implementation in code | The reference and the behavior contract; check real components, semantics, actions and render in the application. A static capture does not prove interaction. |
| Transfer | The given source and allowed delta; check preserved essential look, behavior and required editability. Do not hide a redesign inside a fidelity claim. |
| Sketch / raster mockup | Meaning, composition and required states at the ordered fidelity. Do not demand instances, a working DOM or a finished library from a picture. |

Honor explicit proposal/approval boundaries. Otherwise complete authorized work;
ask only about consequential unresolved scope, shared effects or feature retirement.
An API capability is not a product-policy decision; an already agreed policy
does not need approval again.

- This automatic skill does not authorize delegation. Use an independent
  reviewer only when the user or an explicitly invoked delegating workflow has
  already authorized subagents. Otherwise keep the review in the primary task
  and do not describe it as independent.

Follow owner instructions. Prefer existing primitives. Justify material dependencies
against alternatives. No unrelated backend, data, installation, hook, client or
scope changes and no product writes during review.

## Common contract

Establish the user's task, the kind of result, the authoritative source for
each decision and the allowed changes before building or judging. Then hold
four invariants, each owned by one procedure:

- Required states come from the brief, scenarios and source behavior, not from
  the variants that exist: [Workspace](references/workspace-consistency.md).
- A shared base is traced to its real consumers, inward and outward; a master or
  an import does not prove use: [Component system](references/component-system.md).
- Editability is an observable effect; a declared property proves nothing until
  a changed value reaches its receiver: [Component system](references/component-system.md).
- Geometry, theme and composition are judged at the affected depth after the
  last write: [Visual judgment](references/visual-judgment.md).

Tie verified, defective, unverified and inapplicable outcomes to the exact
artifact: [Acceptance](references/scenario-testing.md).

## Select a thematic procedure

Read the applicable procedure before its decision. Start with the row matching
the task; add another only for a dependency actually affected. These are internal
procedures executed in this task, not separate agents or new native skill entries.
Reuse sections already read. Links name conditional dependencies, not a reading
chain; do not load the whole directory or evaluation corpus.

| Task or decision | Procedure |
| --- | --- |
| Using or auditing DESIGN.md or another design rule | [Check its authority and scope](references/visual-judgment.md#establish-which-source-governs-each-decision). Distinguish an intended rule from a description of the current build. |
| New substantial UI or unfamiliar pattern without a sufficient supplied reference | [Reference discovery](references/reference-discovery.md), before choosing a custom implementation |
| Shared base, families, nested reuse, property effect, design-to-code mapping; one defect on several screens | [Component system](references/component-system.md) |
| Design-system/library information architecture, consumer-facing resources, internal/example/lifecycle separation | [Design-system organization](references/design-system-organization.md) |
| Adding/retaining primitive mechanics or standard visual states, staged library adoption | [Reuse and migration scope](../code-change/references/reuse-and-migration.md) |
| Action placement, draft departure, local/shared effects | [Actions and scope](references/actions-and-scope.md) |
| Forms, field composition, validation, typing/paste/autofill, submission | [Forms and input](references/forms-and-input.md) |
| Nested, filtered or bulk selection, counts/order, control classification | [Selection](references/selection.md) |
| Hit areas, gestures, popup geometry, modality, coexisting states; hover feedback, a focus ring left after a pointer choice, a drag that hides what is held or where it will land | [Interaction](references/interaction-and-layout.md) |
| Animation, reveal, collapse, continuity, ordered transitions; a jump, flash or empty frame between correct endpoints | [Motion](references/motion-and-transitions.md) |
| Tables/grids, composite keyboard behavior, assistive access | [Accessibility and composites](references/accessibility-and-composites.md) |
| Shared screens, navigation state, panels, size owners, supported environments; headers, edges or panels that differ between screens | [Workspace](references/workspace-consistency.md) |
| Computed results, async refresh, writes/retries, invalidation; a list or value that blinks or blanks while refreshing | [Data lifecycle](references/data-lifecycle.md) |
| Totals, rates or a metric repeated across views | [Recompute from the metric definition](references/content-and-recovery.md#verify-what-the-presentation-implies). Sum only additive parts that cover the range without overlap. Mark a total unverified if the inputs cannot establish it. |
| Labels, status meanings, recovery guidance; repeated words, facts or default values | [Content](references/content-and-recovery.md) |
| Acceptance/regression checks, evidence after the last write, realistic load | [Acceptance](references/scenario-testing.md) |
| User feedback, including previews. Preserve each distinct symptom before grouping or assignment | [User remarks](references/user-remarks.md) |
| Composed result, sources of truth, tokens/fonts/theme, geometry depth, library readability, assets; misaligned edges or rows, unintended wrap or clipping | [Visual judgment](references/visual-judgment.md) |
| Transferring an interface, selecting its target-system basis, structural replacement or migration | [Design transfer](references/design-transfer.md) |
| Any read or write through the Figwright adapter | [Figwright](references/figwright.md), before the first operation |
| Figma-specific design-system structure through Figwright: published components, cross-file libraries, properties and slots | [Figwright design-system mechanics](references/figwright-design-system.md), with Figwright |
| Playwright actions, readiness waits or screenshot baselines | [Browser checks](references/browser-checks.md). For edits [compare the value on return](assets/playwright/README.md#check-an-edit-on-return). |
| A confirmed source-discovery or stale-byte problem that needs an extra source check | [UI source identity](references/ui-source-context.md) |

Before a fix, open the rows for the task and for each reported or visible
symptom listed after a semicolon. A label edit without another symptom needs
only its own row.

When implementation changes component responsibilities, shared code or reactive
ownership, use [code-change](../code-change/SKILL.md) for those decisions,
including its conditional Vue procedure. For read-only review, use the applicable
criteria through [code quality verification](../independent-audit/references/code-quality.md)
without changing this task's authority. UI journey rules remain in the procedures above.

For explicit delivery planning, cross-screen sequencing or a multi-stage transfer,
use available [implementation-planning](../implementation-planning/SKILL.md) with
the agreed journeys, artifact identity, required states and shared dependencies.
UI criteria and artifact checks remain here.

When an existing product's journeys must first be reconstructed for a broad
redesign, screen/control inventory or designer handoff, use
[product-flow-mapping](../product-flow-mapping/SKILL.md). Consume its stable
scenario/state/action links, retained outcomes and evidence gaps; this skill
retains UI quality, capture and canvas-operation criteria. A local edit with an
already sufficient scenario contract does not need a new product-wide map.

## Common execution and finish

1. Establish the mode, outcome, starting state, authoritative source and actual
   entry path from the brief. Before attributing live behavior, identify
   source/build, runtime and data. Read only the applicable procedures and the
   documentation of the tool in use.
2. Trace affected owners to consumers. Classify missing shared rules, bypassed
   primitives, flow mismatches or local defects. For a systemic change decide
   the shared contracts and migration order first; for a small one find the
   nearest responsible owner. When a reusable library itself changes, preserve
   its consumer-facing organization and public/internal boundary as well as the
   components inside it. Repeated complaints require revisiting that cause and
   omitted paths, not another isolated patch or another master; step 5 closes
   the class.
3. Apply the selected procedure and its distinguishing check plus valid control.
   When compatibility is unclear, make a bounded reversible probe on a
   representative and a risky case before propagating a mechanism. Scale
   content to the risk; a small repair need not inventory the whole product.
4. Repeat the real action across affected paths, preserving input and save/cancel.
   Reuse matching gate/hook evidence, run missing and owner-required checks. Ask
   whether a check could pass while the complaint remains true. Observe the risky
   state before helpers repair it. For test design, use Acceptance above.
5. Before finishing a visual or interaction repair, close its defect class as
   [User remarks](references/user-remarks.md#close-the-defect-class) says.

When an authorized multi-step mutation resumes after interruption, reconcile it
with the available [continuation procedure](../implementation-planning/references/continuation.md)
before the next write.

Before showing a rendered or drawn result, even a preview, check the whole
view after the last write against the task and data. Show a useful preview.
For rendering changes follow Visual judgment's
[measurement section](references/visual-judgment.md#measure-alignment-instead-of-judging-a-screenshot)
in every cell of the product's [measurement matrix](references/browser-checks.md#walk-the-measurement-matrix).
A screenshot alone cannot establish alignment. When the change touches
loading, refresh, hover, scrolling, a screen or object switch or a disclosure,
also inspect the frames between the endpoints with
[Motion](references/motion-and-transitions.md#inspect-motion-between-its-endpoints).
A preview does not suspend authorized work; wait only for an explicit checkpoint
or a consequential unresolved preference. Distinguish supplied facts,
observations, inference and gaps; missing access is not proof that no check ran.

Before showing users a non-wording interface change (install, release, build for
checking), run a separate contrarian pass on the exact tested artifact,
challenging at least one stale, failed or recovery state. With delegation
authorized, a non-author reviewer runs it; otherwise the primary runs it directly.
Compare what the reader and the checks each missed. Reconcile every
uncertain reading that affects the task, even in a favorable
review. Show the distinguishing cue and a checked neighboring case, repair
and recheck, or keep the claim inconclusive. Record any agreed deferral separately.

Report the operator outcome, each criterion's evidence or gap, actual automated
and visual checks, residual risks and runtime cleanup in the existing task. For
edits use code-change's [verification report](../code-change/SKILL.md#inspect-the-final-structure).
Check transfer, journeys, editability and reuse directly. User approval is separate.
For method changes use available [skill evaluation](../skill-evaluation/SKILL.md).
Keep evaluation data out of the task.
