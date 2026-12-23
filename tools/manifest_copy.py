"""Save or reconstruct the revision-owned part of an installed plugin tree.

By default a local Git ref keeps the exact commit reachable. Only differing
files need a second copy. A standalone snapshot carries every installed file
on the revision's list. Both formats exclude foreign paths, including nested
repositories. Restore always builds a new directory for inspection.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from collections.abc import Iterator
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import subprocess
import sys
import tempfile
from time import sleep
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
TREE = "tree"
REPORT = "manifest.json"
REF_PREFIX = "refs/assay/rollback/"
# A hook can point Git at its own repository even with an explicit -C.
GIT_REDIRECTS = {
    "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_QUARANTINE_PATH", "GIT_NAMESPACE", "GIT_SHALLOW_FILE",
}
# A gitlink (160000) names another repository's commit.
FILE_MODES = {"100644", "100755", "120000"}


class UnusableInput(Exception):
    """The snapshot or one of its inputs cannot support a safe rollback."""


def blob_id(data: bytes, width: int = 40) -> str:
    digest = hashlib.sha256() if width == 64 else hashlib.sha1()
    digest.update(b"blob %d\0" % len(data))
    digest.update(data)
    return digest.hexdigest()


def linked(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0)
                                     & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def git(repository: Path, *arguments: str, payload: bytes = b"") -> bytes:
    # A missing object must fail locally, even in a partial clone.
    command = ["git", "-C", str(repository), "--no-replace-objects", "-c", "protocol.allow=never", *arguments]
    env = {key: value for key, value in os.environ.items() if key not in GIT_REDIRECTS}
    env["GIT_NO_LAZY_FETCH"] = "1"
    completed = subprocess.run(command, input=payload, capture_output=True, env=env)
    if completed.returncode:
        reason = completed.stderr.decode("utf-8", "replace").strip().splitlines()
        raise UnusableInput(f"git {arguments[0]}: {reason[-1] if reason else 'failed'}")
    return completed.stdout


def revision_manifest(repository: Path, revision: str) -> tuple[str, dict[str, tuple[str, str]]]:
    """The full commit id and {path: (mode, blob id)} of every file it tracks."""
    commit = git(repository, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").decode().strip()
    listing = git(repository, "ls-tree", "-r", "-z", "--full-tree", commit)
    entries = {}
    for record in listing.decode("utf-8", "surrogateescape").split("\0"):
        if record:
            header, path = record.split("\t", 1)
            mode, kind, object_id = header.split()
            if kind == "blob" and mode in FILE_MODES:
                entries[path] = (mode, object_id)
    if not entries:
        raise UnusableInput(f"revision {commit[:12]} tracks no files")
    return commit, entries


def read_blobs(repository: Path, objects: set[str]) -> dict[str, bytes]:
    """Check the actual contents, not just the presence of an object name."""
    request = "".join(oid + "\n" for oid in objects).encode("ascii")
    stream = io.BytesIO(git(repository, "cat-file", "--batch", payload=request))
    blobs = {}
    for oid in objects:
        header = stream.readline().split()
        if len(header) != 3 or header[:2] != [oid.encode(), b"blob"]:
            raise UnusableInput(f"unavailable Git blob {oid}")
        data = stream.read(int(header[2]))
        if stream.read(1) != b"\n" or blob_id(data, len(oid)) != oid:
            raise UnusableInput(f"corrupt Git blob {oid}")
        blobs[oid] = data
    return blobs


def check_path(name: str) -> None:
    if not isinstance(name, str) or "\\" in name or ":" in name or "\0" in name:
        raise UnusableInput(f"unsafe snapshot path: {name!r}")
    for part in name.split("/"):
        reserved = os.path.isreserved(part) if hasattr(os.path, "isreserved") else PureWindowsPath(part).is_reserved()
        if part.lower() in ("", ".", "..", ".git") or part.endswith((" ", ".")) or reserved:
            raise UnusableInput(f"unsafe snapshot path: {name!r}")


def check_parents(root: Path, name: str) -> None:
    # Checking only the leaf would follow a directory link in place of a package.
    parent = root
    for part in name.split("/")[:-1]:
        parent /= part
        if os.path.lexists(parent) and linked(parent):
            raise UnusableInput(f"linked directory in snapshot path: {parent}")


@contextmanager
def new_directory(output: Path, source: Path) -> Iterator[Path]:
    if os.path.lexists(output):
        raise UnusableInput(f"output already exists: {output}")
    output = output.resolve()
    if output.is_relative_to(source.resolve()):
        raise UnusableInput(f"output must lie outside {source}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "ready"
        staging.mkdir(mode=0o700)
        yield staging
        # Windows can refuse a directory rename while a newly written file
        # is open. Retry only the rename, never replace an intervening tree.
        for delay in (0.01, 0.05, 0.1, 0.25, 0.5, None):
            if os.path.lexists(output):
                raise UnusableInput(f"output already exists: {output}")
            try:
                staging.rename(output)
                break
            except PermissionError as error:
                if delay is None or getattr(error, "winerror", None) not in (5, 32):
                    raise
                sleep(delay)


def unlisted_paths(source: Path, manifest: dict[str, tuple[str, str]]) -> list[dict[str, object]]:
    """Every path in source the manifest does not name, a foreign directory once."""
    listed = set(manifest)
    holders = {parent.as_posix() for name in listed for parent in PurePosixPath(name).parents}
    found: list[dict[str, object]] = []
    for current, directories, files in os.walk(source, followlinks=False):
        base = Path(current)
        kept = []
        for name in sorted(directories):
            path = base / name
            relative = path.relative_to(source).as_posix()
            if relative in listed:
                continue  # a tracked link to a directory; the copy step records it
            if linked(path) or relative not in holders:
                count = 0 if linked(path) else sum(len(names) for _, _, names in os.walk(path, followlinks=False))
                found.append({"path": relative + "/", "files": count, "link": linked(path)})
            else:
                kept.append(name)
        directories[:] = kept
        for name in sorted(files):
            relative = (base / name).relative_to(source).as_posix()
            if relative not in listed:
                found.append({"path": relative, "files": 1, "link": linked(base / name)})
    return found


def installed_file(source: Path, relative: str) -> tuple[os.stat_result, bytes | str] | None:
    """The status and content of a listed path, a link's target as text. None when it is missing."""
    check_path(relative)
    check_parents(source, relative)
    path = source / relative
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if linked(path):
        return info, os.readlink(path)
    if not stat.S_ISREG(info.st_mode):
        raise UnusableInput(f"expected a file or link: {path}")
    return info, path.read_bytes()


