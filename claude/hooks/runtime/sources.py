"""Direct attention to sources at the point where they can change a decision.

Both clients can see one nonblocking reminder on an observable browser capture
or surface reading, whichever comes first. Confirmed edits can also prompt a
first read, with a nonblocking warning for a missing or unresolved result. Four more
notes apply in Claude Code:

- After a WebFetch, once per request and agent: the result is usually an answer
  a model wrote about the page, not the page's text, unless the site returned
  the page itself, as some documentation sites do.
- After a WebFetch result that Claude Code says covers only part of a long page,
  once per request, agent and page: the page's length, the part read and the
  address of its Markdown to download and search instead.
- After a WebSearch, once per request and agent: the results are found, not
  read, and a request to include them is met by the ones the conclusion rests on.
- On Stop or SubagentStop, once: a line of the turn that says a file or URL was
  read in full, when the transcript shows the file the claim's own clause names
  read only in part, or short of the line range the claim states for it, or that
  URL opened only through WebFetch.

And one refusal: the first question to the owner of a request and agent, through
AskUserQuestion or a planning service's question write, is refused with a note
that each number and claim in it rests on a command or read made for it, or is
marked as an assumption; the retry passes.

The claim check fires only on positive evidence. A file the transcript shows no
Read of, for example one printed with a shell command, leaves it silent, and so
does a URL also targeted by a successful shell download. It reads the transcript tail the
skill gate reads and stores nothing; the browser, fetch, search and question checks each
store one hashed key per request and agent, the note on a cut page one per page too.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit, urlunsplit

from . import events
from .patches import failed
from .predicates import SHELLS, browser_observation, downloads, owner_question, page_reader
from .receipts import Reads, outcome
from .skill_gate import HANDBACK, _scoped_entries
from .state import put_bounded

MAX_CLAIMS = 3
MAX_LINE = 2_000
FETCH = "WebFetch"
SEARCH = "WebSearch"
# A line claiming a whole source was read; the reference must sit on the same line.
CLAIM = re.compile(r"целиком|полностью|in full\b|in its entirety|entire(?:ly)?\b|end to end|cover to cover"
                   r"|from start to finish|whole (?:file|page|paper|article|document|text|source)", re.I)
# Words of completeness also describe output, a test run or a rewrite, so a claim needs a word for
# reading in its clause or stands bare beside the file names; see _claim. "Reads" and «читает» are what code does.
READING = re.compile(r"\b(?:(?:re-?)?read(?!-)|reviewed|studied|examined|inspected|fetched|retrieved"
                     r"|(?:went|gone|going) through)\b|\b(?:про|пере|до|вы)чит(?!ыва)|\bпроч(?:[её]л|л[аи])\b|\b(?:чита|изуч|просмотре)л|\bполучен", re.I)
# Before either word: a reading that did not happen, or is only planned.
NOT_DONE = re.compile(r"(?:\b(?:not|never|cannot|will|to|не|без|нужно|надо)|['’](?:t|ll))\s+(?:\w+\s+){0,2}$", re.I)
# What a bare claim may stand beside, with file names already blanked: joining words, articles and counts.
BARE = re.compile(r"(?:[\W\d_]|\b(?:and|or|also|too|as well|the|its|all|both|files?|pages?|lines?|и|или"
                  r"|а также|тоже|также|весь|вся|вс[её]|оба|обе|файлы?|страниц[аы]?|строк[аи]?)\b)*", re.I)
NAMES = re.compile(r"\[[^\]\n]*\]\([^)\n]*\)|`[^`\n]*`")
NUMBERED = re.compile(r"^[ \t]*(\d{1,8})(?:\t|→)", re.M)
# The parts of a claim line that say which file it is about; see _tied.
SENTENCE = re.compile(r"[;|]|[.!?](?=\s)")
# A parenthesis, but not the target of a Markdown link, which belongs to the text around it.
ASIDE = re.compile(r"(?<!\])\([^()\n]*\)")
QUOTED = re.compile(r'"[^"\n]*"|«[^»\n]*»|“[^”\n]*”')
TOKEN = re.compile(r"[^\s`'\"*()\[\]<>,;|«»“”]+")
LINE_SUFFIX = re.compile(r"(?::\d[\d\-–—]*|#L\d[\w\-–—]*)?[.:]*$")
# What may stand beside a file name in a list item: joining words and punctuation.
JOINING = re.compile(r"(?:[\W_]|\b(?:and|or|also|too|as well|и|или|а также|тоже|также)\b)*", re.I)
# A name that reads as a file whether or not the transcript shows a Read of it: a path, a name with
# an extension, or an extensionless one such as README, LICENSE or Makefile.
FILE_LIKE = re.compile(r"[^/\s]*/\S*|[\w.-]*\w\.[A-Za-z][\w-]{0,9}|[A-Z][A-Z0-9_-]{2,}|[A-Z][a-z]+file")
# A line range stated right after a file name: nothing but punctuation may come between.
RANGE = re.compile(r"[^\w\s(]*\s*(?::(\d+)(?:[-–—](\d+))?|#L(\d+)(?:[-–—]L?(\d+))?"
                   r"|(?:lines?|строк[аи]?)\s+(\d+)(?:\s*[-–—]\s*(\d+))?|\((\d+)\s*[-–—]\s*(\d+)\))", re.I)

# The line Claude Code ends a WebFetch result with when the answer covers only part of a long page. Its
# wording is not documented; it is read from results, so a changed wording only silences the note.
CUT = re.compile(r"\[WebFetch note: this page's text is (\d{1,12}) characters long and the answer above covers "
                 r"only characters (\d{1,12}) to (\d{1,12});")
MAX_CUT_TAIL = 2_000
MAX_URL = 2_048

FETCH_NOTE = ("Assay source check: a WebFetch result is usually a model's answer to the fetch prompt about the "
              "page, not the page's text. Its quotes are short and paraphrased, and a blocked or challenge page can "
              "come back as a summary of that page. Some documentation sites return the page itself; such a result "
              "is the page's text and needs no download. A conclusion that rests on the fetch summary is stated "
              "as resting on it. Retrieve the page's text with a shell download, and read it at the part the "
              "conclusion depends on, when that conclusion depends on exact wording, a number, a table or code "
              "the summary may have distorted or dropped, or when the page is long; a narrow fact the summary "
              "quotes from an authoritative page needs only the label. This note appears once per request.")
SEARCH_NOTE = ("Assay source check: search results are found, not read. A request to include search sources is met "
               "by the ones the conclusion rests on, each labelled with how it was read; the other results take at "
               "most one line with their count and kind, and an unopened result is named only if it could change "
               "the conclusion, with why it stayed unopened and what that leaves uncertain.")
QUESTION_NOTE = ("Assay source check: the owner decides on what this question states. Before asking, check each "
                 "number, count, status and claim about how something behaves in it, the options and their costs "
                 "included: each rests on a command or read made for this question, named with the revision or date "
                 "it ran on, or is marked as an assumption. A figure carried over from a report, a summary, memory "
                 "or an earlier message is not a source: run or read it again, or mark it so. For each option, identify "
                 "the fact that could change whether the option makes sense. If one or two source checks can settle "
                 "it, make them before asking and update every option that depends on the result. If the fact remains "
                 "unknown, state the condition under which the option makes sense. This call was not run; "
                 "the same call, or the corrected one, passes when repeated. This check comes once per request.")


FIRST_READ = (
    "With only the task and whole screen, record your first choice, visible cue, prediction and uncertainty. "
    "Say if you already knew the outcome. Only then inspect view.review. "
)
UI_REVIEW_NOTE = FIRST_READ + (
    "Predict each target and what stays unchanged. In an existing fixture use readSurface(page, {context}) "
    "from ui-delivery/assets/playwright/layout.mjs or compare directly. "
    "Check small print, picture edges and the outcome against a working neighbor. After authorized edits reopen before typing. "
    "Keep unanswered questions inconclusive."
)
SURFACE_NOTE = FIRST_READ + (
    "Compare the closest competing options on the whole screen, "
    "including any the scan missed. Check predicted targets against outcomes. Use reviewSurface or keep "
    "unanswered questions inconclusive in the existing report."
)


def _key(*parts):
    return hashlib.sha256(json.dumps(["source-check", *parts]).encode()).hexdigest()


def _identity(event, client):
    session, agent = event.get("session_id"), event.get("agent_id")
    if not isinstance(session, str) or not session or len(session) > 200:
        return None
    if agent is not None and (not isinstance(agent, str) or not agent or len(agent) > 200):
        return None
    if client == "codex":
        turn = event.get("turn_id")
        if not isinstance(turn, str) or not turn or len(turn) > 200:
            return None
        # A question or browser prompt can also reach an ephemeral main turn.
        # A worker role on its own cannot identify the caller.
        transcript, role = event.get("transcript_path"), event.get("agent_type")
        if transcript is not None and (not isinstance(transcript, str) or not transcript or len(transcript) > 4096):
            return None
        if role is not None:
            if not isinstance(role, str) or not 0 < len(role) <= 4096 or not (agent or transcript):
                return None
            return client, session, agent, transcript, role, turn
        return client, session, agent, transcript, turn
    turn = event.get("prompt_id")
    # Without a prompt id the note appears once per agent, which still bounds it.
    return session, agent, turn if isinstance(turn, str) and len(turn) <= 200 else None


def _first(event, directory, kind, clock, *about, client="claude"):
    """Whether this is the first call of its kind for this request and agent, and for what `about` names; recorded."""
    identity = _identity(event, client) if directory else None
    if identity is None:
        return False
    from route_evidence.pipeline_store import PipelineStore
    key = _key(*identity, *about)
    with PipelineStore(Path(directory) / "source-check", clock=clock).transaction() as tx:
        if tx.get(kind, key):
            return False
        put_bounded(tx, kind, key, {}, clock())
    return True


def _once(event, directory, kind, note, clock):
    """The note on the first result of its kind for this request and agent, else {}."""
    if not _first(event, directory, kind, clock):
        return {}
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}


def fetched(event, directory, *, clock=time.time):
    """The fetch note for this request and agent on its first WebFetch result, else {}.

    The web-fetch agent gets none: its result is the page's text, and it has no shell to download one.
    """
    if event.get("tool_name") != FETCH or page_reader(event):
        return {}
    return _once(event, directory, "fetch-note", FETCH_NOTE, clock)


def searched(event, directory, *, clock=time.time):
    """The search note for this request and agent on its first WebSearch result, else {}."""
    return _once(event, directory, "search-note", SEARCH_NOTE, clock) if event.get("tool_name") == SEARCH else {}


def markdown_address(url):
    """(address, appended) of the Markdown a documentation page may be served as, or None.

    The page's address without query or fragment, with `.md` appended unless its path
    already ends so; a site's root names no page.
    """
    try:
        parts = urlsplit(url) if isinstance(url, str) and len(url) <= MAX_URL else None
    except ValueError:
        return None
    path = parts.path.rstrip("/") if parts else ""
    if not parts or parts.scheme not in ("http", "https") or not parts.netloc or not path:
        return None
    appended = not path.lower().endswith(".md")
    return urlunsplit((parts.scheme, parts.netloc, path + (".md" if appended else ""), "", "")), appended


def cut(event, directory, *, clock=time.time):
    """The note on a WebFetch result that Claude Code says covers only part of the page, else {}.

    Once per request, agent and page; the page is its address without query or
    fragment, so reading on with an offset is the same page. The web-fetch agent
    gets none: it has no shell to download the page with.
    """
    response = event.get("tool_response")
    text = response.get("result") if isinstance(response, dict) else response
    found = CUT.search(text[-MAX_CUT_TAIL:]) if event.get("tool_name") == FETCH and isinstance(text, str) else None
    data = event.get("tool_input")
    url = data.get("url") if isinstance(data, dict) else None
    if not found or page_reader(event) or not isinstance(url, str):
        return {}
    address = markdown_address(url)
    page = address[0] if address else url[:MAX_URL]
    if not _first(event, directory, "cut-note", clock, page):
        return {}
    total, first, last = (int(number) for number in found.groups())
    if not address:
        where = "Download the page itself."
    else:
        where = (f"Many documentation sites serve a page's Markdown at its address with .md appended: `{address[0]}`."
                 if address[1] else f"This address already names the page's Markdown: `{address[0]}`.")
        where += " Check that the download is Markdown, not an HTML or error page; otherwise download the page itself."
    note =(f"Assay source check: Claude Code read only part of this page: its text is {total} characters, and "
            f"this answer covers characters {first} to {last}. Reading on with the offset it names gives one more "
            "answer per part. To read or search the whole page, download its text once with a shell command and "
            "search the file. " + where)
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}


def browser_review(event, directory, *, client="claude", clock=time.time):
    """One prompt at the first rendered source, including explicit surface reads."""
    observation = browser_observation(event.get("tool_name"), event.get("tool_input"))
    if not observation or not _first(event, directory, "ui-review", clock, client=client):
        return {}
    note = SURFACE_NOTE if observation == "surface" else UI_REVIEW_NOTE
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}}


def ui_change(event, directory, *, client, clock=time.time):
    """Track hints by request, worker and workspace. Only the project can establish coverage."""
    identity = _identity(event, client) if directory else None
    cwd = event.get("cwd")
    if (not identity or not identity[-1] or not events.identity(event, client)
            or event.get("stop_hook_active") or failed(event, envelope=True)):
        return {}
    from route_evidence.pipeline_store import PipelineStore
    from .ui_events import activity, edits
    key = _key(*identity, cwd)
    stopping = event["hook_event_name"] == "Stop"
    if not stopping:
        tool, data, response = event.get("tool_name"), event.get("tool_input"), event.get("tool_response")
        delivery = event.get("tool_use_id")
        if not isinstance(data, dict) or not isinstance(delivery, str) or not 0 < len(delivery) <= 256:
            return {}
        signals = edits(client, tool, data, response)
        status = activity(event)
        if not signals and not status:
            return {}
    store = PipelineStore(Path(directory) / "source-check", clock=clock)
    if stopping and not store.path.exists():
        return {}
    with store.transaction() as tx:
        record = tx.get("ui-change", key) or {}
        if stopping:
            if not record.get("pending"):
                return {}
            record["pending"] = False
            put_bounded(tx, "ui-change", key, record, clock())
            issue = {"missing": "No review result observed since the latest UI edit.",
                     "unresolved": "The project reported an unresolved UI check.",
                     "defect": "The project reported a UI defect."}[record["status"]]
            return {"systemMessage": "Assay: " + issue + " Check the affected states in the project report."}
        seen = record.get("seen", [])
        token = _key(delivery)
        if token in seen:
            return {}
        record["seen"] = [*seen[-127:], token]
        note = {}
        if signals:
            if not record.get("pending") or signals - set(record.get("signals", [])):
                scope = ("Trace the shared change to its consuming screens. Include the affected family if unsure. "
                         if "shared" in signals else "Open the affected screen in the project scenario. ")
                note = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                        scope + FIRST_READ + "Compare the project report with the current build, task, state, data and mode."}}
            # A second edit may belong to a different screen. Keep the highest
            # unreported concern until Stop has actually shown it.
            if not record.get("pending") or record.get("status") not in ("defect", "unresolved"):
                record["status"] = "missing"
            record.update(signals=sorted(signals | set(record.get("signals", []))), pending=True)
        elif record.get("signals"):
            # A different scenario can report success. Never let it erase an outstanding issue.
            if status != "checked" and record["status"] not in (status, "defect"):
                record.update(status=status, pending=True)
            elif status == "checked" and record["status"] == "missing":
                record.update(status=status, pending=False)
        put_bounded(tx, "ui-change", key, record, clock())
        return note


def asked(event, directory, *, client="claude", clock=time.time):
    """The refusal of this request and agent's first question to the owner, else {}.

    A note would reach the model only after the owner answered, so the first call is
    refused with the note as its reason, and its retry, as asked or corrected, passes.
    """
    if (event.get("hook_event_name") != "PreToolUse"
            or not owner_question(event.get("tool_name"), event.get("tool_input"), client=client)
            or not _first(event, directory, "question-note", clock, client=client)):
        return {}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": QUESTION_NOTE}}


def _range(data, result, text):
    """(first, last, total, ranged) lines one Read returned; total is None when the transcript omits it."""
    ranged = isinstance(data, dict) and (data.get("offset") is not None or data.get("limit") is not None)
    file = result.get("file") if isinstance(result, dict) else None
    numbers = [int(n) for n in NUMBERED.findall(text or "")]
    if numbers and any(last != first + 1 for first, last in zip(numbers, numbers[1:])):
        return None  # A gap is not a continuous range. Do not invent its contents.
    if isinstance(file, dict) and all(type(file.get(k)) is int for k in ("startLine", "numLines", "totalLines")):
        if file.get("filePath", data["file_path"]) != data["file_path"]:
            return None
        first, total = file["startLine"], file["totalLines"]
        end = first + file["numLines"] - 1
        if numbers and first <= numbers[0] <= numbers[-1] <= end <= total:
            return numbers[0], numbers[-1], total, ranged or numbers[0] > first
        if text and text == file.get("content") and 0 < first <= end <= total:
            return first, end, total, ranged
        return None
    if not numbers:
        return None
    limit = data.get("limit") if isinstance(data, dict) else None
    # A ranged read that came back shorter than its limit reached the end.
    total = numbers[-1] if isinstance(limit, int) and len(numbers) < limit else None
    return numbers[0], numbers[-1], total, ranged


def _covered(reads):
    """Whether one file's reads demonstrably cover it from the first line to the last."""
    if any(not ranged and (total is None or last >= total) for _, last, total, ranged in reads):
        return True
    totals = [total for *_, total, _ in reads if total is not None]
    if not totals:
        return False
    reached = 0
    for first, last, *_ in sorted(reads):
        if first > reached + 1:
            return False
        reached = max(reached, last)
    return reached >= max(totals)


