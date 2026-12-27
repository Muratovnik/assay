# Visual judgment

Use for a requested visual critique, distinctive design or cleanup of a generic
interface, and for judging the composed result of any created, implemented or
transferred UI artifact: a screen, a mockup, a component library or its code.
Evaluate the actual audience, task, brand and rendered composition; match the
depth of the check to the ordered artifact. Structural links and property
effects belong to [Component system](component-system.md); sizing behavior of
screens and containers to [Workspace](workspace-consistency.md).
Reuse supplied visual references; a popular font, component library or color is
not evidence of poor design or of how the work was produced.

Inspect hierarchy, density, alignment, type scale, contrast, spacing and the
relationship between actions and content. Repeated cards, gradients, decorative
icons and generic copy are questions to investigate, not defects by syntax.
Explain what an observed choice obscures, wastes or contradicts in this brief.
Source can confirm a CSS value; pixels and interaction establish its effect.
Label unavailable visual evidence rather than pretending to have seen it.

Judge the composed screen after component fixes: working controls and smooth
motion do not prove a clear next step or useful space allocation. Compare primary
task prominence with maintenance actions, cramped fields with surrounding blank
space, and help/disclosure placement with the text it explains. In empty or
prerequisite states, check whether the next supported action is apparent. Do not
invent missing calculations from a screenshot alone or add explanatory clutter
when the existing controls already communicate the dependency.

For a supplied reference, identify which hierarchy, density, grouping, controls
and visual encodings serve the brief. Separate them from illustrative data or
functions the product does not support. Removing invented features does not
justify dropping useful category markers, bulk actions or spatial relationships.
Compare reference and candidate at comparable viewport and content conditions;
check both the composition and working controls rather than matching CSS values.
This is not a mandate for pixel identity or for implementing fictional features.

Record later user preferences in the product's existing requirements or task
criteria. They govern subsequent work, but do not retroactively make an earlier
reference-matching choice a defect or become universal rules for other products.

Respect intentional consistency. A single system font, repeated layout or
familiar accent can be the right choice. Reusing an appropriate solution across
projects is valid; novelty and a second typeface are not acceptance criteria.
Apply the product's accessibility and behavior contracts even when the requested
change is primarily aesthetic.

For a scoped correction preserve valid structure and tokens. For an authorized
redesign choose a coherent direction and implement it at the agreed scale;
explain only the decisions that help assess the result. Ordinary reversible
choices need no per-control approval. Pause only for an explicit approval
boundary or consequential unresolved preference. A review-only request returns
findings and proposals without editing the product.

Inspect the rendered result when possible and judge it against the original
brief. Show a useful preview without turning it into an automatic stop. Separate
what was observed, checked automatically and actually approved by the user.
If the design already serves the task well, a clean assessment is valid.

## Contents

