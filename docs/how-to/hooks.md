# Configure and diagnose command hooks

Assay's plugin hooks are local commands, not prompt/agent hooks. They do not call
models, install dependencies or modify client settings. In Claude
Code the skill gate and the source check read the tail of the session transcript
at `Stop` and `SubagentStop`, and the [mid-turn skill note](#mid-turn-skill-note-in-claude-code)
reads it at `PreToolUse` when the gate's records do not show a skill loaded. Their text and any
subsequent agent work still consume context/quota.
Skills-only installations do not install hooks.

## Install, enable and verify separately

The generated Claude manifest is `hooks/hooks.json`. Codex explicitly selects
`hooks/codex.json` through its plugin manifest. Both invoke one runtime command
per matching event. `PreToolUse` matches every tool, because the reading-role
boundary and the spawn checks need to see each call. Both clients register
tool results and `Stop` for [UI review](#browser-review-in-claude-code-and-codex).
Claude Code also watches native spawn results and failures, and `WebFetch`
and `WebSearch` results for the [source check](#source-checks-in-claude-code).

The Claude manifest uses the exec form: Claude Code starts `python` with the
script path as an argument, without a shell, so Windows needs no Git Bash for
it and an unusual plugin path needs no quoting. When the hook fails, cannot
start or times out, Claude Code runs the tool anyway, except for `Agent` and
`Task`: their entry sets `onFailure: "block"` (Claude Code 2.1.295 or later),
so a launch the guard could not check is refused instead of running unrouted.
That includes a guard that times out, so it allows 10 seconds: under machine
load a guard has run past 5 seconds and refused a correct launch. `SubagentStop` and a subagent's `SubagentHandback`
call allow 15 seconds, because their checks read the worker's whole transcript;
the other events allow 5. A hand-back the hook cannot check in time goes through
unchecked.

Use Python 3.11+ as `python` in the client's environment. Recognizing an explicit
skill choice also needs `markdown-it-py` from `hooks/requirements.txt`, installed in
an isolated environment used by that command. Repository contributors already get
this from `requirements-tools.txt`. Assay never installs it automatically. A missing
parser makes explicit choices unrecognized, not permission to bypass a route-table
check; the skill check, the session/delegation reminders and the guard do
not need the Markdown parser.
Optional rule/configuration/state failures retain the basic reminders and never
replace a routing guard response.

After installing/updating the full plugin, inspect the client's hook UI and
execution diagnostics. Codex requires trust of the current definition; updates
can invalidate that trust. Disabled hooks and managed-only policies can prevent
execution. Installing files, passing a unit test or running doctor does not prove
that the client enabled, trusted or invoked the hook.

From the checkout or installed plugin root:

```text
python -I -B hooks/runtime/cli.py doctor --client claude
python -I -B hooks/runtime/cli.py doctor --client codex
```

`doctor --settings <explicit-settings.json>` reads an explicitly supplied client
settings file and lists other pre-tool handlers for review. It does not execute
their commands, inspect hidden managed settings, prove they rewrite inputs, or
edit the file. Review overlapping handlers and remove duplicate Assay registration
through the native plugin/settings interface. Native plugin ownership is the
installation mechanism; this change does not add a second settings installer.

Update/remove/rollback the plugin with its native lifecycle; linked installations
still follow [the existing external-snapshot procedure](upgrade-linked-install.md).
Keep foreign settings unchanged. Do not copy the hook into user settings in addition
to enabling the plugin. After rollback, review trust again.
`claude-routes` no longer exists, so nothing removes the agent definitions it
generated in an earlier release; delete them yourself, see
[upgrade from 0.28](../../skills/route-subagents/references/route-table.md#upgrade-from-028).
Persistent plugin data has its own lifetime and is not an install-state database.

### Check the Codex plugin after installation

After installing, updating or rolling back `assay@assay`, use the source
checkout with the same hook manifest as the installed revision. Check a
representative project in the environment where the hooks will run.

```text
python -B tools/check_codex_hooks.py --cwd <project>
```

By default this uses `codex` on PATH and the current directory. Supply
`--codex <executable>` to check a different binary, such as the one bundled
with a desktop client. On Windows choose the executable itself. Repeat for
clients or projects with different installations or settings.

The check starts a temporary [app server](https://developers.openai.com/codex/app-server/)
and asks for `hooks/list`. It does not start a conversation, invoke handlers
or change approvals. It checks the bundled command definitions against the
checkout. Verify the installed files separately.

| Exit | What the client reported | Next step |
|---|---|---|
| 0 | All expected hooks match, are enabled and have status `trusted`. | Use a real occurrence of the relevant event to verify execution. |
| 1 | The inventory differs, or a handler is disabled or lacks approval. | Inspect the listed events, package and [hook settings](https://developers.openai.com/codex/hooks/). |
| 2 | The inventory could not be verified. | Check the binary, working directory and protocol support. |

With `modified`, review the installed package before deciding whether to
trust it in `/hooks`. Even when the commands match, an update can change
the content they run. Reinstalling the same revision can also change the
[cached Git metadata](https://github.com/openai/codex/issues/63133)
used in the content check. Recheck after review. An already open session
may still have an earlier configuration.

## Input language and model-facing language

All Assay-authored hook instructions, restored reminders and diagnostics are in
English, matching the skills. The hooks never match the user's wording to pick a
method, so a request in any language receives the same English context. Do not
localize hook output based on the input language or force user-facing replies
into English. The user's reply-language preference is unchanged.

Explicit selections accept forms such as `Use the skill code-change`,
`Apply the skills independent-audit and code-change` and inline-code native names
such as `assay:code-change`, `$code-change` or `/assay:code-change`. Unknown names
are not installed or guessed. These input aliases do not change canonical names.

## The skill check

Every `UserPromptSubmit` adds the same short **skill check**: the agent decides
from the task itself, not from the tools it has at the moment, which Assay skills
apply. When it starts applying a skill not yet in use in the conversation, or the
set changes, it opens that message with one short sentence in the user's
language that names each skill in backticks and says what it is for:

```text
Using `assay:code-change` and `assay:test-writing` to fix the parser and cover it.
```

It then loads each named skill it has not loaded yet before any other tool call.
A missing tool does not make a skill inapplicable: a skill that needs one is still
announced and loaded, and the agent says what is missing. If no skill applies
or the same set still fits, it skips the opening sentence. If it skips a skill
the task obviously calls for, it says why in a few
words, without backticks, so the gate below does not read that as an
announcement. The check lists every installed, enabled skill with a one-line cue
from `hooks/activation-rules.toml`. The model judges relevance from the task in
whatever language it is written; the hook reads nothing in the prompt to build
the check. In Claude Code, once the session has loaded skills, the check also
names them (`Already loaded in this session: code-change.`) from the gate's
records, so the agent can tell which skills are already in use.

Claude Code also delivers a background task's notification and a subagent's
hand-back as prompts. Such a prompt starts with `<task-notification>`, or carries
`<agent-message` and `[Subagent hand-back]` in its first 600 characters, and gets
one line instead of the list: if the report changes the task, decide again which
skills apply, from the last full check. In 30 live sessions four of five checks
went to these prompts, and in the largest none was followed by a skill load. A
message that another session or a running agent sends this one starts with
`Another Claude session sent a message` and a `<cross-session-message` or
`<agent-message` tag. It can carry a task, so its one line says to decide again
if it brings one, without repeating the list. A relayed prompt of either kind
leaves the owner's last suggestion in place for a restore after compaction.

The check exists because a skill's description is the only automatic route to it,
and that route is unreliable on its own. Claude Code drops the descriptions of the
least-used skills when its listing exceeds the
[character budget](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short),
and a model that sees a description can still decide to answer without the skill.
In a [published comparison](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals),
a hook that made the model evaluate each skill before acting activated skills far
more reliably than no hook or a plain reminder. That was one author's small,
English-only sample, so treat it as a reason to measure, not as a guarantee.

Earlier versions asked for a line such as `Assay: code-change` at the start of
every reply and again in the final reply, and `Assay: none` when nothing applied.
The line repeated on every turn, including turns that only answered a
subagent's notification. The sentence follows the format Codex uses for its own
skills and Anthropic's
[guidance for Claude](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5#user-facing-progress-updates):
say in one sentence what you are about to do before the first tool call.

The check costs about 2 KB of English text (roughly 500 tokens) on every
prompt, in Claude Code and Codex alike; in Claude Code the list of skills
already loaded adds up to 0.3 KB more. A test keeps it under 2,700 characters
with room for one more skill. It stays in the conversation until
compaction. It is not re-sent when a session resumes or compacts, so after a
compaction the current request's check may survive only in the summary.
In Codex the check adds that Codex's own skill instructions already ask for such
an announcement, so the agent makes one announcement with the exact
`assay:<name>` names rather than two.

After reading a skill, the main Codex agent can identify which procedure
applies. When it selects a new one, it names the procedure and the skill
once in an update it would already send. Use the section title for an inline
step. Lead with the action, or with the reason when explaining a decision.
In a longer update put the names on their own line. For example:

> I'll check whether requiring the product name hides studies of the same
> task on other systems. I'm using `search-and-coverage` from `assay:evidence-research`.

The same check can continue without another mention. Keep exact output
formats intact. This guidance adds no separate message or stop check.
Naming a procedure does not establish that it was read or applied.

A subagent's packet is not a user prompt, so subagents get a variant at their
start instead, see [subagents](#subagents). The agent leaves the sentence out
when a request fixes an exact output format. For scripted runs whose output must
stay clean, such as `claude -p` pipelines, turn the check off with
`disabled_rules: ["skill-check"]` (see below). The checks at a stop can still
continue such a run's turn, so its consumer reads every text of the turn, not
only the final `result`; see [the skill gate](#the-skill-gate-in-claude-code).

### The skill gate in Claude Code

Naming a skill is not loading it: in measured runs an agent sometimes named
`evidence-research` and went straight to the work. In Claude Code a `PreToolUse`
record notes each Assay skill the session loads, through the Skill tool or a read
of its `SKILL.md`. When the turn announces a skill this session has not loaded,
the `Stop` hook continues the turn once with feedback saying so. An announcement
is an `assay:<name>` in backticks on the first line of one of the turn's
messages, or the earlier format's leading `Assay:` line. The feedback asks for the
skill to be loaded and the work checked against it, and says that the answer
already given stands. Finding nothing to change is a normal result: a few words
saying the answer is unchanged close the turn, naming nothing read and claiming
nothing about the work, and nothing needs changing only to show an effect. Only
corrections that matter need more, without repeating the answer. A continued turn
still ends on text, so without that form the only thing left to write would be a
change. A subagent keeps a single line instead, since what it writes next may be
all its parent receives. The feedback is `additionalContext`, not a block, so
Claude Code shows it as hook feedback rather than a hook error and applies its
usual limit on stop-hook continuations. The gate stays silent while
`stop_hook_active` is set. It needs the plugin data directory, so it is inert
without hook state.

The feedback goes to the model, so all a person would otherwise see is the short
reply it leads to. Any check that continues a stop, this one and the
[source](#source-checks-in-claude-code), [branch](#branch-check-in-claude-code)
and [report](#report-check-in-claude-code) checks, therefore also returns
`systemMessage`, the hook field Claude Code shows to the person: one line such as
`Assay: skill gate sent Claude a note.` It says that a check fired, not what came
of it. A refused hand-back adds no such line: the subagent hands back again and no
short reply is left to explain.

A headless run, `claude -p` or the Agent SDK, has no person watching the turn: a
program reads its output. A continued stop adds another assistant text to the
turn, and the final `result` holds only the last one. In one of two `claude -p`
runs with Claude Code 2.1.328 on 25 November 2026, that last text was the few
words saying the answer was unchanged, and the answer itself, a file path the
prompt asked for, was only in the earlier text. A program that runs Claude Code
headless with Assay's hooks enabled therefore reads every assistant text of the
turn, from `--output-format stream-json --verbose` or the SDK's assistant
messages, not only the final `result`. The checks cannot ask for the whole
answer again in such a run alone, because the hook input does not say whether a
person is watching.

The announcement usually opens an earlier message of the turn than the final
reply, so the gate reads the tail of the session transcript, as the
[hooks reference](https://code.claude.com/docs/en/hooks) suggests for conditions
the hook input alone cannot settle. The same read finds loads its records miss.
A continued, resumed or forked session has a new session ID and empty records,
but its transcript carries the earlier loads. After a compaction only the skills
the compaction re-attached count, because older loads are no longer in the
context. A record's 24-hour lifetime restarts each time the gate uses it, so a
long session keeps its loads. The transcript is written asynchronously and may
not yet hold the turn's latest messages; the gate reads at most the last 16 MB,
skips the subagents' entries in the main transcript, and stores only skill names.
When the transcript cannot be read, the records alone decide, as before. A
subagent's hand-back or another session's message that arrives after the turn
ended opens a turn of its own, as a task notification does, so the reply to it is
not held to the previous turn's announcements; one that arrives while tools are
still running stays part of the turn.

The gate guarantees only that an announced skill gets loaded. It cannot tell
whether the agent chose the right skills; a turn without an announcement passes.
A line that only mentions a skill in backticks with the `assay:` prefix can
continue a turn once; the feedback lets the agent close that without a load. A
subagent's load does not count for the main session. Codex has no gate: its
skill loads are not visible reliably enough to act on. Turn the gate off with
`disabled_rules: ["skill-gate"]`; disabling the check also disables it.

### Subagents

A subagent starts without the main session's loaded skills and never receives
the per-request check. At `SubagentStart`, in Claude Code and Codex, the hook adds
a check for the subagent instead: the skills its packet names apply, it may add
others its work needs, it loads each before the work, through the skill tool or
by reading `<name>/SKILL.md` under the installed `skills` directory, which the
check names for profiles without the skill tool. It opens its first message with
the same one-sentence announcement and does not restate it in its report.
In Claude Code the gate above also runs at `SubagentStop`, on the subagent's own
transcript: a subagent that announced a skill it did not load continues once.
The same holds for the [source](#source-checks-in-claude-code),
[branch](#branch-check-in-claude-code) and [report](#report-check-in-claude-code)
checks.

A subagent that ends its turn while a background launch of its current packet
is still running is waiting, not answering, so none of these checks runs at that
stop. The task notification that resumes the subagent does not start a new turn,
so without this rule every wait was checked like a final answer, and the same
line was quoted again at each wait: three workers in one day got a note at every
wait for their own gate run.

- A launch is a call with `run_in_background`, or a command Claude Code moved to
  the background. The client reports a moved command as `Command was moved to the
  background (ID: …) after running for …` or `Command did not complete within its
  …s timeout and was moved to the background (ID: …)`, at the start of the result
  or after the output the command printed. A launch the client refused never ran.
- A launch ends with the task notification that names its task or its call, or
  with a `TaskStop` or `KillShell` call that names its task and was not refused.
- The current packet starts with the subagent's prompt, or with the latest message
  the coordinator sent it while it worked. A launch from an earlier packet that
  never reported does not keep later stops unchecked.

When the transcript cannot be read, an id in it is not a string, or the wait is on
something else, such as a Monitor, the stop counts as final and is checked. The
final stop and the hand-back hold below are checked as before. A false claim made
at a wait is held at the final stop.

A subagent that reports through `SubagentHandback` delivers the report when it
calls the tool, before it stops, so a continuation at the stop cannot change what
the parent received. The feedback rarely reaches such a subagent anyway: in one
owner's sessions from 17 to 29 October 2026, the subagent's transcript shows the
feedback added to its context after 21 of 148 stops that followed a hand-back,
and after all 53 stops that came before one, although Claude Code's
[hooks reference](https://code.claude.com/docs/en/hooks#subagentstop) says such
feedback keeps a subagent running. So the same checks run when the subagent
calls `SubagentHandback`, with its report as the final message. When one of them
has feedback, the hook refuses that first hand-back with the feedback as the
reason. The reason says the report has not reached the parent yet, that the
check's advice not to repeat the answer does not apply, and that the next
hand-back goes through. The next one does, whatever it contains: a subagent that
stops without handing back leaves its parent without the report, so a refusal
is never repeated. At most one refusal comes per subagent and request, kept as
one hashed key like the mid-turn note's. Without the plugin data directory,
where that key lives, no hand-back is refused. After a delivered hand-back the
stop checks stay silent; after a refused one they speak as before.

In live runs with Claude Code 2.1.304, a subagent refused once handed back again
in all five: three with a stand-in refusal and two with this hold. Where the
packet allowed it, the new report kept its text and added the missing lines;
where the packet fixed a one-line report, the subagent kept that line. A
subagent that stopped without handing back left its parent only a notice that
no report was delivered and that a `SendMessage` can ask for it.
`disabled_rules: ["handback-hold"]` turns off the refusal and leaves the stop
checks. Codex `SubagentStop` accepts no feedback context, so the Codex manifest
does not register it, and Codex has no hand-back hold: Codex subagents get the
check only, at `SubagentStart`.
`disabled_rules: ["skill-check"]` turns off the subagent check as well.

At the same start, in Claude Code and Codex, the hook states the report's form:
the subagent writes its report to the agent that launched it in English, even
when its other instructions name a reply language, and keeps the final message
within about 1,500 tokens, the budget
[route-subagents](../../skills/route-subagents/references/packet-contracts.md#returns)
asks a packet to state. It cuts restating the packet and narrating its steps and
keeps every finding, evidence pointer, check and unresolved issue. What it
delivers for people, such as files, messages, UI text, commits or translations,
keeps its readers' language, and a packet that names another language for the
report itself, another budget or an exact output format wins. A language the
packet names for a file, a comment or other output does not change the report's.
In one owner's sessions to 6 November 2026, with Russian set as the reply
language, 113 of 387 reports on English packets that named no language came back
in Russian, against 6 of 82 when the packet asked for English, and 14 of 591
packets stated the budget. The text adds about 0.85 KB to each subagent's start. `disabled_rules: ["report-form"]` turns it off
and keeps the skill check; `"skill-check"` keeps the report form.

In Claude Code the same start also says how to wait for a long run, in the
words of the
[route-subagents packet line](../../skills/route-subagents/references/claude-code-routing.md#waiting-inside-a-background-worker):
start the run in the background with its own deadline, wait for it in a
foreground loop of at most 170 seconds sent with the Bash tool's `timeout` set
to 200000, and after 30 minutes of waiting, or behind a machine-wide lock, end
the turn once and name the run's output file. A packet carries that line only
when its author expected a long wait, and a worker that meets one anyway ends
its turn on its run: each such stop wakes the agent that launched it, and a
pause past five minutes makes the worker's next request write its whole context
again. A packet that says how to wait wins. The norm was measured on Claude
Code's Bash tool only, so Codex gets no such line. The text adds about 0.4 KB to
each Claude Code subagent's start, waiting or not. `disabled_rules: ["wait-form"]` turns it off
and keeps the other two.

Phrase rules that matched English/Russian wording were retired: they missed
paraphrases and every other language and needed a rule per phrasing. Only an
explicit skill choice is still recognized deterministically. It adds a short
suggestion naming that skill in front of the check. Explanations, quoted commands
and negative requests do not count as a choice. The CommonMark parser excludes
blockquotes, fenced/indented code, lists and headings, and only the first request
paragraph can make a choice.

### Source checks in Claude Code

A `WebFetch` result is usually not the page. For most pages Claude Code hands the
page to a model with the fetch prompt and returns that model's answer, with short
paraphrased quotes, and a blocked or challenge page can come back as a summary of
the block. Some documentation sites, such as Claude Code's own, return the page's
text itself, whatever the prompt asks. In a measured
run an agent made seven such fetches of one study, got a challenge page, a 403 and
a 404, and answered from a news article and the abstract; with a shell download
of the same page it found the table the answer depended on.

After the first `WebFetch` result of a request, the `PostToolUse` hook adds a note
saying so; a result that is the page itself is the page's text and needs no
download. The hook does not tell the two apart, so the note leaves that judgement
to the agent. A conclusion that rests on the fetch summary is always stated as resting
on it. The page's text is downloaded with a shell command and read where the
conclusion depends on it only when that conclusion depends on exact wording, a
number, a table or code the summary may have distorted or dropped, or when the page
is long; a narrow fact the summary quotes from an authoritative page needs only the
label. The note names no download tool, since the hook cannot see which ones the
session has. How to save and read the download is in `evidence-research`'s
evidence and claims reference. The note appears once per
request and agent, keyed by the prompt ID Claude Code sends; without one, once per
agent. It needs the plugin data directory, where it keeps one hashed key per
request and agent. Claude Code's built-in `web-fetch` agent gets no note: its
`WebFetch` result is the page's text, and it has no shell to download one.

A long page is read only in part. Claude Code then ends the `WebFetch` result with a
line giving the page's length, the characters the answer covers and the offset to
read on from. Reading on gives one more answer per part, and agents that needed the
whole of a long documentation page downloaded it again by guesswork. When a result
ends with that line, the hook adds a note with the page's length and the part read,
and asks for one shell download of the whole text, searched as a file. It names the
address to try: the page's address without query or fragment, with `.md` appended,
which many documentation sites serve as the page's Markdown, or the address itself
when it already ends in `.md`. The hook cannot see whether that address exists, so
the note asks to check that the download is Markdown and not an HTML or error page.
The note appears once per request, agent and page, so reading on from an offset does
not repeat it, and it joins the note after a fetch when both apply. The hook
recognises the line by its wording, which Claude Code does not document; if the
wording changes, the note stops and nothing else does. The `web-fetch` agent gets no
such note either.

A `WebSearch` result lists what was found, not what was read, and Claude Code ends
it with a request to include those sources in the answer. After the first such
result of a request, the hook adds a second note: the request is met by the sources
the conclusion rests on, each labelled with how it was read; the other results take
at most one line with their count and kind, and an unopened result is named only if
it could change the conclusion, with why it stayed unopened and what that leaves
uncertain. The note appears on the same terms as the note after a fetch, under its
own key, so a request with both gets both. `evidence-research` states the same rule
for clients without this hook.

At `Stop` and `SubagentStop` the hook reads the same transcript tail as the skill
gate. When a line of the turn says a file or URL was read in full (`in full`,
`entire`, `end to end`, `целиком`, `полностью` and similar) and names a file
whose `Read` calls returned only part of it, or a URL opened only through
`WebFetch`, the turn continues once with feedback naming what was read. For a URL
the feedback says that the claim holds only if the site returned the page itself.
The answer
stands, and one line saying what was actually read is enough when nothing else
changes: unlike the gate's closing words, that line corrects a claim.

A claim is about the files its own clause names. A line splits into sentences at
`;`, `|` and a sentence end outside parentheses, and a sentence splits into clauses
at its commas. These forms tie a claim to the files around it:

- the files of its clause, and those of the clauses before it that also name files:
  `Read parser.py, reports.py and hooks.md in full`;
- the list items that follow it, which hold only file names and joining words such
  as `and`, `too` or `тоже`: `Read parser.py in full, reports.py too`;
- the list after a colon that follows the claim word: `Read in full: a.md, b.md`;
- when its clause names no file: a parenthesis there that holds only file names
  (`Read the parser in full (src/parser.py)`); the list item just before a clause
  the claim opens (`parser.py, read in full, sets the default`); in a table row,
  the first cell that names a file (`| parser.py | read in full |`).

In these lists and parentheses a name that looks like a file counts as a file name
even when the transcript has no `Read` of it: a path, a name with an extension such
as `notes.txt`, or an extensionless name in capitals such as `README`, or such as
`Makefile`. It ties nothing itself and does not end the list, so
`полностью прочитаны parser.py, notes.txt, reports.py` and
`Прочитал целиком parser.py, README и reports.py` hold both partly read files. Any
other word still ends a list: in `Read parser.py in full, notes.txt was skipped,
reports.py too` the claim is about `parser.py` alone.

A Markdown link's target counts as part of the text around it. A file named in any
other parenthesis belongs to that parenthesis, and a claim word inside quotation
marks is a quotation. A path, or its end from a directory on, names the read files
it ends. A bare file name names every read file with exactly that name, and the
claim holds when one of them was read in full. A line range counts only when it
follows the name with nothing but punctuation between them, as in
`parser.py:120-380`, `parser.py#L10-L20`, `parser.py lines 1–400` or
`parser.py (1–900)`; it is then compared with the reads of that range. A line
number elsewhere in the sentence is not a range: `Read parser.py in full and found
the bug at line 120` is held to the whole file.

Replayed over the holds in one owner's transcripts of the two weeks to 10 November
2026, 15 of 24 no longer fire, and each of those was false. About half of the 9 left
are true. The others use the claim word for something other than reading, such as
a test file run in full, or name the part read by a symbol instead of lines. The
cost is that a claim is no longer checked when the file it means is named outside
these forms:

- in another clause that is not a list item, as in "I opened `parser.py`, and read
  it in full" or "Read in full the parser, which lives in parser.py";
- in another sentence, as in "Opened `parser.py`. Read it in full.";
- in a parenthesis that also holds other words, as in "done in full (`tokenize` in
  `src/parser.py`)".

The check fires only on positive evidence. A file printed with a shell command leaves
no `Read` in the transcript, and a URL that a shell command also names counts as
downloaded, so neither triggers it. Reads before the latest compaction are not
counted. A subagent's transcript records no line counts, so there a ranged read
counts as reaching the end only when it returned fewer lines than its limit, and
a plain `Read` counts as complete. The skill gate's feedback takes priority at the
same stop.

`disabled_rules: ["fetch-note"]` turns off the note after a fetch,
`"truncation-note"` the note on a page read in part,
`"search-note"` the note after a search and `"read-claims"` the stop check.

### Question source check in Claude Code and Codex

A question to the owner is where an unchecked number does the most harm: the owner
decides on what the question states. Rewriting a question after the owner has read
it does not undo that, so the hook holds the question before it is asked. At
`PreToolUse` it refuses the first question of a request and agent with a note: each
number, count, status and claim about behaviour in the question, its options and
their costs included, rests on a command or read made for this question and names
the revision or date it ran on, or is marked as an assumption; a figure carried over
from a report, a summary, memory or an earlier message must be checked again or
marked as an assumption. For each option, identify the fact that could change
whether the option makes sense. If one or two source checks can settle it, make
them before asking and update every option that depends on the result. If the fact
remains unknown, state the condition under which the option makes sense.

The check needs a writable plugin data directory or a configured `state_dir`.
The retry passes, including after a correction. In Codex the next turn gets a
fresh check, keyed by `turn_id` and the session and agent identity. It handles
`request_user_input` and `request_user_input_async`.

Claude Code handles `AskUserQuestion` with the same key as the note after a fetch.
When the `midturn-critical-discussion` row
refuses the same `AskUserQuestion` call, the one refusal carries both notes,
skill note first, and the retry passes both.

Both clients handle planning MCP calls to `create_work_item_request` and
`apply_work_item_changes` with a `questions` entry for the owner. An explicit
`addressees` field targets agent sessions. A peer-only call leaves the check
available for the next owner question.

`disabled_rules: ["question-sources"]` turns off this check independently in
both clients.

### Browser review in Claude Code and Codex

The existing `PreToolUse` hook can point to the rendered UI while it is still
available. It looks for a page screenshot or accessibility snapshot in an
inline script in a shell call, in the Node REPL tool, or in a browser MCP
snapshot tool. The note suggests predicting the effect of competing actions
and comparing outcomes on return. It neither runs the script nor reads images
or the browser. It never refuses or rewrites a call.

The first recognizable capture or `await readSurface(...)` gets one note per
request and agent. With just the task and the whole screen, record the first
choice, visible cue, prediction and uncertainty. Say if you already knew the
outcome. Then open `view.review`. Seeing the proposed call cannot
prove that a measurement succeeded. A command that only names a test file
or a tool outside the client's hook coverage can leave no sign. Quoted code
in a script may look like an invocation. A higher-priority hook reply wins.

**Optional edit reminders.** To try them, set `"ui_edit_review": true` in
the [hook configuration](#optional-state-and-privacy). Omit the option or set
it to `false` to keep just the existing browser reminder. Both manifests
register the additional events, so the hook command can still run when
reminders are off. No project test or browser is started by the hook.

On `PostToolUse`, Assay can suggest a screen to check after a confirmed
Claude Code `Write` or `Edit` or a Codex `apply_patch`. This includes calls
inside code mode when the client delivers the nested tool event. Assay uses
the changed text and available context in that event. A new exit beside
another exit in a dialog, a changed label or a shared style can prompt a
review. The first note withholds the suspected problem. For shared styles
follow the project's dependencies to consuming screens, widening the check
to the affected family if the graph is incomplete. Shell commands alone,
dynamic composition and edits outside the delivered context can escape
detection. Run the project's screen checks before delivery even without a note.

After matching the expected build, scenario, state, data and mode in the
project test, the test can print one plain line on standard output, for example

```text
ASSAY_UI_REVIEW {"build":"b3","scenario":"card","state":"edit","data":"sample","mode":"phone-375","status":"checked"}
```

Use anonymous labels of 1–64 ASCII letters, digits or `._:-` and a status of
`checked`, `unresolved` or `defect`. The hook needs a completed shell result
with a separate numeric zero exit status. A string from Codex unified
execution cannot establish that status, even with a printed success header.
Claude Code results can also omit it. In either case, or for a background job
or malformed line, check the project report directly. A matching line indicates activity
only. Verify coverage and outcomes in the project report, including states a
different successful scenario could miss. A later UI edit needs fresh evidence.
At `Stop`, Assay can show a single warning for missing activity or a reported
problem without restarting the turn. A higher-priority reply takes precedence.

Edit tracking requires a state directory, session, working directory, turn
or prompt ID and a tool call ID. The store separates workers and keeps only
hashed identities, signal categories, status and notification bookkeeping
for up to a day. Disable all these UI notes with
`disabled_rules: ["ui-rendered-review"]`. Disabling `skill-check` or
`skill/ui-delivery` also turns them off.

### Branch check in Claude Code

A skill routes conditional depth into `references/`, and its `SKILL.md` names when
each reference applies. Loading the skill does not load those references. In two
weeks of observed sessions agents loaded a skill and skipped a reference whose
condition the turn plainly met in about two of three sampled turns. In one of them
an agent loaded `evidence-research`, skipped its `search-and-coverage` reference,
searched once with a candidate list fixed in advance and answered that none of the
existing skills did what the user wanted; the user then found several that did.

At `Stop` and `SubagentStop` the hook reads the same transcript tail and checks a
fixed table. Each row pairs a reference with a sign of its condition that the turn's
own actions or words show:

| Rule | Skill and reference | Sign in this turn |
| --- | --- | --- |
| `coverage-claims` | `evidence-research` → `search-and-coverage` | a line saying that no tool, skill, library or other solution exists, or that none of the candidates qualifies (`none of these skills`, `there is no maintained library`, `ни один из навыков`, `готового решения нет` and similar) |
| `branch-vue-structure` | `code-change` → `vue-structure` | an edited `.vue` file |
| `branch-quality-checks` | `code-change` → `effective-quality-checks` | an edited linter, formatter, type-checker, test-runner, hook or CI configuration file, a tool section written into `pyproject.toml` or `setup.cfg`, or `git mv` |
| `branch-bounded-review` | `independent-audit` → `bounded-review` | an agent launched as a reviewer or auditor, by its type or its description; a worker that fixes or implements findings does not count |
| `branch-implementation-units` | `implementation-planning` → `implementation-units` | a new plan file written with `Write`: one under a `plans` directory or named for a plan |
| `branch-ui-acceptance` | `ui-delivery` → `scenario-testing` and `visual-judgment` | an edited component, markup or style file other than a test |
| `branch-languages` | `technical-writing` → `languages` | a documentation file written with at least forty Cyrillic or Chinese characters, except agent memory notes |

A file written under a scratch directory (`tmp`, `temp`, `scratchpad`, `.private`) gives no sign from any row, as in the mid-turn note below; a task worktree under `tmp/worktrees/<name>` is a checkout, so its files do.

When a row's sign appears in this turn, the session or subagent loaded the skill
since the latest compaction, and the reference was not read in that span by `Read`
or a shell command naming it, the turn continues once. One note names every such
reference with the condition the skill states and the turn's own evidence, quoting
up to two lines or naming up to two files. A skill that compaction re-attached
counts as loaded, but a read before compaction does not count. A session or
subagent that has not loaded the skill is not held to its references, and a sign
from an earlier turn does not count. The note ends as the gate's feedback does.

A session's turn that a relayed message opened gets no note: a task notification,
a subagent's hand-back or a message from another session or agent, recognized by
the origin Claude Code records for the entry or by its opening text. Such a turn
mostly passes on a report, and a claim it restates is the report's. A turn stays
the owner's when the owner's prompt is among the messages that open it, or when a
notification arrives while the turn is still running. A subagent's final stop is
checked as before, since its notifications arrive inside its packet.

The signs are deliberately narrow and still approximate. A write made through a
shell command is not seen. The absence wording can match a documented fact about
the work; a claim already limited to what was examined needs no correction.
A condition the transcript cannot show, such as whether a comparison is
consequential, has no row. The skill gate's feedback and a contradicted full-read
claim take priority at the same stop, since a turn continues at most once. Each
rule ID in `disabled_rules` turns its row off; a disabled skill drops its rows too.

### Mid-turn skill note in Claude Code

The skill check arrives once per request, and some work shows its skill only
later: an agent downloaded documentation with `curl` without loading
`evidence-research`, and nothing in the request had named research. The announcement rule above is
a request to the agent; this note is a fact it can act on at the call itself.

At `PreToolUse`, when one tool call shows a sign from the table below and neither
the gate's records nor the transcript tail show that skill loaded by this agent,
the hook adds a note of about 300 characters. It names what the call does (a file
name, a host or the first question's header, never a path or a URL), the skill and
the decision that skill governs there, and says the session has not loaded it. An example, for an edit of
a test file: `Assay skill note: this call edits a test file (test_app.py). The
assay:test-writing skill governs what behavior the test pins and whether it fails
without the fix; this session has not loaded it. The skill check expects it
loaded (skill tool or its SKILL.md) and named in one short sentence.` It is
stated as fact and runs no model.

| Rule | Skill | Sign in one tool call |
| --- | --- | --- |
| `midturn-evidence-research` | `evidence-research` | `WebFetch`, `WebSearch`, an `Agent` (earlier `Task`) launch of Claude Code's built-in `web-fetch` agent, or a shell command whose `curl`, `wget`, `Invoke-WebRequest` or `Invoke-RestMethod` targets a non-local URL; a reachability probe (`-I`, output discarded), `gh api` and a local address do not count |
| `midturn-code-change` | `code-change` | an edit or write of a source file (Python, Go, JavaScript and TypeScript, C#, Java, shell and PowerShell scripts and similar) that is not a test, an interface file or generated output |
| `midturn-test-writing` | `test-writing` | an edit of a test file: under `test`, `tests`, `__tests__` or `spec`, named `test_*`, `*_test.*`, `*.test.*` or `*.spec.*`, or `conftest.py` |
| `midturn-ui-delivery` | `ui-delivery` | an edit of an interface file: `.vue`, `.svelte`, `.jsx`, `.tsx`, `.css`, `.scss`, `.sass`, `.less`, `.html` |
| `midturn-technical-writing` | `technical-writing` | an edit of a `README` or of a Markdown, MDX or reStructuredText file under `docs`, except `docs/plans` and `docs/research`; agent instructions, memory notes and change logs do not count |
| `midturn-skill-evaluation` | `skill-evaluation` | an edit of a `SKILL.md`, a skill's `references` or `evals` file, or `activation-rules.toml`, except one a product ships in its own repository |
| `midturn-critical-discussion` | `critical-discussion` | an `AskUserQuestion` call, the point where the owner chooses between options, unless every question can leave things as they are: a multi-select question, or an option labelled so, in English or Russian (`Keep`, `Later`, `Не менять`) |

A path under `node_modules`, `dist`, `build`, `vendor`, `.venv`, a minified, declaration
or generated file, and a scratch directory (`tmp`, `temp`, `scratchpad`, `.private`)
gives no sign. A task worktree under `tmp/worktrees/<name>` is a checkout, so its files do.
A skill file is a product's when the nearest directory above it, links resolved, that
holds `.claude-plugin/plugin.json` or `.git` (a directory, or a worktree's file) holds
`.git` and no such manifest: a repository that is not a plugin. So an edit of
`server/skill/<name>/SKILL.md` in a product's repository asks for nothing, and a product
kept inside a library's tree is still the product. A plugin manifest keeps the sign
whatever its `name`, as for another skill library or a renamed fork, and so does a file
with no `.git` above it up to the root, or a relative path. What this still misses is a
project-local skill in a repository that is not a plugin, such as a team's own skill
kept beside its code: it gets no note either. A file belongs to one row: a test file gives `test-writing` and not also `code-change`,
an interface file `ui-delivery` and not `code-change`.

The note appears at most once per skill, request and agent. The key is one hashed
entry kept like the fetch note's, from the prompt ID Claude Code sends and the
agent ID, and without a prompt ID it appears once per agent. A skill counts as
loaded when the gate's records show it, otherwise when the transcript tail does:
the Skill tool, a `Read` of its `SKILL.md`, or a skill that a compaction
re-attached. The loads found there are added to the records, so a resumed session
reads the transcript once. A subagent is judged by its own records and its own
transcript, the file under `<session>/subagents/`. A skill read with a shell command is not
seen as loaded, and neither is a write made with one. A routing guard's reply, a read-only profile's
refusal and the launch reminder on the same call take priority and the note is
not given. The note needs the plugin data directory and goes with the skill check:
`disabled_rules: ["skill-check"]` turns it off with the check, and a disabled skill
drops its row.

The option `skill_note_form` in the hook configuration chooses the form. `note`, the
default, gives the text as context beside the call. `deny` refuses the first
matching call with the same text as the reason and passes the repeated call, so
it costs one extra turn and shows the reason in Claude Code as a refusal. Both
forms keep the key, so a skill is named once either way. The `midturn-critical-discussion`
and `midturn-evidence-research` rows always take the `deny` form: a note reaches the model
on its next request, which for `AskUserQuestion` comes after the owner has answered and
for a fetch comes with the source already read, so only a refusal arrives while the
choice can still change. In live Claude sessions the research note was followed by a
load in 4 of 14 cases.

Claude Code's built-in `web-fetch` agent gets neither form. It has `WebFetch` alone,
so it can load no skill, and its prompt takes any refused fetch for a permanent
failure: in a session on 22 November 2026 it reported the refused page as unread,
and the page had to be read again in the main session. The refusal falls instead on
the `Agent` call that launches it, where the page is chosen: the first such launch
of a request without `evidence-research` loaded is refused, with the host of the
first URL in the prompt as its evidence, or `web-fetch` when the prompt has none. The routing
guard neither checks that launch nor adds a note to it, and it gets no launch
reminder, since the agent stands in for a tool; a routing guard's refusal, such as
the one for a launch from a subagent, still comes first.

Codex gets no note. A Codex agent reads a `SKILL.md` with a shell command such as
`Get-Content`, often inside a longer command or the code-mode `exec` wrapper, and the gate keeps no load
records for it. In a sample of Codex sessions from two weeks, 134 of 463 command items that name a
`SKILL.md` carried Codex's own `read` classification; the other 329 were compound
commands, searches and listings that name the file without loading it. Until the load can be
recognised from the hook input and survives a compaction, a note would either
sound every time or never, so no row is enabled there.

The signs are narrow and approximate. Over two weeks of one owner's sessions, a
sample of up to 20 notes per row had at least 80 % of its notes appropriate
(the skill really applied to what that call was doing). A row on a different
kind of work can behave differently; each rule ID turns its row off. For
`midturn-critical-discussion`, 185 of 223 owner questions from 5 to 19 October 2026
came with the skill not loaded, in 32 sessions. An agent that loads the skill after
the refusal is not refused again, so the refusal falls on the first question of a
session, and again after a compaction that did not keep the skill.

Questions that already offer to do nothing pass for this reason. Of the 10 refusals
from 2 to 5 November 2026, none changed what the owner chose, each cost about two more
requests, and 9 had such an option. Of the 21 refusals since 19 October, two corrected
the question, and neither had one. The match reads only the label, so it says nothing
about whether the option's basis is right, and a miss refuses as before.

### Rerun note in Claude Code

A run that fails on a different setup error each time looks like progress: the
results differ, and the exit code is often 0 because the verdict is only in the
output. A detector that waits for identical errors or a failed exit stays silent
there. In the observed loops `code-change` was loaded, but the reference that says
when repeated runs should give way to tracing the consumer's prerequisites,
`references/diagnostic-reproducer.md`, was never opened.

At `PreToolUse`, when a `Bash` or `PowerShell` call runs the same scenario for the
fifth time since the owner's last message and that reference was not read since
the latest compaction, the hook adds one note: `Assay rerun note: this call is run
5 of the same scenario (e2e/run.ps1) since the owner's last message. The
assay:code-change reference references/diagnostic-reproducer.md governs when
repeated runs should give way to tracing the consumer's prerequisites; it has not
been read in this context.` The rule is `rerun-diagnostic-reproducer`.

A scenario is the first run a command line names: a script, by its last two path
parts and its arguments, whether an interpreter starts it or it is called directly,
or a test command with its filter (`python -m pytest tests/test_app.py -k parse`, `dotnet test …
--filter X`, `npm run test:unit`, `go test ./...`). Redirections, pipes and later
commands are ignored, so a new log name does not make a new scenario. Inline code
(`python -c`, `python -`, a heredoc) is not a run. Results and exit codes are not read.

Only a message from the owner starts the count again. A task notification that
starts a turn after a background run does not, and neither does a compaction: the
runs it summarized still happened. A `Read` of the reference, or a shell command
naming `code-change` and `diagnostic-reproducer.md`, keeps the note away until the
next compaction. The note comes at most once per scenario, owner message and agent,
kept as one hashed key in the plugin data directory, and a subagent is judged by its
own transcript. It does not depend on the skill check; a disabled `code-change`
skill or the rule ID turns it off. A skill note on the same call takes priority.

The threshold is five because fixing and rechecking a gate three or four times is often
ordinary work. Replayed over two weeks of one owner's Claude sessions, the note came
106 times in 32 sessions at three runs, 45 times in 20 sessions at four and 15 times
in 11 sessions at five; the loop that prompted the rule was caught at every threshold
before the owner intervened.

### Test note in Claude Code

`code-change` asks a report whose work modified or removed existing tests to name
them under its checks table: `Tests changed: <tests> — <why>`. The skill says so
when it loads, the report is written much later, and reports, most often those of
subagents, left the line out.

Claude Code gets the `test-change-note` reminder with the first successful
edit that changes an existing test file. Name the affected tests and explain
why you changed or removed them. Assay never reads the reply to check this
line. A skill note or refusal can still appear before the edit.

At `PreToolUse`, the hook predicts the result of `Edit` or `Write`. It checks
whether the old nonblank lines still occur in order, including repeated lines.
Trailing whitespace does not count. Moving or removing a line can trigger
the note. An insertion alone stays silent, even when adding a `return` changes
what a test does. For `NotebookEdit`, replacing or deleting a cell in a changed
notebook counts. Inserting a cell stays silent.

At `PostToolUse`, the hook checks the call ID, input and successful result
against the file on disk. A failure, denial, missing result or mismatch leaves
the reminder available. The comparison needs readable UTF-8 files up to 4 MiB
and matching events. Concurrent edits or formatting can prevent a match.
A confirmed `Write` to a new path exempts it for all agents in the session.
Shell edits and creations are invisible to this check.

The hook uses the test names in the `midturn-test-writing` row, plus classes
such as `ParserTests.cs` and `ParserTest.java` (also Kotlin and Swift). It counts
fixtures under `tests` and interface tests such as `Panel.test.tsx`. It ignores
Markdown, reStructuredText, README files, scratch paths and generated output.

The session record holds hashes for the main agent, each reminded subagent
and newly created paths, up to 6,000 entries in total. Each agent gets at most
one note while that record lasts. Each new entry renews the record for 24 hours.
At capacity the hook skips new entries instead of evicting earlier ones.
Pending calls have a separate limit of 128, with the oldest dropped first.
Disabling `code-change` or `test-change-note` turns off this check.

### Report check in Claude Code

A hook cannot judge whether a check was the right one or whether a ready-made
solution existed, but it can see that the line stating it is missing. `code-change`
asks for a table `Status | Check | Result` after editing code, with a `Verified` row
per material check and a `Not verified` row for a check that was tried and failed or
cannot be known yet; `ui-delivery` refers to it, and `implementation-planning` asks
a plan file for a `What already exists` section. Each skill names its labels in
Russian and Chinese too and keeps the English ones in any other language.

At `Stop` and `SubagentStop`, the hook reads the turn back to its start and stops
at a compaction. The turn continues once with one note listing each missing line:

| Rule | Skill | Sign in the turn | Missing |
| --- | --- | --- | --- |
| `report-verification` | `code-change` | an edit or write of a source, test or interface file, or a `git add` of one | a table row or a line labelled `Verified` or `Not verified` in the final message |
| `plan-existing` | `implementation-planning` | a `Write` of a plan file, as the branch check recognises one, by an agent that has loaded `implementation-planning` | a `What already exists` heading in that plan, written then or by a later edit |

A plan file is known by its name, so the skill decides what it is: the session or
subagent has loaded `implementation-planning` since the latest compaction, counted as
the skill gate counts loads (the Skill tool, a `Read` of its `SKILL.md`, a skill the
compaction re-attached). A table of review verdicts written to `plans.md` by an agent
with only `independent-audit` loaded is not asked for the section. The cost is that a
plan written without the skill is not asked for it either; the skill check is what
asks for the skill.

The check has no row for the reuse line. Whether a reuse decision was taken is not
visible in the tool calls, and a `Reuse: not applicable` line written to satisfy a
check reports no decision; `report-reuse`, the ID of the removed row, is still
accepted in `disabled_rules` and does nothing.

A verification row needs a status followed by a nonempty check and result.
The outer pipes are optional, so `Verified | unit suite | passed` counts.
A labelled line such as `- **Verified:** unit suite passed` also counts. The
value must follow the colon on the same line. A full-width colon `：` works too.
The check looks for these forms and the plan heading outside backtick and
tilde fences. It skips lines indented by four or more spaces or a tab, so
keep the report at the top level. It cannot tell whether a check ran or
whether its result supports the claim.

The Russian labels `Проверено`, `Не проверено` and `Что уже есть` and the Chinese
labels `已验证`, `未验证` and `已有什么` count too. The hook reads them from the
same table the skills are checked against. Use the English labels for other
languages. Files are named
by their last path part, and the classes of files are the mid-turn note's. A shell
edit is seen only through the files the turn stages with `git add`. A subagent's
report and a queued task notification do not start a turn, so an edit that an earlier
message of the turn already reported with its line is not named again: in
one live session the same three files were asked for after each of four relayed
messages. An edit after that message is.

In the main session the verification line is not asked for while a background
command or agent launched in this turn still runs: in one owner's sessions from 18
October to 1 November 2026, 44 of 53 such notes came at a stop made to wait for one,
and the agent wrote its report twice. A notification delivered as a prompt starts a
turn, unless a background launch of this turn comes before it, so the edits made
before the wait are still asked for at the stop after it. A subagent's wait gets no
check at all, as [described above](#subagents), and its final stop is asked as
before. The cost is that an agent that finishes without
waiting for its background task gets no request for the line. A task is known by the
client's words for a background launch; if those words change, the note simply comes
at the earlier stop again.

When the branch
check also has a note for the same stop, both go out in one continuation, since a
turn continues once. A disabled skill or the rule ID turns a row off; the check does
not depend on the skill check. Codex gets no report check.

Replayed over two weeks of one owner's Claude sessions, before the skills asked for
these lines, 203 of 1,199 turns edited code and 197 of them ended without a
verification line; 14 turns created a source file without a reuse line and 13 wrote
a plan without the section. The note is the cost of that gap until the lines become
routine. The reuse row counted in that replay has since been removed, as described
above.

## Hints do not grant authority

Neither the check nor an explicit-choice suggestion authorizes edits, delegation,
installation or tool use beyond the request; both say so. A suggestion asks to
reuse sufficient existing research/plans and preserve the user's scope. It does
not claim to load a skill or assume that a particular MCP tool exists. Even an
observed Skill load or an announcement would not prove compliance with a method.

The session reminder is three sentences: use matching installed skills; when the
user authorizes subagents, by a request or a standing authorization in their own
instructions, use `route-subagents` before substantial solo work; no delegation
is authorized by it. The rest of the routing checklist is added at
session start whenever the hook resolves a routing configuration the way the
launch check does, through `ASSAY_ROUTING_CONFIG` or the plugin data directory's
`routing.json` binding, and that configuration has a route table for the hook's
client; otherwise it arrives in the reminder before each launch. A configuration
without a table, or written for the other client, gets no checklist.
The checklist says to apply `route-subagents` before every launch, to start the
launch's description with a task class from the route table and the child's next
name, to pass exactly that class's model and effort, and where a refusal's remedy
is. A configuration that is retired or cannot be validated keeps the checklist and adds one sentence with
the reason, because it refuses every launch; session start itself never fails.
A routing guard reply takes precedence over a suggestion. The runtime never
adds `allow` to advance a workflow and never exempts a launch after repeated
failures. Assay returns no blocking Stop decision; the Claude skill gate above
continues a turn at most once, through feedback. Assay does not ship a hook
that guards project paths; to require approval for edits to tests or check
configuration, see [project guards](project-guards.md).

## Optional state and privacy

Without a data directory, suggestions are stateless. The runtime uses the client's
`PLUGIN_DATA` / `CLAUDE_PLUGIN_DATA` when present. Alternatively set
`ASSAY_HOOK_CONFIG` to an absolute path of an owner-controlled JSON file:

```json
{
  "disabled_rules": [],
  "disabled_skills": ["skill/ui-delivery"],
  "skill_note_form": "note"
}
```

An optional `state_dir` must be absolute. Skill IDs use the catalogue's
`skill/<name>` form; a disabled skill leaves the check and cannot be chosen
explicitly, which does not prevent the user or model from using it directly.
`disabled_rules: ["skill-check"]` turns the per-request check and the gate off
and keeps explicit choices; `"skill-gate"` turns off only the Claude gate, and
`"fetch-note"`, `"truncation-note"`, `"search-note"` and `"read-claims"` the Claude
source checks, `"test-change-note"` the note on an edit that changes an existing
test, `"question-sources"` the question check in both clients,
`"ui-rendered-review"` the UI notes, `"handback-hold"`
the refusal of a subagent's first hand-back, `"report-form"` the report language and
budget a subagent is told at its start, `"wait-form"` how a Claude Code subagent is
told to wait for a long run, and each
rule ID of the branch check table or of the mid-turn note table one of its rows.
`skill_note_form` is `"note"` (the default) or `"deny"`, see the mid-turn note above. The
IDs of the retired phrase rules (`research`, `delegation`, `planning` and the
rest) and of the removed `report-reuse` row are still accepted and do nothing, so an
existing configuration keeps working; any other unknown ID is an error.

Small namespaced technical reminder records reuse the existing `PipelineStore`
SQLite transactions, path checks and expiry, not a new storage engine. Each such
hook namespace is capped at 128 records with a 24-hour lifetime. These records
contain hashes, rule IDs, event names and decision classes, never prompts, paths,
arguments or transcript text. The hooks keep no event log and no feedback
records. The options `record_events`, `feedback_capture` and `feedback_trigger`
were removed with them; a configuration that still names one is refused with a
message listing the removed names, so delete them from the file.

Scope includes client, session, working directory and agent identity. Codex also
uses transcript *identity* without opening that file; absent both agent and
transcript identity, it abstains from stateful behavior rather than merging all
workers under their parent's session. Codex turn/tool IDs deduplicate replayed
delivery. Delivery is checked transactionally **before** changing active context,
including prompts without a suggestion. An old duplicate cannot overwrite a newer task or
cancel pending restoration; changing rule versions does not create a new native
delivery. This protection lasts only while its bounded record remains retained,
not forever and not across unidentified deliveries. Claude prompt text is never hashed to invent a turn ID: identical words
can be a legitimate new task. Consequently duplicate Claude prompt deliveries
without IDs cannot be reliably suppressed.

A new request replaces the active suggestion, even when it names no skill. A
whole plain continuation such as `continue`, `resume` or `продолжай` can instead
retain an unexpired suggestion for the same identity and fingerprint; the check
is added again either way. Quoted/code/list examples, extra paragraphs and scope
modifiers are not this continuation form. `continue, but only prepare a plan` is
a new request; it clears rather than inherits.
The hook stores only a suggestion, not the task, permission or a `skills_used`
claim. The agent still reconciles the actual work and current authority through
[continuation](../../skills/implementation-planning/references/continuation.md).

Changed rules/skill entrypoint bytes invalidate restoration. Clear/end/expiry
retire context. Claude can restore on supported session resume/compact events.
Codex PostCompact accepts no additionalContext: it only marks restoration pending;
the next supported pre-tool event can include a brief reminder. If a routing
reply owns that event, the undelivered reminder remains pending, whether the
routing reply denies or rewrites the operation. A genuinely new prompt cancels
stale restoration. Without usable identity/data storage, no restoration is claimed.
Cross-plugin content duplication cannot be deduplicated by this runtime.

## Client contracts and model settings

Optional `pipeline.host` in the existing routing config records declared facts:

```json
{
  "surface": "cli",
  "version": "2.1.292",
  "provider": "anthropic",
  "agent_scope": "user"
}
```

These are examples, not discovered local settings. Unknown is the default. Doctor
separates declared host, documented mechanism, configured files and observations.
A manually supplied version is not an independently verified installed version,
and no check decides anything from it. Whether a launch can carry an effort shows
in the active tool schema, so Doctor and `routing_status` report `per_call_effort`
as `null` with `effort_transport: inspect_exposed_tool_schema`.

### Routing configuration and binding

The route-table check and the host observations read the routing configuration,
which the hooks find through `ASSAY_ROUTING_CONFIG` or the plugin data
directory's `routing.json` binding; see
[bind the configuration](../../skills/route-subagents/references/route-table.md#bind-the-configuration-to-the-hooks).
Doctor reports `routing_binding_found` and `routing_config_found`. It exits 2 with
a message that names the rename when the data directory still holds only the old
`routing-telemetry.json`, or when `ASSAY_ROUTING_TELEMETRY_CONFIG` is set, and
with a message that lists the keys to remove when the configuration is written for
an older schema or an object-form `pipeline.unrouted_agents`, which is now a list
of agent types only. An invalid `pipeline` value, such as `explicit_routes: "sometimes"`, an
`inventory_ttl_hours` out of range, a malformed `unrouted_agents` list, a `host` field
outside its contract or a misspelt key, gets a message naming the key and what it
accepts, never the value. The same configuration refuses recognized launches at run
time with the same message, and session start adds it to the routing checklist.
[Upgrade from 0.28](../../skills/route-subagents/references/route-table.md#upgrade-from-028)
lists the steps, including the removed hook options, and
[Upgrade from 0.29](../../skills/route-subagents/references/route-table.md#upgrade-from-029)
the `unrouted_agents` change.

### Claude

The Agent call carries both the model and the effort (Claude Code 2.1.292 and
later). Without a route table the hook refuses a launch that does not name both;
with one it checks the pair against the declared class, see
[route-table launches](../../skills/route-subagents/references/claude-code-routing.md#route-table-launches).
An older client has no effort field, so these checks pass only a fork, a `resume`,
the built-in `web-fetch` agent, an exempt type and, without a route table, a definition pinning both. For any
other launch, update it or set `pipeline.explicit_routes` to `off`.
Before either check it refuses an Agent call made inside a subagent, because only
the primary routes; see
[launches from a subagent](../../skills/route-subagents/references/claude-code-routing.md#launches-from-a-subagent).

The call and a definition outrank an unforced `CLAUDE_CODE_SUBAGENT_MODEL`; a
forced one naming another model is a conflict, and the literal `inherit` counts
as unset. An unresolved `auto` effort cannot prove the selected effort. No global setting
is changed. Model/provider/organization caps still require runtime evidence.

With the plugin's routing binding, hook event processing also records which
model an Agent launch's alias resolved to and which effort ran, in the binding's
cache directory; `routing_status` returns them as `host_observations`. Hooks are
workflow checks, not isolation against a hostile client or process. PostToolUse
cannot undo work already performed.

### Codex

Hints, read-only preflight and, with a route table, a
`spawn_agent` check are supported: the hook refuses a spawn that does not follow
its declared class or would inherit the parent's settings, see
[route-table launches](../../skills/route-subagents/references/codex-routing.md#route-table-launches).
Codex hook input does not name the calling agent, so the hook cannot refuse a
child's own spawn. `agents.max_depth = 1` did not stop one on codex-cli 0.171.0
(observed 2026-11-25), so that ban rests on the instructions alone; see
[launches from a subagent](../../skills/route-subagents/references/codex-routing.md#launches-from-a-subagent).

Use the exposed tool schema, not an API's fields or Claude effort aliases. For a
read-only check of *supplied effective inputs*:

```text
python -I -B hooks/runtime/cli.py route-preflight --client codex --input route-inputs.json
```

The JSON object contains `expected: {model, effort}`, `supplied` native arguments,
and optionally `definition`, `defaults`, `parent`, `tool_schema`, `spawn_fields`. These
must come from the actual effective custom-agent/configuration/tool surface.
`spawn_fields` explicitly binds `model` and `effort` to argument names in that
reviewed native schema; null marks an unexposed field. Without a binding, the
preflight reports uncertainty instead of assuming that config keys are tool keys.
This command neither discovers hidden config nor grants a dispatch permit. It
checks selected routing fields and exposed enums, not a full JSON Schema validator.
Custom-agent values take precedence; selecting a model without a supplied/default
effort leaves that model's default unresolved, not inherited by assumption. A
custom definition setting only model preserves the previously resolved effort.

`route-preflight` exits 0 only when the supplied routing fields match without
unresolved evidence, 1 for a demonstrated configuration conflict, and 2 for
missing or invalid evidence. A conflict dominates concurrent uncertainty. Even
exit 0 does not verify a native launch; `launch_verified` remains false.

Hosted WebSearch, write_stdin continuation and documented specialized opt-outs
are not covered by these pre-tool hooks. Matcher aliases do not rename native
payloads: `spawn_agent` remains `spawn_agent`, not Claude's `Agent` envelope.

## Offline checks and evidence levels

```text
python -B -m unittest tools.test_hook_contracts tools.test_hook_regressions tools.test_skill_reminder
python -B tools/check.py --all
python -I -B hooks/runtime/cli.py replay --client codex --input sanitized-events.jsonl
```

Replay processes up to 1,000 bounded JSONL events with no installed configuration,
receipts or state. It cannot spend quota or replay a launch. Its result is labelled
`synthetic_replay`; a saved real event is still only a replay of input, not a fresh
client run. The prompt fixtures and expected results are independently authored.
Replay exits 0 only after processing at least one supported event without a
processing error. A valid event with no applicable hint is a successful check;
an empty input, unsupported event, invalid JSON or failed processing exits 2.
JSON inputs reuse the routing decoder, rejecting duplicate keys and non-finite
numbers rather than silently choosing a conflicting option. Live hook input
errors still exit 1 (non-blocking), not the diagnostic command's exit 2.

Fixtures test routing decisions, state transitions and generated shell commands.
They do not measure skill usefulness, actual client load, sandbox effectiveness,
model adherence or quota savings. No model benchmark/eval is required by this change.
Use ordinary work incidents to add sanitized regressions, and keep native observation
and human assessment separate from a green unit suite.

Replay shows only what the hook emits; the skill check is the same for every
prompt, so it cannot show which skills an agent then chooses. To measure that,
run real requests through the client, for example with a
[`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) suite whose
cases grade `tool_used: Skill`, in the languages you actually use and with nearby
cases where no skill should load. Such a suite loads only this plugin, so it
measures the check and the descriptions, not competition for the listing budget
in your full installation; check that with `/context` and the listing itself.

## Sources and adopted mechanisms

Contracts were checked against primary documentation on 2026-09-29. A new client
release must requalify affected claims rather than silently inheriting this date.

- [Claude subagents](https://code.claude.com/docs/en/sub-agents): model precedence,
  scope restrictions, discovery, frontmatter effort and event attribution.
- [Claude model configuration](https://code.claude.com/docs/en/model-config) and
  [hooks](https://code.claude.com/docs/en/hooks): environment/cap limits, one writer
  per event, permission-neutral rewrites and post-action observation limits.
- [Codex hooks](https://developers.openai.com/codex/hooks) and
  [subagents](https://developers.openai.com/codex/subagents): trust, aliases,
  PostCompact output, rewrite permissions, coverage and custom config precedence.
- [Claude skills](https://code.claude.com/docs/en/skills): description-based
  invocation and the listing budget that drops descriptions of rarely used skills.
- [Skill activation comparison](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals)
  (blog, 2026-02): a hook that makes the model evaluate each skill before acting,
  measured against no hook and a plain reminder. Its keyword-free design replaced
  the earlier declarative phrase suggestions modelled on the
  [diet103 hook README](https://github.com/diet103/claude-code-infrastructure-showcase/blob/main/.claude/hooks/README.md).
- [Superpowers session hook](https://github.com/obra/superpowers/blob/main/hooks/session-start):
  client-specific output and avoiding double injection; not a full-skill dump.

The implementation reuses CommonMark, TOML, SQLite and existing routing ownership.
It adds no model router, general policy engine, custom markdown parser or installer.