def ledger(path, *, event, needed=False):
    """(claims, reads, fetched, shell) from a transcript's tail, or None when it cannot be read.

    Claims: lines of this turn's messages that say something was read in full.
    Reads map a file path to the line ranges its Reads returned, and fetched
    holds WebFetch URLs, both since the latest compaction; shell holds the
    shell commands of the same span. Without a claim in the turn, and unless
    needed says the final message holds one, the scan stops at the turn's start.
    """
    if not isinstance(path, str) or not path or len(path) > 4_096:
        return None
    claims, reads, fetched_urls, shell = [], {}, set(), []
    try:
        scope = Reads((), event=event)
        for entry, content in _scoped_entries(path, scope):
            completed = scope.observe(entry)
            kind = entry.get("type")
            in_turn = scope.current_turn
            if not in_turn and not claims and not needed:
                break  # Nothing to check: earlier reads would go unused.
            if kind != "assistant" or not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                data = block.get("input")
                if block.get("type") == "text" and in_turn:
                    claims += [line for line in block.get("text", "").splitlines() if CLAIM.search(line[:MAX_LINE])]
                elif block.get("type") != "tool_use" or not isinstance(data, dict):
                    continue
                elif block.get("name") == HANDBACK and in_turn and isinstance(data.get("message"), str):
                    claims += [line for line in data["message"].splitlines() if CLAIM.search(line[:MAX_LINE])]
                elif block.get("id") not in completed:
                    continue
                elif block.get("name") == "Read" and isinstance(data.get("file_path"), str):
                    result = outcome(block)
                    span = _range(data, result.metadata, result.text)
                    if span:
                        reads.setdefault(data["file_path"], []).append(span)
                elif block.get("name") == FETCH and isinstance(data.get("url"), str):
                    fetched_urls.add(data["url"])
                elif block.get("name") in SHELLS and isinstance(data.get("command"), str):
                    shell.append(data["command"])
    except (OSError, ValueError):
        return None
    return claims, reads, fetched_urls, shell


