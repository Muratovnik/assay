"""Local diagnostics for a project that assigns reviews to changed plans."""
from __future__ import annotations

from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import subprocess

from runtime import gate, reports, review_events
from runtime.decisions import Revision


def _git(root, *args, data=b""):
    # A caller inside a Git hook may have a different index and repository.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", "-C", root, *args],
        input=data, capture_output=True, check=True, timeout=15, env=env,
    ).stdout


def _changes(config):
    root = Path(config["repository"])
    folder = config["plans"]
    if (not root.is_absolute() or not isinstance(folder, str) or "\\" in folder
            or any(part in ("", ".", "..") for part in folder.split("/"))):
        raise ValueError("invalid project rule")
    if _git(root, "rev-parse", "--show-prefix").strip():
        raise ValueError("expected repository root")
    base, tip = config["base"], config["candidate"]
    commits = (base, tip)
    if not all(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", oid) for oid in commits):
        raise ValueError("expected full commit IDs")
    types = _git(root, "cat-file", "--batch-check", data=("\n".join(commits) + "\n").encode())
    if [line.split()[:2] for line in types.decode().splitlines()] != [[oid, "commit"] for oid in commits]:
        raise ValueError("unavailable commit")
    # Treat a rename as a new destination, including moves from outside the rule.
    records = _git(root, "diff-tree", "-r", "--raw", "--no-abbrev", "--no-renames",
                   "--no-ext-diff", "--no-textconv", "--diff-filter=AMT", "-z", base, tip, "--", folder)
    changes = {}
    if records:
        if not records.endswith(b"\0"):
            raise ValueError("incomplete tree comparison")
        fields = records[:-1].split(b"\0")
        for header, path in zip(fields[::2], fields[1::2], strict=True):
            _, mode, _, oid, _ = header.decode().split()
            name = path.decode()
            if name.lower().endswith(".md"):
                changes[name] = oid if mode in ("100644", "100755") else None
    return root, changes


def _document(root, oid):
    if not oid or int(_git(root, "cat-file", "-s", oid)) > gate.MAX_INPUT:
        raise ValueError("unsupported plan")
    blob = _git(root, "cat-file", "blob", oid)
    if not blob.decode().strip() or b"\0" in blob:
        raise ValueError("invalid plan text")
    return hashlib.sha256(blob).hexdigest()


def inspect_plans(config, client, directory, *, decisions=(), read=None):
    """Derive the inventory before consulting the local store. Never certify content."""
    if set(config) != {"repository", "base", "candidate", "plans", "job_id", "session_id"}:
        raise ValueError("unexpected receiver inputs")
    root, changes = _changes(config)
    jobs = config["job_id"]
    if isinstance(jobs, str):
        jobs = dict.fromkeys(changes, jobs)
    if not isinstance(jobs, dict) or not all(isinstance(v, str) for v in jobs.values()):
        raise ValueError("invalid assignments")
    counts = Counter(jobs.values())
    items = []
    for path, oid in changes.items():
        job = jobs.get(path)
        item = {"path": path, "status": "unknown", "open": None}
        items.append(item)
        try:
            item["digest"] = _document(root, oid)
        except (ValueError, OSError, subprocess.SubprocessError):
            item["reason"] = "plan text unavailable or unsupported"
            continue
        if not job or counts[job] != 1:
            item["reason"] = "missing or ambiguous assignment"
        elif not directory:
            item["reason"] = "observations disabled or store unavailable"
        else:
            result = review_events.read(directory, client=client, session_id=config["session_id"],
                                        job_id=job, digest=item["digest"])
            item.update(status=result["status"], reason=result["reason"])
            if result["status"] == "observed":
                item["review_version"] = f"{item['digest']}:{result['revision']}"
                review = Revision(f"{client}:{config['session_id']}:{job}", item["review_version"])
                item["open"] = reports.outstanding(result["notices"], review=review, decisions=decisions, read=read)
    status = "observed" if all(item["status"] == "observed" for item in items) else "unknown"
    return {"status": status if items else "not_applicable", "candidate": config["candidate"],
            "acceptance": "unknown", "plans": items}
