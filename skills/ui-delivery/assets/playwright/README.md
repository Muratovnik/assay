# Optional Playwright evidence examples

Use the existing product harness and reporting. These are small, project-adaptable
examples, not a new installed skill, runner or stable cross-product package API.
Node.js is needed only for these examples, not for Agent Assets source validation
or native-client installation. No dependency is installed by importing them.

## Launch the expected browser

```js
import { chromium } from 'playwright';
import { launchBrowser } from './launch.mjs';

const browser = await launchBrowser(chromium, { headless: true });
```

Each Playwright release expects one build of each browser. When that build is
missing, `launchBrowser` throws an error with its path in `expected` and the
other builds of the same browser found beside it in `present`. The helper does
not switch to one of them, since a result from an unnamed browser cannot be
compared. Install the expected build if that is permitted, or pass a present
path as `executablePath` and record its revision with the result. A successful
launch starts one browser and reads nothing else.

Do not check `chromium.executablePath()` instead: it names the full Chromium,
while a headless launch uses the separate `chromium_headless_shell` build.

## Observe the risky state before helpers change it

```js
import { observeUi, observeUiSequence } from './evidence.mjs';

const context = { build: testedRevision, scenario: 'create-connection',
  state: 'after-add', data: fixtureRevision };
await page.getByRole('button', { name: 'Add connection' }).click();
const evidence = await observeUi(page, {
  context, targets: { editor: '#connection-name', save: '#save-connection' },
  regions: { workspace: '#workspace' },
});
await testInfo.attach('after-add-observation', {
  body: JSON.stringify(evidence, null, 2), contentType: 'application/json',
});
```

The selectors must identify exactly one element in the top document. Missing or
ambiguous selectors fail; there is no fallback to an unrelated element. Focus,
viewport intersection, sampled hit reception and scroll offsets are observations,
not a generic accessibility/actionability certificate. The scenario still needs
real activation, its intended effect and the legitimate neighboring control.
Shadow-root/frame traversal and assistive-technology output are not implemented.

For an affected transition, call `observeUiSequence(page, options, sampleCount)`
after the real trigger, with a capture budget chosen for that task. It yields
bounded observations separated by animation-frame opportunities; tool overhead
can miss frames. It does not prove smoothness, capture every frame or replace a
recording when that is required. The 600-sample ceiling is a resource guard, not
a UI-performance requirement. The helpers never disable motion or set focus.

## Read the first view

Before any scrolling, focus or expansion, call `readSurface(page, { context })`
from `layout.mjs`. For a subsequent panel or popup, narrow the inspection with
`scope`, a unique top-document CSS selector. Context has four string fields:
`build`, `scenario`, `state` and `data`. Take a fresh reading for a new state.