- [Read the whole view before the explanation](#read-the-whole-view-before-the-explanation)
- [Judge information displays by their question](#judge-information-displays-by-their-question)
- [Establish which source governs each decision](#establish-which-source-governs-each-decision)
- [Check tokens, fonts and theme through the composition](#check-tokens-fonts-and-theme-through-the-composition)
- [Inspect geometry at the affected depth](#inspect-geometry-at-the-affected-depth)
- [Measure alignment instead of judging a screenshot](#measure-alignment-instead-of-judging-a-screenshot)
- [Keep asset provenance](#keep-asset-provenance)
- [Set the intended hierarchy](#set-the-intended-hierarchy)
- [Optional composition pilot for new surfaces](#optional-composition-pilot-for-new-surfaces)
- [Preserve meaning across display modes](#preserve-meaning-across-display-modes)

## Read the whole view before the explanation

Start with the task and the complete view at its intended size, including a
gallery entry before it goes to the user. Leave in-product labels visible.
Record what draws attention first, which item a changed value, status or action
appears to belong to, what the person would do next and what remains ambiguous.
Get this answer before opening remarks, code, captions, expected answers,
examples or measurement results. When reviewing your own work or already
briefed, mark that limitation and test the most plausible competing reading.

On a reduced or blurred copy, inspect grouping and the order of attention.
Compare the observed hierarchy with the [intended hierarchy](#set-the-intended-hierarchy).
Return to the original to check labels, spacing and the prominence of exceptions,
then walk the actual task to its outcome where interaction is available. For
example, a dashboard can fit cleanly while routine counters hide an urgent fault.

For a decision carried by a mark, look at its nearest alternative in place.
Read what each mark means from the visible screen. Then check which meaning
the underlying records require. A legend can explain a symbol yet leave two
outcomes indistinguishable where the person must act. On a disposable copy
remove the suspected cue without moving its neighbors, or compare the same
state in a supported display mode. Inspect the original again. Check text,
shape, lightness, position and grouping before concluding that color alone
carries the distinction. An absent extra label is harmless if the existing
ones already make the choice clear.

Compare that reading with the underlying record and a neighboring state that
separates the interpretations. For instance, change only the account nearing
its limit. Does the warning follow that account? Do the label, value and
reset time still read as one group? Two views can agree on the same unclear
code. Check what it denotes, using accepted design and known remarks where
relevant. Preserve genuinely unknown values and doubts about a required
distinction even when the overall assessment is favorable. Follow
[observation handling](user-remarks.md#preserve-the-observation) to reconcile
findings and retain their sources. A disputed relationship can also use the
optional [analogue pilot](reference-discovery.md#optional-analogue-pilot-after-review).

Measure the disputed relationship on the rendered example, such as separation
within and between groups, alignment across a wrap or the action's position
relative to its recipient. A page can fit and still crowd unrelated groups
together. Compare a legitimate case such as an intentional child indent or
a wrapped name that stays with its value. Avoid a universal spacing cutoff.
Record a mismatch or unresolved reading with the existing evidence.

On a static capture read neighboring labels and secondary lines together.
Test a possible omission against visible counts and qualifiers. For a suspected
repeat, identify the two fragments, what each adds and which comparison gets
harder. The same words in different rows can be useful.

On Windows, for a text-heavy local PNG within scope, run the optional
[image check](../scripts/ui_image.py) with the installed recognition language,
for example `python -B scripts/ui_image.py --language en-US panel.png` from the
skill folder with the actual image path. It uses Windows PowerShell 5.1 and
local Windows OCR. It returns up to 20 candidate rectangles in image pixels,
without recognized text, for adjacent phrases of two to twelve words.
Verify them in the image. Recognition can change letters, combine columns
or miss wrapped words. The check cannot grade meaning or prove absence.
Successful observation exits 0 even with candidates. Unsupported input,
unavailable recognition or no readable words exits 2. Use direct comparison
if this check is unavailable. It accepts a local PNG up to 16 MiB and
16,777,216 pixels within the system recognizer's dimensions. The recognition
budget is 20 seconds and 8,192 words or tokens.

## Judge information displays by their question

For a dashboard, chart, metric group or operational table, identify the user's
question and how the displayed information supports understanding, comparison,
monitoring or a decision. Judge selection and prominence of measures, comparison
basis, units, labels and table columns against that purpose, not a familiar
sidebar/cards/chart/table template. Keep object identity and information needed
for the task; do not add conventional columns with no useful role.

For claims made by a badge, color, motion, event stream or numerical encoding,
read [implied claims](content-and-recovery.md#verify-what-the-presentation-implies).
That procedure owns truthfulness and the demo/unverified boundary; this one owns
whether the encoding and composition make the intended interpretation clear.

- Failure: large overview cards displace the overdue queue an operator must work;
  a graph occupies the primary region but does not help answer the stated
  question, distinguish relevant cases or understand a trend.
- Decision: adjust grouping, prominence or representation to the task using the
  available data. Do not invent measurements or new product features to justify
  a more impressive layout.
- Valid control: exploratory analysis and trend monitoring are legitimate goals
  without an immediate action button. Repeated cards can support comparison of
  homogeneous measures; a familiar chart, system font or gradient is not itself
  a defect. Preserve an already useful composition and the accepted system.
- Check: walk through the actual question at representative viewport and content
  conditions, including a relevant empty or unavailable state. Can the audience
  identify, compare or locate what the task requires? On a display that watches
  for problems, the worst case must be at least as noticeable as a healthy one;
  a faint cell holding the worst value inverts the display. Inspect the composed
  result where available; supplied layout facts do not establish a browser
  execution.

This is a scoped diagnostic, not a mandatory dashboard redesign or a requirement
for an action button on every chart. It needs no new planning document. A local
repair need not inventory unrelated screens, and an audit still returns findings
without editing the product.

## Establish which source governs each decision

When relying on a design rule or reviewing a design document, locate the
decision behind it and its scope. Separate current behavior, future intent
and illustrative examples. Test the rule against an affected journey, a
boundary state and the actual data definitions. Check other sections, shared
consumers and tests for contradictory instructions. A test copied from the
rule cannot validate the premise. Preserve confirmed exceptions and flag
unresolved product choices. Correct dependent examples and checks together
when authorized.

For a document audit, account for every section. For each disputed claim name
what would disprove it and find a real case on either side of the distinction.
For example, a rule about the count on a button can mean visible, selected or
affected records. Try a filter that separates those sets. Keep an approved
target when the build falls short. Flag an unsupported claim about the current
product even if a screenshot or a test repeats it. A local repair checks only
the claims it relies on.

When several sources exist, assign authority by question: the product's behavior
contract answers what a control does, the current library or API answers what
exists to build with, normative tokens answer intended values, the observed
render answers what the build actually does and a visual reference answers how
it should look. Check which theme or token source the build or instance really
uses. Name a discrepancy with documentation and resolve it by the standing
product decision; the runtime is not automatically right, and a convenient
value must not be chosen silently. In a transfer compare essential properties
with the source; in a new design compare with the brief and the agreed system.
A local task needs only its affected sources; do not require a new
design-system document or a rewritten owner instruction.

## Check tokens, fonts and theme through the composition

Choose a token by semantic role and source, not by a matching color value.
Verify the actual font family, weight and line-height at the consumer; a
foundations showcase and a bound size do not prove the right font on the screen.
Theme must pass through nested instances, surfaces, text, borders and overlays:
check mode/theme overrides and resolved values where the chain can break. Account
for ancestor paint in the final surroundings: fill, opacity, radius, clipping,
gaps and seams. A neutral wrapper must not add a surface by accident; a
transparent wrapper and a deliberate local fill are both valid when they match
the role. Do not mandate one variables collection, theme variants, styles,
native slots, guides, annotations or code mapping; pick the mechanism that
delivers the needed change with maintainable handoff.

- Failure: a dark parent contains a nested instance left on the light theme; a
  white rectangular wrapper shows at the corners of a rounded control.
- Check: read resolved values and overrides on the nested elements, and inspect
  the composed render in each affected theme, not the theme name.

## Inspect geometry at the affected depth

This file owns the depth rule; other procedures link here. After an edit,
check the bounds of the content, its parent, the component set or section and
the affected neighbors. Checking only the top-level children misses variants
overlapping inside a set or a background bleeding through correct children.
State the actual traversal depth of any geometric claim and do not declare the
whole file sound from one sample.

Distinguish an intended runtime overlay (popup, modal, stacked surface) from an
accidental overlap of independent examples on a canvas. Check clipping,
reachability of the last element, focus rings, padding/gap, wrapping and voids.
Do not cure a wrong height owner with successive manual resizes; fix the owner
of the size. A library is itself a composition to judge: meaningful grouping,
stable order and readable axes let a user scan the current element and compare
variants. Zero intersections do not prove legibility. This visual judgment does
not establish the library's information architecture: consumer findability,
public/internal/example boundaries and family discoverability belong to
[design-system organization](design-system-organization.md). Do not impose one
page skeleton, fixed grid or mandatory showcase set on every project.

## Measure alignment instead of judging a screenshot

A screenshot judged by the agent that made the change does not establish
alignment: a few pixels of drift, a hanging second line or a ring left after a
click pass that look repeatedly. After a change that affects rendering, measure
the changed screens at each supported width and in their affected states:

- text of elements with one role at one level (section headers, rows, a
  disclosure among them) starts at one edge, within 1 px; a dot, chevron or icon
  before a label must not move the label's text off that edge;
- a control and its label share a vertical center with the label's first line,
  and a control is not taller than its row unless the row is meant to grow;
- spacing uses the product's scale where it has one;
- text wraps only where the layout means it to, and no line is clipped, cut by an
  ellipsis or pushed outside its column; a wrapped line starts at its column, not
  under a neighboring icon;
- on a button-like control a focus indicator appears when focus arrives from the
  keyboard and not after a pointer choice that returns focus by script; a text
  field may show focus after a click.

Declare the intended exceptions before measuring: indentation that encodes a
level, an optical offset of an icon, a wrap the narrow width is meant to produce.
An exception named only after a measurement failed is a defect until the
product's design says otherwise. Report measured values with their widths and
states, not "looks aligned"; a value without its condition proves nothing for
another width. In a browser the [layout helper](browser-checks.md#measure-layout-in-the-browser)
measures these; in a design tool, read the bounds the tool reports.

- Valid control: an intended indentation, a deliberate wrap at narrow width and a
  keyboard focus indicator stay; removing the indicator outright to silence a
  pointer ring is a regression, not a fix.
- Check: the same measurement on the representative before and after the fix,
  and on every consumer the defect class reaches (see [class closure](user-remarks.md#close-the-defect-class)).

## Keep asset provenance

Keep the origin and a fitting lifecycle for every asset used. A temporary tool
link can serve a preview, but a delivered result obtains its resource through
the accepted asset pipeline or a stable dynamic source. Verify the intended
variant, size/aspect ratio and how the asset is fetched after the session ends.
Do not replace an exact asset with an approximate glyph because of a similar
name; a one-off preview and a standard CDN or API are both legitimate. The terms
under which a borrowed asset may be used follow the
[borrowing procedure](../../evidence-research/references/component-evidence.md#borrow-a-specific-resource);
this section keeps the variant and lifecycle checks.

## Set the intended hierarchy

For a new screen or substantial layout change, state the person's task and what
comes immediately before and after it. Working, reading, learning the product
and browsing a gallery call for different emphasis. Derive density from what
must be compared together. Name the leading signal, the information it needs
nearby, the groups and what happens as space shrinks.

When plausible layouts serve the task differently, compare simple sketches on
the same hard state and name the observation that would change the choice.
Keep accepted choices with the existing product decision. Routine local repairs
use the established layout.

On the built view, check which signal wins against the others. If simplifying
a busy area, remove just one competing label, boundary or accent on a copy.
Can the person still pick the right item, compare its value with its peers
and find the next action? Restore the smallest cue that changes a wrong
reading. Compare all three readings at the width or state where they diverge.
Keep useful density, including color that supports a comparison. With no
demonstrable gain, keep the original.

## Optional composition pilot for new surfaces

When the composition will spread to other views, build a representative working
slice first. Use real content in a hard state, such as a dense table, failed form
or editor with a panel. Compare its visible hierarchy with the stated intent
and follow the task through before propagating it.

When repeated source-discovery failures justify it, the optional
[UI source fingerprint command](ui-source-context.md) can verify explicitly named
source paths and bytes. It does not infer authority, create DESIGN.md, or prove
that the implementation follows those sources.

## Preserve meaning across display modes

For affected supported themes and contrast modes, verify meaningful state and
focus remain distinguishable when color or decorative shadows are unavailable.
Use appropriate text, shape, icon or pattern as well as color; do not replace
every cue with extra prose. Check the actual control and active/focus/selected
states in their container, including forced colors where applicable. A token
contrast check alone cannot show that the focus outline survived rendering.

Preserve deliberate branding and existing sufficient cues. Do not introduce a
new theme as a prerequisite for a local visual repair. Keyboard and assistive
interaction additionally use [Accessibility](accessibility-and-composites.md).

[Impeccable: robustness and accessibility](https://github.com/pbakaus/impeccable/blob/4bee58d89e4b3d3b4a1c44cfd2445dce03cf09e6/.agents/skills/impeccable/reference/harden.md)
provides supporting patterns, not a replacement for the product's requirements.
