"""Public-source adapters. Parse measurements; never execute downloaded code."""
from __future__ import annotations

import email.utils
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from .cache import FetchError
from .core import MAX_BYTES, EvidenceError, effort, identity, loads, number, validate_snapshot

# Endpoints, not a model ranking. A new model needs no code change. New benchmark
# revisions are explicit because changed task sets must not be silently pooled.
SOURCES = {
    "deepswe": {"id": "deepswe", "benchmark": "DeepSWE", "version": "1.1",
                "url": "https://deepswe.datacurve.ai/artifacts/v1.1/leaderboard-live.json",
                "adapter": "deepswe", "revision": 3},
    "cursorbench": {"id": "cursorbench", "benchmark": "CursorBench", "version": "4.1",
                    "url": "https://prod.cursor.com/evals", "adapter": "table", "revision": 6},
    "frontiercode": {"id": "frontiercode", "benchmark": "FrontierCode", "version": "2.0",
                     "url": "https://cognition.com/data/frontier-code-2.0/data.json",
                     "browser_url": "https://cognition.com/frontiercode", "task_count": 132,
                     "adapter": "frontiercode", "revision": 7},
    "terminal-bench": {"id": "terminal-bench", "benchmark": "Terminal-Bench", "version": "4.0",
                       "url": "https://www.tbench.ai/", "adapter": "browser", "revision": 6,
                       "preferred_data": "harbor-public-api"},
    "terminal-bench-4-1": {"id": "terminal-bench-4-1", "benchmark": "Terminal-Bench", "version": "4.1",
                           "url": "https://www.tbench.ai/", "adapter": "browser", "revision": 1,
                           "preferred_data": "harbor-public-api"},
}
for key, tab, label, name in (("qna", "qna", "QnA", "Codebase QnA"),
                              ("tw", "testwriting", "Test Writing", "Test Writing"),
                              ("refactoring", "refactoring", "Refactoring", "Refactoring")):
    sid = "swe-atlas-" + key
    SOURCES[sid] = {"id": sid, "benchmark": "SWE Atlas " + name, "version": "unversioned",
                    "url": "https://labs.scale.com/leaderboard/sweatlas-" + key,
                    "adapter": "atlas", "revision": 3}
    current = sid + "-1-1"
    SOURCES[current] = {"id": current, "benchmark": "SWE Atlas " + name, "version": "1.1",
                        "url": "https://labs.scale.com/leaderboard/swe-atlas?tab=" + tab,
                        "tab_label": label, "adapter": "atlas-unified", "revision": 1}


def snapshot(source: dict, rows: list, updated=None, warnings=None) -> dict:
    return validate_snapshot({"schema_version": 1, "source_id": source["id"],
                              "source_url": source["url"], "benchmark": source["benchmark"],
                              "version": source["version"], "source_updated_at": updated,
                              "warnings": warnings or [], "rows": rows})


def base_row(model, reasoning, harness, subset="all", metric="resolve_rate"):
    return {"model": model, "effort": reasoning, "harness": harness,
            "subset": subset, "metric": metric, "protocol": "publisher-default",
            "score_low": None, "score_high": None, "evaluated_at": None}


def deepswe(source: dict, body: str) -> dict:
    data = loads(body)
    if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
        raise EvidenceError("DeepSWE: expected rows array")
    rows = []
    for item in data["rows"]:
        if not isinstance(item, dict):
            raise EvidenceError("DeepSWE: malformed row")
        row = base_row(item.get("model"), item.get("reasoning_effort"), item.get("harness"),
                       metric="pass_at_1")
        # pass_at_4 is not an alternative spelling of pass_at_1.
        row.update(score=item.get("pass_at_1"), score_low=item.get("ci_lo"),
                   score_high=item.get("ci_hi"), cost_usd=item.get("mean_cost_usd"),
                   output_tokens=item.get("mean_output_tokens"),
                   duration_seconds=item.get("mean_duration_seconds"), steps=item.get("mean_agent_steps"),
                   cost_basis=item.get("cost_basis") or "publisher API pricing; date not specified",
                   sample_count=item.get("n_attempted"), task_count=item.get("n_tasks_attempted"),
                   configuration=item.get("config"), ci_method=item.get("ci_method"),
                   token_details={k: v for k, v in item.items() if k.startswith("mean_")
                                  and ("tokens" in k or k == "mean_compute_units")},
                   protocol="scored-attempts; provider/verifier/network errors excluded")
        rows.append(row)
    return snapshot(source, rows, data.get("generated_at"),
                    ["Costs use the artifact's published tariff, not subscription quota.",
                     "Harness version and per-row evaluation date are not supplied."])


