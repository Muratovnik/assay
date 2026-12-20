"""Decide from one tool call alone whether a hook check can apply to it.

The Claude hook runs before every tool call, and most calls are ones no check
answers or records. These predicates let the hook entry tell those calls apart
before it loads the rules, the routing modules and the stores. The checks that
own them (the mid-turn note, the rerun note, the test note, the skill gate) import them from
here, so the entry and the checks cannot disagree about which calls they read.
"""
from __future__ import annotations

import re

from .scratch import is_scratch

# The profiles that may only read and report; any plugin prefix before the last ":" is ignored.
READING_ROLES = frozenset({"evidence-reviewer", "official-docs-researcher"})
# Claude Code's built-in agent that reads a page the agent launching it chose. It has WebFetch alone, so it
# can load no skill; it starts without the SubagentStart context, its prompt takes any refused fetch for a
# permanent failure, and its WebFetch result is the page's text rather than an answer about the page.
PAGE_READER = "web-fetch"
# The Claude Code tools that launch a subagent; Task is the name earlier versions gave Agent.
LAUNCHES = frozenset({"Agent", "Task"})

WRITES = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})
SHELLS = frozenset({"Bash", "PowerShell"})
WEB = frozenset({"WebFetch", "WebSearch"})
QUESTION = "AskUserQuestion"
CODEX_QUESTIONS = frozenset({"request_user_input", "request_user_input_async"})
# A planning service's MCP tools that put a question to the owner, under whatever server name the client
# registered them (`mcp__planning__…`, `mcp__plugin_tracker_planning__…`). The batch write asks only through
# its `questions` group.
PLANNING_QUESTION = re.compile(r"^mcp__.+__(create_work_item_request|apply_work_item_changes)$")
MAX_PATH = 4_096
MAX_COMMAND = 65_536

# A visible Playwright call in a local script, not a guess based on a test or file name.
_BROWSER_TOOL = re.compile(r"mcp__.+__browser_(?:snapshot|take_screenshot)")
_SCRIPT = re.compile(r"(?:^|[;&|\r\n])[ \t]*(node(?:\.exe)?|python(?:3(?:\.\d+)?)?|py|bun|deno)(?=[ \t\r\n]|$)", re.I)
_EVAL = re.compile(r"""(?:-[ec]|--eval)[ \t]+(\\?["'])""")
_CAPTURE = re.compile(r"(?:\bpage\s*\.\s*screenshot|\.\s*(?:ariaSnapshot|aria_snapshot))\s*\(")
_SURFACE = re.compile(r"\bawait\s+(?:\w+\.)?readSurface\s*\(")


def _python_argument(tail, inline, tool):
    """Unquote one literal shell argument before tokenizing Python. Never expand shell expressions."""
    quote = inline[1]
    if len(quote) != 1:
        return tail[inline.end():].partition(quote)[0]
    if tool == "Bash":
        import shlex

        try:
            return shlex.shlex(tail[inline.start(1):], posix=True, punctuation_chars=True).get_token() or ""
        except ValueError:
            return ""
    # PowerShell doubles the surrounding quote or escapes it with a backtick.
    code = []
    i = inline.end()
    while i < len(tail):
        ch = tail[i]
        if ch == quote:
            if not tail.startswith(quote * 2, i):
                return "".join(code)
            i += 1
        elif quote == '"' and ch == "`" and i + 1 < len(tail):
            i += 1
            ch = tail[i]
        code.append(ch)
        i += 1
    return ""


def _browser_script(command, invocation, tool):
    """Only sample the program argument or body. A separate search can quote the same code."""
    # A PowerShell here-string piped to an interpreter, directly or via a script file.
    for quote in ("'", '"'):
        start = command.find("@" + quote)
        end = command.find("\n" + quote + "@", start + 2)
        if 0 <= start < end <= invocation.start():
            return command[start + 2:end]
    tail = command[invocation.end():].lstrip(" \t")
    if tail.startswith(("<<", "- <<")):
        first, _, body = tail.partition("\n")
        marker = first.split("<<", 1)[1].strip().strip("'\"")
        return body.partition("\n" + marker)[0] if marker else ""
    inline = _EVAL.match(tail)
    if inline and invocation[1].lower().startswith("py"):
        return _python_argument(tail, inline, tool)
    return tail[inline.end():].partition(inline[1])[0] if inline else ""


