"""Source notes for the Codex Apps web tool, including calls inside Code Mode."""
from __future__ import annotations

import re

from .patches import failed

TOOL = "mcp__codex_apps__search_service_web_run"
SEARCH = ("system2_search_query", "literature_search_query", "image_query")
PAGE = ("open", "find", "click")
HEADER = re.compile(r"^【turn[^】\n]{1,100}】 [^\n]*; Total lines: (\d{1,9})\s*$")
LINE = re.compile(r"^L(\d{1,9}):")


def _has(data, keys, field):
    return any(isinstance(rows := data.get(k), list) and any(
        isinstance(row, dict) and isinstance(row.get(field), str) and row[field].strip() for row in rows
    ) for k in keys)


def requested(data, rules):
    return ((rules.search_note and _has(data, SEARCH, "q"))
            or ((rules.fetch_note or rules.truncation_note) and _has(data, PAGE, "ref_id")))


def _excerpt(text):
    """Look only for a numbered gap in a declared page. Never infer completeness."""
    total = expected = 0
    for line in text.splitlines():
        if match := HEADER.match(line):
            if 0 < expected < total:
                return True
            total, expected = int(match[1]), 0
        elif total and (match := LINE.match(line)):
            number = int(match[1])
            if expected < number < total:
                return True
            expected = max(expected, number + 1)
    return 0 < expected < total


def feedback(record, data, result, rules):
    if not isinstance(result, dict) or failed(result):
        return ""
    blocks = result.get("content")
    if not isinstance(blocks, list):
        return ""
    texts = [b["text"] for b in blocks if isinstance(b, dict) and b.get("type") == "text"
             and isinstance(b.get("text"), str) and b["text"].strip()]
    if not texts:
        return ""
    notes = []
    if rules.search_note and not record.get("web_search") and _has(data, SEARCH, "q"):
        notes.append("Search listings are leads. Label any snippet you rely on and check the original "
                     "if it could change the conclusion.")
        record["web_search"] = True
    if _has(data, PAGE, "ref_id"):
        if rules.truncation_note and not record.get("web_excerpt") and any(map(_excerpt, texts)):
            notes.append("The numbered output omits lines. Check any missing passage that matters or narrow the claim.")
            record["web_excerpt"] = True
        if rules.fetch_note and not record.get("web_page"):
            notes.append("Use only passages visible to you. A summary or a longer result inside a wrapper "
                         "cannot support a claim that you read the whole page.")
            record["web_page"] = True
    return "Assay source check: " + " ".join(notes) if notes else ""
