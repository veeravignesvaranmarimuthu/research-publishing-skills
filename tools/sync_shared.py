#!/usr/bin/env python3
"""Copy the canonical shared files into both skills and keep a sha256 lock (replaces tools/sync_shared.sh).

Usage (the repository root holds shared/, publication-pathfinder/, peer-review-orchestrator/):
  python tools/sync_shared.py            copy changed shared files into both skills, remove copies of files
                                         deleted from shared/, and rewrite shared.lock.json
  python tools/sync_shared.py --check    verify, change nothing: exit 1 if any skill copy differs from shared/,
                                         is missing, or the lock is stale or unreadable
  --root PATH                            repository root (default: the folder above tools/)

Every file under shared/ (scripts/, references/, tests/) goes to the same relative path in each skill. Edit shared
files only under shared/; a hand edit inside a skill is reported by --check and overwritten by the next sync.
Text files are hashed with line endings normalised to LF, so Windows (CRLF) and Linux (LF) checkouts produce the
same lock, and are copied with LF endings (a CRLF shell script would not run on Linux). A copy of a file deleted
from shared/ is removed only if it is unchanged since the last sync; a hand-edited one is left in place, recorded
under "orphans" in the lock, and reported by every sync and --check until you delete it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("publication-pathfinder", "peer-review-orchestrator")
LOCK_NAME = "shared.lock.json"
LOCK_VERSION = 2
SKIP_PARTS = {"__pycache__", ".pytest_cache"}
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".csv", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".sh"}


class SyncError(Exception):
    """A problem that stops sync before anything is written."""


def is_text(path: Path, data: bytes) -> bool:
    """Known text suffix, or no suffix (LICENSE, NOTICE) and no NUL byte."""
    suffix = path.suffix.lower()
    return suffix in TEXT_SUFFIXES or (not suffix and b"\0" not in data)


def content(path: Path) -> bytes:
    """File bytes; text files with CRLF normalised to LF."""
    data = path.read_bytes()
    return data.replace(b"\r\n", b"\n") if is_text(path, data) else data


def digest(path: Path) -> str:
    return hashlib.sha256(content(path)).hexdigest()


def safe_rel(rel: str) -> bool:
    """A lock entry must be a plain relative path inside the skill (a hand-edited lock must not reach outside)."""
    parts = Path(rel).parts
    return bool(parts) and not Path(rel).is_absolute() and ".." not in parts and ":" not in rel


def shared_files(shared: Path) -> list[str]:
    return sorted(p.relative_to(shared).as_posix() for p in shared.rglob("*")
                  if p.is_file() and not SKIP_PARTS & set(p.relative_to(shared).parts))


def build_lock(shared: Path) -> dict:
    return {"version": LOCK_VERSION, "files": {rel: digest(shared / rel) for rel in shared_files(shared)}}


def read_lock_full(root: Path) -> tuple[dict | None, str | None]:
    """Return ({"files": {...}, "orphans": [...]}, problem); None when the lock is missing or unreadable."""
    path = root / LOCK_NAME
    if not path.exists():
        return None, f"{LOCK_NAME} is missing: run sync"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        files, orphans = data["files"], data.get("orphans", [])
        if not isinstance(files, dict) or not isinstance(orphans, list):
            raise TypeError("'files' must be an object and 'orphans' a list")
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return None, f"{LOCK_NAME} is unreadable ({exc!r}): run sync"
    return {"files": {str(k): str(v) for k, v in files.items() if safe_rel(str(k))},
            "orphans": sorted({str(o) for o in orphans if str(o).split("/", 1)[0] in SKILLS and "/" in str(o)
                               and safe_rel(str(o).split("/", 1)[1])})}, None


def read_lock(root: Path) -> tuple[dict[str, str] | None, str | None]:
    """Return (files, problem); files is None when the lock is missing or unreadable."""
    full, problem = read_lock_full(root)
    return (full["files"] if full else None), problem


def lock_diff(old: dict[str, str], new: dict[str, str]) -> str:
    groups = (("added", sorted(set(new) - set(old))),
              ("removed", sorted(set(old) - set(new))),
              ("changed", sorted(k for k in set(old) & set(new) if old[k] != new[k])))
    return "; ".join(f"{label}: {', '.join(names)}" for label, names in groups if names)


def skill_dirs(root: Path) -> list[Path]:
    missing = [s for s in SKILLS if not (root / s / "SKILL.md").is_file()]
    if missing:
        raise SyncError(f"no SKILL.md in {', '.join(missing)} under {root}")
    return [root / s for s in SKILLS]


def check(root: Path = DEFAULT_ROOT) -> list[str]:
    current = build_lock(root / "shared")["files"]
    old, problem = read_lock(root)
    problems = [problem] if problem else []
    if old is not None and old != current:
        problems.append(f"{LOCK_NAME} is stale ({lock_diff(old, current)}): run sync")
    full, _ = read_lock_full(root)
    for orphan in (full or {}).get("orphans", []):
        if (root / orphan).is_file():
            problems.append(f"{orphan} was deleted from shared/ but kept (hand-edited): delete it or move it to shared/")
    try:
        skills = skill_dirs(root)
    except SyncError as exc:
        return problems + [str(exc)]
    for skill in skills:
        for rel, want in current.items():
            target = skill / rel
            if not target.is_file():
                problems.append(f"{skill.name}/{rel} is missing")
            elif digest(target) != want:
                problems.append(f"{skill.name}/{rel} differs from shared/{rel}")
    return problems


def _remove_orphan(skill: Path, rel: str, old_digest: str, notes: list[str], kept: set[str]) -> int:
    target = skill / rel
    if not target.is_file():
        return 0
    if digest(target) != old_digest:
        notes.append(f"kept {skill.name}/{rel}: deleted from shared/ but edited in the skill; remove it by hand")
        kept.add(f"{skill.name}/{rel}")
        return 0
    target.unlink()
    parent = target.parent
    while parent != skill and not any(parent.iterdir()):
        parent.rmdir()
        parent = parent.parent
    return 1


def sync(root: Path = DEFAULT_ROOT) -> tuple[int, int, list[str]]:
    """Copy only files whose content differs. Return (copied, removed, notes)."""
    shared = root / "shared"
    skills = skill_dirs(root)
    lock = build_lock(shared)
    current = lock["files"]
    full, _ = read_lock_full(root)
    old = full["files"] if full else {}
    kept: set[str] = set()
    notes: list[str] = []
    for orphan in (full or {}).get("orphans", []):  # still there from an earlier sync: keep reporting it
        if (root / orphan).is_file() and orphan.split("/", 1)[-1] not in current:
            kept.add(orphan)
            notes.append(f"kept {orphan}: deleted from shared/ but edited in the skill; remove it by hand")
    copied = removed = 0
    for skill in skills:
        for rel, want in current.items():
            dest = skill / rel
            data = content(shared / rel)
            if dest.is_file() and dest.read_bytes() == data:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            copied += 1
        for rel, old_digest in old.items():
            if rel not in current:
                removed += _remove_orphan(skill, rel, old_digest, notes, kept)
    if kept:
        lock["orphans"] = sorted(kept)
    (root / LOCK_NAME).write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return copied, removed, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify only; exit 1 on drift")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="repository root")
    a = ap.parse_args(argv)
    root = a.root.resolve()
    if not (root / "shared").is_dir():
        print(f"sync_shared error: {root / 'shared'} not found", file=sys.stderr)
        return 1
    if a.check:
        problems = check(root)
        for p in problems:
            print("DRIFT:", p)
        print(f"{len(problems)} problem(s)")
        return 1 if problems else 0
    try:
        copied, removed, notes = sync(root)
    except (SyncError, OSError) as exc:
        print(f"sync_shared error: {exc}", file=sys.stderr)
        return 1
    for n in notes:
        print("NOTE:", n)
    print(f"copied {copied} file(s), removed {removed} stale copy(ies); lock written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