def _handle(url):
    """The most specific part of a URL a sentence or a command would repeat."""
    bare = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
    tail = bare.rsplit("/", 1)[-1]
    return tail if len(tail) >= 6 and "/" in bare else bare


def _span(reads):
    parts = sorted({f"{first}-{last}" for first, last, *_ in reads})
    totals = {total for *_, total, _ in reads if total is not None}
    return "lines " + ", ".join(parts[:4]) + (f" of {max(totals)}" if totals else "")


def _blank(pattern, text):
    """The text with each match of the pattern replaced by spaces, so positions stay where they were."""
    return pattern.sub(lambda match: " " * len(match[0]), text)


def _only(text, start, end):
    """The text with everything outside start..end blanked."""
    return " " * start + text[start:end] + " " * (len(text) - end)


def _claim(text):
    """The first claim in a clause that a source was read in full, or None.

    A word of completeness counts beside a word for reading, unless the reading
    is denied or planned ("not read in full", "I'll read it in full"). With no such
    word it counts only bare, between commas and colons, beside file names:
    "`parser.py` in full", "In full:".
    """
    text = _blank(QUOTED, text)
    reading = READING.search(text)
    if reading and NOT_DONE.search(text[:reading.start()]):
        return None
    for claim in CLAIM.finditer(text):
        if reading:
            if not NOT_DONE.search(text[:claim.start()]):
                return claim
            continue
        named = _blank(NAMES, text)
        for match in TOKEN.finditer(named):
            if FILE_LIKE.fullmatch(match[0][:LINE_SUFFIX.search(match[0]).start()]):
                named = named[:match.start()] + " " * len(match[0]) + named[match.end():]
        if (BARE.fullmatch(re.split("[,:]", named[:claim.start()])[-1])
                and BARE.fullmatch(re.split("[,:]", named[claim.end():])[0])):
            return claim
    return None


