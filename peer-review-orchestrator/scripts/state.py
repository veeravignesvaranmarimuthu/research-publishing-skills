#!/usr/bin/env python3
"""Run state for resume (review/state.json or pub/state.json).

Usage:
  state.py init  <run_dir> --mode M --sha SHA [--budget normal|economy] [--skill-version 3.1] [--agents A B ...] [--force]
  state.py check <run_dir> --mode M --sha SHA        # prints JSON: action fresh|resume|restart, done, next
  state.py stage <run_dir> N
  state.py agent <run_dir> NAME pending|running|done|failed [--stage N] [--files F ...] [--note TEXT]
  state.py next  <run_dir>                           # first unfinished agent (pending|running|failed) or `none`
  state.py show  <run_dir>

state.json holds: skill_version, mode, budget, manuscript_sha256, stage, agents{name:{status,stage,files,note}}.
`init` on an existing file with the same sha256 and mode keeps it (resume); a different sha or mode starts fresh
(old file kept as state.json.old). --budget on a resume updates the stored budget. A corrupt state.json is an error,
except with `init --force`, which sets it aside as state.json.old. Writes are atomic and serialised with a lock file
(state.json.lock), so agents updating their status in parallel do not lose each other's changes.
Never re-run an agent whose status is `done`; resume `running`/`failed` ones.
Exit codes: 0 ok, 1 error, 2 no state file (check/next/show).
"""
import argparse, contextlib, json, os, sys, time, uuid
from pathlib import Path

STATUSES = ("pending", "running", "done", "failed")
LOCK_TIMEOUT_S = 30.0
LOCK_STALE_S = 120.0
REPLACE_TRIES = 20  # Windows: os.replace fails while another process has state.json open for reading


def _retry(fn, *args):
    for i in range(REPLACE_TRIES):
        try:
            return fn(*args)
        except PermissionError:
            if i == REPLACE_TRIES - 1:
                raise
            time.sleep(0.05)


def _read_token(lock):
    try:
        return lock.read_text(encoding="utf-8")
    except OSError:
        return None


@contextlib.contextmanager
def locked(d):
    """Exclusive lock on <d>/state.json.lock (O_EXCL create holding a unique token). A lock older than LOCK_STALE_S
    (left by a crashed process) is moved aside atomically; on exit the lock is removed only if it is still ours."""
    Path(d).mkdir(parents=True, exist_ok=True)
    lock = Path(d) / "state.json.lock"
    token = f"{os.getpid()}-{uuid.uuid4().hex}"
    deadline = time.monotonic() + LOCK_TIMEOUT_S
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(token)
            break
        except FileExistsError:
            pass
        except PermissionError:  # Windows: lock being deleted by its owner
            pass
        try:
            if time.time() - lock.stat().st_mtime > LOCK_STALE_S:
                with contextlib.suppress(OSError):
                    os.replace(lock, Path(d) / f"state.json.lock.stale-{token}")
                    os.remove(Path(d) / f"state.json.lock.stale-{token}")
                continue
        except FileNotFoundError:
            continue
        if time.monotonic() > deadline:
            raise TimeoutError(f"{lock} held for over {LOCK_TIMEOUT_S:.0f}s; delete it if no agent is running")
        time.sleep(0.05)
    try:
        yield
    finally:
        if _read_token(lock) == token:
            with contextlib.suppress(OSError):
                _retry(os.remove, lock)


def path(d):
    return Path(d) / "state.json"


def load(d):
    p = path(d)
    if not p.exists():
        return None
    try:
        st = json.loads(_retry(p.read_text, "utf-8-sig"))
    except ValueError as e:
        raise ValueError(f"{p} is corrupt ({e}); `init --force` sets it aside and starts fresh") from e
    if not isinstance(st, dict) or not isinstance(st.get("agents"), dict):
        raise ValueError(f"{p} is not a state file; `init --force` sets it aside and starts fresh")
    return st


