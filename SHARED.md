# Repo kit: shared files for publication-pathfinder and peer-review-orchestrator (rev 3.1)

Layout (repository root):
```
shared/                      canonical copies (edit here only)
  scripts/                   _text, estimate_cost, handoff, intake, metrics, ms_stats, ref_check, state,
                             tracker_sync, select_guidelines
  references/                addons.md, reporting_guidelines.json, source_ledger.md, fields/, handoff/
  tests/                     conftest.py and test_shared_*.py
  LICENSE, NOTICE.md         copied into each skill so a skill folder installed on its own keeps its licence
publication-pathfinder/      skill
peer-review-orchestrator/    skill
tools/sync_shared.py         copies shared/ into both skills; writes shared.lock.json (sha256 of each shared file)
tools/tests/                 tests for the sync tool
shared.lock.json
```

Workflow:
1. Edit, add or delete a shared file under `shared/` only.
2. `python tools/sync_shared.py` copies changed files into both skills, removes copies of files you deleted from `shared/` (a copy edited by hand is kept, and reported by every sync and `--check` until you delete it), and rewrites the lock. It stops without writing anything if either skill folder has no `SKILL.md`.
3. `python tools/sync_shared.py --check` (e.g. in CI or before packaging) exits 1 if a skill copy was edited by hand or is missing, or the lock is stale or unreadable; a stale lock names the files that changed.
4. `python -m pytest shared/tests tools/tests` at the root, and `python -m pytest tests` in each skill folder.

Line endings are ignored when hashing text files, so a Windows checkout (CRLF) and a macOS/Linux checkout (LF) agree on the lock. `--root PATH` runs the tool against another checkout.

`tools/sync_shared.py` replaces the old `tools/sync_shared.sh` (works on Windows, macOS and Linux). Skill-specific files that share a name but differ on purpose (`references/contract.md`, `references/runtime.md`) are not in `shared/`.

Maintenance: once a year, or before a release, open each URL in `shared/references/source_ledger.md` and `reporting_guidelines.json`, confirm the fact, and write the date.
