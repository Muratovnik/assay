# Browser actions and visual baselines

Use only for the applicable browser-testing mechanism; the Acceptance procedure
owns scenario design and evidence levels.

## Contents

- [Playwright actions](#playwright-actions)
- [Establish capture readiness](#establish-capture-readiness)
- [State-specific evidence](#state-specific-evidence)
- [Measure layout in the browser](#measure-layout-in-the-browser)
- [Walk the measurement matrix](#walk-the-measurement-matrix)
- [Screenshot baselines](#screenshot-baselines)
- [Sources](#sources)

## Playwright actions

Reuse its existing fixtures, configuration and reporting. Prefer user-facing
role/name or label locators and retrying assertions. A generator can translate a
scenario plan into code, but review its assertions against the expected outcome;
a recorded sequence is not its own acceptance oracle.

Be precise about what an action or assertion establishes:

- `toBeVisible()` does not mean inside the viewport. `toBeInViewport()` checks
  intersection; choose a relevant ratio or geometry check where partial clipping
  matters. Neither alone proves the next step is understandable or unobstructed.
- Pointer actions such as `click()` can scroll their target into view. For an
  Add/reveal complaint, assert the intended feedback, viewport and focus state
  immediately after the real trigger, before the next action repairs that state.
- To verify tab order or returned focus, assert what the application did and
  navigate with `page.keyboard`; do not use `focus()` or `locator.press()` to
  manufacture the focus being tested. Explicit focus is valid for unrelated
  setup, not proof of keyboard reachability.
- Forced clicks, dispatched events and direct URLs may bypass the failing path.
  Use them only where that path is not the assertion's subject; they do not
  establish ordinary pointer operability or navigation reachability.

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
Each measurement is the
product's: what to measure stays with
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
- [Visual comparisons](https://playwright.dev/docs/test-snapshots)
- [Test Agents](https://playwright.dev/docs/test-agents)
- [Accessibility testing and its limits](https://playwright.dev/docs/accessibility-testing)
- [Figma: capture limitations for scroll-driven, animated, canvas and virtualized UI](https://help.figma.com/hc/en-us/articles/40826832449303-Turn-coded-screens-into-editable-design-layers)
- [CodeMiner42: reproduced Code-to-Canvas reveal and full-page geometry failures](https://blog.codeminer42.com/figma-code-to-canvas-what-the-demo-didnt-show-you/)