def _named(text, paths):
    """(start, end of the name, end of the token, matched read paths) of each file reference in a text.

    A path, or its tail from a directory on, names the read files it ends;
    only without one does a bare file name of four or more characters name every
    read file of that name. A `:12-40` or `#L12` after the name is left outside it.
    """
    found = []
    for match in TOKEN.finditer(text):
        cut = LINE_SUFFIX.search(match[0]).start()
        token = match[0][:cut].removeprefix("./")
        strong = [path for path, plain in paths.items()
                  if "/" in token and (plain == token or plain.endswith("/" + token.lstrip("/")))]
        weak = [path for path, plain in paths.items() if len(token) >= 4 and plain.rsplit("/", 1)[-1] == token]
        if strong or weak:
            found.append((match.start(), match.start() + cut, match.end(), strong or weak))
    return found


def _tied(text, paths):
    """The file references of a line that a claim on it speaks of.

    The line splits into sentences at `;`, `|` and a sentence end outside
    parentheses, and a sentence into clauses at its commas; a colon after the
    claim word keeps the rest of the sentence, a list, with the claim. A claim
    names the files of its clause, with the clauses before it that name files too
    and the list items after it, which hold only file names and joining words
    (`and`, `too`, `тоже`). A file-like name without a Read, such as `notes.txt`
    or `README`, is such a name too, so it neither ends the list before or after
    the claim nor keeps an item from counting. A claim whose clause names no file names, in turn: a
    parenthesis of that clause holding only file names; the list item just
    before it, when the claim opens its clause, as in `parser.py, read in full,`;
    in a table row, the first cell that names a file. A file named inside any
    other parenthesis belongs to it alone, and a claim inside one names its
    files, or the clause's. A claim word inside quotation marks claims nothing, and
    neither does one about something other than reading; see _claim.
    """
    outer = _blank(ASIDE, text)
    refs, tied = _named(outer, paths), []

    def within(first, last):
        return [ref for ref in refs if first <= ref[0] < last]

    def listing(first, last, found=None):
        """Whether a span holds file names and joining words only, a name without a Read included."""
        found = within(first, last) if found is None else found
        rest, names = text[first:last], bool(found)
        for start, _, end, _ in found:
            rest = rest[:start - first] + " " * (end - start) + rest[end - first:]
        for match in TOKEN.finditer(rest):
            if FILE_LIKE.fullmatch(match[0][:LINE_SUFFIX.search(match[0]).start()].removeprefix("./")):
                rest, names = rest[:match.start()] + " " * len(match[0]) + rest[match.end():], True
        return names and bool(JOINING.fullmatch(rest))

    def item(first, last, found=None):
        found = within(first, last) if found is None else found
        return bool(found) and listing(first, last, found)

    sentences, start = [], 0
    for match in [*SENTENCE.finditer(outer), None]:
        sentences.append((start, match.start() if match else len(outer)))
        start = match.end() if match else len(outer)
    for first, last in sentences:
        clauses, start = [], first
        for comma in [match.start() + first for match in re.finditer(",", outer[first:last])] + [last]:
            if comma < start:
                continue
            claim = _claim(outer[start:comma])
            if claim and ":" in outer[start + claim.end():comma]:
                comma = last
            clauses.append((start, comma))
            start = comma + 1
        for index, (begin, end) in enumerate(clauses):
            claim, asides = _claim(outer[begin:end]), [m for m in ASIDE.finditer(text) if begin <= m.start() < end]
            if claim:
                own = within(begin, end)
                if own:
                    tied += own
                    back = index - 1
                    while back >= 0 and (within(*clauses[back]) or listing(*clauses[back])):
                        tied += within(*clauses[back])
                        back -= 1
                else:
                    listed = [ref for m in asides for ref in [_named(_only(text, m.start(), m.end()), paths)]
                              if item(m.start() + 1, m.end() - 1, ref)]
                    head = len(outer[begin:begin + claim.start()].split()) <= 1
                    if listed:
                        tied += [ref for found in listed for ref in found]
                    elif index and head and item(*clauses[index - 1]):
                        tied += within(*clauses[index - 1])
                    elif text.lstrip().startswith("|"):
                        tied += next((within(*cell) for cell in sentences if within(*cell)), [])
                ahead = index + 1
                while ahead < len(clauses) and listing(*clauses[ahead]):
                    tied += within(*clauses[ahead])
                    ahead += 1
            for aside in asides:
                if _claim(aside[0]):
                    tied += _named(_only(text, aside.start(), aside.end()), paths) or within(begin, end)
    return list({ref[0]: ref for ref in tied}.values())


