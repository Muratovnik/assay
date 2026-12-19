# Scenario-led UI acceptance

Use to design or audit acceptance/regression checks. Ordinary fixes can use the
selected procedure's checks and the entrypoint's finish procedure; they do not
automatically require this file. For Playwright actions or screenshot baselines,
also read the applicable section of [browser checks](browser-checks.md).

## Contents

- [Derive the scenario](#derive-the-scenario)
- [Choose distinguishing checks](#choose-distinguishing-checks)
- [Check interaction under representative load](#check-interaction-under-representative-load)
- [Evaluate the evidence](#evaluate-the-evidence)
- [Method references](#method-references)

## Derive the scenario

Connect the user's goal and starting state to the actual entry/actions, observable
result at risky transitions and committed/unchanged objects. Include relevant
save/cancel, failure, retry and return behavior. Use the brief and approved contract;
recorded clicks reveal current behavior, not necessarily correct expectations.
An API capability cannot resolve an unsettled product policy.

Derive expectations independently of the catalog that was produced: the brief,
scenarios and the source's behavior name the required states, so a complete set
of manufactured variants can still miss a supported state. This is acceptance
of ordinary UI work, not an evaluation of the skill.

For broad work map supported journeys before generating tests, including older
and direct-entry paths; when no reliable scenario inventory exists, reconstruct
it with [product-flow-mapping](../../product-flow-mapping/SKILL.md), which owns
that inventory. Link reported defects to these outcomes and look for
omitted consumers, states or scale conditions after the defect list turns green.
Record that omission check separately in existing task reporting. Defect closure
is narrower than systemic acceptance. A label-only change need not acquire a full
product specification or invented failure modes.

For a material workflow, account for entry/discovery, empty or initial data,
input/selection and validation, commit, pending, success/partial failure,
departure and return. Check applicable keyboard, assistive/non-hover access and
load conditions across those stages. Mark a family as covered, needing a check,
inapplicable or unresolved in existing task evidence; use the routed procedure
for detail. Do not turn this into every-device testing for a local repair. A
fresh combination such as filter + pagination + return or edit + row switch +
late save can reveal gaps that isolated complaint cases miss.

Choose the next probe by how often the path is used, what could go wrong
and how hard it is to undo. Start with one change. Combine it with a second
when the first changes its effect. For instance, narrowing a result list
matters differently when the first group is empty. Follow leads from the
actual view. Preserve what was visible before help or a workaround. A risk
you named but couldn't reach stays open. Use the brief throughout and finish
the supplied cases even if exploration took another route.

## Choose distinguishing checks

Give the goal and starting view without the click path. Record the first
choice, the cue for it and any detour or help needed. Why take this step now?
What shows progress? A different successful route can be valid. A script that
already knows where to click cannot establish discoverability.

When the operation succeeds, look back at the first attempt. What did the
person expect, what happened instead and how did they recover? Someone may
try a status, get no response and then find the link that opens the correct
record. Identify the lost step even though the destination and data are
right. A direct alternative or a deliberate confirmation can be valid.
Without an observed attempt, describe the risk and what would disprove it.
Do not infer a person's intentions from a scripted action.

Choose a pair that forces a different answer. For example, an equipment
panel shows the same serial number before and after a handover. Which team
can now collect it? Predict the answer from the screen, then check the
assignment independently. Compare with an unchanged item. A test that reads
the assignment twice could pass while the panel still shows the old team.

Where safe in a disposable test, keep the correct data and substitute just
that plausible display fault. The check should now reject the result and
accept the restored display. If a browser is unavailable, trace both paths
through the renderer and check supplied frames for the required distinction.
A simulated DOM can check event order but cannot tell what the person saw.

For a risky outcome, derive a second path from a rule of the product. Name
what can vary, what should follow it and what must stay put. Replay from the
same conditions on disposable data. Verify that the variation actually took
effect. Compare visible feedback and source state independently on both paths.
Reuse setup up to the choice, never the transition under test. In Playwright
see [paired paths](../assets/playwright/README.md#vary-one-condition).

- Reorder before saving. Did the edit follow the selected record? A visible
  deselection that prevents a write can be correct.
- Deliver a late response around a retry. Check the number of committed orders
  and whether a further attempt still looks necessary. A successful write can
  leave the screen silent.
- Reorder a gallery before reopening a copied link in a fresh session. Check
  whether the link promises a particular work or the collection.
- Change an input at its domain limit. Check whether the endpoint is included
  and which result updated. A shared filter may legitimately change both panes.

Try a result that is correct in one respect and wrong in another. Navigation
can work while the action looks attached to a different row. Totals can
balance while periods are indistinguishable. For each material distinction,
check the consumer outcome separately and include a valid neighboring case.
Use the [whole view](visual-judgment.md#read-the-whole-view-before-the-explanation)
for perceived relationships, the source record for meaning and the rendered
elements for dimensions. Reuse an existing check where it separates the cases.

For material changes cover successful completion, consequential boundary/failure,
recovery and risky intermediate states. Choose input classes by their effect on
the outcome; combine conditions only where their interaction matters. Reuse
existing coverage, focused unit/component checks for rules and application checks
for composed journeys. Do not create a second framework or exercise every state
permutation end-to-end.

Use deterministic isolated data and the requested build/runtime. Fixtures may
bypass unrelated setup, not the navigation, permission or transition under test.
Choose cardinality by risk: a three-item test can prove arithmetic, not usability
with hundreds of overlaps; an actual product cap of three makes that scale valid.
Exercise zero/one/several/large populations only where behavior or effort changes.

Choose viewport, zoom and input conditions from supported environments and the
specific interaction risk. A convenient fixed resolution is a harness setting,
not evidence of responsive acceptance. When layout is the guarantee, assert the
relevant geometry, visibility or operability under those conditions; do not add
arbitrary device coverage to a scenario whose result is independent of layout.

Assert distinguishable consumer outcomes, not only an editor badge, toast or
class. Do not invent propagation for explicitly local state. Preserve a nearby
valid control: mixed versus independent-parent selection, accidental shifting
versus intentional expansion, lost draft versus a recoverable failed save.

Ask whether the test could pass while the complaint remains true. In particular,
separate presence checks cannot prove mutually exclusive states, center clicks
cannot prove edge acquisition, and endpoint snapshots cannot prove motion. Use
the affected procedure's concrete oracle rather than duplicating all domain checks
here. Observe risky states before helpers scroll/focus/dismiss or requests settle.
CSS-only changes can break operability; choose coverage by guarantee, not extension.

## Check interaction under representative load

For dense collections, search, bulk work or expensive computation, exercise
typing, scrolling and the next action at realistic cardinality. Distinguish a
request legitimately pending from a main thread that prevents input or feedback.
Use existing measurement/profiling to locate an observed bottleneck; measure the
affected interaction again after a material optimization, under comparable data.

Do not infer performance from small fixtures or mandate virtualization after an
arbitrary row count. Debouncing every keystroke or imposing one request deadline
can damage the task. When virtualization is justified, check selection, identity,
focus and required navigation to offscreen items as well as speed; use
[Accessibility](accessibility-and-composites.md#match-semantics-to-the-interaction)
for the relevant composite model. Preserve a sufficient small native table.

## Evaluate the evidence

Use a bounded rendered review for hierarchy, density, ambiguous controls, copy and
the apparent next step. Automation can preserve an approved presentation but cannot
approve its meaning. A narrow objective invariant may have sufficient automated
evidence without a visual pass. The entrypoint governs preview/approval boundaries;
neither screenshots nor user approval replace required behavior checks.

Tie the result to the exact artifact after the last write. Imported, linked to
the system, visually compared and verified in a scenario are different results;
a successful readback of a stored value does not hide a missing visible effect.
Classify each claim as verified, defective, unverified or inapplicable with a
brief basis.

Keep the goal, first choice, reached transitions, observed result and any
stop with its reason in the existing record alongside the criterion and
assertion. Preserve the failed path when turning a confirmed issue into a
repeatable check. Separate specified, automated, executed, visually inspected and
user-approved results. Test count, an existing suite or missing runtime access
does not establish a pass. Distinguish harness evidence from the production path.
For visual baselines, the browser reference below owns review/update safeguards.

## Method references

- [GOV.UK on setting tasks without hints](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing#design-the-tasks)
- [GenderMag on action and feedback](https://gendermag.org/Docs/GM_Form_v3_Action.pdf)
- [Genie on varying independent actions and the limits of that assumption](https://doi.org/10.1145/3485533)
- [Kea on checking application properties](https://xyiheng.github.io/files/Property_Based_Testing_for_Android_Apps.pdf)
- [Test design: input classes and transitions](https://github.com/stellarlinkco/myclaude/blob/f2e75c1263a2d5f09cdc4bb3dfe3635c635ff296/skills/test-cases/references/testing-principles.md)
- [Playwright: user-visible tests](https://playwright.dev/docs/best-practices)
- [Browser action and baseline checks](browser-checks.md)
- [gstack: functional and performance failure classes](https://github.com/garrytan/gstack/blob/0d1bd5616c0ef096bb7ccee336f63c60ee408618/qa/references/issue-taxonomy.md)

These are methods, not permission for installation, new roles or configuration.