def tree_differences(repository: Path, revision: str, source: Path) -> tuple[str, list[str]]:
    """The full commit id and each path where source differs from it.

    Git runs only in repository. In source even `git status` or `git diff` can rewrite
    the index, and a client that fingerprints the installed tree then withdraws trust.
    The tree's own Git metadata is not compared.
    """
    if not source.is_dir() or linked(source):
        raise UnusableInput(f"installed tree is not a plain directory: {source}")
    commit, manifest = revision_manifest(repository, revision)
    differences = []
    for relative, (mode, expected) in sorted(manifest.items()):
        found = installed_file(source, relative)
        if found is None:
            differences.append(f"missing: {relative}")
            continue
        content = found[1]
        if isinstance(content, str):
            same = mode == "120000" and blob_id(os.fsencode(content.replace(os.sep, "/")), len(expected)) == expected
        else:
            same = blob_id(content, len(expected)) == expected
        if not same:
            differences.append(f"changed: {relative}")
    differences.extend(f"not in the revision: {entry['path']}" for entry in unlisted_paths(source, manifest)
                       if entry["path"] not in (".git", ".git/"))
    return commit, differences


def pin_commit(repository: Path, source: Path, commit: str, objects: set[str]) -> str:
    # A ref cannot keep borrowed objects alive in the lending repository.
    locations = git(repository, "rev-parse", "--path-format=absolute", "--git-common-dir",
                    "--git-dir", "--git-path", "objects").splitlines()
    common, worktree, objects_dir = (Path(os.fsdecode(line)).resolve() for line in locations)
    if any(path.is_relative_to(source) for path in (repository.resolve(), common, worktree, objects_dir)):
        raise UnusableInput("Git storage is inside the installation being replaced")
    if os.path.lexists(objects_dir / "info" / "alternates"):
        raise UnusableInput("repository borrows objects from another store")
    read_blobs(repository, objects)
    ref = REF_PREFIX + uuid4().hex
    git(repository, "update-ref", "--no-deref", ref, commit, "0" * len(commit))
    return ref