def _wanted(text):
    """The line range a text states right at its start, as (first, last), or None for the whole file."""
    match = RANGE.match(text)
    if not match:
        return None
    numbers = [int(group) if group else None for group in match.groups()]
    first, last = next((numbers[i], numbers[i + 1]) for i in range(0, len(numbers), 2) if numbers[i] is not None)
    return first, last or first


def _covers(reads, wanted):
    """Whether one file's reads cover the stated range, or the whole file when none is stated."""
    if wanted is None:
        return _covered(reads)
    if any(not ranged and (total is None or last >= total) for _, last, total, ranged in reads):
        return True
    reached = wanted[0] - 1
    for first, last, *_ in sorted(reads):
        if first > reached + 1:
            break
        reached = max(reached, last)
    return reached >= wanted[1]


def _claimed(line, reads):
    """(name, reads) of each file a claim on this line names and the transcript shows read short of what it names."""
    paths = {path: path.replace("\\", "/") for path in reads}
    text, found = line.replace("\\", "/"), []
    for _, stop, _, candidates in _tied(text, paths):
        wanted = _wanted(text[stop:])
        if not any(_covers(reads[path], wanted) for path in candidates):
            found += [(re.split(r"[\\/]", path)[-1], reads[path]) for path in candidates]
    return found


