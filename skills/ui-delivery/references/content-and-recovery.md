# Content and recovery

Use when choosing names, explanatory copy, status vocabulary or error handling,
or when a visual cue, number, comparison or activity display implies a fact.

## Contents

- [Let the control carry its meaning](#let-the-control-carry-its-meaning)
- [Connect a count to the action it describes](#connect-a-count-to-the-action-it-describes)
- [Do not collapse distinct states into one decoration](#do-not-collapse-distinct-states-into-one-decoration)
- [Verify what the presentation implies](#verify-what-the-presentation-implies)
- [Announce meaningful updates](#announce-meaningful-updates)
- [Keep recovery in the user's working context](#keep-recovery-in-the-users-working-context)
- [Primary references](#primary-references)

## Let the control carry its meaning

Name objects and actions in terms the user recognizes. Keep an action's wording
consistent from entry point through confirmation and result. Put identity fields
where they establish the object being created or edited. Prefer a label that
explains the action over a paragraph teaching the user to interpret it.

- Failure: redundant introductory/helper sentences repeat the visible label;
  internal service terminology becomes navigation; a generic cross ambiguously
  means close, remove a reference or delete the underlying object.
- Decision: retain the words needed for choice, scope, consequence or recovery;
  remove narration that adds none of them. Align label, icon, location and effect.
- Valid control: unfamiliar concepts, costly/irreversible effects and repair
  instructions can require explanation. Progressive disclosure can move secondary
  help, but must not hide information needed to make the current choice safely.
- Check: ask what a user can predict from the actual control before reading a
  separate explanation. Use real localized content; do not fix one language by
  enforcing English casing or punctuation rules everywhere.

When a term or an instruction changes, check the product's established usage
in each affected language. Follow the instruction to the control it names.
Can the user find and use it in that state? Then look where else the same
term appears. Can the user tell, for example, whether “Remove” takes an item
out of a collection or deletes it everywhere? Allow inflection and shorter
labels where the context makes the connection clear. With Playwright you can
[check the label, accessible name and effect](../assets/playwright/README.md#check-which-record-a-button-opens).

Inspect the complete local group, not each string alone: title, tab, selected
filter, action, count and status can repeat the same noun or fact until useful
content is crowded out. Keep information that changes the current choice; put
background explanation in existing help/documentation when it is not needed at
that point. A generic all-items filter need not be repeated as a second heading.
The same holds across a collection: a value that is the default for nearly every
row, repeated as a badge on each, hides the rows that differ. Show the exceptions
and state the default once where the user needs it. A table column the user
sorts, filters or compares by keeps its value on every row.

A familiar contextual command may use an icon with an accessible name and a
discoverable explanation, following [Interaction](interaction-and-layout.md#make-disclosed-help-usable).
An unfamiliar or consequential action may still need visible wording. Separate
navigation from refresh/edit and make the destination/effect predictable. Remove
redundant persistent success narration without hiding pending, failed or stale
state. Check the whole header at realistic width; shortening every button into
an unexplained icon is not an acceptable density fix.

## Connect a count to the action it describes

When a nearby count describes exactly the population a command acts on, consider
one control that combines action and count instead of unrelated status fragments.
Keep its effect apparent through suitable wording or a recognizable contextual
icon and accessible name. A resource noun and number alone can look like passive
status or navigation. Keep configuration and refresh distinct when their effects
differ; grouping must not silently change the operation's scope.

Check the counted population against the actual affected objects, including
selection/filter changes and supported loading, failure or partial outcomes.
Retain meaningful pending/error/freshness feedback; an unknown count is not zero.
For async identity or propagation changes use [Data lifecycle](data-lifecycle.md).
Judge the complete rendered group and activate the real command: a shorter header
or a button containing a badge alone does not establish clarity or correct scope.

A global total may legitimately remain separate from an action on selected items.
Do not insert every nearby metric into a button, imply all items are affected
when only a subset is, or mandate icons where a visible verb is needed.

## Do not collapse distinct states into one decoration

Give each relevant state a truthful meaning: loading has no result yet; empty is
a successful result with no items; zero matches comes from a filter; unavailable
or failed reads do not establish emptiness. Show pending work and partial failure
without falsely announcing success. Retained data during refresh needs an
understandable freshness/error indication when it may no longer be current.

- Failure: an unavailable count is rendered as zero; one boolean uses Yes while
  another uses an unexplained dash; first-open failures look like an empty app.
- Decision: define the semantic vocabulary at the shared owner. Distinguish false,
  unknown and not applicable wherever the distinction changes interpretation.
  Display the same meaning consistently, including accessible text.
- Valid control: a documented dash can mean not applicable; it should not also
  silently mean false, missing or failed. A spinner may suit a short local action;
  structural loading placeholders suit content whose shape is known.
- Check: exercise initial load, refresh success/failure, genuinely empty and
  filtered-empty data, stale data and partial results. Verify the result reported
  to the user agrees with the authoritative operation.

Read the localized title, explanation, action and resulting status in sequence
with realistic names and values. What would someone think happened and what,
if anything, would they try next? When a follow-up fails, vary the main
result while keeping that failure the same. If the list cannot refresh,
can the reader tell a confirmed save from one
[awaiting confirmation](data-lifecycle.md#reconcile-writes-and-retries)?
Would “Try again” refresh the list or submit the change twice? Revise jargon,
blame or reassurance where it implies an unsupported cause, hides a result or
invites an unsafe retry.

When implementing async results or shared refresh, use
[Data lifecycle](data-lifecycle.md) for result identity, intermediate states and
propagation. Consistent status wording does not prove that consumers update.

When a result is unavailable because a prerequisite is missing, give the relevant
reason and supported next step in the working context. Verify that completing
that step can reach the result; use the data-lifecycle check for the actual
calculation path. A clearer message alone does not repair a permanently blocked
calculation. Do not invent a repair action when no user action can resolve it.

## Verify what the presentation implies

A status dot, trend arrow, badge, event stream or chart can assert a state,
comparison or event without stating it in a sentence. Identify what the audience
can reasonably infer in this context and connect material claims to their
available basis: source, object/population, measurement or event time and relevant
freshness. A connected indicator must mean what the product contract says was
checked, not merely that the screen mounted. Decorative animation must not pose
as live activity. Keep this check scoped to the affected display; no new global
claims register or analytics backend is required.

For a comparison, establish the measure, unit, population, period and baseline.
Do not invent a growth percentage when a baseline is absent, or substitute zero
for unknown data. A zero baseline needs an appropriate non-percentage treatment;
it is not evidence of zero growth. Explain the basis where it changes the user's
interpretation, without putting a methodology paragraph on every card.

When one number appears in several places, such as a tile, a tooltip, a chart
peak and a table total, check each place against a value computed outside the
display. Recompute the total for the selected range using the metric's
definition. Sum only additive values from non-overlapping parts that cover
the range. For example, count a returning visitor once for the period, even
if they appear on several days. Where only daily counts are available, the
period's unique count can remain unverified. See
[data lifecycle](data-lifecycle.md#establish-that-a-valid-result-is-reachable)
for the independent-input check. A change needs a direction: where lower is
better, a fall is good news. Show a change on a very small base or over an
incomplete period neutrally with its basis rather than styling it as a problem.

- Failure: success styling is fixed while the operation is pending or failed;
  generated events appear to be actual account activity; a trend claims change
  against a period the source does not contain.
- Decision: retain a supported claim, correct an evidenced mismatch, and mark an
  unavailable basis as unverified rather than declaring the display fabricated.
  Do not delete existing content merely because a screenshot cannot prove it.
  For a new design, use known facts or distinguish illustrative content instead
  of filling evidence gaps with invented achievements.
- Valid control: a clearly identified demo, simulation or prototype may use
  synthetic data. Keep that context in any independently delivered screen or
  export where its loss would mislead; a sufficient shared label need not be
  repeated on every cell. Ordinary loading skeletons need no sample-data label
  when they do not imply a measured result.
- Check: trace a representative claim to its actual source and compare the
  rendered and accessible meaning during success, pending, unavailable and stale
  states relevant to the change. Include a genuine supported claim and a clearly
  identified simulation as controls. Source inspection, supplied facts and an
  executed transition are different evidence; a static artifact cannot prove
  runtime propagation. Use [Data lifecycle](data-lifecycle.md) for that check.

## Announce meaningful updates

Make relevant search results, completion, waiting and error status available
without requiring visual observation or moving focus away from ongoing work.
Use the existing semantic announcement mechanism with enough object/action
context. Do not announce every cell refresh or turn the whole changing screen
into a live region; not every content change is a status message.

Check the resulting announcement and focus during an applicable async operation,
including repeated updates. Visible text or an `aria-live` attribute by itself
does not qualify assistive behavior; distinguish inspected semantics from an
executed assistive-technology check. For focusable restriction reasons and
composite controls use [Accessibility](accessibility-and-composites.md).

## Keep recovery in the user's working context

Attach fixable errors to their controls or affected object. Offer the appropriate
retry, edit, authorization route or other supported repair near the failed task.
On form submission, associate errors with their controls, make the first actionable
error reachable and preserve entered values. Use [Forms](forms-and-input.md) when
validation timing or input/submission handling changes. System-level failures may
need a form-level message rather than a fabricated field error. A diagnostics page can explain details without being
the only place the user can discover or recover from a failed operation.

- Failure: disabled Save gives no reason; a failed submit discards input; the user
  has to recreate selection to retry a bulk action.
- Valid control: a genuinely unmet prerequisite can disable an action when the
  reason and next step are available. Completed items in a partial batch should
  not necessarily be repeated with the failed ones.
- Check: fail once after entering realistic data, repair the relevant cause and
  finish. Inspect preserved input/selection and actual completed versus pending
  effects, not just the disappearance of an error toast.

## Primary references

- [Anthropic: user-facing interface language](https://github.com/anthropics/skills/blob/53048666b05b4799081517d00e09e0a2dd688678/skills/frontend-design/SKILL.md)
- [Cloudscape: validation and recovery](https://cloudscape.design/patterns/general/errors/validation/)
- [Cloudscape: loading and refreshing](https://cloudscape.design/patterns/general/loading-and-refreshing/)
- [Cloudscape: table states](https://cloudscape.design/patterns/resource-management/view/table-view/)
- [WCAG: status messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)
