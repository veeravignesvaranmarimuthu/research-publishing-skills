# Runtime: resume, metrics, economy, estimate, reminders, vetting cache, co-author board (load at Stage 0)

Scripts are shared with the orchestrator (`scripts/state.py`, `metrics.py`, `estimate_cost.py`, `tracker_sync.py`); run each with `--help` for exact flags. All are Python 3.9+, standard library only.

## Resume (`pub/state.json`)
Fields: skill_version, mode, budget, manuscript_sha256, stage, and per agent `pending | running | done | failed` with stage, output files and note.
- Stage 0: `python scripts/state.py check pub --mode <mode> --sha <sha256>` prints `fresh | resume | restart`, the `done` agents and the next one. Then `state.py init pub --mode <mode> --sha <sha256> --budget <normal|economy> --skill-version 3.0 --agents Profiler Scout Triage ...` (same sha and mode keeps the file; a different sha or mode starts fresh and keeps `state.json.old`).
- Per agent: `state.py agent pub <Name> running --stage N` before launch; `state.py agent pub <Name> done --files <outputs>` when it returns (`failed --note ...` on error). `state.py stage pub N` at each stage; `state.py next pub` gives the first unfinished agent.
- Never re-run a `done` agent. On a rate limit resume the same agent; never restart the stage.

## Run metrics
After each agent: `python scripts/metrics.py log pub --agent <Name> --model <model> --tokens <subagent tokens from the Agent tool result> --minutes <m> --stage N --files <outputs>` (appends to `pub/metrics.jsonl`). At the end of a run (Stage 7, or when stopping): `python scripts/metrics.py summary pub --skill pathfinder --mode <mode> --budget <b> --words <n> --tracker pub/out/roadmap_board.csv` appends one line to `pub/run_log.md`: total tokens, minutes, items per priority (P1/P2/P3).

## Economy (`BUDGET: normal | economy`)
Default normal. Suggest economy when the author mentions usage limits or cost. Economy: every Opus agent runs on Sonnet at the same effort (L1, L2, L4, framing editor, response planner); the orchestrator is asked for `standard` only, never `full`. Before Stage 1 run `python scripts/estimate_cost.py --words <n> --mode <mode> --skill pathfinder --budget <normal|economy> --metrics pub/metrics.jsonl` (words from `ms/index.md`; it calibrates from earlier runs when `metrics.jsonl` holds them; for orchestrator calls estimate with `--skill orchestrator --mode standard`). v2 datapoint: a standard orchestrator run on about 41,600 words used roughly 2.4M subagent tokens. It is an estimate: say so, in one or two lines, and let the author choose mode and budget. Pass `--budget` to `build_handoff.py`.

## Start-of-invocation reminders
`python scripts/deadlines.py` reads `pub/decisions.md` (any line with an ISO date, `[x]` or "done" skips it) and the `deadline` column of `pub_portfolio/portfolio.csv`, and lists overdue items and those due within 14 days (`--days N`). Show it before anything else. If the host offers scheduled tasks, offer one reminder for the next date; create it only if the author says yes.

## Journal vetting cache
`pub_portfolio/journal_cache.jsonl` (shared across papers): `vet_cache.py put --journal X --fact apc_usd --value 1500 --source <URL>` after each verified fact (a source URL is required; the check date is added); `vet_cache.py get --journal X` for fresh facts (default 90 days); `vet_cache.py stale --journals pub/journals/candidates.csv` lists what to re-vet. Cached facts older than 90 days are re-vetted; metrics change every year, so never extend the 90 days silently. Cached facts still carry their URL and date in the shortlist.

## Co-author action board
The Consolidator writes `pub/readiness/roadmap.jsonl` (one item per line: `id, priority P1|P2|P3, severity, fix_cost, location, quote, issue, action, status`; orchestrator findings keep their IDs, own findings use B, RC, L4, OV prefixes) next to `roadmap.md`.
- `python scripts/tracker_sync.py export --items pub/readiness/roadmap.jsonl --out pub/out/roadmap_board.csv [--keep <previous board.csv>]` writes the CSV with `owner`, `status`, `due` and `note` columns (importable to Google Sheets or Excel). Co-authors edit those columns only.
- `python scripts/tracker_sync.py import <edited.csv> --into pub/out/roadmap_board.csv` merges owner, status, due and note back by item ID and never touches item text (exit 3 lists unknown IDs).
- `python scripts/tracker_sync.py claims pub/out/roadmap_board.csv --out review/author_claims/tracker_done.md` lists `status=done` rows as the author's claims for the recheck; they are claims to verify, not proof.

## Optional add-ons
`references/addons.md` lists each add-on, where it is used and its fallback. Detect by tool names in the session; never install during a run; mention a useful missing add-on once at the end. Zotero (`mcp__zotero*`) and Mendeley (`mcp__mendeley*`): at Stage 0 and Stage 7 export the author's library (read-only) and pass it to `ref_check.py --library`; without the MCP tools ask the author for a BibTeX, RIS or CSL-JSON export. Never write to their library unless they ask for that specific change.
