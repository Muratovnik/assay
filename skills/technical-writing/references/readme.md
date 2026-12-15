# README module

Use when creating or substantially rewriting a README, following another
project's example or applying an agreed README style.
For a local correction, consult only the affected part and keep the existing
layout. This module is an entry within `technical-writing`; it creates no new
agent, slash command, catalog entry or mandatory delegation.

## Contents

- [Establish what the reader is getting](#establish-what-the-reader-is-getting)
- [Select a presentation contract](#select-a-presentation-contract)
- [Compose the page](#compose-the-page)
- [Presentation and completion](#presentation-and-completion)

## Establish what the reader is getting

Identify audience, product, version scope and render target from the task and
project sources. A public package, a hosted app, an internal tool and a folder's
maintainer notes need different first steps. A monorepo is a layout, not an
installation method. Read relevant manifests, entry points/help, existing docs,
release evidence, licence, workflows and available visual assets. Do not scan the
whole repository when the needed facts are already bounded.

Work out what the page must cover before choosing an example.

- Start with the user's words and relevant corrections. If asked to do for
  another project what was done here, read the reference through the relevant
  sections. Identify the choices its structure makes easy. A request to match
  only its typography stays that narrow.
- Compare those needs with the applicable style and the page being replaced.
  What would readers lose if a claim, route or warning disappeared? Keep
  required notices. For other warnings, identify the action that would
  change without the advice. Keep the condition beside that action and drop
  general reminders that change nothing.
- Check the product's scope against its actual capabilities. What work would
  readers overlook if they took the example for the whole product? A simple
  utility may fit entirely in one example.
- What affects suitability but cannot be seen in a quick demonstration?
  Look for evidence about that property in the project itself. For example,
  what a recommendation engine checks in the user's data differs from
  how its designers tested their recommendations. Look for a reported
  comparison or deployment outcome. A test plan establishes only intent.
  If the evidence is absent or unrelated, omit the claim.

For each material choice, identify where the page will answer it, why it
doesn't apply here or what remains to verify. Group related choices.
Check project requirements before dropping existing content. A contribution
guide or document check can require a table on the page even if a separate
index already exists. Keep long, required lists easy to bypass.

Look for ways to obtain and use the product in the request, reference,
project docs and package layout. Check distribution and native integration
sources before choosing which paths to show. If the reference groups setup
by client, compare what this project ships with those clients' documented
requirements. A client may import individual files without supporting the
plugin. Distinguish tested installations from documented options, respect
the project's support limits and omit unverified commands. Let readers
choose by environment and see what each option includes. Lead with the usual
path and link to less common variants. Compare each short procedure with
its source through the first use. Put any necessary activation, restart or
other follow-up beside the command. Keep the remaining setup details behind the link.

A declared console entry point does not disprove another invocation. A
manifest alone does not establish registry publication. A working source
command or demonstration does not establish the acquisition and native-use
path. Source-based use can be primary when it is the actual intended route.

For every retained procedure, including developer instructions, use
[procedure conditions](document-design.md#establish-procedure-conditions) to establish
setup from sufficient authoritative sources, following checks delegated by the
inspected entry point when needed.
Place prerequisites, directories, files and access before the first action that
needs them, allowing earlier steps or usable prerequisite handoffs to supply them.
Do not inherit conditions known only to the editor's environment.

## Select a presentation contract

Read [the README profile](readme-profile.md) for a new README or a full layout
change. Use an explicitly supplied house style first. Otherwise retain an
established project standard. For a new page without one, the bundled profile
applies within the scope its own adoption note states, and is a working draft
outside it. Draft with it rather than blocking on cosmetic questions; a project
outside that scope needs its own approval before the preset becomes its
standard. Keep the approval note out of the README.

After a profile is chosen, its applicable requirements are requirements: do not
remove an agreed hero, badge row or section order just because minimalism is
preferred by the model. Decide content eligibility using
[document design](document-design.md#select-content-before-arranging-it) and the
conditions below; a visual style does not require an unnecessary section.
Equally, formatting never authorizes a false claim, a
fabricated asset or an unsafe instruction. Report conflicts or missing required
material to the author rather than silently changing the standard.

Choose one skeleton:

- [Public product](../assets/readme-public.template.md) for a public tool,
  package, application or reusable library.
- [Internal or maintainer document](../assets/readme-internal.template.md) for
  team setup, an internal tool or a repository/folder intended for maintainers.

The templates contain authoring slots, not finished prose. Populate applicable
parts, remove instructions and unused slots, and translate headings consistently.
No unfilled template marker belongs in the delivered page. Explicitly explained
user parameters such as a token variable remain legitimate.

## Compose the page

Name the product type and the job it helps the reader do. State what
matters to that choice before installation or a long inventory. Include
a constraint or mechanism when it changes suitability or explains
otherwise unclear behavior. Avoid inflated claims and generic praise.
Where the decision depends on evidence, give the supported conclusion
here and link to the details. Preserve the limits of the result. A change
that affected one observed behavior need not improve the entire outcome.
Use the audience's established terms and keep distinct uses separate. Apply the
[content review](document-design.md#review-the-finished-content) to the opening
and feature list together so a property is not restated as another capability.

Add a demonstration when it explains a non-obvious behavior, comparison or
choice. Use a relevant existing screenshot, working demo link or supported
example. A missing screenshot does not require a text example; an obvious
before/after pair may add nothing to the purpose already stated. If one example
also teaches first use, keep it once. Never invent an asset or execution receipt.

Include installation or access instructions when this audience needs information
beyond the route the publication surface already supplies: prerequisites, a
choice of package or environment, permissions, or an unusual step. A catalog
page whose manager handles installation may need only product-specific conditions;
a repository page may still need the actual download or access link. Confirm what
the reader can already see rather than assuming every catalog handles setup.

Include first-use steps when an action after installation is needed to obtain a
result. Automatic operation with no setup needs no ritual `Quick start` section.
When a procedure is needed, provide its starting state, ordered actions and
observable result, with explained placeholders and real platform differences.
Label illustrative output as an example. A documented supported command needs
no repetitive personal disclaimer, but do not assert a test that did not happen.
First use means applying the acquired product to this reader's own task through
its supported interface, including native integration where applicable. Building,
testing or packaging the repository belongs here only when necessary for that use;
otherwise keep contributor setup with the contributor route. A demonstration can
teach that first use when it supplies the same route; a separate demo needs its own
role and cannot fill a missing normal-use path.

Keep product information, reference detail and contributor tasks distinct. Link
actual existing documents instead of manufacturing a docs tree. Important limits
belong before the decision or action they affect, even if the standard footer
also collects less urgent limits. Planned work can be omitted from current
Features or clearly separated; never present it as available.
Keep release deltas and author verification notes in their appropriate record
unless they change the reader's decision here. Use existing changelog navigation
when useful; do not add a rolling `What changed` summary by default. After a
behavior change, reconcile the related current claims instead of layering a new
exception onto stale prose.

## Presentation and completion

Use [presentation details](readme-presentation.md) when adding badges, images,
HTML, diagrams, a table of contents or community modules. For a text-only README
with no such elements, the profile and selected skeleton are enough.

Review the full saved README within the opened scope, including retained opening
claims and connected procedures. Return to the request, reference and original
page. What should readers be able to decide or do that the draft still
leaves out? For a public page, read up to the point where a reader
chooses a route. Point to the words that establish suitability and any
evidence the decision needs. A link suffices for further reading. Bring
back an omitted fact if it changes the choice or enables a necessary step.
Drop general reminders that change no action. Reconcile affected claims with
their [canonical owners and projections](document-design.md#update-the-semantic-unit).
Use an available permitted project renderer or check path, with the bounded fallback
and reporting limits in [delivery checks](../SKILL.md#deliver-and-check-the-artifact).
Verify from the actual repository path. The first dependent action should not be
separated from necessary setup by collapsible content or a wall of decorative
material. Link captions should say what the reader will find; an icon or badge must not be the only statement of a
critical limitation. Verify renamed heading anchors and inbound links within the
opened scope. Do not fabricate a full inbound-link audit.

Deliver one README file without a surrounding code fence or a method report.
For literal source in chat, use a fence longer than those inside. Put any needed
asset request, unresolved claim or narrow verification note in a separate handoff.
Limit coverage notes to the following differences and group related items.

- requested work left undone
- ways to obtain or use the product from the request or reference that
  could not be verified here
- claims, routes or warnings removed without replacement
- necessary changes on other surfaces outside the assignment

Give a brief reason and say what would resolve each open gap. Skip unused
template slots, merged duplicates and routine edits.
Keep factual correctness, house-style compliance and the owner's editorial
preference separate when reporting an audit; no combined score is necessary.
