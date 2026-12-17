# Handoff to peer-review-orchestrator (contract v1.1)

Use when `peer-review-orchestrator` is installed. Pathfinder prepares the inputs, the orchestrator reviews, Pathfinder turns the outputs into the publishing roadmap. **Never run Pathfinder's L1-L3 lenses when the orchestrator ran**; they would duplicate its R1-R9 lenses. Pathfinder works fully without the orchestrator (built-in lenses, D4). The schemas and rules are in `references/handoff/` (`CONTRACT.md`, `handoff_in.schema.json`, `handoff_out.schema.json`).

## Which orchestrator mode, when

| Pathfinder stage | Handoff stage | Orchestrator mode | When |
|---|---|---|---|
| 3B Readiness triage | `3B` | `triage` | Always, if installed |
| 4 Readiness review | `4` | `standard` | Default; Realistic or Safe targets; under ~5,000 words; always in economy |
| 4 Readiness review | `4` | `full` | Ambitious or top-tier targets, theses, flagship venues (adds R5 literature, R8 compliance, R9 Devil's Advocate); not in economy |
| 4R and 8 | `4R`, `8` | `recheck` | After the author revises |

Size rule: over ~25,000 words the orchestrator warns about cost; offer `triage` first, then `standard` on the part closest to submission.

## Writing `review/handoff_in.json` (before every call)
1. Make sure `pub/inputs.md`, `pub/profile.md` and (when a journal is chosen) `pub/pack/rules.md` exist.
2. `python scripts/build_handoff.py --stage 3B|4|4R|8 --mode <mode> --manuscript <file> [--budget economy] [--target-venue "<journal>"] [--previous-review-dir review]` writes `review/handoff_in.json` with the sha256, `field_pack`, `questions_already_answered: true` and the reuse block (filled when `review/ms/manuscript.sha256` equals the current hash, so the orchestrator skips intake and triage; it re-runs triage only if the target venue changed).
3. `python scripts/handoff.py validate-in review/handoff_in.json`. If validation fails, fix the inputs; never hand-write around it.
4. Put the author's change list or response letter in `review/author_claims/` before a recheck, never in the supplementary files.

Field mapping used by the builder (edit `pub/inputs.md` or `profile.md` to change a value): TARGET_VENUE = chosen journal else `unknown`; VENUE_RULES = `pub/pack/rules.md` plus `pub/readiness/benchmark.md`; FIELD, MANUSCRIPT_TYPE, DOCUMENT_TYPE from `profile.md`/`inputs.md`; AUTHOR_CONSTRAINTS = CONSTRAINTS with who fixed each (`(fixed by X)`); PENDING_BY_DESIGN = planned work with dates (`text | due`); PLACEHOLDER_MARKERS = markers the drafts use; DEADLINE_CONTEXT = DEADLINE; ENGLISH_VARIANT = LANGUAGE; AI_USE and AI_USE_POLICY from `inputs.md` and `rules.md`; PREVIOUS_REVIEW_DIR for recheck.

## Reading `review/out/handoff_out.json` (first, before any other output)
1. `python scripts/handoff.py validate-out review/out/handoff_out.json`. **Both sides accept major version 1 only.** On any other major version or a failed validation, stop and tell the author which skill to update; never guess field meanings.
2. Gate G1 uses `gate.result` (`continue | stop-recommended`, with `gate.reason`). Gate G2 starts from `readiness_suggested` (`Not ready | Ready after P1 | Ready`; null in triage), then the Consolidator adds Pathfinder's own B, RC, L4 and OV items. Never re-score or soften adjudicated findings.
3. `status: stopped_at_gate` or `partial`: tell the author what is missing and offer to resume the orchestrator (it resumes from its own `state.json`).

| Orchestrator output (`files` in handoff_out) | Pathfinder use |
|---|---|
| `triage_report` | Gate G1; article-type advice; reporting guideline (`reporting_guideline`) |
| `review_report`, `scores` | Readiness (G2); evidence for the tier choice in Stage 5 |
| `action_tracker` | Becomes P1/P2/P3 in `pub/readiness/roadmap.md`, keeping its finding IDs; basis of the co-author board |
| `cover_letter_points` | Input to the Stage 7 cover letter |
| `summary_for_authors` | Plain-English summary for the author |
| `recheck_report` | Stage 4R and 8: resolved, partly resolved, not addressed |

Pathfinder's own findings get their own ID prefixes: B (benchmark), RC (ref_check, including library comparison), L4, OV (overlap).
