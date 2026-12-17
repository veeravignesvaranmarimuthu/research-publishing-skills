# Handoff contract v1 (Pathfinder <-> Orchestrator)

Replaces the prose field mapping. Both skills ship identical copies of this folder (synced from `shared/handoff/`).

- **Pathfinder writes** `review/handoff_in.json` before each call (stages 3B, 4, 4R, 8) and validates it: `python3 scripts/handoff.py validate-in review/handoff_in.json`.
- **Orchestrator reads** it at Stage 0 when present. Then it does not ask the Stage 0 "ask once" questions (`questions_already_answered: true`), loads `field_pack`, and reuses earlier work (below).
- **Orchestrator writes** `review/out/handoff_out.json` at Stage 7 (or when it stops at a gate) and validates it with `validate-out`.
- **Pathfinder reads** `handoff_out.json` first. Gate G1 uses `gate.result`; Gate G2 starts from `readiness_suggested`, then the Consolidator adds Pathfinder's own B / RC / L4 / OV items. It never re-scores adjudicated findings.
- **v1.1 (skills rev 3.1):** adds three optional `part_a` fields, `PERMISSION` (`own work | co-authors agreed`), `AI_POLICY_CHECKED` (true/false) and `RETENTION` (`keep | delete ms copies after delivery`). A 1.0 file stays valid; a missing field means "ask once" (or "keep" for RETENTION).
- **Version check:** both sides accept major version 1 only. On any other major version, or a file that fails validation, stop and tell the user which skill to update. Never guess field meanings.

## Readiness rule (Orchestrator computes `readiness_suggested`)
- `Not ready`: any unresolved Critical finding, or decision `Reject` / `Reject and resubmit`.
- `Ready after P1`: otherwise, any unresolved Major finding or decision `Major revision`.
- `Ready`: otherwise. Triage mode: `null`.

## Reuse rule (no repeated intake or triage)
When `reuse.manuscript_sha256` equals the current manuscript hash and `reuse.review_dir` exists:
- reuse `ms/`, `map.md`, `triage.md` and `ledger/T.jsonl` from that folder (skip Stages 0 conversion, 1 and 2);
- re-run Stage 2 only if `part_a.TARGET_VENUE` differs from `reuse.target_venue_at_triage`.
A changed hash means a full intake. Recheck mode instead uses section hashes for incremental re-review.
