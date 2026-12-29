# Browser actions and visual baselines

Use only for the applicable browser-testing mechanism; the Acceptance procedure
owns scenario design and evidence levels.

## Contents

- [Choose checks from the rendered surface](#choose-checks-from-the-rendered-surface)
- [Playwright actions](#playwright-actions)
- [Establish capture readiness](#establish-capture-readiness)
- [State-specific evidence](#state-specific-evidence)
- [Measure layout in the browser](#measure-layout-in-the-browser)
- [Locate a change between widths](#locate-a-change-between-widths)
- [Walk the measurement matrix](#walk-the-measurement-matrix)
- [Screenshot baselines](#screenshot-baselines)
- [Sources](#sources)

## Choose checks from the rendered surface

Start from the whole view and the task, including a preview or an audit with
no reported symptoms. Answer the operator's question from visible cues first.
Then compare the answer with the data, design decisions and a neighboring case.
For a static image, mark interactions and unseen states unverified.

Capture the initial view before interacting. On a disposable fixture where
local scrolling and screenshots are safe, use this in the existing Playwright
script (adjust the import path). For a passive reading omit `probeMasks`.

```js
const { readSurface, reviewSurface } = await import('./assets/playwright/layout.mjs');
const view = await readSurface(page, { context: { build, scenario, state, data }, probeMasks: true });
for (const value of reviewSurface(view).inconclusive)
  console.log(JSON.stringify({ label: state, width: view.viewport.width, value }));
console.table(view.edges);
console.table(view.scrollports);
```

Use real build, task, state and dataset labels. Take the `task` question first.
Its sample points identify places to compare. Read the labels there and at a
neighbor, then look beyond the sample. Follow the [scenario](scenario-testing.md#derive-the-scenario)
through a real action where authorized. Compare what changed with what should
have stayed put, including other objects. Check transient feedback before
waiting for the final state. A collapsed control, an unmarked status or text
below the fold can matter even when absent from the sample. If a change can
move or reveal the next control, [check the next press](../assets/playwright/README.md#check-the-next-press)
before looking up the new position. Keep the actual questions visible in
the test output, including when a script summarizes several states.

For paired positions, try to distinguish the alternatives without tooltips,
internal names or implementation knowledge. For each, change just one thing
on safe data and check which object actually changed. Test a nearby case
where the right answer differs. Include the surrounding title and controls.
Keep the first reading and each doubt in the existing report or
[reviewSurface](../assets/playwright/README.md#account-for-the-first-reading).
Record what the scan missed. Testing a known repair answers a different
question from discovering the problem without a hint.

Answer the questions in `review` with evidence for each group.
Combine repeated observations when the effect
is the same. Identify the specific choice or action each difference affects.
Trace the offsets from the top frame down the view.
Different wrappers and their padding explain how a step arose. To dismiss
it, show the hierarchy it communicates, a matching control or an existing
product decision. Otherwise report the unexplained shift with the numbers
and its visual effect. Separate a frame projecting out of a column from
text inset inside that frame.

For each scrolling box compare its frame with its parent and content.
When only a few rows are in reach, identify competing panes and fixed
siblings along the chain of larger frames. Compare the usable space before and after
expansion. An optional expansion leaves the initial allocation unchanged.
For neighboring panels, trace the labels across the gap and check the same
group when it stacks. For marks beside text, compare the offsets from the
letters in each presentation, including popups. Compare how full-width pictures
meet the inside of the frame on neighboring items and at the next width.
For an editable surface, [check the value on return](../assets/playwright/README.md#check-an-edit-on-return)
through each relevant exit. Run `readSurface` again with
the new `scope` after the view changes. Confirm the pairing on screen.
When the mask changes the scrollbar strip, inspect the thumb and track
at the reported position. A draggable thumb can still disappear under a fade.
Keep an unobserved effect open. Include the conclusion in the report.
See [reading limits](../assets/playwright/README.md#read-the-first-view).

Run the applicable checks below on the affected surface. Use existing
product tests where they measure that relationship on this build. Check what
ran and what it asserted. A matrix names conditions to reach. Observe any
missing relationships directly. In a review leave the product untouched.

| What the user sees | What to compare |
| --- | --- |
| A shared column, rail or toolbar | Trace the reading edge down the view. Compare the starts of headings, control groups, selected backgrounds and content in the same column. Separate frame edges, text edges and deliberate child insets. |
| An icon or control beside text | Compare visible centers with the text's first line and the same pair on related surfaces, including transient ones. Check the ink when equal CSS boxes hide different baselines, font metrics or empty space in an asset. |
| A long list, table or pane | Before expanding, scrolling or focusing, measure visible rows, frame and usable parent space after fixed siblings. Check what consumes the rest. Compare a short case. Scrolling can work in a needlessly cramped frame. |
| Scrollable content with an overlay, clipped edge or fade | Show real scrollbars. At both ends and mid-scroll check what reaches the track, thumb, labels and last action. Compare the actual pixels or hit targets with the effect isolated. Overflow alone cannot show an obstruction. |
| Repeated sections or plots | Compare separation within a group and across neighbors, including intervening axes, labels, dividers and wrapping. Can the reader assign each label or action to its owner? Allow a clear boundary made by space alone. |
| Adjacent interactive parts or marks | Walk the pointer through interiors, seams, empty space and the neighboring item in small steps. Observe the target, highlighted value, hint identity, content and position along the path. Separate a legitimate change of owner from flicker within one item. |
| A scale, edge target or extreme value | Try the visible extremes and both sides of their hit area, including at the frame boundary. Compare the actual readout and action against the source at that coordinate. A nearby hit can silently select a different value. |
| Feedback, reveal or live change | Hold the pointer still. Compare the target and surrounding layout before, during and after the change with short and long content. Check whether the original point still reaches the intended action. |

For continuous interaction, use [`walkPointer`](../assets/playwright/README.md#walk-across-a-boundary)
or an equivalent short trace. Start with the relevant `pointer-paths` in
the current reading. Check the endpoints against the actual marks. Use a
dedicated page and keep any movements within the authorized test scope.
Report the visible response from an interior
through the boundary to the next interior and back. On a vertical scale
include a path across the outermost painted mark and the plot floor.
When a point touches an edge of the view, check
that the coordinates are inside the viewport and that a real element
received the input. A null hit cannot confirm which element was targeted.

Use the matched control or a product decision to interpret differences. Give
numbers and the visible consequence for a defect, including one the design
document never mentions. Avoid inferring a universal spacing limit. Keep the
other applicable checks open after the first finding. In the review include
a short disposition for the observed relationships, even if an adjacent
problem looks worse. State which cases could not be exercised and why.

## Playwright actions

Reuse its existing fixtures, configuration and reporting. Prefer user-facing
role/name or label locators and retrying assertions. A generator can translate a
scenario plan into code, but review its assertions against the expected outcome;
a recorded sequence is not its own acceptance oracle.

In a script of your own, open the browser with
[`launchBrowser`](../assets/playwright/README.md#launch-the-expected-browser).
If Playwright's expected build is missing, it names that build and those present.

Be precise about what an action or assertion establishes:

- `toBeVisible()` does not mean inside the viewport. `toBeInViewport()` checks
  intersection; choose a relevant ratio or geometry check where partial clipping
  matters. Neither alone proves the next step is understandable or unobstructed.
- Pointer actions such as `click()` can scroll their target into view. For an
  Add/reveal complaint, assert the intended feedback, viewport and focus state
  immediately after the real trigger, before the next action repairs that state.
  When targets compete, check which one received the event and what changed
  before the layer closes or the pointer moves. A click on a container can
  reach a child. If an exact point beside it works, compare both outcomes.
  Check whether the child has a different valid action or the test aimed
  at the wrong object. A later hit test cannot recover the earlier event.
- To verify tab order or returned focus, assert what the application did and
  navigate with `page.keyboard`; do not use `focus()` or `locator.press()` to
  manufacture the focus being tested. Explicit focus is valid for unrelated
  setup, not proof of keyboard reachability. If focus seems to vanish,
  [read the current view](../assets/playwright/README.md#check-the-next-press)
  before the next key or click. Check for an active command inside a
  collapsed panel.
- Forced clicks, dispatched events and direct URLs may bypass the failing path.
  Use them only where that path is not the assertion's subject; they do not
  establish ordinary pointer operability or navigation reachability.
- Preserve a reported direct move and click. From the same initial state,
  check the gradual approach separately and compare which action each
  triggered. A direct mouse move can skip intermediate targets. Sample the path with
  real moves and read the intervening frames. A single role count after hover
  cannot exclude delayed content. Verify the visible words and placement
  while the trigger is active. To conclude absence, confirm that the reaction
  finished and the same probe detects a known positive in that view. Otherwise
  leave absence unverified. For ordinary DOM text the [delayed text
  example](../assets/playwright/README.md#check-delayed-text) does this.

Example: Add at the top of a long list silently appends an editor below the fold.
A test that clicks Add and then the appended field can pass because the second
click scrolls. If the intended flow moves into the editor, assert its viewport
presence and expected focus before that click. A valid alternative keeps the
current position and exposes visible feedback plus an explicit route to the new
editor: assert that feedback and route first, then follow it. Do not require every
offscreen append to auto-scroll or steal focus.

## Establish capture readiness

Before using a browser/render capture as source evidence, establish whether the
chosen state is materially present, not merely whether the page stopped making
requests. Interfaces can reveal content only after scrolling or intersection,
render large collections through virtualization, keep independent scroll regions,
or place overlays and sticky/fixed content outside the geometry implied by a
full-document capture. A canvas or other opaque rendered surface can also limit
what structural evidence the capture mechanism exposes.

Use the product's supported interaction to materialize the state needed for the
claim and observe the expected region before capturing it. If content is
visibility-triggered, exercise the relevant reveal/scroll rather than assuming a
generic idle condition loaded it. For virtualization, a viewport capture can
represent the visible state but cannot establish that the whole collection was
captured; preserve that scope or use a fitting bounded source/capture method for
the required material.

- Failure: a long page is called complete because the initial viewport is stable,
  while sections that render on intersection were never materialized.
- Valid control: a static page whose required content is already present needs no
  synthetic scroll tour or extra stabilization ritual.
- Check: name the state/material required by the claim, the observation that shows
  it is present, and the capture scope (viewport, document, region or platform).
  If the mechanism cannot represent the needed content faithfully, keep that as a
  limitation instead of treating absence in the capture as absence in the source.

## State-specific evidence

When the existing harness lacks the required observation, the optional
[Playwright examples](../assets/playwright/README.md) provide `observeUi`, bounded
`observeUiSequence`, `scanAccessibility` and `triageFindings`. Adapt only the needed
example; do not install a second runner, auto-enable hooks or copy all helpers.
These are examples, not a qualified cross-product runtime dependency.

Reproduce the chosen state deliberately. Reuse an existing story, fixture or
scenario when one exists; set data, time and access, and confirm fonts and
assets are ready before capturing. Do not wait for idle in a way that erases the
loading, transition or failure state under test. Distinguish viewport, full-page
and platform capture mechanisms. A native platform without Storybook or a
browser does not require installing one: take the available path and name the
gap. For capture used as transfer source material, the duties in
[Design transfer](design-transfer.md) apply.

Tie evidence to the build, scenario, current state and deterministic dataset.
Observe before another action scrolls, focuses or dismisses the obstacle. Pointer
hit samples and viewport intersection describe geometry, not complete operability,
keyboard access or visual quality. Actual activation and its effect remain part
of the scenario. Bounded sampling may miss intermediate frames; use the Motion
procedure when making claims about a running transition.

Open the relevant menu, dialog or error state before an accessibility scan, and
verify the intended scope is present. Use the owner's explicit rule selection.
Keep violations, incomplete results and engine failures distinct; incomplete is
not a pass. Existing known issues may use exact rule/target/scenario/state waivers
with reasons and expiry; retain expired or unmatched waivers for review. Never
silence a file or a whole rule to make a result green. A clean scan does not prove
keyboard completion, screen-reader announcements or full WCAG conformance.

Reuse the product's report attachments. DOM observations and screenshots are
separate captures, not an atomic snapshot. Review output for sensitive data;
the example omits values and raw HTML, but selectors and screenshots can still
identify records. Upload nothing automatically.

## Measure layout in the browser

[Visual judgment](visual-judgment.md#measure-alignment-instead-of-judging-a-screenshot)
says what to measure; the optional [layout helper](../assets/playwright/README.md#measure-alignment-instead-of-judging-a-screenshot)
measures it. `measureText` returns each target's box, its visible text line boxes
and the clipping of text that is actually cut; `compareEdges` checks a shared text
edge with declared indentation offsets, `compareRow` a control against its label's
first line, and `indicatorStyle` with `indicatorDiff` shows whether focus changed what is painted.
Take the indicator snapshot before interaction, after a real pointer choice and
after real keyboard focus; the layout helpers never resize, click, focus or wait,
and the [matrix](#walk-the-measurement-matrix) sets the widths and states. An
existing project helper that measures the same values serves equally.

For a frame check, run the real trigger, or wait through one cycle of a screen
that refreshes itself, and sample with `observeUiSequence` or repeated
`measureText` calls between animation frames: a placeholder, an empty list or a
jump appears in the samples even when both endpoints are correct. Sampling can
miss a frame, so a clean run is evidence, not proof; a recording settles a claim
about smoothness.

## Locate a change between widths

When space can change a decision, hold one task and state steady. Try empty,
long and similar values where each could change the cue. For a setting that
can wrap, combine a narrow pane, larger text, a longer translation and an
inline error if they compete for space. Can you still connect the result to
that setting and reach the last action after scrolling?

Start with supported widths and known breakpoints. Probe between each pair
even when both ends look alike. For example, two branches may share a name.
A street address that wraps still distinguishes them. Losing both addresses
for part of the range can make the choice impossible.

On a dedicated Playwright page with an explicit viewport, optionally call
`sweepWidths(page, { context, widths, read, ready, budget })` from
[matrix.mjs](../assets/playwright/matrix.mjs). Supply distinct positive
integer widths and the same evidence context as the other measurements.
After each resize, optional `ready(page, cell)` can wait for product data.
After settling, `read(page, cell)` checks the intended state and returns a
short label for the visible relationship, such as `distinct` or `same`.
The cell adds `width` to the context. Throw on missing evidence. Keep both
callbacks read-only and bound their waits. The helper restores viewport
dimensions only. Resizing can change application state and screen emulation.

The budget counts attempts (default 24, maximum 64) and must fit at least
two anchors and a midpoint wherever one fits. The sweep then narrows each
observed change in rounds. Compare the `left` and `right` samples of each
entry in `boundaries`. Until they are adjacent, the exact change remains
open. Inspect both sides from a fresh load with the same data, identify
what moved or disappeared and check the effect on the choice. Record
`samples`, failed attempts in `unmeasured` and inclusive missing ranges in
`gaps`. Equal readings can hide a reversal inside any gap. Add targeted
probes where a missed change would matter.

## Walk the measurement matrix

A measurement holds only for the widths, states and data it ran with, and a check
of the default screen misses what lives in an open panel, a menu, a table view, a
window near the end of its span, real long names or under a scrollbar. The
product keeps these in one short file, its measurement matrix, and names its path
in its instructions or test setup; interface work in a project without one starts
by writing it:

- `widths`: the supported widths, with one `height`;
- `states`: each with a `name`, the `enter` steps that reach it from a fresh load
  and the names of the measurements that apply there (`measure`, by default the
  file's own); the default state is always measured;
- `data`: a worst-case fixture set or a copy of real data, as a `path` or the
  `command` that puts it in place;
- `launch`: browser options that show scrollbars. Playwright starts headless
  Chromium with `--hide-scrollbars`, so a classic scrollbar is neither painted
  nor given width and `offsetWidth` equals `clientWidth`;
  `ignoreDefaultArgs: ['--hide-scrollbars']` keeps it, so that content under a
  scrollbar and a missing scrollbar show.

```json
{ "widths": [1280, 390], "height": 800,
  "launch": { "ignoreDefaultArgs": ["--hide-scrollbars"] },
  "data": { "command": "npm run seed:worst-case" },
  "measure": ["row-edges", "text-cut"],
  "states": [
    { "name": "filters-open", "visible": "#filters-menu", "enter": [
      { "action": "click", "selector": "#filters" },
      { "action": "wait", "selector": "#filters-menu" }] },
    { "name": "timeline-end", "enter": [{ "action": "press", "selector": "#timeline", "key": "End" }],
      "measure": ["text-cut"] } ] }
```

A cell is one width and one state. Each starts from a fresh load and enters its
state through the real steps, never from what the previous cell left; a state
that cannot be entered is unmeasured, not passed. Confirm the intended state
at measurement time. Use the optional `visible` selector for a unique visible
target after settling, or check the distinguishing fact in the product harness.
An empty collection needs its own positive signal such as a completed query
and an empty view. A loop over zero matches cannot establish success.
Bind each required outcome to an assertion on the original evidence. Select
its width, state and readings independently of the tests that happen to run.
Check the product's actual test selection or use the matrix helper's
[required comparisons](../assets/playwright/README.md#require-the-actual-comparison).
Omit one required reading as a control. If that still passes, the check
cannot support the claim. A new component or repair also needs a failing
example of the behavior itself. In a disposable render, restore just the
fault and verify that the intended assertion fails, then remove the change.
A broken setup or a different failure gives no such evidence.

Each measurement belongs to the product. Choose values using
[Visual judgment](visual-judgment.md#measure-alignment-instead-of-judging-a-screenshot),
and the values are reported with their cell. The
[matrix helper](../assets/playwright/README.md#walk-a-measurement-matrix) walks
this file; a project harness that does the same serves equally. On a synthetic
holdout, a sweep of open states caught both open-state faults that a check of
the default state missed. When a remark shows a state or data set the matrix
lacked, add it as [User remarks](user-remarks.md#against-a-written-rule) says.

## Screenshot baselines

For screenshot comparisons, review the initial baseline against the intended UI
and compare in a controlled rendering environment. On failure, distinguish a
product regression, fixture/environment problem and intentional contract change.
Repair the responsible layer; do not weaken assertions, skip checks or refresh
snapshots just to obtain green. An approved visual change can legitimately update
the reviewed baseline while retaining behavior checks.

## Sources

- [Assertions](https://playwright.dev/docs/test-assertions)
- [Input](https://playwright.dev/docs/input)
- [Mouse movement and intermediate events](https://playwright.dev/docs/api/class-mouse#mouse-move)
- [Setting realistic tasks without giving away the answer](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing)
- [Selecting small changes to challenge tests](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/)
- [Visual comparisons](https://playwright.dev/docs/test-snapshots)
- [Test Agents](https://playwright.dev/docs/test-agents)
- [Accessibility testing and its limits](https://playwright.dev/docs/accessibility-testing)
- [Figma: capture limitations for scroll-driven, animated, canvas and virtualized UI](https://help.figma.com/hc/en-us/articles/40826832449303-Turn-coded-screens-into-editable-design-layers)
- [CodeMiner42: reproduced Code-to-Canvas reveal and full-page geometry failures](https://blog.codeminer42.com/figma-code-to-canvas-what-the-demo-didnt-show-you/)
