# A small paired pilot

Use this when a method change needs initial evidence, not when correcting an
already justified typo. Reuse the available client, existing evaluation packets
and ordinary artifact inspection. This is not a requirement to build a runner,
dashboard, sandbox, exporter or new results database.

## Contents

- [Fix the question before the runs](#fix-the-question-before-the-runs)
- [Inspect four distinct results](#inspect-four-distinct-results)
- [Conclude within the sample](#conclude-within-the-sample)
- [When a pilot is not enough](#when-a-pilot-is-not-enough)
- [Prior work and limits of transfer](#prior-work-and-limits-of-transfer)

## Fix the question before the runs

Use two conditions for one question. When both questions matter, reuse the
same current version in three matched conditions on each task.

| Condition | What the executor receives |
| --- | --- |
| A | Ordinary tools and instructions without Assay, its hooks or copies of its rules |
| B | The same setup with the current collection and its normal discovery route |
| C | The same setup as B with the candidate revision |

Compare B with A for the current collection's contribution and C with B for
the change. Comparing C with A alone cannot attribute a gain to the edit.
Freeze the brief, acceptance criteria, input and revision identities, model,
effort, client, tools, permissions and budget before starting. Use separate
fresh sessions and vary the order across tasks. Keep the evaluator blind to
the condition where possible. Record any differences that could affect the result.

If both the facts and the procedure changed, C against B measures their
combined contribution. To isolate the procedure, give the current method
the same factual reference as the candidate. Keep access and instructions
for finding it equivalent. Compare this condition with B for the reference
and with C for the remaining change. If only the latter question matters,
run only that pair. Count any extra runs before seeking authorization.
Record what was actually consulted. If discovery also changed, evaluate
unaided discovery separately before crediting the procedure alone.

Start with a known failure, a nearby valid solution and a simple unrelated
task that should trigger no extra procedure. Three tasks in three conditions
take nine subject runs before repeats or separate judging. Count those costs
in the proposed budget and obtain authorization before running. A pilot is
diagnostic. Reserve a further case before tuning a material generalization.
An exposed case becomes regression data.

Match the task to the claimed improvement. A supplied-fact recommendation can
probe understanding, but cannot replace an implementation task when the claim is
better execution. Inspect the delivered artifact and its real consumer boundary,
not just the final explanation. A project issue or historical change can supply
a task only after its original requirement is recovered and its solution, grading
keys and private data are excluded from the executor's input.

For a full writing, review or repair task, retain the complete saved document or
review report and its actual handoff. Assess that result against the original
brief, including functional completeness, retained material, necessary setup and
whether the handoff truthfully reflects saved files and verification.
Passing a small content-selection exercise, local checks or a reviewer verdict
does not replace inspecting and accepting the complete delivered artifact. Keep
a candidate unaccepted when the full result still fails the task; later successes
on isolated decisions do not close that failure.

Do not put grading keys, earlier answers or evaluation-only instructions in the
executor's packet. Preserve raw outputs, artifacts and failures separately from
future inputs. Authorized work copies and frozen evidence packets serve different
purposes; use existing isolation controls without claiming a fresh context alone
isolates the filesystem.

Before cleanup, check suspected cross-run reads against the tool result and
the file version each run wrote. A shared filename alone proves nothing.
A refusal that returned no data shows only an attempt. A run can read its own output.
If a run read another run's output, flag the affected comparison and retain
the evidence. If the writer or read result is unclear, record that uncertainty.

An executor that runs with a shell installs no packages or browsers and runs no
`git`: say so in its packet and deny those commands in its tool permissions. Keep
each run in its own ignored directory inside the project. Use the project's
usual scratch area unless the comparison includes plugin hooks. In that case
choose comparable paths for all conditions that pass the
[hook workspace check](eval-design.md#calibrate-the-evaluator-before-trusting-its-verdict),
for example separate permitted task worktrees under `tmp/worktrees/<name>/`
with no other scratch segment. If no permitted path qualifies, stop before
the comparison. Keep the client's configuration isolated as below.

A run also inherits the client's setup. Start each subject run with a new, empty
client configuration directory, which keeps out the user's settings,
instructions, skills, plugins, hooks, memory and earlier runs' history; supply
credentials and what the condition includes, such as the skill under test,
explicitly. It does not keep out what the working directory brings: instruction
files in it and above it, so a run inside a project loads that project's
instructions, and that project's settings, hooks and tool servers. Switch that
discovery off for the run, checking what else the switch drops, or record which
files loaded; none may carry the method under test into its baseline.
Organization policy, the launching environment's variables and the client's
built-in defaults also remain: name the model, the effort and any second model
the client can attach, such as an advisor or a permission reviewer, or turn it
off, and confirm from the run's per-model usage that no unnamed model was called.
A tool can call a model of its own, as a web search does: attribute that usage
to the tool's calls before treating it as an unnamed model.

Check what the client actually exposed before admitting a pair. A fresh home,
a plugin switch or a prompt preview cannot establish this. Capture each run's
ordered catalog (for example Codex `skills_instructions`, or Claude's `init.skills`
plus the transcript listing), exact descriptions, resolved paths and corresponding
skill bytes at run time. Record activation from load events separately from
availability. Report activation as an outcome when testing selection.

Use [pilot controls](../scripts/pilot.py) from the evaluator, outside the
subject's workspace. Construct one `Skill(name, path, description, content, active)`
per visible entry, with raw bytes and observed activation. Give each
`Exposure(model, effort, permission, roots, skills)` its own alias-to-path table.
Map only proven equivalent working roots to the same location. Check the planned
intervention against its frozen bytes separately, then call `require_match` on
the surrounding conditions. Keep unmatched runs as separate observations.
Missing traces or an unresolved listing leave comparability unknown. An empty
control inventory requires separate positive evidence of absence.

For a selection test, match availability before the decision. A choice
to skip the skill under equal conditions is an outcome. Keep that choice
out of the matched inputs. An unrelated difference in available tools or
permissions makes the pair ineligible for a win. Retain the attempt, cost
and potential harm in the original denominator and test both directions
for an unknown result. Check the same input on both sides to distinguish
an intended change in behavior from accidental drift.

For Claude print mode, use `Claude(model, effort, permission, max_turns)` with
the exact model ID. Its arguments disable automatic review by selecting a
non-auto mode and its environment disables the advisor. Check the effective
mode and transcript. A tool model needs both observed calls and matching
per-model request counts. The WebSearch mapping covers an observed client
configuration only. Revalidate it when changing clients or providers.

Keep one `Series(client, budget=..., sessions=...)` for the authorized set.
Call `run(execute, enforced_max=...)` once per session, in sequence. Use decimal
dollar amounts. The existing executor receives arguments, environment overrides
and the reserved maximum. Apply the overrides, pass the prompt on stdin and
enforce the maximum externally. Never pass it through `--max-budget-usd`: the
client can expose that value to the subject and change its decision to search.
A terminal result reports money already spent. Without an independently
enforced bound, decline a hard-cap run. Turn counts alone cannot guarantee it.

Return decoded stream events and a transcript summary for that session with
lists of observed `models`, `advisorModel`, `effort` and `perTurnEffort`.
Retain the stream and reservation in the executor's ledger across interruptions.
Reconcile before resuming. The in-memory series charges the final per-model
totals once, including fresh input, cache writes, cache reads and output.
An incomplete or unexpected result stops subsequent launches. Keep the failed
attempt and its full reservation until reconciled.

Before spending a session, exercise the critical tool chain from the
subject's directory with its actual profile and restrictions. For browser
work use a disposable page. Launch through the test runner, perform a real
action, read its result and verify the screenshot reached the workspace.
A successful host launch or a zero exit alone cannot establish that path.
Keep probe logs out of the application. If a capability is missing, fix
the setup or use a supported equivalent with the same limits on both sides.
Do not silently substitute static images for an interactive comparison.
Check the traces separately for use of the tool on the actual task.

A cost limit passed to the client is shown to the subject, and a subject can
name it as its reason to skip a check. Enforce the limit from the cost each run
reports instead, or hold it equal across conditions and say that it was visible.

When the user's real configuration is itself the subject, the run cannot start
from an empty one, and the user's hooks then record each run in the user's own
memory and tracking services. Mark those runs with one identifier the services
store, keep the list of their sessions, and remove them with the user's
permission when the runs end.

Before measuring, complete the hook workspace check above with a smoke task
in each hooked condition. Confirm the mid-turn note, Stop check and note
after a web fetch in its transcript.

For an untrusted or materially changed evaluation, use
[evaluation design](eval-design.md) first. A pilot's few tasks need not be
divided into working, selection and final splits; identify what was exposed and
keep the conclusion explicitly diagnostic.

## Inspect four distinct results

| Question | Useful observation | Invalid substitute |
| --- | --- | --- |
| Was the method selected? | Actual load/read event with the intended invocation route | The model saying it used the skill |
| Did its criteria change a decision? | Relevant action and resulting artifact against the brief | Repeated terminology or a longer report |
| Was valid nearby work preserved? | No false rejection, unsolicited effects or unnecessary process | Passing only the originally broken case |
| Was the completed task cheaper? | Total observed effort/cost through accepted delivery | Worker API price or token count alone |

Keep one row per task and condition in the existing record. Link the trace
and artifact. Record selection, which version and sections actually reached
the executor before the decision, the observed decision, task acceptance,
regressions, corrections and cost separately. A load of `SKILL.md` does not
show that a linked rule reached the executor. Mark missing evidence unknown.

Keep missed loads in the ordinary comparison. If a changed reference never
reached the executor, its advice remains untested. A separately authorized
pair with the relevant passage supplied in both versions can diagnose the
advice itself. Keep that pair separate from ordinary discovery results.

Count preparation, optional advisor work, failed attempts, review, integration
and remaining user corrections. Count usage call by call: each model call once,
even where a transcript repeats it, with its model and its token kinds, such as
fresh input, cache writes, cache reads and output, priced at that model's rates,
including subagents and models the run did not name. A token total across models
or kinds is not a cost: their prices differ many times over, so fewer tokens can
cost more. Reconcile the sum with the bill where it can be split by run; a
client's cost estimate is not the bill. Keep wall time, billed usage and
subscription quota distinct. Record missing measurements as missing. Use
deterministic checks for objective properties and review artifacts for qualities
those checks cannot establish. A harness failure is not evidence against the
method.

## Conclude within the sample

A small pilot can reveal a regression or an obviously wasteful instruction. It
cannot establish general quality, universal model portability or a savings rate.
Keep uncertainty and adverse results. Report a tie or unresolved comparison as
no demonstrated improvement on that criterion. Do not rerun unchanged cases until
they pass, average incompatible conditions or substitute successful discovery for
successful delivery. Remove or narrow guidance only when the protected outcome
and the legitimate control remain represented.

## When a pilot is not enough

Use [bounded iterative improvement](iterative-improvement.md) when the authorized
task calls for successive candidates.

## Prior work and limits of transfer

[Anthropic's skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator)
provides concrete baseline/candidate and output-review mechanics. Borrow the
comparison structure, not an obligatory parallel campaign.
[Anthropic's evaluation guide](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
separates objective checks, broader grading and trajectory inspection.
[SkillsBench](https://arxiv.org/abs/2602.12670) and
[Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) study different instruction
interventions and environments; neither supplies a measured score for Assay.
[RouteLLM](https://github.com/lm-sys/RouteLLM) motivates calibrating a routing policy
against a simple baseline, not transferring request-level economics directly to
an entire agent workflow. These sources inform method design, not results for
this candidate.
