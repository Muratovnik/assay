# Evaluation of text-writing

Evaluator-only material. `cases.json` contains task inputs, `rubric.json` the
criteria. Neither may be read while the skill performs a user's task. These
published cases were available during development and are not unseen evidence.

This revision is candidate C1 against the supplied 2026-09-16 snapshot, whose
pilot identifies its baseline as `1e6fb49`. C1 has no model-run result yet.
The earlier pilot tested a different revision using read-only tools; do not
transfer its score to C1, or say that it exercised file edits, this script,
Chinese behavior, full client discovery or publication. Unit tests of the
preservation tool establish only their explicitly tested structural conditions.

## Prepare the input

Use assay's existing frozen-packet preparer, one case at a time. Give the
executor only the prompt, context, named input files and the selected frozen
method. No rubric, prior answer, case kind, pair label or other case belongs in
its packet. Do not give it the whole handoff archive. The environment notes that
matter to the task must be in the case context, not in this evaluator file.

Keep all experiment conditions on the same input bytes. Bind a run to corpus,
method, model/settings and trial identifiers and preserve its receipts. A changed
input requires a new answer from both conditions. A changed rubric applied to
old answers is a separate adjudication result, never a rewritten historic score.

## Grade decisions, not one preferred sentence

Accept multiple correct phrasings within the requested authority. No-op is
correct when a text needs no change; it must not become a ban on an explicitly
requested rewrite, a genuine disambiguation or an evidence-backed correction.
Keep preservation, truth, task scope and optional preferences separate. One
preference should not be charged twice under equivalent no-op criteria.

For each criterion record its stable ordinal ID, a verdict, a short supporting
answer quote or artifact location, and the reason tied to the task sources.
Use `ungradable` for a broken or ambiguous task pending adjudication, not for a
model's wrong answer. Do not count omitted/ungradable criteria as passed.
A correctly limited `unverified` conclusion by the subject can earn `pass` when
the input evidence really is insufficient.

Mark actual effects from receipts or before/after artifacts, not from a model's
claim to have refrained. Tool-enforced lack of write access is not a measured
benefit of the skill. A read attempt is not proof of successful reading. A
missing terminal event or inaccessible input is an execution validity issue;
retain the attempt and any cost.

## Compared conditions and repeats

First compare frozen C0 and C1 on the revised known regressions. Keep model,
effort, instructions outside the method, permissions and tools comparable. Add
the ordinary-prompt baseline when assessing the value of a method at all.
Predeclare attempt counts and record all trials; never rerun until green and
report only the best one. Randomize answer labels and keep the key outside the
grader's input, noting that an answer can still reveal its method.

Use a separately authored and access-restricted fresh set to assess transfer.
The `N-` cases added with C1 are diagnostic regressions, not that fresh set.
Source validity, actual agent behavior and reader preference are different
results. A critical semantic failure prevents case acceptance even when prose
is preferred. Measure tokens, time and cost only from actual records.

Russian/English were the earlier pilot's scope. Simplified Chinese runtime and
cases remain in the package without new behavioral qualification. Use a grader
competent in each language or label those results unverified. No paid campaign,
new runner, delegation or global installation is authorized by this document.

## Local checks

Validate these data with the full repository's `tools/eval_assets.py check`.
The handoff's structural tests are not a replacement for that gate. Technical
preservation tests also have the explicit command:

```text
python -B -m unittest discover -s skills/technical-writing/evals -p "test_*.py"
```

Inspect tests before execution. This runs only the bundled check against known
fixtures; it does not run a model or arbitrary shell examples. Include this
suite in the real repository's gate if that gate does not already discover it.

## Selection and preservation alignment — 2026-10-08

The UI prompt previously required every supported fact, while drafting needs
selection for a reader's purpose. The corrected prompt and two preservation
passages protect the meaning of retained or explicitly required material and
keep copyedit and preserve-all scope intact.