def frontiercode(source: dict, body: str) -> dict:
    data = loads(body)
    if not isinstance(data, dict) or data.get("subsets") != {"main": source["task_count"]}:
        raise EvidenceError("FrontierCode: unexpected suite or task count")
    models, harness, efforts, scores = (data.get(key) for key in ("models", "harness", "efforts", "data"))
    if (not isinstance(models, list) or not models or any(not isinstance(model, str) for model in models)
            or len(set(models)) != len(models)
            or any(not isinstance(index, dict) or set(index) != set(models) for index in (harness, efforts, scores))):
        raise EvidenceError("FrontierCode: incomplete or ambiguous model inventory")
    rows = []
    for model in models:
        levels, by_effort = efforts[model], scores[model]
        if (not isinstance(levels, list) or not levels or any(not isinstance(level, str) for level in levels)
                or not isinstance(by_effort, dict) or len(set(levels)) != len(levels) or set(levels) != set(by_effort)):
            raise EvidenceError("FrontierCode: incomplete or ambiguous effort inventory")
        for level in levels:
            subsets = by_effort[level]
            if not isinstance(subsets, dict) or set(subsets) != {"main"} or not isinstance(subsets["main"], dict):
                raise EvidenceError("FrontierCode: expected measurements of the main suite")
            measured = subsets["main"]
            row = base_row(model, None if level == "na" else level, harness[model], metric="mergeability")
            row.update(score=measured.get("new_score"), task_count=source["task_count"],
                       cost_usd=number(measured.get("cost"), "cost"),
                       output_tokens=number(measured.get("tokens"), "tokens"),
                       cost_basis="published API cost per rollout; not subscription quota",
                       protocol="publisher-json; harness version and evaluation budget unspecified",
                       published_rates={"pass_rate": number(measured.get("correct"), "correct", upper=1),
                                        "flag_rate": number(measured.get("flagged_rate"), "flagged_rate", upper=1)})
            rows.append(row)
    return snapshot(source, rows, warnings=["Per-row evaluation dates and confidence intervals are not supplied."])


