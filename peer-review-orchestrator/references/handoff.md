# Handoff with the Publication Pathfinder (contract v1.1)

**Load at Stage 0 when `review/handoff_in.json` exists, and at Stage 7 / any stopping gate.** The contract itself is `references/handoff/CONTRACT.md` (schemas beside it). The Orchestrator also works with no handoff file: the user types Part A.

## In (O3)
1. `python3 scripts/handoff.py validate-in review/handoff_in.json`. Invalid, or major version not 1: stop; tell the user which skill to update. Never guess field meanings.
2. Map to Part A: top-level `mode`, `budget` -> MODE, BUDGET; `manuscript.file`, `.supplementary` -> MANUSCRIPT_FILE, SUPPLEMENTARY_FILES; `part_a.*` keys have the same names as Part A (`AUTHOR_CONSTRAINTS` items `{text, fixed_by}`, `PENDING_BY_DESIGN` items `{text, due}`, `FOCUS` list, `AUTHOR_CLAIMS` text; v1.1 optional `PERMISSION`, `AI_POLICY_CHECKED`, `RETENTION`, see inputs.md). `field_pack` selects the field pack (modes.md).
3. `questions_already_answered: true` -> skip the Stage 0 input check questions; log what is missing instead.
4. Write the mapped Part A into `run_log.md` as the run's inputs.

## Reuse (O4)
`python3 scripts/handoff.py reuse-check review/handoff_in.json` (add `--current-sha` after intake hashing is known; hashes are of the original file). If `reuse` is true: copy `ms/`, `map.md`, `triage.md`, `ledger/T.jsonl` from `reuse.review_dir` (or run `intake.py ... --reuse-from <old>/ms`), skip Stages 0 conversion, 1 and 2, and log "reused from <dir>". Re-run Stage 2 only if `rerun_stage2` is true (TARGET_VENUE differs from `target_venue_at_triage`). A different hash means full intake; recheck mode uses section hashes instead (recheck.md).

## Out
At Stage 7, or when you stop at a gate (`GATE: stop-recommended` and the user declines to continue; triage mode):
`python3 scripts/handoff.py write-out --review-dir review --mode <mode> --status complete|stopped_at_gate|partial [--gate continue|stop-recommended --gate-reason "..."] [--reporting-guideline "..."]`
It reads `out/scores.json` (written by `score_totals.py --write`), `adjudicated.jsonl` (or `ledger/T.jsonl` in triage mode), `verify/`, `metrics.jsonl`, and validates against `handoff_out.schema.json` before writing `out/handoff_out.json`. Exit code 1 means invalid: fix inputs, do not hand-edit. Triage mode: `readiness_suggested` is null. Readiness is computed by script from the contract rule; never overridden in the handoff.