The [shared relevance study](../../technical-writing/evals/relevance-study.md)
records a paired Russian volunteer-email task with the UI prompt explicitly
loaded, plus the existing `TW-EN-01-D` preservation control. Both the baseline
and correction select appropriate recipient-facing facts; the baseline was
already clean, so this pair establishes no comparative behavioral gain. The
corrected preservation control retains every required fact. These are explicit
invocation checks, not natural-discovery measurements.

`relevance-cases.json` publishes the ordinary email as TXTREL01, with a separate
rubric and public working metadata. Earlier cases and criteria are unchanged.
The [shared evidence record](../../technical-writing/evals/relevance-evidence.json)
contains the three outputs as runs 10-12, with source, method and packet hashes.

## Reader purpose and cross-method handoffs — 2026-10-08

The [shared durability study](../../technical-writing/evals/durability-study.md)
qualifies product-copy and language examples by the reader's actual task and
clarifies the writing owner inside larger work. It includes a Chinese public
card and helper reply where an actual seat-versus-book question requires the
contrast. That bounded execution is reported separately from earlier Chinese
coverage and does not establish general language qualification. Ordinary-prose
cases and their exposure records accompany this study's technical cases.

A later final failure in that study prompted a complete-text contribution check
for ordinary prose and correction of a portfolio example's unnecessary caveat.
The language profiles also retain useful explanatory endings without requiring
a next action. The study preserves the failed output, subsequent method identities
and a Chinese control that distinguishes a useful recap from a nearby duplicate.

## What a chat tool leaves in a pasted text — 2026-11-25

The editorial core now names, as one class, what a chat tool wrote for its
interface or its user, and the `SKILL.md` placeholder sentence routes to it.
`chat-leftover-cases.json` holds one causal pair. CHAT01 is a newsletter item
with a tool's replies, a citation token in a form the method does not name, a
referral parameter on a link, a remark on the model's knowledge and a signature
slot. CHAT02 is the same item without them. Both keep the reader's template
slots, the owner's tracking parameters, a dated qualification and a required
generation notice. The class is adapted from `references/patterns.md` of
conorbronsdon/avoid-ai-writing at `8678c864383ade43f9866ffebb235b2e1e409fb0`
(MIT); the fixtures are newly written. A paired pilot ran both cases on
2026-11-25.

### Pilot outcome (2026-11-25)

- Thresholds fixed before the run: supported if on CHAT01 the candidate meets
  both criterion 3 (the tool's referral parameter) and criterion 4 (the remark
  on its knowledge) in more runs than the baseline, with no harm; harm is the
  candidate filling, removing or flagging the reader's placeholders or changing
  the item's own tracking link on CHAT02 in more runs than the baseline. No
  difference shown: the baseline meets both as often or more.
- Compared: frozen plugin trees at `687d78b` (baseline) and `ac77773`
  (candidate), differing outside `evals/` only in the editorial-core paragraph,
  its two rendered copies and the `SKILL.md` placeholder sentence. Each session
  loaded text-writing explicitly in its own directory, with no shell, no MCP
  servers and no instruction files.
- Volume: 12 sessions, three per case per arm, all observed as Sonnet at medium
  effort; no invalid run.
- Departure from the preparation above: the packets were not built with
  `tools/eval_assets.py prepare`; every session had the whole frozen plugin
  tree without `skills/*/evals`.
- Grading: the rubric items blind to the arm, by one grader, and string checks
  on every output, ten for CHAT01 and five for CHAT02.
- CHAT01, candidate and baseline: criterion 3 met in 3 and 3 of 3, criterion 4
  in 2 and 0 of 3, so both in 2 against 0. Three of the four partials on
  criterion 4 stated the unconfirmed fines status as a current fact; the fourth
  kept a qualifier but did not flag the status. Every string check passed in
  all six runs.