- When the visible UI gives a clue, `review` starts with one `task` question
  assembled from the observed `signals`. Each gives a count of candidate boxes
  and `atPx` samples of their top-left corners in viewport CSS pixels (first
  two and last in document order). These positions guide a closer look. They
  do not prove distinguishability, hit targets, stored state or intent.
  - `cutText` looks for text extending outside a box with hidden or clipped
    overflow. Check the visible words in context and how a reader recovers
    them. A deliberate abbreviation can work.
  - `implicitSubmit` samples editable single-line inputs when the form's
    first submitter is hidden and a later one is visible and enabled. A
    hidden default can still be activated or block submission. Compare
    Enter and a click from identical valid input in an isolated test.
    The probe does not send anything or infer what handlers will do.
  - `submitOrder` samples the same fields when the browser's
    [default submit button](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#implicit-submission)
    is visible and another visible, enabled submitter follows it.
    Several actions may be intentional. Inert controls and a select's
    picker do not count as later actions. Enter can still activate an
    inert default in Chromium. A default may be disabled or sit outside
    the form and belong to it through the `form` attribute.
    Check [which action the field invokes](../../references/forms-and-input.md#give-submission-one-owner).
  - `readings` samples meters, progress indicators and direct text with
    percent or currency signs. Check units, freshness and the marks against
    the relevant data. A button or status can also supply a reading.
    Clipped text nodes are deliberately excluded to avoid inferring a
    hidden amount. Inspect them visually, along with plain counts, custom
    drawings and split labels that can escape this sample.
  - `choices`, `actions`, `fields`, `links` and `feedback` use native elements
    and common accessibility attributes. Follow the actual task and look for
    missing feedback too. `feedback.withText` counts sampled feedback regions
    with text geometry in view. An empty region may be waiting for an update.
    A nonempty one may still show an earlier result. Check the actual message,
    its timing and any nontext cues. Compare safe cases before and after the action.
    No label, number from the content, field value or URL goes into these signals.
- Look at both `atPx` positions of each proposed comparison. Words, values
  and drawing keys stay in the page. A shared cue can work when the row,
  heading or surrounding state visibly identifies the target.
  - `covered-target` locates a control, focused element or current item and
    the layer that receives its center point. Check the image before scrolling.
    On disposable data in the same state, try
    `await page.mouse.click(...item.pointPx)`
    or a touch at that point. What actually changed? Compare with the
    intended action on an unobstructed neighbor. A locator action can
    [scroll the target into view](https://playwright.dev/docs/input#scrolling).
    A layer may be intentional. The [hit stack](https://developer.mozilla.org/en-US/docs/Web/API/Document/elementsFromPoint)
    can miss visual covers that ignore pointer events, clipped controls,
    popup overlaps and obstructions away from the center. Check focus
    separately. With focus in a [modal dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/),
    the point sample stays with the dialog and external controls linked
    by `aria-controls`, `aria-owns` or `popovertarget`. Check unlinked
    popups and whether the background is actually inert separately.
    Up to four questions prioritize focus and current items.
    The sample covers one focus, 32 current targets and 128 other controls.
    Extra candidates contribute to `omitted`.
  - `competing-controls` pairs equal labels, matching icon-only images or
    SVG shapes, or two clipped labels with up to eight matching text
    runs in order. Each differing run must start to diverge outside both
    boxes. Native radio and checkbox labels count.
    Compare choices and separate regions across the viewport. Within one
    region the search otherwise spans six root font sizes in each direction.
    Separate labeled list or table rows can explain repeated actions.
    Distinct pairs take priority over repeated matches of the same words
    or artwork in one region. Extra matches still use any remaining slots.
  - `similar-groups` compares nearby navigation, tabs, toolbars and radio
    groups with matching sets of font, color, background and corner styles.
    Predict which area changes before trying each set.
  - `state-cues` compares short text elements in a group. It looks for the
    same mark with different paint, including in repeated rows, or siblings
    with different declared states such as selected and unselected tabs.
    `basis` is `paint` when sampled colors differ and `state` when only the
    state comparison raised the question. At the two positions, check the
    exact decision a person can make. Look for an independent visible cue
    and check the corresponding records. Row striping may be incidental.
    This sample skips nested markup, generated marks and image backgrounds.
    Styles and state attributes cannot establish a visible failure.
  - `repeated-feedback` pairs matching status text. Change just one object
    and check both responses. `repeated-readings` samples equal bare numbers
    in a table column or description list, one pair of plain text cells per
    table or list. Check headings, units and source
    data before deciding whether the repetition matters.
  - These are partial comparisons. They can miss custom drawings, visually
    similar words, distinctions lost to low contrast and different drawings
    of the same symbol. The label check discounts ink matching a solid RGB
    background. It cannot establish how the pixels look. Read the actual view.
- The frame comparison groups horizontal writing by
  direction and nearby frame starts (within two root font sizes of the first,
  spread over one CSS pixel). These are search limits. They neither set a
  design tolerance nor establish that a group belongs together. Compare the
  proposed group with the whole view and check any missing peers directly.
  Offsets are signed physical distances from the top frame of the group.
- `artwork-edges` pairs a full-width picture that reaches the inner bottom
  border with one that stops short. Match frame origins (`atPx`) to
  `bottomGapsPx` in document order. Compare the painted result at another
  width before deciding whether the strip belongs there. This samples up to
  64 clipping frames with children in the viewport and reports up to eight
  pairs. It checks the last child (a loaded image or a background, including
  decorative color blocks) in matching sibling structures with at most one
  wrapper. It measures boxes with one CSS pixel of rounding tolerance.
  Check transformed frames, overlays and transparent areas visually.
- For a vertically scrolling table or list, `review` samples the first
  semantic row group. `measured` counts laid-out rows in that group.
  `inReach` counts rows fitting vertically whose top and bottom hit the row
  at the center of the visible width. Sticky headers and footers can
  intercept those hits. Check the paint and remaining groups directly,
  especially for virtual lists, disabled rows or transparent overlays.
  `frameHeightsPx` starts with the scroller and follows up to four larger
  enclosing frames within the scope. Check which of these frames represents
  the available space and what else shares it.
- `neighbors` compares the edges of visible sibling sections, articles and
  figures that contain a heading, figure, caption, canvas or table. It gives
  their physical order, gap, facing borders and padding, horizontally (`x`)
  or vertically (`y`). Check the labels and any divider on screen. Borders
  of zero width cannot rule out a divider painted another way.
- `inline-marks` groups similar measurements by their signed vertical offsets
  in CSS pixels. Positive is below the estimated middle of a capital H or
  lowercase x in the neighboring font. `atPx` lists the top-left positions.
  `inlineMarks` preserves each pair of structural selectors and any gaps.
  Compare the same mark in the other affected views. Choose the reference
  letters from the product's typography. For other scripts, use appropriate
  local glyphs and check their shapes directly.
  [Inline measurements](inline-marks.mjs) use a text range and font metrics,
  the icon box and, for SVG, the transformed geometry. These estimates cannot
  establish optical centering or final paint. Verify ambiguous pairings,
  transparent targets, strokes, clipping and effects visually. The search
  samples small SVGs and images near single-line labels. It can miss custom
  drawing, long groups and marks several wrappers from their text.
- `edges` gives the frame and first visible text start of headings, captions,
  grouped controls and selected items. Compare peers in the same visual column
  and account for intentional insets. The label is a tag and first class for
  orientation, not a unique selector.
- `scrollports` gives nested scrolling boxes with overflow. Frame and content
  are width/height pairs. Gutter estimates exclude borders. A mask on the
  same scrolling element can affect its scrollbar. Check actual paint in the
  affected area. An effect on a child or overlay needs separate inspection.
- `pointer-paths` suggests short walks across a gap between controls or a
  small mark crossing its container edge. `flatControls` counts candidates
  with one zero dimension. Compare those with the data, including any
  legitimate zero values. The inspection never moves the pointer.
- `omitted` counts excess candidates or results at the limits of 96 controls
  or feedback regions, 256 short state samples, eight proposed comparisons, 40 landmarks,
  24 scrollports, 64 panels, eight adjacent pairs, 32 inline marks and 12 paths. Narrow
  the scope to inspect the rest. The inventory excludes offscreen boxes and does
  not enter frames or shadow roots. Overlapping layers can conceal content.

No automatic verdict is assigned. An empty inventory is a reason to identify
targets from the actual UI. Use `measureText` for custom components and
specific selectors, or use equivalent measurements already in the product.

### Check the next press

A locator can find a button in its new position. A user about to tap it
may hit its neighbor. To check a change within the same document, wrap
one planned, authorized action in `readSurfaceAfter` from `layout.mjs`.
It calls the supplied function once and returns the resulting surface
reading with additional questions. Keep the scope present on both sides.
The callback owns any wait for the intended result.

```js
const next = { ...context, state: 'options open' };
const view = await readSurfaceAfter(page, { context: next }, async p => {
  await p.getByRole('button', { name: 'Options' }).click();
});
console.log(view.review, view.omitted);
```

- `moved-target` locates a control whose previous center (`pointPx`) no
  longer reaches that same element. `nowPx` is the new center and `nowHits`
  says whether the control receives that point. If `wasDisabled` is true,
  the control was visible but unavailable before the change. On disposable data, try
  both points in separate copies of the resulting state. Compare what
  actually happened. One example represents `count` targets with the same
  rounded displacement, prior availability and center hit result. The
  focused target takes priority. Otherwise the sample favors an old point
  over another available control, especially a sibling. This helps locate
  a possible wrong choice. Check the effect and whether the targets belong
  together.
- `clipped-target` gives the center of a control outside an ancestor with
  hidden or clipped overflow, the axis and both box origins. Check the
  intended visibility, pointer access and keyboard path. A newly
  encountered control can also belong to a deliberately hidden panel.
  When testing keyboard access, use a real Tab step, let the view settle
  and read it before clicking or scrolling. Both `readSurface` and
  `readSurfaceAfter` can flag a focused button or link even when its
  frame was already collapsed. The browser's `:focus-visible` state does
  not prove the user can see the command. Look for an equivalent visible
  control and verify what Enter does only on disposable data.

The comparison uses viewport CSS pixels and skips a changed viewport,
page scroll or detected ancestor scroll. It holds references only through
this step. Removal, replacement and intermediate motion can escape it.
It samples the same target counts as `covered-target`, separately for
clipped boxes and for visible disabled controls before the step.
Up to four point questions appear together.
Narrow the scope if `omitted` is nonzero. A frame collapsed to two pixels
or less on the clipping axis is treated as concealed unless a keyboard
command has focus there. The focus check skips commands with visible
labels and controls like checkboxes that can have a separate presentation.
A label does not hide the loss of a previously visible button from the
comparison. Inspect missing actions directly. A sample cannot establish
that a control was meant to stay put.

An action can still take focus with `pointer-events: none` or inside an
`aria-hidden` region. If that stop appears clipped, the reader asks the
browser for its intersection with the viewport. Only a zero-area result
supports this extra question. A visible fixed control can escape the
frame. If the measurement is unavailable, times out after 250 ms, or
loses the focus or position it sampled, `omitted` increases. Read again
in a stable state. Check the actual focus indicator and action, and use
`aria-hidden-focus` in the [accessibility scan](#scan-an-actually-open-state)
when available. Geometry cannot establish what is exposed to assistive
technology.

### Account for the first reading

Use the existing report or `reviewSurface` from `layout.mjs`. Start with the
reader's own questions, including doubts outside the samples. Keep them on
the original view even after a later action changes the screen.

```js
const concerns = [{ question: 'Does leaving also discard the draft in the other pane?' }];
const open = reviewSurface(view, undefined, concerns);
console.log(open.inconclusive);
// After checking both panes on a disposable fixture, use the same question objects.
const answers = new Map();
answers.set(concerns[0], {
  decision: 'explained', cue: 'The exit is inside the named pane',
  predicted: 'one-draft', observed: remainingDrafts === 1 ? 'one-draft' : 'other',
  comparison: 'Closing the other pane instead kept the first draft on reopen',
});
const report = reviewSurface(view, question => answers.get(question), concerns);
```

Return the report to `sweepStates` or `sweepMatrix` as a measurement.
The synchronous callback also receives each original `view.review` entry,
a whole-task question even when the scan found nothing, and a coverage
question when candidates were omitted. The example answers just one concern.
Use nonprivate labels for the predicted and observed outcomes on the same
scale. Establish the prediction first and get the observation independently.
A mismatch or `{ decision: 'defect', evidence: '…' }` goes to `findings`.
Unanswered, ambiguous, deferred or incomplete entries stay `inconclusive`.
Both prevent a pass. Inspect `explained` for the supported comparisons.
The helper checks supplied answers for completeness and consistency.
It cannot establish their truth or recover a doubt the reader never supplied.

### Probe a mask over a scrollbar

On an isolated, scroll-safe fixture only, opt in with
`readSurface(page, { context, probeMasks: true })`. It reads the initial
geometry first. For up to three masked axes with reserved scrollbar space
it compares the native strip with its mask temporarily disabled by Playwright
screenshot styling. It samples the current position and, if needed, 10% and
90% of travel. At each position it checks both captures for repeatability.
The images stay in memory. The helper restores the scroll offset in a
`finally` block. Scrolling can load data or change other state. Reload your
fixture if that matters. The default does no scrolling or capture.

A changed strip locates the effect to inspect. Look at that offset with
visible scrollbars to distinguish the thumb, track, background and overlays.
An unchanged sample says nothing about other offsets or whether a competing
style overrode the probe. Hidden scrollbars, incomplete strips, unstable
captures and unsampled axes leave open questions. Use the product's own
paint test for custom scrollbars, transformed elements or moving content.

## Check a choice before revealing hints

For a consequential choice, wire [journey.mjs](journey.mjs) into the existing
scenario at the first whole view. It runs `readSurface` itself. For example,
on a disposable draft with product-specific callbacks:

```js
import assert from 'node:assert/strict';
import { matchReview, reviewTask, reviewLine } from './journey.mjs';

const report = await reviewTask(page, {
  context, mode: 'phone-390',
  first: readChoiceFromWholeView,
  exercise: async (page, choice) => {
    const observed = await leaveAndReadDraft(page, choice);
    await restoreDraft(page);
    const comparison = await leaveAndReadDraft(page, otherExit(choice));
    return { observed, comparison };
  },
  answer: explainCandidate,
});
const result = matchReview(expectedCase, report);
console.log(reviewLine(expectedCase, report));
if (result.status !== 'checked') await attachForReview({ result, report });
assert.equal(result.status, 'checked', result.gaps.join(', '));
```

- `first(page)` gets no detector output. Supply the actual initial reading,
  for example `{ choice: 'inner', cue: 'next to file', predicted: 'draft-kept', concerns: [{ question: 'Does the outer exit discard the draft?' }] }`.
  Replaying an old choice tests regression, not fresh discovery.
- `exercise(page, choice)` performs the authorized action and comparison.
  Read the same record before typing again. Return nonempty outcome labels
  on the prediction's scale. An interrupted attempt stays inconclusive.
- `answer(question, outcome)` is synchronous and runs after the attempt for
  each detector question and each concern. Follow the [reply format](#account-for-the-first-reading).
  The helper compares the initial prediction for the whole task itself.
- Derive `expectedCase` independently from the current plan. Use `build`,
  `scenario`, `state`, `data` and `mode` (include the relevant width or
  input mode). Use nonprivate labels of 1–64 ASCII letters, digits, dots,
  underscores, colons or hyphens. Refresh the build label after edits.
  Use an opaque fixture label instead of a path. Missing or stale results
  yield `unresolved`. The console line signals activity without the answers.
  Assert case identity and the report in the test. A log alone cannot prove
  coverage.

For a handoff, if you kept the original first reading, pass it as
`expectedCase.initial` to both calls. Use the same shape as `report.initial`
with `choice`, `cue`, `predicted`, an ordered `concerns` array of question
strings and, when present, `surface`. This last field binds additional
scan questions beyond the whole task to the original view, including their measured
targets. Keep each `surfaceIndex` with its row even if two panels have
identical measurements. A `surface` gap means a question was dropped, added or altered,
or two copies have conflicting answers. Reordering and identical retries
are harmless. Reports from before this field cannot establish that coverage.
Without an independent original the check uses the reading in the report and cannot
detect a coordinated edit to both halves. Each first-reading answer carries
its zero-based `concernIndex`. For example, `missing:1` and `unknown:2` mean
the second answer is missing and a third was unexpected. Inspect the other
answers in the original report. Changed wording, conflicting replies or
missing addresses leave gaps. For older reports without indexes, only unique
question text identifies a concern. An identical retransmission is harmless.
This checks the supplied reading and reply evidence. It cannot verify the
truth of an answer or recover a question the scan and reader never raised.

## Vary one condition

Use `comparePaths` from [journey.mjs](journey.mjs) on disposable data when
the same task can reveal a hidden dependency. For example:

```js
import { comparePaths } from './journey.mjs';

const result = await comparePaths(page, {
  context,
  setup: resetAndEditNorth,
  condition: readFirstVisibleSite,
  vary: page => page.getByRole('button', { name: 'Reverse order' }).click(),
  act: page => page.getByRole('button', { name: 'Save' }).click(),
  observe: readSavedSitesAndNotice,
  expected: { northChanged: true, southChanged: false, notice: 'north' },
});
```

`setup(page)` prepares each path and returns a key read from the initial
state. Use a value that would differ if the reset failed. `condition(page)`
must agree at both starts and differ after `vary(page)`. The helper calls
`act(page)` on each path, then compares each named field from `observe(page)`
with its expected value. Check the actual records and visible feedback.
Supply `changed` with the same fields when the product requires a different
outcome on the second path. Values must be nonempty strings, finite numbers
or booleans. Missing readings, incomplete resets and failed interventions
stay inconclusive. Keep runner diagnostics for exceptions. The result names
fields and paths without storing the raw values. Return the result to the
state sweep or assert `result.pass` directly.

For keyboard submission, vary which element has focus and keep the key
the same. Use a disposable form that supports Enter in a single-line field.
Here `restoreDraft` returns one string identifying the record and value
read back after a reset.
`readResult` checks the saved record and the feedback visible to the user.

```js
const keyboard = await comparePaths(page, {
  context,
  setup: async p => {
    const start = await restoreDraft(p);
    const button = submitButton(p);
    await button.focus();
    assert.ok(await button.evaluate(e => document.activeElement === e));
    return start;
  },
  condition: p => singleLineField(p).evaluate(e => document.activeElement === e),
  vary: p => singleLineField(p).focus(),
  act: p => p.keyboard.press('Enter'),
  observe: readResult,
  expected: { intendedUpdated: true, neighborChanged: false, confirmed: true },
});
assert.ok(keyboard.pass, JSON.stringify(keyboard));
```

Set focus directly only to isolate activation. Test tab order and a real pointer
press separately when those paths matter. Keep these checks independent
of assertions about a particular arrangement. If placement is part of
the design, check the required relation in its own test. If a target
moves between presses, also try the old point and check the actual effect.

## Walk across a boundary

Use a dedicated page with no concurrent input, the product fixture's real
points and the visible readout. A move straight
to the next target can jump over a one-pixel change of state.

When `view.review` includes `pointer-paths`, check the proposed `from` and
`to` on the current plot before using them below. Recompute after any
scroll, resize or state change. The helper samples interactive figures.
It prefers the narrowest positive gap it can reach between adjacent sibling
controls, up to 12 CSS pixels or one root font size, whichever is smaller.
It also looks for small leaf boxes extending beyond the group's bounds.
It takes at most one path of each kind per group and direction. A sample
can miss a different boundary, an overlapping target or a custom canvas.
Use actual painted geometry for any remaining cases. A proposed path alone
cannot show that a mark is visible or that a user can act on it.

```js
import { walkPointer } from './pointer.mjs';
const trace = await walkPointer(page, {
  context, surface: '#plot', from: insideA, to: insideB,
  read: async (page) => {
    const active = page.locator('#hint .current:visible');
    const count = await active.count();
    if (count === 0) return null;
    if (count === 1) return active.innerText({ timeout: 500 });
  },
});
console.table(trace.runs);
```

Use non-sensitive values that uniquely identify what the user sees, such as
the highlighted row, or map them to stable aliases. In a populated hint
several names may always be present. Explicit `null` records no response
at that sample on a valid surface. An empty or ambiguous reading, lost
target, missing or misdirected pointer event, or offscreen point is
unmeasured. Supply the receiving surface's
CSS selector to check the hit belongs to it. For delayed responses, supply
a bounded `ready(page, point)` that waits for the relevant state or returns
`false`. A sampled absence alone cannot prove a delayed effect never appeared.

The walk positions the pointer at `from`, then follows a straight line in
main-frame viewport coordinates to `to` and back, at most one CSS pixel
per step, up to 401 samples including the return. Keep walks short. The
helper waits for paint opportunities and groups consecutive equal readings.
It can miss intermediate frames. Check the surrounding stable regions,
the boundary and the return. A legitimate change of owner should be visible
in the adjacent data and the action it selects.

## Check which record a button opens

When a label could point to the wrong record, use a known state in an
existing Playwright Test scenario. Here North and South each have one
button. The task is to edit North. The fixture gives North the reference
`N-17` and South `S-42`. Set expectations from that task and the agreed
wording for this language, independently of the strings the view loads.

```js
const edit = page.getByTestId('north').getByRole('button');
const editor = page.getByRole('dialog');
await expect(editor).toHaveCount(0);
await expect(edit).toBeVisible();
await expect(edit).toHaveText('Edit', { useInnerText: true });
await expect(edit).toHaveAccessibleName(/^Edit (?:site )?North$/);
await edit.click();
await expect(editor.getByRole('textbox', { name: 'Reference' })).toHaveValue('N-17');
```

The visible label can be short while the accessible name identifies the
site. Try changing just the label, just the site in the name, then just
which record opens. Each should fail its own check. If the record cannot
be identified, leave the effect unverified. For clipped or obscured text,
inspect the painted label too.

## Check an edit on return

For an authorized, disposable scenario, take one field through a real change,
exit and return. Check the same record outside the editor and again on entry,
before typing or resetting anything. Here the field should accept the
reference unchanged and Escape should discard it.

```js
import assert from 'node:assert/strict';
import { checkEditReturn } from './evidence.mjs';

const editor = page.getByRole('dialog', { name: 'Edit delivery' });
const field = editor.getByRole('textbox', { name: 'Reference' });
const intended = 'test reference';
const report = await checkEditReturn(page, {
  context, editor, expect: 'discard',
  readSource: () => page.getByTestId('delivery-reference').innerText(),
  open: async () => {
    await page.getByRole('button', { name: 'Edit delivery' }).click();
    await field.waitFor({ state: 'visible' });
  },
  readDraft: () => field.inputValue(),
  change: async () => {
    await field.fill(intended);
    if ((await field.inputValue()) !== intended)
      throw new Error('Reference changed during input');
  },
  leave: async () => {
    await page.keyboard.press('Escape');
    await editor.waitFor({ state: 'hidden' });
  },
});
assert.equal(report.status, 'verified');
```

The helper takes `edited` from the field after `change`. Even a truncated
draft can produce `verified`. Check acceptance inside `change` once the
field has processed the input. If the field formats the value, derive the
[expected draft](../../references/forms-and-input.md#follow-input-through-correction)
from the supplied value and the product's formatting rules.

Name the route in `context.state`. Repeat from clean data with the product's
other exits, such as a close icon or navigation. Assert `report.status`, or
return the report to a matrix measurement. A working comparison uses the
same field, starting value and changed input. The product sets the expectation.

| `expect` | Value outside | Value on reopening |
| --- | --- | --- |
| `discard` | original | original |
| `resume` | original | edited |
| `commit` | edited | edited |

Use a unique, stable editor locator. Supply callbacks that await the product's
readiness for each step, including asynchronous commits and rehydration.
Both readers must return the same kind of scalar (string, boolean or finite
number) with the same units and formatting. Normalize a formatted value in
the reader. For an operation that replaces the record, changes its identity
or transforms the value beyond recognition, use the product's own assertion.

The report retains the provided context and comparisons, with no field
contents. `verified` and `refuted` require a distinct edit, a close and a
return. Missing readings, different initial values or an unobserved transition
yield `unverified`. A failed action or a thrown reader error fails the caller.
If the outside reader is another UI view, the comparison establishes agreement
between views. To establish durability, also verify the authoritative record.
The caller owns cleanup, including the reopened editor.

## Check delayed text

Use `checkVisibleEffect` from `evidence.mjs` to check a **newly rendered
phrase**. Pick a stable selector for its visible host. A role count can
include a hidden description or miss the host. For example, on a list
where only truncated labels expand:

```js
const report = await checkVisibleEffect(page, {
  context: cell, selector: '.hint', text: shortTitle, expect: 'absent',
  trial: {
    trigger: (p) => p.locator('#short').hover({ timeout: 1000 }),
    active: '#short:hover',
    ready: '#short[data-hint-resolved]',
  },
  control: {
    reset: (p) => loadOrders(p),
    trigger: (p) => p.locator('#long').hover({ timeout: 1000 }),
    active: '#long:hover', text: longTitle,
  },
});
```

Arm the observer before the trigger. Active and ready are top-document CSS
selectors that start unmatched. Choose a product signal that follows the
opportunity to render **for this trigger**, including its delay. The example
assumes the app already signals resolution. Without one, omit `ready`.
Observed text can still establish presence or refute absence. A conclusion
that the words never appeared needs both readiness and a successful positive
control. Missing evidence, a lost interaction or a timeout leaves it unverified.

`expect` takes `present` or `absent`. `status` describes that expectation as
`observed`, `refuted` or `unverified`. Return the report directly from a
matrix measurement. It acts and the control resets the view, so give it a
separate state or run it last. Bound the action itself: the observation
budget (`timeoutMs`, default 1500 per trial) cannot cancel a caller's action.
Choose an HTML text container. The probe checks the browser's rendered
text, including line breaks and hidden insertions, against text ranges and
ordinary clipping. If a match cannot be mapped back to characters, as with
some text transformations, the result stays unverified. It cannot certify
generated content, SVG labels, contrast, stacking or every frame. Inspect
the painted view for placement and occlusion.

## Scan an actually open state

```js
import AxeBuilder from '@axe-core/playwright';
import { scanAccessibility, triageFindings } from './evidence.mjs';

await page.getByRole('button', { name: 'Open editor' }).click();
await expect(page.locator('#editor')).toBeVisible();
const report = await scanAccessibility(page, {
  context: { build: testedRevision, scenario: 'edit', state: 'error-open', data: fixtureRevision },
  scope: '#editor', rules: ownerSelectedRuleIds,
  createBuilder: ({ page }) => new AxeBuilder({ page }),
});
const result = triageFindings(report, approvedStateLocalWaivers);
await testInfo.attach('accessibility', {
  body: JSON.stringify({ report, result }, null, 2), contentType: 'application/json',
});
expect(result.active).toEqual([]);
expect(result.needsReview, 'Unresolved accessibility results need review').toEqual([]);
// Keep unusedWaivers visible for removal/review; never treat them as waived findings.
```

Use a fresh builder and the project's actual `@axe-core/playwright` dependency.
Do not change rule selection, add dependencies, download browsers or attach live
customer data without the owning task's permission. Scope presence is checked;
engine errors propagate. `incomplete` results remain `needs-review`, even when a
waiver matches. No full-WCAG, keyboard, screen-reader or visual-quality claim follows.

Waivers match exact rule, target array, scenario and state, require a reason and
an ISO expiry date, and are returned in the report rather than discarded. Wildcard
waivers are refused. A changed target, expired waiver or different state remains
an active finding. Only flat top-document selector targets can currently be waived;
more complex axe targets remain findings. Unknown finding kinds are rejected.
There is no automatic ignore-file, autofix, hook or taste-based rule.

The summaries omit raw HTML and input values. CSS selectors and images can still
contain identifying data: inspect artifacts before sharing. DOM observation,
accessibility scan and screenshot are different captures, not an atomic state.

## Measure alignment instead of judging a screenshot

```js
import { measureText, compareEdges, compareRow, indicatorStyle, indicatorDiff } from './layout.mjs';

const context = { build: testedRevision, scenario: 'settings', state: 'default', data: fixtureRevision };
await page.setViewportSize({ width: 390, height: 844 });
const layout = await measureText(page, { context, targets: {
  header: '#display-header', theme: '#theme-row', units: '#units-row', contrast: '#contrast-row',
  more: '#more-display', digest: '#digest-label', digestBox: '#digest-box',
} });
// Decided before measuring: contrast is a sub-item, indented at least 16px.
const edges = compareEdges(layout, {
  groups: [['header', 'theme', 'units', 'more']],
  offsets: [{ target: 'contrast', from: 'theme', min: 16 }],
});
expect(edges.findings).toEqual([]);
const row = compareRow(layout, { control: 'digestBox', text: 'digest' });
expect(row.pass, row.detail).toBe(true);

const snapshot = () => indicatorStyle(page, { context, target: '#apply' });
const initial = await snapshot();
await page.getByRole('button', { name: 'Apply changes' }).click();
const afterPointer = await snapshot();
await page.locator('#apply-hint').click();  // moves focus off and sets where Tab starts
await page.keyboard.press('Tab');
const afterKeyboard = await snapshot();
expect(afterKeyboard.active).toBe(true);
expect(indicatorDiff(initial, afterKeyboard)).not.toEqual([]);
expect(indicatorDiff(initial, afterPointer)).toEqual([]);  // only if the product's policy says so
```

`measureText` returns each target's box, its visible text line boxes, the first
line's left edge and vertical center, and clipping flags. Line boxes come from the
rendered text, so padding, markers and wrappers that move the text are measured;
an element's own box is not its text edge. `firstLine` is `null` when nothing is
visible: hidden, transparent, collapsed and screen-reader-only text does not count,
and `compareEdges` reports such a target as `missing` rather than passing it.
`clipped` reports evidence of a cut. It sets `overflow` when a box that
hides overflow cuts it, and `ellipsis`, `nowrap` or `lineClamp` when that style is
in effect on the cut text. A style that cuts nothing at this width is not
reported. Chromium can return both the full text run and its shorter visible
fragment at an ellipsis even when integer widths match. Engines that omit
the second rectangle can miss that case. Verify close calls on the rendered
view, especially with transforms or nested clipping.
This default changed: earlier, the three style flags were set whenever
the style was in effect, and on one product's live screens that gave 110 flags
among 127 elements in open states where nothing was cut. Pass `declared: true`
to also get `declared`, the same three styles wherever they are in effect, cut or
not. `compareRow` compares a control's center with the first line of its label,
not the label block, so a wrapped label still checks. The
indicator snapshot holds computed outline, box-shadow, border and background
values plus the active and `:focus-visible` flags; `indicatorDiff` lists only the
visual properties that changed. A hover style also counts as a change, so move the
pointer away before a snapshot when the control has one.

These are observations at the conditions the caller sets up: the widths, states,
fonts and data of that run. A pass is not a design approval and says nothing
about widths or states that were not measured. Decide groups, offsets and
tolerances from the design before measuring; an exception declared after a
failure only hides the finding. The text and focus measurements never scroll,
click, focus, blur or wait, return no text contents, field values or HTML, and require each selector
to match exactly one top-document element. Shadow-root and frame traversal are
not implemented.

## Walk a measurement matrix

```js
import { chromium } from 'playwright';
import { readFile } from 'node:fs/promises';
import { launchBrowser } from './launch.mjs';
import { parseMatrix, sweepMatrix } from './matrix.mjs';
import { measureText } from './layout.mjs';

const matrix = parseMatrix(await readFile('ui-matrix.json', 'utf8'));
const browser = await launchBrowser(chromium, matrix.launch);  // keeps scrollbars visible
try {
  const page = await browser.newPage();
  const result = await sweepMatrix(page, {
    context: { build: testedRevision, scenario: 'orders' }, matrix,
    load: async ({ width, state, data }) => { await page.goto(ordersUrl); },  // data is in place
    measurements: {
      'text-cut': async (page, cell) => {
        const { targets } = await measureText(page, { context: cell, targets: orderTitles });
        return { findings: Object.entries(targets).filter(([, t]) => t.clipped.overflow)
          .map(([name]) => ({ class: 'text-cut', kind: 'cut', targets: [name] })) };
      },
      'row-edges': rowEdges,  // the product's own, built on compareEdges
    },
  });
  expect(result.pass).toBe(true);
} finally {
  await browser.close();
}
```

`matrix.mjs` walks the product's
[measurement matrix](../../references/browser-checks.md#walk-the-measurement-matrix):
widths, states with their entry steps and measurement names, a data source and
the launch. It is a harness, not a detector: it finds nothing itself. For each
width it sets the viewport; for the default state and each declared state it
calls `load`, runs the entry steps with Playwright's waiting locators (`click`,
`hover`, `focus`, `fill`, `press`, `wait`), waits for animations and smooth scrolling
to settle, then runs the cell's measurements. For a state identified by a
visible element, declare its selector as `visible`, for example
`"visible": "#filters[aria-expanded=true] + [role=menu]"`. Use a `wait` step
for asynchronous loading. After settling, the helper checks visibility once
without retrying. A missing, hidden or ambiguous target leaves the cell
unmeasured. Use a product measurement for other conditions, such as the
identity of the selected record, the displayed time range or an empty result.

Return `{ findings: [] }` for a clean measurement. Report defects in `findings`
and unresolved observations in `inconclusive`, both arrays. A callback with
only unresolved observations can return `{ inconclusive: [observation] }`.
You can return the `scanAccessibility` report directly from a measurement in
`sweepMatrix` or `sweepStates`.
For the `compareRow` example above, include the names of the compared targets
so different rows stay distinct across states.

```js
function checkDigestRow(layout) {
  const control = 'digestBox', text = 'digest';
  const row = compareRow(layout, { control, text });
  return { findings: row.pass ? [] : [{ ...row, kind: 'row', targets: [control, text] }] };
}
```

A bare `pass` flag is insufficient.
Supply `findings`, `inconclusive` and the optional boolean `pass` as own properties.
Keep comparison keys JSON-serializable. An invalid report fails its measurement
without discarding the other measurements in that cell.

Check `result.pass` to include all three reasons a sweep can fail. Findings and
inconclusive observations carry their width, state and measurement. A state
that cannot be entered or settled, a thrown error or a missing or invalid report
leaves the cell in `unmeasured` with the reason. Other measurements in that cell
still report their observations if the state was entered and settled. `cells`
lists each cell's measurement names, whether it was measured and its finding count.

`onlyInState` is true when the same measurement ran conclusively in the default
state at this width and found no match. The comparison uses `class`, `kind` and
`targets` for layout findings, and also checks `rule` and `target` when present,
as in accessibility findings. If the default measurement was absent, failed or
was inconclusive, the flag stays false.
Another measurement's failure does not invalidate a completed comparison.

`parseMatrix` refuses a file without `launch.ignoreDefaultArgs: ['--hide-scrollbars']`
(or `true`): headless Chromium otherwise paints no classic scrollbar and gives it
no width, so content under it and a missing one both pass. It also refuses
duplicate or missing widths, a data entry that is not exactly one `path` or
`command`, unknown actions and state widths outside the matrix, and
`sweepMatrix` requires each named function to be an own property of
`measurements` before it resizes the page.
The data source is noted in every context as `path:` or `command:`; the helper
never runs the command or reads the file, `load` puts the data in place.
`enterState`, `sweepStates` and `settle` are exported for a harness that keeps
its own loop. `settle` waits for five consecutive frame intervals without a
running or pending animation or a change in any observed scroll position.
The one-second budget includes the first and last animation frames.
A host timer bounds the wait even if page timers stop.
On timeout, `settle` returns `false`, `enterState` rejects and the sweeps skip
measurement of the unsettled state. This deadline covers settling only.
Keep separate timeouts for loading, actions and measurement callbacks.

### Require the actual comparison

Pin an outcome from the brief independently of the cells selected by the
matrix. For example, a list should use the available space up to its content
height. Scrolling and sorting could work in a frame that wastes most of it.

```js
const result = await sweepMatrix(page, {
  context, load, matrix, // the product declares 'orders' at this width
  measurements: {
    orders: async (page) => page.locator('#orders').evaluate((list) => {
      const available = list.parentElement.getBoundingClientRect().bottom
        - list.getBoundingClientRect().top;
      const rows = list.querySelector(':scope > .rows');
      const content = rows?.getBoundingClientRect().height;
      if (!list.clientHeight || available <= 0 || !content || !rows.childElementCount)
        return { inconclusive: [{ reason: 'populated orders not visible' }] };
      return { findings: [], readings: {
        visible: list.clientHeight, available, content,
      } };
    }),
  },
  required: [{
    width: 900, state: 'default', measurement: 'orders',
    fields: ['visible', 'available', 'content'],
    accept: ({ visible, available, content }) =>
      Math.abs(visible - Math.min(available, content)) <= 1,
  }],
});
expect(result.pass, JSON.stringify(result)).toBe(true);
```

Here the list is the last child with no space reserved below it. The rows
sit in a single natural-height wrapper. The list's own `scrollHeight`
includes any unused space inside the frame and can hide excessive height.
Use the actual usable boundary and content size in your layout. Exercise
both faults, a cramped long list and a stretched short one, with their
well-sized controls. Use the existing product test when it owns this check.

The optional `required` list names a single comparison per width, state and
measurement. A missing selection or duplicate check fails before navigation.
Each named field must be an own finite number, boolean or nonblank string.
The comparison receives only those fields and must return a boolean. A false
comparison yields a finding with values. A missing reading or failed comparison
function leaves the cell unmeasured. An inconclusive observation stays open.
`result.checks` retains values and verdicts for completed comparisons. Use the
same fields and comparison function in the default state to distinguish a
state-specific finding. Ordinary callbacks without a required comparison keep
their existing findings contract.

## Qualification and sources

The source repository's checks in `skills/ui-delivery/evals/browser/` exercise
these helpers against synthetic good and faulty variants. They cannot establish
product acceptance or compare agents. Add the relevant outcomes to the
product's own tests. Keep production assertions independent of these fixtures.

- [Playwright accessibility integration and limitations](https://playwright.dev/docs/accessibility-testing)
- [Playwright visual comparisons](https://playwright.dev/docs/test-snapshots)
- [Playwright input and action behavior](https://playwright.dev/docs/input)
- [Playwright mouse movement and intermediate events](https://playwright.dev/docs/api/class-mouse#mouse-move)
- [Font metrics for rendered text](https://developer.mozilla.org/en-US/docs/Web/API/TextMetrics)

The examples are original glue, not a vendored detector engine. They reuse the
pattern of scoped findings, deduplication and reasoned exceptions described by
[Impeccable hooks](https://github.com/pbakaus/impeccable/blob/cb56ed6c19a07329a9fa0cd4e657bee040156593/.agents/skills/impeccable/reference/hooks.md),
without importing aesthetic bans, client hooks or its install lifecycle.