def read_report(snapshot: Path) -> dict:
    path = snapshot / REPORT
    if linked(snapshot) or linked(path):
        raise UnusableInput("linked snapshot or manifest")
    report = json.loads(path.read_bytes())
    if not isinstance(report, dict) or report.get("version", 1) not in (1, 2):
        raise UnusableInput("unsupported snapshot format")
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", report["revision"]):
        raise UnusableInput("invalid snapshot revision")
    if report.get("version", 1) == 1:
        report["storage"] = "standalone"
    if report["storage"] == "git":
        if not re.fullmatch(REF_PREFIX + "[a-f0-9]{32}", report["pin"]):
            raise UnusableInput("invalid rollback ref")
    elif report["storage"] != "standalone":
        raise UnusableInput("unknown snapshot storage")
    return report


def release_pin(repository: Path, snapshot: Path) -> None:
    report = read_report(snapshot)
    if report["storage"] == "git":
        git(repository, "update-ref", "--no-deref", "-d", report["pin"], report["revision"])


def copy_by_manifest(repository: Path, revision: str, source: Path, output: Path, *,
                     standalone: bool = False) -> dict:
    """Save installed bytes that the pinned commit cannot supply."""
    if not source.is_dir() or linked(source):
        raise UnusableInput(f"installed tree is not a plain directory: {source}")
    source = source.resolve()
    commit, manifest = revision_manifest(repository, revision)
    files, links, directory_links = [], {}, []
    installed = {}
    pin = None
    try:
        with new_directory(output, source) as staging:
            for relative, (_, expected) in sorted(manifest.items()):
                entry = {"path": relative, "expected": expected}
                found = installed_file(source, relative)
                if found is None:
                    files.append(dict(entry, status="missing"))
                    continue
                info, data = found
                if isinstance(data, str):
                    links[relative] = data
                    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_DIRECTORY:
                        directory_links.append(relative)
                    continue
                mode = stat.S_IMODE(info.st_mode)
                if mode > 0o777:
                    raise UnusableInput(f"unsupported special permission bits: {source / relative}")
                installed[relative] = data
                actual = blob_id(data, len(commit))
                status = "same" if actual == expected else "changed"
                files.append(dict(entry, status=status, actual=actual, mode=mode))

            report = {"version": 2, "revision": commit, "source": str(source), "files": files,
                      "links": links, "directory_links": directory_links, "unlisted": unlisted_paths(source, manifest)}
            same = {entry["expected"] for entry in files if entry["status"] == "same"}
            if same and not standalone:
                try:
                    pin = pin_commit(repository, source, commit, same)
                except (UnusableInput, OSError) as error:
                    report["fallback"] = str(error)
            report["storage"] = "git" if pin else "standalone"
            if pin:
                report["pin"] = pin
            for entry in files:
                if entry["status"] == "missing" or (pin and entry["status"] == "same"):
                    continue
                dest = staging / TREE / entry["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as stream:
                    stream.write(installed[entry["path"]])
                if blob_id(dest.read_bytes(), len(commit)) != entry["actual"]:
                    raise UnusableInput(f"snapshot data mismatch: {dest}")
            (staging / REPORT).write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    except BaseException:
        if pin:
            git(repository, "update-ref", "--no-deref", "-d", pin, commit)
        raise
    return report


def restore_snapshot(repository: Path, snapshot: Path, output: Path) -> dict:
    """Reconstruct files in a fresh directory, including pre-versioned full copies."""
    report = read_report(snapshot)
    commit = report["revision"]
    files, links = report["files"], report["links"]
    if not isinstance(files, list) or not isinstance(links, dict) or not (files or links):
        raise UnusableInput("invalid snapshot inventory")
    names = [entry["path"] for entry in files] + list(links)
    for name in names:
        check_path(name)
    paths = {Path(name) for name in names}
    if len(paths) != len(names) or any(parent in paths for path in paths for parent in path.parents):
        raise UnusableInput("conflicting snapshot paths")

    blobs = {}
    if report["storage"] == "git":
        _, manifest = revision_manifest(repository, commit)
        if set(names) != set(manifest) or any(entry["expected"] != manifest[entry["path"]][1] for entry in files):
            raise UnusableInput("snapshot inventory disagrees with commit")
        blobs = read_blobs(repository, {entry["expected"] for entry in files if entry["status"] == "same"})

    with new_directory(output, snapshot) as staging:
        for entry in files:
            name, status = entry["path"], entry["status"]
            if status == "missing":
                continue
            if status not in ("same", "changed"):
                raise UnusableInput(f"cannot reconstruct {name}: {status}")
            if report["storage"] == "git" and status == "same":
                data = blobs[entry["expected"]]
                mode = entry["mode"]
            else:
                check_parents(snapshot, TREE + "/" + name)
                saved = snapshot / TREE / name
                if linked(saved) or not saved.is_file():
                    raise UnusableInput(f"invalid stored file: {name}")
                data = saved.read_bytes()
                mode = entry["mode"] if report.get("version") == 2 else stat.S_IMODE(saved.stat().st_mode)
            if blob_id(data, len(commit)) != entry["actual"]:
                raise UnusableInput(f"snapshot data mismatch: {name}")
            if not isinstance(mode, int) or not 0 <= mode <= 0o777:
                raise UnusableInput(f"invalid file permissions: {name}")
            dest = staging / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
            dest.chmod(mode)

        # Nothing can be written through a restored link, including a directory link.
        for name, target in links.items():
            check_parents(staging, name)
            dest = staging / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(target, target_is_directory=name in report.get("directory_links", []))
    return report


def summary(report: dict) -> str:
    counts: dict[str, int] = {}
    for entry in report["files"]:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    unlisted = report["unlisted"]
    left = sum(entry["files"] for entry in unlisted)
    parts = [f"{count} {status}" for status, count in sorted(counts.items())]
    parts.append(report["storage"])
    parts.append(f"{len(report['links'])} links recorded")  # type: ignore[arg-type]
    parts.append(f"{len(unlisted)} unlisted paths ({left} files) not copied")  # type: ignore[arg-type]
    return f"manifest copy of {report['revision'][:12]}: " + ", ".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--revision", help="commit or tag the tree was installed from")
    action.add_argument("--restore", type=Path, metavar="SNAPSHOT", help="rebuild into a new directory")
    action.add_argument("--release-pin", type=Path, metavar="SNAPSHOT", help="retire its local rollback ref")
    parser.add_argument("--standalone", action="store_true", help="store all revision files without pinning Git")
    parser.add_argument("--source", type=Path, help="installed tree, such as a plugin cache")
    parser.add_argument("--output", type=Path, help="new directory for the snapshot or restored files")
    parser.add_argument("--repository", type=Path, default=ROOT,
                        help="Git repository that holds the revision (default: this checkout)")
    args = parser.parse_args(argv)
    if args.revision is None and (args.source or args.standalone):
        parser.error("--source and --standalone apply only to --revision")
    if args.revision is not None and not args.source:
        parser.error("--revision requires --source")
    if bool(args.output) == bool(args.release_pin):
        parser.error("supply --output only when saving or restoring")
    try:
        if args.release_pin:
            release_pin(args.repository, args.release_pin)
            print("No rollback ref retained for this snapshot.")
        elif args.restore:
            report = restore_snapshot(args.repository, args.restore, args.output)
            print(f"Restored {report['revision'][:12]} with local changes to {args.output}")
        else:
            report = copy_by_manifest(args.repository, args.revision, args.source, args.output,
                                      standalone=args.standalone)
            if "fallback" in report:
                print(f"Keeping a standalone copy: {report['fallback']}", file=sys.stderr)
            print(summary(report))
    except (UnusableInput, OSError, ValueError, KeyError, TypeError) as error:
        print(f"manifest copy: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
