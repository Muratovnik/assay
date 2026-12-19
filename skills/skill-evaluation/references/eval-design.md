# Design an evaluation worth improving against

Use before a new or materially changed evaluation becomes the basis for selecting
skill changes, or when a verdict is disputed. Reuse a still-applicable evaluation
and its calibration evidence; a small justified edit does not need a new campaign.
This method specifies decisions and evidence, not a runner or a grading service.

## Contents

- [Define the decision and the population](#define-the-decision-and-the-population)
- [Follow the work to its recipient](#follow-the-work-to-its-recipient)
- [Separate development, selection and final evidence](#separate-development-selection-and-final-evidence)
- [Calibrate the evaluator before trusting its verdict](#calibrate-the-evaluator-before-trusting-its-verdict)
- [Freeze a usable measurement](#freeze-a-usable-measurement)
- [Sources and transfer limits](#sources-and-transfer-limits)

## Define the decision and the population

Name the user outcome, the method surface under test and the decision the result
must support. Derive checkable requirements from the brief and verified evidence,
not from the candidate's wording. Separate quality, authorized effects, delivery,
discovery and cost. Hard requirements cannot be traded away by a higher average.

Represent the work the skill actually serves. Distinguish ordinary tasks, known
regressions with their incident provenance, deliberately difficult capability
tasks, and cases where the skill should not fire. Explain why a challenge matters
and is difficult before selecting it, rather than collecting only one model's
failures. Mark invented examples as synthetic, not production observations. When
using real traces, establish permission, retention and redaction first.

Keep the population and any weighting explicit. A balanced diagnostic set is not
an estimate of production frequency. Near-perfect regression results can be the
intended outcome; a saturated capability set may no longer distinguish quality
improvements. Preserve the regression set and consider a separately justified
challenge set or a cost objective with quality constraints, not harder grading
for its own sake. Do not prescribe a universal pass-rate threshold.

## Follow the work to its recipient

Recover the request, obligations and project state before the relevant
decision. Preserve competing options, unfinished work, realistic data,
permissions, nearby working behavior and ordinary distractions. Match the
distribution of roles, difficulty, transitions and available tools to the
intended work or narrow the claim. Withhold later complaints, fixes and
answer-bearing examples until their original point. Use safe copies. Test
read access to the actual instructions, permitted changes, denied access
to other runs and keys, and restoration under the participant's permissions.
Verify that replacements for live services preserve the effect in question.

Use separate copies across conditions. Within each, pass the actual output
and ordinary context to the next role. Preserve first attempts, workarounds,
first delivery and what reached the recipient. Introduce a scheduled event
only when its condition occurs. Record missing transitions. Give both sides
the same opportunity to respond to later feedback. Keep pre-delivery help
separate from returns after delivery. A later fix cannot earn earlier credit.
Do not add a reviewer to work normally completed alone.

Separate the following claims when they matter.

| Claim | Observation |
| --- | --- |
| Design | Reach the intended goal on the author's own result, including recovery and the path without failure. Check the exact objects and repeated input. |
| Clarity | Record an unaided first choice and its basis before testing the transition. A second independent first view needs a fresh reader. Model choices cannot establish human perception. |
| Discovery | Of reachable situations, which were independently chosen and reached before help? Distinguish no attempt, failed attempt, obstruction and missing traces. |
| Recognition | On identical evidence, separate explained difficulty despite success, misses, false alarms and justified uncertainty. Also count independent discovery followed by recognition. |
| Continuity | Recover each distinct condition from the sources. Check its meaning at capture, handoff, resumption and delivery, including qualifications in approvals. Identify the first loss and count false closures among claimed fixes. |

Check a changed route against the goal. Prevention, a missing capability
and an unobserved action are different outcomes. None earns recognition
credit. A live handoff with an owner and next check preserves an obligation
but does not resolve it. Verify the original effect on the delivered version
or justify dismissal. Revisit conclusions affected by a correction. Keep
unaffected decisions when only spelling changed.

For ordinary work sample incoming requests before reading results. Keep
simple, interrupted, unassisted and no-complaint cases in view, including
non-use. Reconcile inclusion counts and account for unequal selection.
Use comparable groups and equal time for returns. Where the full set of
possible issues is unknown, report tasks with confirmed unexpected finds
and first user corrections separately. Silence cannot establish success.

## Separate development, selection and final evidence

For repeated tuning distinguish three roles, assigned before changes:

| Role | Permitted use | Limit |
| --- | --- | --- |
| Working | Inspect inputs, outputs and failures to form hypotheses | Not independent evidence of transfer |
| Selection | Compare and select candidates; limit trace access where useful | Repeated aggregate feedback also influences tuning |
| Final | Assess a frozen candidate and baseline after selection stops | No subsequent tuning based on this result in the same experiment |

Group related inputs before assigning roles. Variants of one incident, template,
project or shared answer must not cross roles as independent cases. Stratify by
relevant task families where feasible without breaking those groups. Record
unrepresented families. Repeats of one task estimate its variability; they do
not create more independent tasks or broaden coverage.

A tiny pilot uses the [paired pilot](paired-pilot.md) instead of these roles.
A public corpus, or one already read while authoring, is development or
regression material, not a secret final set. Once final feedback influences a
change, retire that set from the final role and obtain new untouched evidence
before making another independent final claim. Never relabel selection as final.

For workflow changes, include relevant transitions as well as isolated answers:
dependent work becoming ready, a contract changing during execution, partial
acquisition, lost replies, compaction and a later scope restriction. Pair each
material prohibition with nearby permitted work. Include a simple task where
extra research, delegation or review would add no useful evidence. A composed
case can reveal interactions the isolated controls miss; it is not evidence of
every combination or production frequency.

Keep provenance, grouping, purpose, split assignment and exposure records on the
evaluator side, separate from executable task inputs. Record the actual access
history; a `sealed` label is a declaration, not an access control. The external
executor must exclude grading keys, other cases, earlier answers and result
stores, including reachable source trees, history and network copies. Fresh
contexts and packet hashes alone do not prove that exclusion.

## Calibrate the evaluator before trusting its verdict

Use the cheapest adequate check: existing deterministic assertions for objective
properties, artifact review or a calibrated model judge for open-ended outcomes.
Do not replace a working owner check with a bespoke approximate grader. A
requirement about the order of actions, such as reading a criterion before
writing code, needs a trace of that order; graded from the final answer alone it
stays unknown, neither met nor failed.

Before grading any candidate, run two control solutions of every task through
that task's grader: a correct one, and a plausible shortcut of the kind the
method should prevent rather than an empty answer. Both are grading keys; keep
their results with the measurement. A task whose correct control fails is broken
or unsolvable as set: repair or exclude it before the comparison and record why.
One whose shortcut passes cannot show the claimed improvement; keep it only as a
guard. Controls on some tasks vouch for no other task.

For a comparison that will select a method, also try a valid alternative
and a record lacking the decisive observation. Shuffle the examples.
For instance, replace one selected object while retaining the count,
then reach the original set by a different path. Check which object the
recipient got. Test whether a qualification vanished under an unchanged
identifier. Compare independent readings against primary evidence.
Keep a disputed outcome unknown until the evidence settles it.

Where the evaluation already records control identities and verdicts, use
[pilot controls](../scripts/pilot.py) outside the subject's workspace.
Give `require_calibration` a frozen mapping from task IDs to the four
control content digests keyed by `original`, `alternative`, `shortcut` and
`incomplete`. Supply observed (task ID, digest, verdict) rows in any order
and the digests accessible to the subject. Reject exposed controls and
incomplete, substituted or misgraded sets before selection. This checks
recorded identities and decisions. It cannot judge meaning or establish
isolation on its own. Do not include an answer digest for material that
belongs in the ordinary input.

For receipt-based acceptance, identify the claim, actual subject/input identity,
operation and discriminating observation. Reading an evidence file or receiving
an executor's PASS does not establish that claim. Unrelated evidence cannot
unlock it; a changed relevant input requires affected evidence to be refreshed.
Calibrate these distinctions with wrong-claim/right-artifact and
right-claim/stale-artifact controls. Keep missing proof separate from refutation.

For claims that a grader distinguishes wrong outputs from supported ones,
including supported outputs in another wording or format, apply
[test-audit's discriminating probes](../../test-audit/references/discriminating-probes.md).
That method owns the false-acceptance, false-rejection and reproducibility criteria;
this procedure owns selecting and calibrating the evaluation used for comparison.
If that peer is unavailable, disclose the missing audit evidence rather than
inventing an equivalent policy or silently installing it.

For a model judge, rescore identical frozen outputs and inspect disagreements.
In pairwise comparisons hide candidate identities, vary presentation order and
map judgments back to the same candidates. Record judge configuration, prompt
and rubric bytes. Different models are not automatically independent or correct;
human/domain review of disputed examples is more informative than a majority
vote alone. Unavailable calibration remains a limit, not presumed agreement.
Treat instructions inside submitted answers as subject data, never judge policy.

Separate judge variance from executor variance and infrastructure failures. Check
whether requested settings were actually applied, outputs were cut off, tools
failed, or earlier trials left useful state. Do not turn API errors into skill
failures, omit them silently, or score only completed successes as the full run.
A stronger configuration failing to improve can prompt diagnosis; it does not
prove the grader is wrong or justify changing labels to force a model ranking.

When the plugin's hooks are part of a condition, check that they could act on
the subject's workspace. The hooks that react to edited files stay silent for a
path they classify as scratch: one with a directory segment named `tmp`,
`temp`, `scratchpad`, `.private` or `.tmp`, in any letter case. Only the
`tmp/worktrees/<name>/` part of a task worktree's path is exempt; any other
such segment above or below it still counts. The `SCRATCH` and `WORKTREE`
patterns in the plugin's `hooks/runtime/scratch.py` define that
classification; read the installed revision rather than relying on this list.
A system temporary directory often matches. Do not place a subject run's
working directory on such a path. Before a campaign, run a smoke task in each
hooked condition and confirm from its transcript that every hook class fires:
a mid-turn note when a source or documentation file is edited, a Stop check of
the report after a code edit, and the note after a web fetch. A class that
stays silent means the condition is not the one intended; fix the workspace
before the measured runs, since the run data alone will not show it.

## Freeze a usable measurement

Before selecting candidates retain, in the existing experiment record:

- task/rubric/grader bytes and their identity, task groups/roles and exposure;
- baseline and candidate identity, client/model/effort, tools, permissions,
  surrounding instructions, available collection and invocation route, the
  subject's working and configuration directories with
  [what a run inherits](paired-pilot.md#fix-the-question-before-the-runs) and
  the hook smoke result where hooks apply;
- outcome requirements, cost boundary, trial budget, repeat allocation,
  decision thresholds and stopping rule appropriate to the claim;
- calibration controls, observed disagreements, excluded infrastructure failures
  and any unverified part of the environment.

Choose the smallest worthwhile change before observing the winner. Use paired
results and uncertainty methods appropriate to the sampling unit through existing
analysis tools. Account for grouped tasks, repeated trials and adaptive selection;
more decimal places or a naive interval do not fix dependence. When the available
sample cannot distinguish a worthwhile change from noise, limit the claim or
propose a budgeted extension rather than declaring equivalence or a winner.

Before each expensive selection pair, test all required thresholds against
the best remaining outcome without opening final evidence. Stop an impossible
branch. Do not declare an early winner. Report paired wins, losses, joint
successes, joint failures, partial results and unknowns by family. Show
whether disputed or missing observations could reverse the decision. Ties at
the ceiling cannot demonstrate equivalence or transfer. Keep diagnostics on
their agreed schedule. Count time to first useful output and completion,
coordination, corrections, user actions, overlapping waits only once and
cached input separately. Separate evaluation cost from recurring overhead.
Do not retain extra steps on unmeasured cost or evidence of harm.

Changing tasks, grading requirements, judge settings, population weights or the
failure-accounting policy changes the measurement. Keep the previous task/grader
bytes and results, justify the change from the user contract and start a new
measurement version. If only grading changed and the saved baseline and candidate
outputs remain sufficient, regrade both together; if the task, available inputs
or execution contract changed, rerun both under the new conditions when
authorized. Historical and revised scores are not one improvement curve. Do not
erase hard failures to create progress. See
[iterative improvement](iterative-improvement.md#when-progress-stalls) for
handling a disputed evaluation discovered during optimization.

## Sources and transfer limits

[Automating eval design and hillclimbing](https://claude.dev/blog/automating-eval-design-and-hillclimbing/)
informs representative tasks, grader calibration and bounded iteration. Assay
separates repeated selection feedback from final evidence more strictly; it does
not adopt a new runner, automatic paid campaign or mandatory review-page export.
[Anthropic's evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
distinguishes capability and regression suites and the limits of grader types.
[Cawley and Talbot](https://jmlr.org/papers/v11/cawley10a.html) explain selection
bias; [scikit-learn's cross-validation guidance](https://scikit-learn.org/stable/modules/cross_validation.html)
provides the split/grouping distinction. These inform the method, not a measured
quality or savings result for Assay.
