# User remarks on a delivered interface

Use when a user remarks on an interface they have been shown or given, before
acting on the remark, and for the class closure of any visual or interaction
repair. A remark is evidence about the product and about the checks that let it
through; fixing the named spot is where the work starts, not where it ends. In
one product, 42 of 94 remarks were against a rule already written down, 9 were
regressions and 43 asked for something no rule said; 28 repeated a class of
defect that had already been named.

## Contents

- [Preserve the observation](#preserve-the-observation)
- [Classify the remark](#classify-the-remark)
- [Against a written rule](#against-a-written-rule)
- [Regression](#regression)
- [New requirement](#new-requirement)
- [Close the defect class](#close-the-defect-class)

## Preserve the observation

Before grouping feedback from a preview or a delivered build, retain the
original words or a precise pointer to the example in the existing work record.
Keep the state, the distinction the user needs to make and a check that would
fail while the symptom remains. A crop locates the symptom. Recover the whole
view for context. Keep private captures in their authorized location.

When reconciling observations after the
[initial reading](visual-judgment.md#read-the-whole-view-before-the-explanation),
retain findings from the task reading alone, from technical checks alone and
from both. Record observations prompted by a later example separately, and
keep each distinct consequence even when findings share a cause. A clean
technical report cannot settle an ambiguous action owner, and a correct first
answer cannot settle a missing label at another width. Use the original view,
data or neighboring state to confirm the disputed distinction. Keep it open
when evidence is insufficient.

Try a partial repair. Opening the correct session can still leave an idle
session looking active. Preserve both outcomes through assignment and review.
Repeated sightings can share a check when the same cause and observation
cover them. For a new surface derive the distinction from the task before
showing it, without inventing a user report.

## Classify the remark

Decide the kind from the product's written rules and its history, not from how
the remark is worded:

- **rule**: a rule the product already has in writing (its design document, an
  acceptance check, a component contract) says what the remark says;
- **regression**: the behavior was right in an earlier revision and is not now;
- **requirement**: no written rule covers it; the user is stating a new one.

A regression that also breaks a written rule takes both procedures and is
recorded as a regression. Where the history or applicable rule is still
unknown, keep the observation unclassified (`remark:`) until checked. A
missing history does not establish a new requirement.

Start the existing tracker step, checklist line or note with the kind and a
colon. Record who found it (`[owner]` for user feedback or `[self]` for an
internal finding) and where (`[preview]` or `[installed]`) when known.
Keep unknowns visible and separate from confirmed counts. A correction
caught internally before showing the work is not a user report.

```text
rule: [self] [preview] section header starts 6 px right of the row labels at 390 px
regression: [owner] [installed] the filter menu closes on the first keystroke again
requirement: [owner] [preview] long project names should wrap
remark: [owner] the open session looks active even when idle
```

## Against a written rule

First [check the rule itself](visual-judgment.md#establish-which-source-governs-each-decision).
If it encodes the disputed behavior, correct the premise and the check together
where the intended outcome is established. Otherwise find what the check missed:
the property it did not measure, the state it did not enter (an open panel or
menu, a table view, a window near the end of its span) or the data it did not
use (real long names, a full list, a scrollbar the test browser hid). Fix the
check first, so that it fails on the reported spot, then fix the spot and see it
pass. A missing state or data set goes into the product's
[measurement matrix](browser-checks.md#walk-the-measurement-matrix). Fixing only the spot leaves the next breach of the same rule for the user to
find.

## Regression

Write a test that fails on the revision the user saw, or on the last revision
where the behavior broke, and passes after the fix; keep it in the product's
tests. A test that passes on that base does not reproduce the remark: find the
state, data or width that does before fixing. Test design follows
[Acceptance](scenario-testing.md#choose-distinguishing-checks).

## New requirement

Propose the rule in terms a measurement can decide, and show its consequence on
real data: which screens and elements it changes, at which widths and states,
and what it costs elsewhere, such as a longer row or a wrapped label. It becomes
a check only after the user confirms it; until then the remark stays open as a
question. A rule an agent wrote, including one in the project's design document,
is not the oracle, as the
[interface review](../../route-subagents/references/review-and-continuity.md#review-an-interface-change)
treats such a premise.

## Close the defect class

Whatever the kind, close the defect class before finishing a visual or
interaction repair: name the class, find its shared owner (component, style,
token or layout rule), list the consumers it reaches and check each, or one
representative of each distinct composition, with the same measurement as the
reported spot. Report that list; a defect fixed only where it was reported is
still open elsewhere. A one-off copy or data edit needs no sweep. Defect closure
stays narrower than systemic acceptance, as
[Acceptance](scenario-testing.md#derive-the-scenario) says.
