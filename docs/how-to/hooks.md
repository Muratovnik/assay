# Configure and diagnose command hooks

Assay's plugin hooks are local commands, not prompt/agent hooks. They do not call
models, install dependencies or modify client settings. In Claude
Code the skill gate and the source check read the tail of the session transcript
at `Stop` and `SubagentStop`, and the [mid-turn skill note](#mid-turn-skill-note-in-claude-code)
reads it at `PreToolUse` for a matching tool call. Their text and any
subsequent agent work still consume context/quota.
Skills-only installations do not install hooks.

## Install, enable and verify separately

The generated Claude manifest is `hooks/hooks.json`. Codex explicitly selects
`hooks/codex.json` through its plugin manifest. Both invoke one runtime command
per matching event. `PreToolUse` matches every tool, because the reading-role
boundary and the spawn checks need to see each call. Both clients register
tool results and `Stop` for [UI review](#browser-review-in-claude-code-and-codex).
For [Codex turn notes](#codex-turn-notes) the hook uses the events a client
actually sends. It never opens a Codex conversation file. Both manifests also
register `SubagentStop`. The two clients support different forms of feedback.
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
python -B tools/check_codex_hooks.py --cwd <project> --revision <installed tag or commit>
```

By default this uses `codex` on PATH and the current directory. Supply
`--codex <executable>` to check a different binary, such as the one bundled
with a desktop client. On Windows choose the executable itself. Repeat for
clients or projects with different installations or settings.

The check starts a temporary [app server](https://developers.openai.com/codex/app-server/)
and asks for `hooks/list`. It does not start a conversation, invoke handlers
or change approvals. It checks the bundled command definitions against the
checkout. With `--revision` it also compares the installed files with that tag
or commit and lists each changed, missing or extra path. Git runs only in the
checkout, never in the plugin cache. The comparison leaves out the cache's own
Git metadata.

With `--revision` the check also reports each optional profile under
`$CODEX_HOME/agents` (by default `~/.codex/agents`). A plugin update can
leave these separate files behind. A historical copy matches an earlier
version of that path in local Git history. Follow the
[linked upgrade procedure](upgrade-linked-install.md) for that profile.
Keep an unknown copy for comparison, especially with a shallow checkout.
The check never replaces a file or confirms which profile a running session loaded.

Profile differences are warnings by default. Add `--strict-profiles` with
`--revision` to return 1 for a mismatch or 2 if the check cannot inspect
the profiles. An absent optional profile is fine in either mode.

| Exit | What the client reported | Next step |
|---|---|---|
| 0 | All expected hooks match, are enabled and have status `trusted`. | Use a real occurrence of the relevant event to verify execution. |
| 1 | The inventory or an installed file differs, or a handler is disabled or lacks approval. | Inspect the listed events, package and [hook settings](https://developers.openai.com/codex/hooks/). |
| 2 | The inventory or the installed files could not be verified. | Follow the message: no answer in time, a failed exit after the answer, or an unusable answer. For the last one check the binary, working directory and protocol support. |

The answer usually arrives within a second or two. The app server can then
take several more seconds to exit while it refreshes plugin marketplaces. The
check allows 15 seconds for each. If the exit fails, it stops the process, prints
what the answer showed and returns 2. Run it again.

With `modified`, review the installed package before deciding whether to
trust it in `/hooks`. Even when the commands match, an update can change
the content they run. Reinstalling the same revision can also change the
[cached Git metadata](https://github.com/openai/codex/issues/63133)
used in the content check. Compare the files with `--revision`, not with Git
in the cache: `git status` and `git diff` there can refresh `.git/index`, and a
new tag or other ref also changes the fingerprint. If you need the Git state itself,
[`git --no-optional-locks status`](https://git-scm.com/docs/git-status#_background_refresh)
avoids that write. A metadata change alone cannot rule out other changes.
Recheck after review. An already open session may still have an earlier
configuration.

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
the check. In Claude Code the check can also name skills whose text the last
stop confirmed (`Already loaded in this session: code-change.`). When a
separate list would cost more space, the check marks each loaded skill
with a leading `+` in the catalog instead. Both forms require an unchanged
transcript snapshot and matching skill bodies.

An explicit selection can also bring a short reminder before a decision.
For example, `Use test-writing` points to the boundary choices for UI tests.
Other reminders cover Vue ownership, checks, the selection of evaluation
examples and the scope and evidence needed for a conclusion without file
edits. The hook cannot infer the same choice from every ordinary request.

Claude Code also delivers a background task's notification and a subagent's
hand-back as prompts. Such a prompt starts with `<task-notification>`, or carries
`<agent-message` and `[Subagent hand-back]` in its first 600 characters, and gets
one line instead of the list: if the report changes the task, decide again which
skills apply, from the last full check. In 30 live sessions four of five checks
went to these prompts, and in the largest none was followed by a skill load. A
message that another session or a running agent sends this one starts with a
`<cross-session-message` or `<agent-message` tag; a transcript puts the line
`Another Claude session sent a message` before it. It can carry a task, so its
one line says to decide again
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

The check sends about 2.5 KB of English text on each prompt in Claude Code
and Codex. The budget includes the loaded-skill hint when present.
Tests keep the catalog-controlled text under 2,700 characters with room
for one more skill. It stays in the conversation until
compaction. It is not re-sent when a session resumes or compacts, so after a
compaction the current request's check may survive only in the summary.
Codex clients can differ in which descriptions they show and whether they
allow naming an implicit selection. The short cues work with a names-only
list. On each new request reconsider the task and explicit choices, even
in an existing conversation. Communication rules of the user and client
apply to the main conversation and to subagents. Where selection is private,
describe only the work. Leave exact output formats intact.

After reading a skill, the main Codex agent can identify which procedure
applies. Where disclosure is allowed, it names a new procedure and its skill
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

When a turn announces a skill and delivery of its current text is unconfirmed,
the `Stop` hook continues the turn once with a reminder. An announcement
is an `assay:<name>` in backticks on the first line of one of the turn's
messages, or the earlier format's leading `Assay:` line. The feedback asks the
agent to use available guidance, open only missing material and check the work
against the applicable procedure. The answer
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
the hook input alone cannot settle. It examines up to the last 16 MB for this
recipient since the latest compaction. A matching `Skill`, `Read`, `Bash` or
`PowerShell` call needs a successful `tool_result` with the same ID and the
current skill body in its visible output. Competing calls or conflicting
results with the same ID cannot establish either success or failure. A later
completed retry can supply fresh evidence. A command may return several files.
Printing a path, starting a background job or retaining the text only in an
internal result leaves delivery unconfirmed. A packet, slash command expansion
or [reattachment after compaction](https://code.claude.com/docs/en/skills)
can supply the same material without proving that the agent reopened the original.

A partial copy, an older version, an unreadable transcript or a delayed result
can all leave delivery uncertain. Use any section already available. The gate
cannot establish understanding, correct use or when a particular decision was
made. Its optional prompt hint stores skill names and hashes for up to 24 hours.
To reuse the hint, the role, transcript evidence and matched revision must
still agree. A session start clears the hint. A delayed result from before
the reset cannot restore it while the reset record is retained.

On compaction the hook keeps a position and a fingerprint of the transcript
tail in the same bounded record. This separates old material from new even
when the transcript marker arrives late. If the position is unavailable or
the transcript has been replaced, an older marker cannot date the reset.
The next prompt with a usable transcript establishes a new starting point.
Earlier commands can still count toward a repeated run. Their output cannot
supply a missing reference to the new context. With no record, the check
relies on the transcript's own compaction marker.

A subagent's hand-back or another session's message that arrives after the turn
ended opens a turn of its own, as a task notification does, so the reply to it is
not held to the previous turn's announcements; one that arrives while tools are
still running stays part of the turn.

The gate covers announced skills only. A turn without an announcement passes.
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
check names for profiles without the skill tool. That directory holds Assay
skills only, so for any other skill the check points at the path in the packet
or the worker's own skill list. It opens its first message with
the same one-sentence announcement and does not restate it in its report.
In Claude Code the gate above also runs at `SubagentStop`, on the subagent's own
transcript. Unconfirmed delivery of an announced skill prompts one reminder.
The same holds for the [source](#source-checks-in-claude-code),
[branch](#branch-check-in-claude-code) and [report](#report-check-in-claude-code)
checks.

A subagent that ends its turn while a background launch of its current packet
is still running is waiting, not answering, so none of these checks runs at that
stop. The task notification that resumes the subagent does not start a new turn,
so without this rule every wait was checked like a final answer, and the same
line was quoted again at each wait: three workers in one day got a note at every
wait for their own gate run.

- A launch is a shell, `Agent` or `Task` call with `run_in_background`, or a command Claude Code moved to
  the background. The client reports a moved command as `Command was moved to the
  background (ID: …) after running for …` or `Command did not complete within its
  …s timeout and was moved to the background (ID: …)`, at the start of the result
  or after the output the command printed. A launch the client refused never ran.
- A launch ends with the task notification that names its task or its call, or
  with a `TaskStop` or `KillShell` call that names its task and has a matching
  successful result. A stop request alone leaves the task outstanding.
- The current packet starts with the subagent's prompt, or with the latest message
  the coordinator sent it while it worked. A launch from an earlier packet that
  never reported does not keep later stops unchecked.

When the transcript cannot be read, an id in it is not a string, or the wait is on
something else, such as a Monitor, the stop counts as final and is checked. The
final stop and the hand-back hold below are checked as before. A false claim made
at a wait is held at the final stop.

Assay checks a `SubagentHandback` report before the tool runs. The
[hooks reference](https://code.claude.com/docs/en/hooks#subagentstop)
describes delivery before `SubagentStop`, with only closing remarks available
at the stop. The [2.1.353 release notes](https://github.com/anthropics/claude-code/blob/v2.1.353/CHANGELOG.md#L37)
describe a stop that can block and receives the report. Check the actual
client version and what the parent received before relying on a correction.
Assay uses the report in the tool call as the final message for the checks
and skips a second check at the stop after a successful hand-back in the
same assignment. Uncertain delivery
of a skill or reference alone leaves the hand-back free to proceed. A source
or report issue can still hold the first hand-back with the feedback as the
reason. The reason says the report has not reached the parent yet, that the
check's advice not to repeat the answer does not apply, and that the next
hand-back can proceed. Assay holds a report at most once while it retains
the same key for the session, subagent and prompt ID. A changed prompt ID
can allow another hold even if the assignment stayed the same. Without
the plugin data directory Assay skips the hold. After a refused attempt
the stop checks still apply.

In live runs with Claude Code 2.1.304, a subagent refused once handed back again
in all five: three with a stand-in refusal and two with this hold. Where the
packet allowed it, the new report kept its text and added the missing lines;
where the packet fixed a one-line report, the subagent kept that line. A
subagent that stopped without handing back left its parent only a notice that
no report was delivered and that a `SendMessage` can ask for it.
`disabled_rules: ["handback-hold"]` turns off the refusal and leaves the stop
checks. In Codex the [optional report review](#codex-turn-notes) can request
one continuation. A message sent directly to the parent can arrive before
this check. Reconcile what the parent actually received with the original
request, changes and caveats, including later corrections.
`disabled_rules: ["skill-check"]` turns off the subagent check as well.

At launch the parent gets a reminder to treat early replies as provisional.
Before the first dependent action, match the version you will use and its
caveats to the original request and updates. If a correction arrives later,
revisit affected decisions. A launch reminder cannot confirm that a recipient
used the latest reply.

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
packets stated the budget. `disabled_rules: ["report-form"]` turns off the report form
and keeps the skill check; `"skill-check"` keeps the report form.

In Claude Code the same start also says how to wait for a long run. The hook
reads the
[route-subagents packet line](../../skills/route-subagents/references/claude-code-routing.md#waiting-inside-a-background-worker)
and passes it on word for word, so its commands and limits are written there
alone. It reaches a worker whose packet foresaw no long wait, which would
otherwise end its turn on its run: each such stop wakes the agent that launched
it. A packet that says how to wait wins.

In Codex, follow a finite job through completion, failure or explicit
handoff. Check readiness for a persistent service. Claude Code's timing and
Bash command apply only to that client. `disabled_rules: ["wait-form"]`
turns off the wait reminder independently of the other two.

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

The words of completeness also describe output, a test run or a rewrite, so on
their own they claim nothing. The clause needs a word for reading (`read`,
`reviewed`, `прочитан` and similar), or the claim stands bare beside the file
names: `parser.py in full`, `parser.py (whole file)`, `Целиком: a.md, b.md`.
`The table in parser.py spells each code out in full` and
`parser.py пришёл в контекст целиком` are left alone, and so is a reading the line
denies or plans, such as `parser.py was not read in full`. A bare
`parser.py in full, exit 0` still counts as a claim although it means a run.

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

Replayed over 22 holds recorded from October to December 2026, the condition on
reading kept 19 and released 3, each of which was false.

The check fires only on positive evidence. Printing a file in a shell leaves
no `Read` entry. A successful download command targeting a URL can explain a
second source of evidence. A printed URL or an unsuccessful fetch cannot.
The shell check looks for literal download targets. A URL in a request
header or data argument can refer to a different page. Variables, wrappers,
complex quoting and command chains can hide the actual request or its
status. Verify the passage separately. Reads before the latest compaction are not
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
fresh check, keyed by `turn_id` and the session and available caller identity. It handles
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
or prompt ID and a tool call ID. Codex edits also need an agent ID or
transcript path. Conflicting result fields cannot clear a pending check.
The store separates workers and keeps only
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
| `coverage-claims` | `evidence-research` → `search-and-coverage` | a sentence saying that no tool, skill, library or other solution exists, or that none of the candidates qualifies (`none of these skills`, `there is no maintained library`, `ни один из навыков`, `готового решения нет` and similar) |
| `branch-vue-structure` | `code-change` → `vue-structure` | a component write or a structural or reactive change, including Vue imports and composables in script files |
| `branch-quality-checks` | `code-change` → `effective-quality-checks` | an edited linter, formatter, type-checker, test-runner, hook or CI configuration file, a tool section written into `pyproject.toml` or `setup.cfg`, or `git mv` |
| `branch-bounded-review` | `independent-audit` → `bounded-review` | an agent launched as a reviewer or auditor, by its type or its description; a worker that fixes or implements findings does not count |
| `branch-implementation-units` | `implementation-planning` → `implementation-units` | a new plan written with `Write`, using the same path and title test as `plan-existing` |
| `branch-ui-acceptance` | `ui-delivery` → `scenario-testing` and `visual-judgment` | an edited component, markup or style file other than a test |
| `branch-test-boundary` | `test-writing` → `boundary-choices` | a new or changed UI test, including a change to an existing assertion |
| `branch-languages` | `technical-writing` → `languages` | a documentation file written with at least forty Cyrillic or Chinese characters, except agent memory notes |

A file written under a scratch directory (`tmp`, `temp`, `scratchpad`, `.private`) gives no sign from any row, as in the mid-turn note below; a task worktree under `tmp/worktrees/<name>` is a checkout, so its files do.

The row applies when its sign appears in this turn and the skill body reached
this recipient in the current context. If delivery of a reference remains
uncertain, one continuation names the condition and quotes up to two lines
or names up to two files. The check compares the requested reference with the
visible result of `Read` or a shell command, or with the text supplied directly.
A reattached skill body covers only that skill. The note leaves room to use an
applicable section already received. A sign from an earlier turn does not count.

A session's turn that a relayed message opened gets no note: a task notification,
a subagent's hand-back or a message from another session or agent, recognized by
the origin Claude Code records for the entry or by its opening text. Such a turn
mostly passes on a report, and a claim it restates is the report's. A turn stays
the owner's when the owner's prompt is among the messages that open it, or when a
notification arrives while the turn is still running. A subagent's final stop is
checked as before, since its notifications arrive inside its packet.

The signs are deliberately narrow and still approximate. A write made through a
shell command is not seen. An absence counts when the negation and the noun for a
solution stand in one sentence, or the noun stands in the sentence before a
pronoun (`I tried five tools. None of them fits`). A sentence gives no sign when it
names the place examined (`in this repository`, `в этой сессии`, `of the reviewed
libraries`), states a condition or a thing to check (`if there is no library`), or
denies the claim. "None of the skills I found" does give one: a fixed candidate
list reads that way. The wording can still match a fact about the work: of 78 lines
that continued a turn before these limits, 30 still do.
A condition the transcript cannot show, such as whether a comparison is
consequential, has no row. The skill gate's feedback and a contradicted full-read
claim take priority at the same stop, since a turn continues at most once. Each
rule ID in `disabled_rules` turns its row off; a disabled skill drops its rows too.

### Mid-turn skill note in Claude Code

The skill check arrives once per request, and some work shows its skill only
later: an agent downloaded documentation with `curl` without loading
`evidence-research`, and nothing in the request had named research. The announcement rule above is
a request to the agent; this note is a fact it can act on at the call itself.

At `PreToolUse` the hook can point directly to the missing reference for
a UI test, Vue structure or a quality check. A label change alone gives no
Vue structure reminder. A proposal is already a choice. A note at this
point can prompt a correction without proving the original choice was sound.
When a call shows a sign from the table below and the
transcript leaves delivery unconfirmed, a note names the action, the skill
and the decision it governs. For example, an edit of `test_app.py` points
to `assay:test-writing` and asks the agent to use the guidance already
available and open only missing material. It runs no model.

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
agent ID and working directory. Without a prompt ID it appears once per
agent in that scope. A subagent's evidence comes from its own transcript under
`<session>/subagents/`. A write through a shell command gives no sign.
A routing guard's reply, a read-only profile's
refusal and the launch reminder on the same call take priority and the note is
not given. The note needs the plugin data directory and goes with the skill check:
`disabled_rules: ["skill-check"]` turns it off with the check, and a disabled skill
drops its row.

The default `skill_note_form` is `note`. With `deny`, the first matching call is
held once in two cases: the latest `Skill` or `Read` attempt in this turn failed,
or nothing in this context has tried to open the skill. The retry passes even
when access remains restricted or the skill does not apply. The
`midturn-critical-discussion` and `midturn-evidence-research` rows use the same
one-time hold under either setting, since a note there arrives when the owner has
answered or the source is read. In one owner's sessions from 22 November to
19 December 2026, 22 of 31 held fetches were followed by a load of the skill. In
the four days when an unopened skill earned only a note, none of 11 was. A missing
result, a partial copy or a transcript read only in part earns only a note. The
independent source check can still refuse an owner question.

Claude Code's built-in `web-fetch` agent gets neither form. It has `WebFetch` alone,
so it can load no skill, and its prompt takes any refused fetch for a permanent
failure: in a session on 22 November 2026 it reported the refused page as unread,
and the page had to be read again in the main session. The check applies to
the `Agent` call that launches it, where the page is chosen. It gives the host
of the first URL in the prompt, or `web-fetch` when the prompt has none. The routing
guard neither checks that launch nor adds a note to it, and it gets no launch
reminder, since the agent stands in for a tool; a routing guard's refusal, such as
the one for a launch from a subagent, still comes first.

The signs are narrow and approximate. Over two weeks of one owner's sessions, a
sample of up to 20 notes per row had at least 80 % of its notes appropriate
(the skill really applied to what that call was doing). A row on a different
kind of work can behave differently. Each rule ID turns its row off.

Questions that already offer to do nothing pass for this reason. Of the 10 refusals
from 2 to 5 November 2026, none changed what the owner chose, each cost about two more
requests, and 9 had such an option. Of the 21 refusals since 19 October, two corrected
the question, and neither had one. The match reads only the label, so it says nothing
about whether the option's basis is right.

### Rerun note in Claude Code

A run that fails on a different setup error each time looks like progress: the
results differ, and the exit code is often 0 because the verdict is only in the
output. A detector that waits for identical errors or a failed exit stays silent
there. In the observed loops `code-change` was loaded, but the reference that says
when repeated runs should give way to tracing the consumer's prerequisites,
`references/diagnostic-reproducer.md`, was never opened.

At `PreToolUse`, when a `Bash` or `PowerShell` call runs the same scenario for the
fifth time since the owner's last message and delivery of the reference is unconfirmed since
the latest compaction, the hook adds one note: `Assay rerun note: this call is run
5 of the same scenario (e2e/run.ps1) since the owner's last message. The
assay:code-change reference references/diagnostic-reproducer.md governs when
repeated runs should give way to tracing the consumer's prerequisites. Delivery
in this context is unconfirmed.` The rule is `rerun-diagnostic-reproducer`.

A scenario starts with the shell, working directory and command text through the
first script or test invocation, including preceding commands, full paths and
flags. The note shows a short label. Two scripts in different trees can both
appear as `e2e/run.ps1` and still count separately. Changing a trailing output
log or a downstream pipe keeps the count. Inline code and heredocs are skipped.
Earlier calls need a matching tool result. A reported program exit counts even
when the error changes. A refusal alone does not.

A new owner message or a successful edit visible in the transcript to a named
input starts the count again. This includes an explicit file path, a Python
module such as `tools.test_app` and Markdown files in the tree for `--docs`.
The hook cannot see external edits, infer dependencies or resolve shell variables.
A task notification or compaction keeps the count. The note stays silent when
the current reference text reached this agent since compaction, through a
matching read result or in the supplied context. A filename alone is insufficient.

The note comes at most once per scenario, owner message and agent,
kept as one hashed key in the plugin data directory, and a subagent is judged by its
own transcript. It does not depend on the skill check; a disabled `code-change`
skill or the rule ID turns it off. A skill note on the same call takes priority.

The threshold is five because fixing and rechecking a gate three or four times is often
ordinary work. In a historical replay with the earlier matching rules over two
weeks of one owner's Claude sessions, the note came
106 times in 32 sessions at three runs, 45 times in 20 sessions at four and 15 times
in 11 sessions at five; the loop that prompted the rule was caught at every threshold
before the owner intervened.

### Test note in Claude Code

`code-change` asks a report whose work modified or removed existing tests to name
them under its checks table: `Tests changed: <tests> — <why>`, or
`Изменённые тесты:` in a Russian reply. The reminder names both forms. The skill
says so when it loads, the report is written much later, and reports, most often those of
subagents, left the line out.

Claude Code gets the `test-change-note` reminder with the first successful
edit that changes an existing test file. In both clients check that the old
failure still shows and a valid alternative passes. Report lost coverage.
Name the affected tests and explain why you changed or removed them. Assay never reads the reply to check this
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
Pending and retired calls each have a separate limit of 128, with the oldest dropped first.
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
| `plan-existing` | `implementation-planning` | a `Write` of a plan file, as the branch check recognises one, by an agent that has loaded `implementation-planning` | a populated `What already exists` section in that plan, written then or by a later edit |

The branch and report checks look for a matching successful result in the
recipient's transcript before counting an operation. A failed edit cannot
supply a missing section. A missing result leaves the change unconfirmed.
The checks cannot verify the final file on disk. In both clients a heading
alone leaves the section empty. Plans longer than 65,536 characters are
skipped because the required section might fall outside the visible text.

A plan needs both a delivery of `implementation-planning` since compaction
and a document sign. A Markdown file in a `plan` or `plans` directory or
a singular name such as `release-plan.md` supplies that sign. For ambiguous
names such as `planning.md` and `plans.md`, and for scratch files in the
report check, the opening title must identify a plan, for example `# Plan`
or `# План работ`. A table of skill findings under those names stays a
table even if the researcher read the whole planning skill. The branch
check skips scratch paths. Other titles, a plan without the skill and
changes made outside the observed calls can pass without a reminder.

The check has no row for the reuse line. Whether a reuse decision was taken is not
visible in the tool calls, and a `Reuse: not applicable` line written to satisfy a
check reports no decision; `report-reuse`, the ID of the removed row, is still
accepted in `disabled_rules` and does nothing.

A verification row needs a status followed by a nonempty check and result.
In a recognized checks table, a complete row cannot fill a gap in another.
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
not depend on the skill check. [Codex turn notes](#codex-turn-notes)
use the event stream available in that client.

Replayed over two weeks of one owner's Claude sessions, before the skills asked for
these lines, 203 of 1,199 turns edited code and 197 of them ended without a
verification line; 14 turns created a source file without a reuse line and 13 wrote
a plan without the section. The note is the cost of that gap until the lines become
routine. The reuse row counted in that replay has since been removed, as described
above.

## Codex turn notes

Codex supplies events for local commands, MCP tools and `apply_patch`, including some
calls inside wrappers. [Tool coverage](https://developers.openai.com/codex/hooks/#tool-coverage)
does not extend to hosted web search or direct actions in an app. A note
returned at `PreToolUse` can enter the model's next request after the tool
has run. It cannot establish that the agent saw it before making a choice.

| Observed event | What to check | Limit |
| --- | --- | --- |
| Proposed patch | A missing reference for a UI test, Vue structure, quality checks or another matching branch. Use the more general skill note when there is no specific one. | A patch contains only its hunks. An unchanged label or a plain addition can leave the underlying design unknown. |
| External download command | Compare the actual source with the claim. Distinguish excerpts, summaries and search results. | The command cannot establish the quality or completeness of the source. |
| A command starting with `git mv` | Check that the moved file still receives the intended checks. | A quoted example or a move buried in a script can be invisible. |
| Matched Codex Apps web result | Label any search snippets used. Check the passage that supports the claim or narrow the claim. | The inner result can be longer than the output that reaches the agent. |
| Fifth matching command | Check why it needs repeating and whether an input changed. | Plain output signals an attempt. A failed program can print the same text as a successful one. |
| Matched, successful patch | Report checks for code and tests. Explain changes or removals of existing test lines. Check existing options in a new plan. | Assay cannot tell whether an assertion still protects the same behavior or whether a reported result is true. |

One patch can raise several distinct branch notes. A configuration change
and a UI test in the same patch keep both references. A specific note replaces
only the matching skill's general reminder. Other skills in that patch keep
their own reminders. Each reference is tracked separately. A successful download with a separate
status can quiet the general source prompt for the turn. Plain output can
only quiet a repeat with the same input. A known failure allows a retry.

For `mcp__codex_apps__search_service_web_run`, the result must have a
nonempty text block and no reported failure. Search queries, page requests
(`open`, `click`, `find`) and gaps in a page's numbered lines can each add a
note once per turn and recipient. One call can combine them. A page may
contain a summary, a challenge or an error. Neither a request nor an unbroken
sequence of lines proves that the agent read the source. Inspect the part
that matters if it is missing. A visible passage that settles the question
needs no second download. These notes never trigger a continuation or
consume the separate command reminder.

Assay pairs the proposed operation with its tool ID, original input and
result for the same recipient and turn. A pending result supplies no
confirmation. Conflicting results, an incomplete file list, a failure or
an unmatched completion cannot confirm a patch. An insertion alone does
not trigger the changed-test note. A test added earlier by this recipient
is exempt while its creation record remains. Changes by other agents and
shell edits can escape this check. The note does not require the report
to repeat a particular sentence.

For a shell read, a requested path and the complete current body in the
tool output can quiet a redundant prompt for that text. A command string
or a successful exit alone cannot. A wrapper can still shorten or discard
the result before the next request. The record never certifies a read or
causes a refusal. Check the original when the task requires it.

Within one recipient's record the hook tracks up to 64 open calls, 128
recent call IDs, 24 repeated scenarios and 256 new test paths. It drops
old entries at the limit. A new turn, compaction, resume or revision
change clears text matches and outstanding operations. Recent identifiers
can still rule out a replay. Test origins and the single test reminder
belong to the recipient's session.

An explicit prompt protects its turn against late tool events from other
turns. A new prompt can replace it. A matching stop without a continuation
allows a new turn to start with a tool. If the client omits both the stop
and the next prompt, an unrelated tool ID cannot safely make that switch.

The corresponding `branch-` and `midturn-` rules and the `fetch-note`, `search-note`, `truncation-note`,
`rerun-diagnostic-reproducer`, `test-change-note`, `plan-existing` and
`report-verification` switches control these notes. A missing skill
disables its rows. The Claude option `skill_note_form` cannot turn these
Codex notes into refusals.

**Optional report review.** Set `"codex_report_review": true` in the
[hook configuration](#optional-state-and-privacy) to try it. The default is
`false`. With `report-verification` enabled, a confirmed code edit and
an unfinished verification table can prompt one continuation at `Stop`
or `SubagentStop`. This includes a final header and Markdown divider
with no rows, or a status row missing the check or result. This uses
[the Codex continuation decision](https://developers.openai.com/codex/hooks/#subagentstop)
with a reason. The hook skips an active continuation, an uncertain
recipient, outstanding calls it tracks and a short answer without a
table. An agent must preserve the requested format. An earlier message
can already be with the parent. Verify which version it used.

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
failures. A stop check can request a continuation when its client and settings
allow one. It confers no authority for a new action. Assay does not ship a hook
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
  "skill_note_form": "note",
  "codex_report_review": false
}
```

An optional `state_dir` must be absolute. Skill IDs use the catalogue's
`skill/<name>` form; a disabled skill leaves the check and cannot be chosen
explicitly, which does not prevent the user or model from using it directly.
`disabled_rules: ["skill-check"]` turns the per-request check and the gate off
and keeps explicit choices; `"skill-gate"` turns off only the Claude gate, and
`"fetch-note"`, `"truncation-note"` and `"search-note"` the respective source
notes in both clients, `"read-claims"` the Claude check on claims of reading,
`"test-change-note"` the note on an edit that changes an existing
test, `"question-sources"` the question check in both clients,
`"ui-rendered-review"` the UI notes, `"handback-hold"`
the refusal of a subagent's first hand-back, `"report-form"` the report language and
budget a subagent is told at its start, `"wait-form"` how a subagent is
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

Context and edit records distinguish the client, session, working directory
and agent. Codex uses transcript *identity* without opening the file.
Those records require an agent ID or transcript path. The one-time question
and browser prompts can also use a session and turn ID for an ephemeral
main turn. A worker role alone cannot identify the caller. Codex turn/tool IDs deduplicate replayed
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

Changed package versions, active rules or skill entrypoint bytes invalidate
restoration. Clear/end/expiry
retire context. Claude can restore on supported session resume/compact events.
Codex `PostCompact` marks restoration pending. A `SessionStart` for
`compact` can restore the suggestion before the next request, even without
a tool. Otherwise the next supported pre-tool event can include a brief
reminder. If a routing
reply owns that event, the undelivered reminder remains pending, whether the
routing reply denies or rewrites the operation. A genuinely new prompt cancels
stale restoration. Without usable identity/data storage, no restoration is claimed.
Cross-plugin content duplication cannot be deduplicated by this runtime.

### Track a local review

Set `ASSAY_REVIEW_EVENTS=1` in the hook environment before launching the
client. Use a writable plugin data directory or an absolute `state_dir`.
Start a fresh `evidence-reviewer` for one document with the receiver's job
ID. Follow the packet instructions in
[Review and continuity](../../skills/route-subagents/references/review-and-continuity.md).
The hook hashes the document after the header as UTF-8, preserving line endings.
The final line `Assay-Reviewed: job1 full R1=limitation` identifies an open
limitation. Read its wording in the original report.

The local check in `docs/how-to/review-status.md` needs the same state
directory, client, session, job and document. It can match a launch only
when the client supplies the full request and a structured worker ID in
the tool result, plus matching reviewer start and stop events. Claude Code
can also report a successful early hand-back in the worker transcript
at stop. An attempt alone is insufficient. Codex transcripts stay closed.
Missing or conflicting evidence leaves the review unknown.

The `review-events` directory holds at most 128 worker records. Identifiers
and document contents are hashed. Only the return status, time and index
of up to 128 numbered items remain alongside those hashes. Records expire
after 24 hours and the next write clears expired records. Use fresh job
IDs. Anyone with write access could change local records. They cannot prove
acceptance, delivery before a decision or resolution of a finding. Keep
them local. Unset the variable to stop recording. This option never requests
another review or blocks chat.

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
Some builds send `agent_id` and `agent_type` on a child's tool call. These
fields are not guaranteed for every spawn. Assay cannot enforce the depth of
all Codex launches. `agents.max_depth = 1` did not stop one on codex-cli 0.171.0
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