def _python_code(script):
    """Keep calls outside quoted examples without executing or compiling the input."""
    import io
    import tokenize

    parts = []
    try:
        for token in tokenize.generate_tokens(io.StringIO(script).readline):
            if token.type == tokenize.ERRORTOKEN:
                return ""
            if token.type == tokenize.COMMENT:
                continue
            if token.type == tokenize.STRING:
                # Python 3.11 returns an entire f-string as one token, including executable expressions.
                if not token.string.lower().startswith(("f", "rf")):
                    parts.append("''")
                    continue
            if tokenize.tok_name[token.type] in {"FSTRING_MIDDLE", "TSTRING_MIDDLE"}:
                continue
            parts.append(token.string)
    except (tokenize.TokenError, SyntaxError, UnicodeError):
        return ""
    return " ".join(parts)


def browser_observation(tool, data):
    """Return 'capture' or 'surface' for an observable call, otherwise None. Never run the script."""
    if not isinstance(tool, str) or not isinstance(data, dict):
        return None
    if _BROWSER_TOOL.fullmatch(tool):
        return "capture"
    if tool in SHELLS:
        command = data.get("command")
        if not isinstance(command, str):
            return None
    elif tool == "mcp__node_repl__js":
        command = data.get("code")
        if not isinstance(command, str):
            return None
    else:
        return None
    script = command[:MAX_COMMAND]
    if tool in SHELLS:
        if not any(term in script for term in ("screenshot", "ariaSnapshot", "aria_snapshot", "readSurface")):
            return None
        invocation = _SCRIPT.search(script)
        if not invocation:
            return None
        script = _browser_script(script, invocation, tool)
        if invocation[1].lower().startswith("py"):
            script = _python_code(script)
    if _SURFACE.search(script):
        return "surface"
    return "capture" if _CAPTURE.search(script) else None


# Linter, formatter, type-checker, test-runner, hook and CI configuration.
QUALITY = re.compile(
    r"(?:^|[\\/])(?:\.?ruff\.toml|mypy\.ini|\.flake8|pytest\.ini|tox\.ini|\.pylintrc|\.pre-commit-config\.ya?ml"
    r"|\.eslintrc[^\\/]*|eslint\.config\.[cm]?[jt]s|\.prettierrc[^\\/]*|prettier\.config\.[cm]?js|biome\.jsonc?"
    r"|\.stylelintrc[^\\/]*|stylelint\.config\.[cm]?js|\.golangci\.ya?ml|lefthook\.ya?ml|\.markdownlint[^\\/]*"
    r"|check\.py)$|[\\/]\.github[\\/]workflows[\\/][^\\/]+\.ya?ml$|[\\/]\.husky[\\/]", re.I)
# A shared Python manifest counts only when the written text holds a tool section.
MANIFEST = re.compile(r"(?:^|[\\/])(?:pyproject\.toml|setup\.cfg)$", re.I)

# This identifies the requested skill. Delivery also needs a matching result.
LOADED_SKILL = re.compile(r"[\\/]skills[\\/]([a-z][a-z0-9-]{0,63})[\\/]SKILL\.md$")

SEPARATOR = re.compile(r"[\\/]")
SOURCE = re.compile(r"\.(?:py|pyi|js|mjs|cjs|ts|mts|cts|go|rs|java|kt|cs|c|h|cc|cpp|hpp|rb|php|swift|sh|bash|ps1|psm1"
                    r"|lua|gd|sql)$", re.I)
INTERFACE = re.compile(r"\.(?:vue|svelte|[jt]sx|css|scss|sass|less|html?)$", re.I)
# Python, Go and JavaScript conventions: a test directory, test_*, *_test, *.test.*, *.spec.*.
TEST = re.compile(r"(?:^|[\\/])(?:tests?|__tests__|spec)[\\/]|(?:^|[\\/])(?:test_[^\\/]*|conftest\.py|[^\\/]*_tests?\.[^\\/.]+"
                  r"|[^\\/]*\.(?:test|spec)\.[^\\/.]+)$", re.I)
# Output of a tool or a package manager, not a file anyone maintains.
GENERATED = re.compile(r"(?:^|[\\/])(?:node_modules|dist|build|vendor|__pycache__|\.git|\.cache|\.venv|venv|\.next|coverage)[\\/]"
                       r"|\.min\.(?:js|css)$|\.d\.ts$|_pb2(?:_grpc)?\.py$|\.generated\.\w+$|\.g\.cs$", re.I)