def save(d, st):
    """Write atomically: a reader never sees a half-written state.json."""
    st["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    Path(d).mkdir(parents=True, exist_ok=True)
    tmp = Path(d) / f"state.json.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(st, indent=2), encoding="utf-8")
    _retry(os.replace, tmp, path(d))


def unfinished(st):
    return [n for n, a in st["agents"].items() if a["status"] != "done"]


def decide(st, mode, sha):
    if st is None:
        return "fresh"
    return "resume" if st.get("manuscript_sha256") == sha and st.get("mode") == mode else "restart"


def init(d, mode, sha, budget=None, version="3.1", agents=(), force=False):
    with locked(d):
        try:
            st = load(d)
        except ValueError:
            if not force:
                raise
            st = {}  # corrupt: set aside below
        act = decide(st or None, mode, sha)
        if act == "resume" and not force:
            for a in agents:
                st["agents"].setdefault(a, {"status": "pending", "stage": None, "files": []})
            if budget:
                st["budget"] = budget
            save(d, st)
            return "resume", st
        if path(d).exists():
            _retry(os.replace, path(d), Path(d) / "state.json.old")
        return ("restart" if act == "restart" else "fresh"), _new(d, mode, sha, budget, version, agents)


def _new(d, mode, sha, budget, version, agents):
    st = {"skill_version": version, "mode": mode, "budget": budget or "normal", "manuscript_sha256": sha, "stage": 0,
          "agents": {a: {"status": "pending", "stage": None, "files": []} for a in agents}}
    save(d, st)
    return st


def set_agent(d, name, status, stage=None, files=(), note=None):
    with locked(d):
        st = load(d)
        if st is None:
            raise FileNotFoundError("no state.json")
        a = st["agents"].setdefault(name, {"status": "pending", "stage": None, "files": []})
        a["status"] = status
        if stage is not None:
            a["stage"] = stage
        if files:
            a["files"] = sorted(set(a.get("files", [])) | set(files))
        if note:
            a["note"] = note
        save(d, st)
        return st


def set_stage(d, n):
    with locked(d):
        st = load(d)
        if st is None:
            raise FileNotFoundError("no state.json")
        st["stage"] = n
        save(d, st)
        return st


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("init", "check"):
        s = sp.add_parser(c)
        s.add_argument("dir"); s.add_argument("--mode", required=True); s.add_argument("--sha", required=True)
        if c == "init":
            s.add_argument("--budget", choices=["normal", "economy"], help="default normal; on resume, updates")
            s.add_argument("--skill-version", default="3.1")
            s.add_argument("--agents", nargs="*", default=[])
            s.add_argument("--force", action="store_true")
    s = sp.add_parser("stage"); s.add_argument("dir"); s.add_argument("n", type=int)
    s = sp.add_parser("agent"); s.add_argument("dir"); s.add_argument("name"); s.add_argument("status", choices=STATUSES)
    s.add_argument("--stage", type=int); s.add_argument("--files", nargs="*", default=[]); s.add_argument("--note")
    for c in ("next", "show"):
        sp.add_parser(c).add_argument("dir")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "init":
            act, st = init(a.dir, a.mode, a.sha, a.budget, a.skill_version, a.agents, a.force)
            print(json.dumps({"action": act, "next": unfinished(st)[:1], "done": [n for n in st["agents"] if n not in unfinished(st)]}))
            return 0
        st = load(a.dir)
        if st is None:
            print("no state.json", file=sys.stderr)
            return 2
        if a.cmd == "check":
            act = decide(st, a.mode, a.sha)
            done = [n for n in st["agents"] if n not in unfinished(st)] if act == "resume" else []
            print(json.dumps({"action": act, "done": done,
                              "next": unfinished(st)[:1] if act == "resume" else [], "stage": st.get("stage")}))
        elif a.cmd == "stage":
            set_stage(a.dir, a.n)
        elif a.cmd == "agent":
            set_agent(a.dir, a.name, a.status, a.stage, a.files, a.note)
        elif a.cmd == "next":
            u = unfinished(st)
            print(u[0] if u else "none")
        elif a.cmd == "show":
            print(json.dumps(st, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TimeoutError) as e:
        print(f"state error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