class Page(HTMLParser):
    """Small HTML reader for visible text and tables; excludes executable data."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.tables = [], []
        self.skip = 0
        self.table = self.row = self.cell = None
        self.headings, self.heading = [], None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1
        if self.skip:
            return
        if tag in ("p", "div", "h1", "h2", "h3", "li", "tr", "br"):
            self.parts.append("\n")
        if tag == "h1":
            self.heading = []
        if tag == "table":
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ("th", "td") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag == "h1" and self.heading is not None:
            self.headings.append(" ".join("".join(self.heading).split()))
            self.heading = None
        if tag in ("th", "td") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None
        self.parts.append(" " if tag in ("span", "td", "th") else "\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
            if self.heading is not None:
                self.heading.append(data)
            if self.cell is not None:
                self.cell.append(data)

    @property
    def visible(self):
        return visible_text(self.parts)


def visible_text(parts):
    return "\n".join(" ".join(line.split()) for line in "".join(parts).splitlines() if line.strip())


def parse_page(body: str) -> Page:
    page = Page()
    page.feed(body)
    return page


class AtlasTabPage(Page):
    """Find the selected tab and read only its linked, active score panel."""

    def __init__(self):
        super().__init__()
        self.tabs, self.panels = [], []
        self.tab = self.panel = None
        self.panel_depth = 0

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if self.skip:
            return
        fields = dict(attrs)
        if tag == "button" and fields.get("role") == "tab" and fields.get("aria-selected") == "true":
            self.tab = fields.get("id"), fields.get("aria-controls"), len(self.parts)
        if tag == "div":
            if self.panel_depth:
                self.panel_depth += 1
            elif fields.get("role") == "tabpanel" and fields.get("data-state") == "active" and "hidden" not in fields:
                self.panel_depth = 1
                self.panel = fields.get("id"), fields.get("aria-labelledby"), len(self.parts)

    def handle_endtag(self, tag):
        if not self.skip and self.tab and tag == "button":
            tab_id, panel_id, start = self.tab
            self.tabs.append((tab_id, panel_id, " ".join("".join(self.parts[start:]).split())))
            self.tab = None
        if not self.skip and self.panel_depth and tag == "div":
            self.panel_depth -= 1
            if not self.panel_depth:
                panel_id, tab_id, start = self.panel
                self.panels.append((panel_id, tab_id, visible_text(self.parts[start:])))
                self.panel = None
        super().handle_endtag(tag)

    def selected_text(self, label):
        if self.headings != ["SWE Atlas"] or len(self.tabs) != 1 or len(self.panels) != 1:
            raise EvidenceError("SWE Atlas: expected one selected tab and one active panel")
        tab_id, panel_id, selected = self.tabs[0]
        observed_panel_id, observed_tab_id, content = self.panels[0]
        if not (tab_id and panel_id and selected == label and (tab_id, panel_id) == (observed_tab_id, observed_panel_id)):
            raise EvidenceError("SWE Atlas: selected tab does not match the requested lane")
        return content


def quantity(value: str):
    value = value.strip().replace(",", "").replace("$", "")
    if value in ("", "—", "-", "N/A", "n/a"):
        return None
    found = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([kKmMbB]?)", value)
    if not found:
        raise EvidenceError("unrecognized numeric cell")
    return float(found[1]) * {"": 1, "k": 1000, "m": 1000000, "b": 1000000000}[found[2].lower()]


def score_measurement(value: str):
    """Preserve a published percentage interval; never discard its uncertainty."""
    if value.strip() in ("", "—", "-", "N/A", "n/a"):
        return None, None, None
    found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%(?:\s*±\s*(\d+(?:\.\d+)?)\s*%)?\s*", value)
    if not found:
        raise EvidenceError("score and confidence width must have explicit percentage units")
    score = number(float(found[1]) / 100, "score", upper=1)
    if found[2] is None:
        return score, None, None
    width = number(float(found[2]) / 100, "confidence width", upper=1)
    return score, max(0, score - width), min(1, score + width)


def table_header(label):
    return " ".join(label.lower().replace("▼", "").replace("▲", "").split())


EFFORT_SUFFIX = re.compile(r"(?:\s+|\[|\()(extra high|xhigh|max|high|medium|low|minimal|none)\s*[\])]?\*?$", re.I)


def split_model(label: str):
    label = label.strip()
    match = EFFORT_SUFFIX.search(label)
    return (label[:match.start()].strip(), effort(match[1])) if match else (label, None)


# FrontierCode renders the effort in its own element after the name, so the
# cell's plain text glues them: "Opus 5.5max". A level is split off a digit or a
# space only; a name ending in letters ("...Flow") is never cut into an effort.
# "na" is the publisher's not-applicable marker: unknown, not a level.
FRONTIER_EFFORT = re.compile(r"(?:(?<=\d)|\s+)(xhigh|max|high|medium|low|minimal|none|na)$", re.I)
FRONTIER_COLUMNS = {"model", "harness", "score", "pass_rate", "flag_rate", "cost_usd", "output_tokens"}


def split_frontier_model(label: str):
    label = label.strip()
    match = FRONTIER_EFFORT.search(label)
    if not match:
        return label, None
    level = match[1].lower()
    return label[:match.start()].strip(), None if level == "na" else effort(level)


def percentage(value: str, field: str):
    if value.strip() in ("", "—", "-", "N/A", "n/a"):
        return None
    found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%\s*", value)
    if not found:
        raise EvidenceError(field + " must have an explicit percentage unit")
    return number(float(found[1]) / 100, field, upper=1)


def parse_tables(source: dict, tables: list, *, subset="all") -> list:
    aliases = {"model": "model", "agent": "harness", "harness": "harness",
               "effort": "effort", "reasoning effort": "effort", "score": "score",
               "resolution rate": "score", "mergeability": "score", "merge rate": "score",
               "cost": "cost_usd", "avg cost": "cost_usd", "avg cost / task": "cost_usd",
               "cost per task": "cost_usd", "tokens": "reported_tokens", "steps": "steps"}
    if source["id"] == "frontiercode":
        aliases.update({"cost / rollout": "cost_usd", "output tokens": "output_tokens",
                        "pass rate": "pass_rate", "flag rate": "flag_rate"})
    if not isinstance(tables, list):
        raise EvidenceError("tables must be an array")
    rows = []
    seen = set()
    for table in tables:
        if not isinstance(table, list) or any(not isinstance(cells, list) or any(not isinstance(c, str) for c in cells) for cells in table):
            raise EvidenceError("malformed table cells")
        if not table:
            continue
        header = {}
        for i, label in enumerate(table[0]):
            label = table_header(label)
            if source["id"] == "cursorbench":
                # HTTP includes both responsive labels; rendered DOM includes
                # one. Recognize the publisher's per-task labels in either form.
                match = re.fullmatch(r"(cost|tokens|steps)\s*(?:\1\s*)?/\s*task", label)
                if match:
                    label = match[1]
            field = aliases.get(label)
            if field is not None:
                if field in header:
                    raise EvidenceError("ambiguous duplicate leaderboard columns")
                header[field] = i
        if "model" not in header or "score" not in header:
            continue
        if source["id"] == "cursorbench" and not {"cost_usd", "reported_tokens", "steps"} <= header.keys():
            raise EvidenceError("CursorBench: expected cost, tokens and steps columns; source layout changed")
        if source["id"] == "frontiercode" and not FRONTIER_COLUMNS <= header.keys():
            raise EvidenceError("FrontierCode: expected model, harness, score, pass rate, flag rate, "
                                "cost / rollout and output tokens columns; source layout changed")
        for cells in table[1:]:
            if len(cells) != len(table[0]):
                raise EvidenceError("leaderboard table row width changed")
            label = cells[header["model"]]
            if not label.strip():
                continue
            model, reasoning = (split_frontier_model if source["id"] == "frontiercode" else split_model)(label)
            if "effort" in header:
                reasoning = effort(cells[header["effort"]])
            default_harness = "Cursor" if source["id"] == "cursorbench" else "publisher-harness-unspecified"
            harness = cells[header["harness"]] if "harness" in header else default_harness
            metric = {"FrontierCode": "mergeability", "CursorBench": "task_score",
                      "Terminal-Bench": "accuracy"}.get(source["benchmark"], "resolve_rate")
            row = base_row(model, reasoning, harness, subset, metric=metric)
            row["score"], row["score_low"], row["score_high"] = score_measurement(cells[header["score"]])
            for key in ("cost_usd", "reported_tokens", "output_tokens", "steps"):
                row[key] = quantity(cells[header[key]]) if key in header else None
            row["cost_basis"] = "published API cost per task; not subscription quota"
            if source["id"] == "frontiercode":
                row["cost_basis"] = "published API cost per rollout; not subscription quota"
                # Published beside the score and kept with the row, like other
                # sources' detail fields; neither rate is a comparison axis.
                row["published_rates"] = {key: percentage(cells[header[key]], key)
                                          for key in ("pass_rate", "flag_rate")}
            elif source["benchmark"] == "Terminal-Bench":
                # The publisher's board schema binds these columns to run totals,
                # just as the preferred API does. Without comparable trial counts
                # they cannot become per-task cost limits or Pareto expense axes.
                row["aggregate_usage"] = {
                    target: number(row[field], target)
                    for field, target in (("cost_usd", "total_cost_usd"), ("reported_tokens", "total_tokens"))
                    if row[field] is not None}
                row["cost_usd"] = row["reported_tokens"] = None
                row["cost_basis"] = None
            row["protocol"] = "publisher-table; harness version and evaluation budget not supplied"
            # Responsive copies of the same table are common. Reject conflicting duplicates.
            key = (model, reasoning, harness, subset)
            if key in seen:
                previous = next(r for r in rows if (r["model"], r["effort"], r["harness"], r["subset"]) == key)
                if previous != row:
                    raise EvidenceError("conflicting duplicate leaderboard row")
                continue
            rows.append(row)
            seen.add(key)
    if not rows:
        raise EvidenceError("no supported leaderboard table; page may require a browser or adapter update")
    return rows


def table_snapshot(source, body):
    page = parse_page(body)
    heading_identity(source, page.headings[0] if page.headings else "")
    return snapshot(source, parse_tables(source, page.tables), warnings=[
        "Small score differences may be noise; uncertainty intervals are preserved where published.",
        "Tokens column semantics are unspecified; stored as reported_tokens, not output or total tokens.",
        "Source does not supply per-row evaluation dates or a machine-readable revision timestamp."])


def atlas(source, body):
    tab_label = source.get("tab_label")
    if tab_label:
        page = AtlasTabPage()
        page.feed(body)
        content = page.selected_text(tab_label)
    else:
        content = parse_page(body).visible
    if "Performance Comparison" not in content:
        raise EvidenceError("SWE Atlas leaderboard section not found")
    section = content.split("Performance Comparison", 1)[1].split("Legend", 1)[0]
    pattern = re.compile(r"(?:^|\n)(\d+)\s*\n(.+?)\s*\n(?:NEW\s*\n)?(\d+(?:\.\d+)?)\s*±\s*(\d+(?:\.\d+)?)", re.S)
    matches = list(pattern.finditer(section))
    if tab_label and [match[1] for match in matches] != re.findall(r"(?m)^\d+$", section):
        raise EvidenceError("SWE Atlas: incomplete score rows in the selected tab")
    rows = []
    for match in matches:
        label = " ".join(match[2].split())
        score, ci = float(match[3]) / 100, float(match[4]) / 100
        if tab_label:
            model_and_harness, reasoning = split_model(label)
            match_harness = re.fullmatch(r"(.+) \(([^()]+)\)", model_and_harness)
            if not match_harness:
                raise EvidenceError("SWE Atlas: expected model and harness in the selected tab")
            model, harness = match_harness.groups()
        else:
            scaffold = re.search(r"\((Claude Code|Codex|Mini-SWE-Agent)\)", label, re.I)
            harness = scaffold[1] if scaffold else "publisher-harness-unspecified"
            model, reasoning = split_model(label.replace(scaffold[0], "") if scaffold else label)
        row = base_row(model, reasoning, harness, metric="strict_task_resolve_rate")
        row.update(score=score, score_low=max(0, score - ci), score_high=min(1, score + ci),
                   protocol=("publisher-unified-table; per-row step budget and harness version unverified" if tab_label
                             else "publisher-table; per-row step budget and harness version unverified"))
        rows.append(row)
    return snapshot(source, rows, warnings=[
        "Quality-only evidence: the leaderboard does not publish comparable per-task costs.",
        ("SWE Atlas 1.1 uses the unified leaderboard and revised grading."
         if tab_label else "Unversioned leaderboard; comparisons are confined to this snapshot and harness."),
        "Missing effort remains unknown and is never mapped to a client's default."])


def refused_redirect(response, reason):
    # urllib closes the response after redirect_request returns. Raising here
    # leaves that job to the handler that refused the redirect.
    if response is not None:
        response.close()
    return FetchError(reason)


class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if new.scheme != "https" or new.netloc != old.netloc:
            raise refused_redirect(fp, "cross-origin redirect refused; update the source definition")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def retry_delay(value):
    if not value:
        return 0
    try:
        delay = float(value)
        return min(86400, max(0, delay)) if math.isfinite(delay) else 0
    except ValueError:
        try:
            return min(86400, max(0, email.utils.parsedate_to_datetime(value).timestamp() - time.time()))
        except (ValueError, TypeError, OverflowError):
            return 0


def needs_browser(source):
    """Whether only the optional browser adapter can acquire this source."""
    return source["adapter"] == "browser" and source.get("preferred_data") is None


class Fetcher:
    def __init__(self, *, browser=False, timeout=15):
        number(timeout, "source timeout", upper=300)
        if timeout <= 0:
            raise EvidenceError("source timeout must be positive")
        self.browser, self.timeout = browser, timeout

    def __call__(self, source, validators):
        if source.get("preferred_data") == "harbor-public-api":
            from .terminal_hub import ENDPOINT, HubUnavailable, fetch_snapshot
            started = time.monotonic()
            try:
                return fetch_snapshot(source, timeout=self.timeout), {}
            except HubUnavailable as exc:
                # No fallback on malformed/version-mismatched JSON, other client
                # errors or Retry-After. Browser access remains opt-in.
                if not self.browser or exc.retry_after:
                    raise
                remaining = self.timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise FetchError("terminal_hub_deadline_exceeded") from exc
                result = Fetcher(browser=True, timeout=remaining).browser_snapshot(source)
                result["warnings"].append("Preferred public API unavailable: " + str(exc))
                result["acquisition"] = {"kind": "browser_fallback", "url": source["url"],
                                         "preferred_url": ENDPOINT, "preferred_error": str(exc)}
                return result, {}
        if source["adapter"] == "browser":
            if not self.browser:
                raise FetchError("browser_disabled: this source needs the optional browser adapter")
            return self.browser_snapshot(source), {}
        headers = {"Accept": "application/json,text/html,text/markdown",
                   "User-Agent": "assay-benchmark-evidence/1"}
        for field, header in (("etag", "If-None-Match"), ("last_modified", "If-Modified-Since")):
            value = validators.get(field)
            if isinstance(value, str) and not any(c in value for c in "\r\n"):
                headers[header] = value
        request = urllib.request.Request(source["url"], headers=headers)
        try:
            with urllib.request.build_opener(SameHostRedirect()).open(request, timeout=self.timeout) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise FetchError("source response exceeds size limit")
                body = body.decode("utf-8")
                result = {"etag": response.headers.get("ETag"),
                          "last_modified": response.headers.get("Last-Modified")}
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 304:
                return None, validators
            raise FetchError(f"source returned HTTP {exc.code}", retry_delay(exc.headers.get("Retry-After"))) from exc
        except (urllib.error.URLError, OSError, UnicodeError) as exc:
            raise FetchError("source transport failed: " + type(exc).__name__) from exc
        if source["adapter"] == "guide":
            from .guides import guide_snapshot
            return guide_snapshot(source, body), result
        parser = {"deepswe": deepswe, "frontiercode": frontiercode, "table": table_snapshot,
                  "atlas": atlas, "atlas-unified": atlas}[source["adapter"]]
        try:
            if source["adapter"] == "atlas":
                page = parse_page(body)
                heading_identity(source, page.headings[0] if page.headings else "")
            return parser(source, body), result
        except EvidenceError:
            if not self.browser or source["adapter"] in {"deepswe", "atlas-unified"}:
                raise
            return self.browser_snapshot(source), {}

    def browser_snapshot(self, source):
        from .browser import capture
        if "browser_url" in source:
            browser_source = {**source, "url": source["browser_url"]}
            result = captured_snapshot(source, capture(browser_source, timeout=self.timeout))
            result["acquisition"] = {"kind": "browser_fallback", "url": browser_source["url"],
                                     "preferred_url": source["url"]}
            return result
        return captured_snapshot(source, capture(source, timeout=self.timeout))


def heading_identity(source, heading, *, selected_version=None):
    heading = " ".join(heading.split())
    if source["version"] == "unversioned":
        if identity(heading) != identity(source["benchmark"]):
            raise FetchError("benchmark_identity_changed")
        return
    expected = source["benchmark"] + " " + source["version"]
    if heading.casefold() in (expected.casefold(), (expected + " Leaderboard").casefold()):
        return
    if (source["id"] == "frontiercode" and heading.casefold() == "frontiercode leaderboard"
            and selected_version == expected):
        return
    if (source["benchmark"] == "Terminal-Bench" and heading.casefold() == "terminal-bench"
            and selected_version == expected):
        return
    raise FetchError("benchmark_revision_absent_or_changed")


def frontier_model_coverage(source, capture, rows):
    """Prove the all-levels table lists every published model, not a filtered subset.

    The best-mode view (one row per model) and the page's published model count
    must both name exactly the models the captured rows name.
    """
    count = capture.get("published_models")
    views = capture.get("views")
    best = views.get("best_reasoning_mode") if isinstance(views, dict) else None
    if type(count) is not int or count < 1 or not isinstance(best, list):
        raise FetchError("browser_capture_missing_model_coverage")
    best_models = {row["model"] for row in parse_tables(source, [best])}
    all_models = {row["model"] for row in rows}
    if best_models != all_models or len(all_models) != count:
        raise FetchError(f"browser_capture_incomplete_models: {len(all_models)} in all reasoning levels, "
                         f"{len(best_models)} in best reasoning mode, {count} published")


def captured_snapshot(source, capture):
    if not isinstance(capture, dict) or not isinstance(capture.get("identity"), dict):
        raise FetchError("browser_capture_missing_identity")
    proof = capture["identity"]
    if not isinstance(proof.get("heading"), str):
        raise FetchError("browser_capture_missing_heading")
    heading_identity(source, proof["heading"], selected_version=proof.get("selected_version"))
    if source["adapter"] == "atlas":
        if not isinstance(capture.get("html"), str):
            raise FetchError("browser_capture_missing_html")
        return atlas(source, capture["html"])
    parts = capture.get("parts")
    expected = {"all"}
    if not isinstance(parts, list) or len(parts) != len(expected):
        raise FetchError("browser_capture_missing_subsets")
    if any(not isinstance(p, dict) for p in parts):
        raise FetchError("browser_capture_invalid_parts")
    if {p.get("subset") for p in parts} != expected:
        raise FetchError("browser_capture_invalid_subsets")
    rows = []
    for part in parts:
        if part.get("identity") != proof or part.get("observed_subset") != part["subset"]:
            raise FetchError("browser_capture_dataset_identity_mismatch")
        tables = part.get("tables")
        if not isinstance(tables, list) or len(tables) != 1:
            raise FetchError("browser_capture_ambiguous_table")
        rows.extend(parse_tables(source, tables, subset=part["subset"]))
    warnings = [
        "Rendered-table acquisition; publisher layout and selectors may change.",
        "No per-row evaluation dates; API costs are not subscription-quota measurements."]
    if source["id"] == "frontiercode":
        frontier_model_coverage(source, capture, rows)
        warnings += ["Pass and flag rates are kept in published_rates as published context, not comparison axes.",
                     "An effort marked na or not shown stays unknown."]
    if source["id"] == "terminal-bench":
        warnings.append("Aggregate run cost/tokens are retained in aggregate_usage, not compared as per-task expenses.")
    return snapshot(source, rows, warnings=warnings)