DOCUMENT = re.compile(r"\.(?:md|mdx|markdown|rst)$", re.I)
README = re.compile(r"(?:^|[\\/])README(?:\.[\w-]+)*\.(?:md|mdx|markdown|rst|txt)$", re.I)
DOCS = re.compile(r"(?:^|[\\/])docs[\\/]", re.I)
# Plans and research are working records, not documentation for a reader.
WORKING = re.compile(r"(?:^|[\\/])docs[\\/](?:[\w.-]+[\\/])*(?:plans?|research)[\\/]|[\\/]plans?[\\/][^\\/]+\.md$", re.I)
# Agent instructions, memory notes and generated change logs are other work.
NOT_DOCUMENTATION = re.compile(r"(?:^|[\\/])(?:CLAUDE|AGENTS|GEMINI|MEMORY|CHANGELOG|SKILL)\.md$|[\\/]memory[\\/][^\\/]+$", re.I)
# A written skill file: its SKILL.md, a reference or eval, or the activation rules. Not the load pattern above.
SKILL_FILE = re.compile(r"(?:^|[\\/])SKILL\.md$|[\\/]skills?[\\/][a-z][a-z0-9-]*[\\/](?:references|evals)[\\/]|"
                        r"(?:^|[\\/])activation-rules\.toml$", re.I)
# A shell command that fetches: the verb must open a command, so a commit message that
# mentions curl does not count.
FETCH = re.compile(r"(?:^|[;&|(`\n]|\$\()\s*(?:(?:\w+=\S+\s+)|(?:\$[\w:.]+\s*=\s*))*(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)"
                   r"(?:\.exe)?(?=\s|$)", re.I)
URL = re.compile(r"https?://(\[[0-9a-f:]+\]|[^\s/:<>()\"'`\[\]]+)", re.I)
LOCAL = re.compile(r"^(?:localhost|127\.\d+\.\d+\.\d+|0\.0\.0\.0|\[?::1\]?|[^.]*\.localhost|[^.]*\.test|"
                   r"host\.docker\.internal|example\.(?:com|org|net))$", re.I)
# Options whose argument can itself be a URL without being the download target.
_VALUE = frozenset({"-H", "-e", "-A", "-d", "-F", "-w", "-b", "-x", "-u", "-T", "-D",
                    "--header", "--referer", "--user-agent", "--data", "--data-raw", "--data-binary",
                    "--data-ascii", "--data-urlencode", "--json", "--url-query", "--request-target",
                    "--form", "--form-string", "--cookie", "--cookie-jar", "--proxy", "--proxy-header",
                    "--user", "--write-out", "--post-data", "--body-data", "--upload-file", "--dump-header"})
# curl bundles short flags up to the first option taking an argument. An
# attached value belongs to that option, even when it contains flag letters.
_CURL_ARG = frozenset("-A -C -D -E -F -H -K -P -Q -T -U -X -Y -b -c -d -e -m -o -r -t -u -w -x -y -z".split())
_OUTPUT = frozenset({"-o", "--output", "--output-document", ">", ">>"})
# Match quoted examples before looking for actual shell command boundaries.
_BOUNDARY = re.compile(r"""'(?:[^']*)'|"(?:[^"\\]|\\.)*"|\\.|(?P<end>[;&|\r\n]+|(?<!\S)#[^\r\n]*)""")
# An option that leaves things as they are, by its label. Whole words: "поставить" contains "оставить".
NO_ACTION = re.compile(r"\b(?:оставить|ничего|не (?:делать|менять|трогать|удалять|выпускать|проводить|ставить"
                       r"|поставлять|включать)|отлож\w*|позже|пока (?:ничего|не\w*)|сначала обсудить|(?:подо)?ждать"
                       r"|do nothing|keep\w*|leave|defer\w*|later|skip)\b|^(?:нет|no)\b", re.I)


def reading_profile(role):
    """The reading profile a native agent type names, or None."""
    if not isinstance(role, str):
        return None
    name = role.split(":")[-1]
    return name if name in READING_ROLES else None


def page_reader(event):
    """Whether Claude Code's built-in web-fetch agent makes this call: a skill note or the fetch note asks what it cannot do."""
    return event.get("agent_type") == PAGE_READER


def owner_question(tool, data, *, client="claude"):
    """Whether a native question or planning write asks the owner.

    The planning service routes an entry with `addressees` to agent sessions.
    A batch can include both kinds of recipient.
    """
    if not isinstance(tool, str):
        return False
    if (client == "claude" and tool == QUESTION) or (client == "codex" and tool in CODEX_QUESTIONS):
        return True
    found = PLANNING_QUESTION.match(tool)
    if not found or not isinstance(data, dict):
        return False
    if found[1] == "create_work_item_request":
        return "addressees" not in data
    questions = data.get("questions")
    return isinstance(questions, list) and any(
        isinstance(question, dict) and "addressees" not in question for question in questions)