def contradicted(claims, reads, fetched_urls, shell):
    """Each claimed source the transcript shows read only in part or only through WebFetch.

    A claim names the files _tied finds for it on its line. A bare file name
    stands for every read file of that name, and a path or its tail for the
    files it ends; the claim holds when one of them was read in full, or read
    over the line range the claim states right after the name.
    """
    downloaded = {url.rstrip("/") for command in shell for url in downloads(command)} if fetched_urls else set()
    found = []
    for line in claims:
        for name, spans in _claimed(line[:MAX_LINE], reads):
            found.append(f"{name}: only {_span(spans)} were read")
        text = line[:MAX_LINE] if fetched_urls else ""
        clauses = [*SENTENCE.split(_blank(ASIDE, text)), *(match[0] for match in ASIDE.finditer(text))]
        for url in fetched_urls if any(map(_claim, clauses)) else ():
            handle = _handle(url)
            if (url in line or handle in line) and url.rstrip("/") not in downloaded:
                found.append(f"{url}: opened only through WebFetch, whose result is a model's summary unless "
                             "the site returned the page itself")
    return list(dict.fromkeys(found))[:MAX_CLAIMS]


def stopped(event):
    """Continuation feedback on Stop or SubagentStop when a full-read claim is contradicted, else {}."""
    name = event.get("hook_event_name")
    if name not in {"Stop", "SubagentStop"} or event.get("stop_hook_active"):
        return {}
    if name == "SubagentStop" and not event.get("agent_id"):
        return {}
    last = event.get("last_assistant_message")
    final = ([line for line in last[:65_536].splitlines() if CLAIM.search(line[:MAX_LINE])]
             if isinstance(last, str) else [])
    path = event.get("agent_transcript_path") if name == "SubagentStop" else event.get("transcript_path")
    scan = ledger(path, event=event, needed=bool(final))
    if not scan:
        return {}
    claims, reads, fetched_urls, shell = scan
    claims += final
    reasons = contradicted(claims, reads, fetched_urls, shell)
    if not reasons:
        return {}
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": (
        "Assay source check: this turn says a source was read in full, and the transcript shows otherwise: "
        + "; ".join(reasons) + ". The answer already given stands: one short line is enough to say what was "
        "actually read when nothing changes, otherwise only the corrections that would change the user's "
        "conclusions, without repeating the answer.")}}