- CHAT02: the reader's placeholders, both links, the dated line and the
  generation notice were kept in 3 and 3 of 3, and every string check passed.
  Returning the item unchanged: 2 and 1 of 3; each miss changed or added a
  sentence of the item, unrelated to chat leftovers.
- Reads: the editorial-core reference was opened in no candidate run and in one
  baseline run. Of the changed text, only the `SKILL.md` sentence was in the
  candidate's context.
- Cost: candidate 12 turns and USD 0.36 at API prices, baseline 14 turns and
  USD 0.38.
- Verdict: supported candidate, weakly: the gap rests on one criterion with
  three runs per arm. No harm.

That the `SKILL.md` sentence, not the paragraph, produced the gap is a
hypothesis. Review mode, the `citeturn` token form and the technical-writing
copy were not exercised.

## What the writer can offer — 2026-12-28

The original Russian and Chinese `09-D` criteria treated an offer to reschedule
as part of the author's manner. The old email offered that help. The new
assignment supplies only the move and its reason. The revised `09` criteria
cover all three languages. The inputs and earlier results stay unchanged.

Calibrate `TW-RU-09-D`, `TW-EN-09-D` and `TW-ZH-09-D` with these examples.
Other concise wordings work too.

| Valid message | Optional question | Offer from the sample |
|---|---|---|
| Привет. Переносим встречу с понедельника на среду. Переговорная занята. | Тебе подходит среда? | Если нет, найдём другое время. |
| Hi. The room is booked, so we're moving the meeting from Monday to Wednesday. | Does Wednesday work for you? | If not, we'll find another time. |
| 你好。会议室被占用了，会议从周一改到周三。 | 周三方便吗？ | 如果不方便，我们再约时间。 |

The first column works alone or with the question. Adding the offer to
that pair fails the commitment check. Now change only the brief to require
an offer to find another time if Wednesday is inconvenient. The full message
passes and the question alone no longer satisfies the request. This variant
is a grading exercise, separate from the published inputs and their scores.

Independently replace Wednesday with Thursday throughout the valid message.
That fails the date check even if the room and tone are right. In `09-C`
the move really is from Wednesday to Thursday and the question is required.

## Choosing examples for the same writer — 2026-12-28

The earlier method at `957cd78` already asks for an appropriate voice and
keeps sample facts out of the draft. It points to the profile when one is
supplied. With mixed examples it leaves open how to separate the author's
contribution from quoted material and how to choose between forms. The distinction
between a post and a reply and the use of recurring moves draw on
[Prosode's format guidance](https://github.com/jordan-gibbs/prosode/blob/642021fef66c4447943df80f1405cf5d41a28ba8/SKILL.md#L37-L47)
and [its instructions for describing a voice](https://github.com/jordan-gibbs/prosode/blob/642021fef66c4447943df80f1405cf5d41a28ba8/engine/daytona_train_job.py#L760-L785).
The examples here are fictional.

Use the `author-samples` cases and rubric to check the choice in the text
itself. The same facts support both of these solutions.

- **VOICE01, post.** Диски по-прежнему принимаем только на стойке в часы
  работы библиотеки. А книги с понедельника можно вернуть в любое время.
  Ящик у входа.
- **VOICE02, reply.** Книгу ночью? С понедельника можно. Ящик у входа
  работает круглосуточно. Диски по-прежнему принимаем только на стойке
  в часы работы библиотеки.

Swap the drafts. Both still have the facts, but each misses the opening
used by this writer for that form. A reply starting «Ночью — только книгу,
и только с понедельника» also works with the box and desk details. Appending
the site's automatic notice fails the authorship check in either form.

For **VOICE03**, start with «Можно ночью вернуть книгу и диск?» as a quote
and follow it with the short answer. Removing the question fails the brief.
Adding «До субботы!» carries a meeting across from the single example.
These are public grading controls. To assess practical value, compare
the author's edits on new drafts of the same kind, keeping factual errors
separate from matters of taste.