def classify(path):
    """The mid-turn row a written file calls for, or None."""
    if not isinstance(path, str) or not path or len(path) > MAX_PATH or GENERATED.search(path):
        return None
    if is_scratch(path):
        return None
    if SKILL_FILE.search(path):
        return "midturn-skill-evaluation"
    if NOT_DOCUMENTATION.search(path):
        return None
    if README.search(path) or (DOCUMENT.search(path) and DOCS.search(path) and not WORKING.search(path)):
        return "midturn-technical-writing"
    if INTERFACE.search(path):
        return None if TEST.search(path) else "midturn-ui-delivery"
    if SOURCE.search(path):
        return "midturn-test-writing" if TEST.search(path) else "midturn-code-change"
    return None


TEST_CLASS = re.compile(r"(?:^|[\\/])[^\\/]+Tests?\.(?:cs|java|kt|swift)$")


def test_file(path):
    """Whether the test change note considers a path a maintained test or fixture.

    Wider than the test row of `classify`: a fixture under a test directory and an interface test such as
    `Panel.test.tsx` count too.
    """
    if not isinstance(path, str) or not 0 < len(path) <= MAX_PATH or "\0" in path:
        return False
    import os
    path = os.path.normpath(path)
    return (not GENERATED.search(path) and not is_scratch(path) and not DOCUMENT.search(path)
            and not README.search(path) and bool(TEST.search(path) or TEST_CLASS.search(path)))


def _option(token, curl):
    if curl and token.startswith("-") and not token.startswith("--"):
        for offset, flag in enumerate(token[1:], 2):
            if flag in "IhMV":
                return "-" + flag, None
            if "-" + flag in _CURL_ARG:
                return "-" + flag, token[offset:] or None
    flag, equals, attached = token.partition("=")
    return flag, attached if equals else None


def _targets(part):
    """Literal HTTP operands only. Headers, request data and probes are not reads."""
    invocation = FETCH.match(part)
    if not invocation:
        return []
    import shlex
    curl = invocation[0].lower().removesuffix(".exe").endswith("curl")
    lexer = shlex.shlex(part[invocation.end():], posix=True, punctuation_chars="<>")
    lexer.whitespace_split = True
    lexer.commenters = ""
    args = iter(lexer)
    targets = []
    for token in args:
        flag, attached = _option(token, curl)
        lower = flag.lower()
        if (flag in ("--head", "--spider", "--version", "--help", "--manual")
                or (curl and flag in ("-I", "-h", "-M", "-V"))):
            return []
        if flag in _OUTPUT or lower == "-outfile" or (not curl and flag == "-O"):
            if (attached if attached is not None else next(args, "")).lower() in ("/dev/null", "nul", "$null"):
                return []
        elif flag in ("-X", "--request", "--method") or lower == "-method":
            if (attached if attached is not None else next(args, "")).upper() == "HEAD":
                return []
        elif (flag in _VALUE or (curl and flag in _CURL_ARG)
              or lower in ("-headers", "-body", "-useragent", "-proxy", "-infile")):
            if attached is None:
                next(args, None)
        else:
            if flag == "--url" or lower == "-uri":
                token = attached if attached is not None else next(args, "")
            if URL.match(token) and not re.search(r"\s", token):
                targets.append(token)
    return targets


def downloads(command):
    """Share quote-aware target selection between the tool gate and the claim check."""
    if (not isinstance(command, str) or len(command) > MAX_COMMAND or not FETCH.search(command)
            or "<<" in command):
        return
    start = 0
    try:
        for match in _BOUNDARY.finditer(command):
            if match["end"]:
                yield from _targets(command[start:match.start()])
                start = match.end()
        yield from _targets(command[start:])
    except ValueError:
        return  # Unfinished quoting leaves this segment unknown.


def external(command):
    """The first external host targeted by an observed download."""
    for target in downloads(command):
        found = URL.match(target)
        if found and not LOCAL.match(found[1]):
            return found[1].lower()
    return None


def _can_leave_as_is(question):
    if not isinstance(question, dict):
        return False
    if question.get("multiSelect") is True:
        return True
    options = question.get("options")
    return isinstance(options, list) and any(
        isinstance(option, dict) and isinstance(option.get("label"), str) and NO_ACTION.search(option["label"].strip())
        for option in options)


def offers_no_action(questions):
    """Whether every question to the owner can leave things as they are.

    A multi-select question can, with its boxes left unticked; a single-choice one needs an
    option whose label says so. Anything malformed cannot.
    """
    return isinstance(questions, list) and bool(questions) and all(_can_leave_as_is(question) for question in questions)


# Commands of one line run in order; a pipe or a redirection ends the part that names the run.
SEGMENT = re.compile(r"\r?\n|;|&&|\|\|")
TAIL = re.compile(r"\s(?:\||[0-9*]?>{1,2}|<).*$", re.S)
SCRIPT = re.compile(r"\.(?:ps1|psm1|py|sh|bash|js|mjs|cjs|ts|mts|rb|lua)$", re.I)
# Code given inline or on standard input is a new program each time, not a rerun.
INLINE = frozenset({"-", "-c", "-e", "-command", "-encodedcommand", "--eval", "--command"})
PREFIX = re.compile(r"^(?:&|\.|env|\w+=\S*|\$env:\w+=\S*)$", re.I)
INTERPRETERS = frozenset({"pwsh", "powershell", "python", "python3", "py", "node", "bash", "sh", "zsh", "ruby",
                          "deno", "tsx", "ts-node", "lua", "perl"})
# Environment managers that run the rest of the line: `uv run pytest`, `poetry run python x.py`.
WRAPPERS = frozenset({"uv", "uvx", "poetry", "pipenv", "pdm", "hatch", "rye"})
VALUED = frozenset({"--with", "--python", "-p", "--project", "--directory", "--env-file", "--extra", "--group"})
RUNNERS = frozenset({"pytest", "vitest", "jest", "mocha", "ava", "tap", "nox", "tox"})
# A package manager or build tool runs tests only through these subcommands.
SUBCOMMANDS = {"npm": {"test", "t", "run"}, "pnpm": {"test", "t", "run"}, "yarn": {"test", "run"},
               "bun": {"test", "run"}, "dotnet": {"test"}, "go": {"test"}, "cargo": {"test", "nextest"},
               "make": {"test", "check"}, "gradle": {"test", "check"}, "gradlew": {"test", "check"},
               "mvn": {"test", "verify"}, "npx": RUNNERS | {"playwright"}}
TESTING = re.compile(r"test|check|e2e", re.I)
MODULES = frozenset({"pytest", "unittest"})


def _tokens(part):
    tokens = [token.strip("'\"") for token in TAIL.sub("", " " + part).split()]
    while tokens and PREFIX.match(tokens[0]):
        tokens.pop(0)
    return [token for token in tokens if token]


def _program(token):
    name = re.split(r"[\\/]", token)[-1].lower()
    return name[:-4] if name.endswith((".exe", ".cmd", ".bat")) else name


def _short(token):
    parts = [part for part in re.split(r"[\\/]+", token) if part and part != "."]
    return "/".join(parts[-2:]).lower()


def _script(tokens, index):
    """A script by its last two path parts with its arguments, a path argument shortened the same way."""
    return " ".join(_short(token) for token in tokens[index:])


def _run(tokens):
    """The signature of one command's tokens, or None."""
    program = _program(tokens[0])
    if SCRIPT.search(tokens[0]):
        return _script(tokens, 0)
    if program in WRAPPERS:
        rest = tokens[2:] if program != "uvx" and len(tokens) > 1 and tokens[1].lower() == "run" else tokens[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0].lower() in VALUED else rest[1:]
        return _run(rest) if rest else None
    if program in RUNNERS:
        return " ".join([program, *tokens[1:]]).lower()
    if program in SUBCOMMANDS:
        command = tokens[1].lower() if len(tokens) > 1 else ""
        if command not in SUBCOMMANDS[program] or (command == "run" and not TESTING.match(tokens[2] if len(tokens) > 2 else "")):
            return None
        return " ".join([program, *tokens[1:]]).lower()
    if program not in INTERPRETERS:
        return None
    for index, token in enumerate(tokens[1:], 1):
        lowered = token.lower()
        if lowered in INLINE:
            return None
        if lowered == "-m":
            module = tokens[index + 1].lower() if index + 1 < len(tokens) else ""
            return " ".join([module, *tokens[index + 2:]]).lower() if module in MODULES else None
        if SCRIPT.search(token):
            return _script(tokens, index)
    return None


def signature(command):
    """What the first run in a shell command line runs: a script's last two path parts or a test command; else None.

    Text after a heredoc marker is the heredoc's body, not commands.
    """
    if not isinstance(command, str):
        return None
    for part in SEGMENT.split(command[:MAX_COMMAND].split("<<", 1)[0]):
        tokens = _tokens(part)
        found = _run(tokens) if tokens else None
        if found:
            return found
    return None
