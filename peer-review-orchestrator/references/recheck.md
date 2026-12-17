# Recheck mode

**Load at the start of a `recheck` run (after Stage 0).**

Run Stages 0-1 on the new version (intake on the revised file; Cartographer on the new `ms/`), then:
1. **Relocate by script.** Find each previous finding's quote (exact, then fuzzy) and heading in the new `ms/` files; write `verify/relocation.tsv`: old ID | old anchor | new anchor | `exact | fuzzy | section only | not found`. Never use old line numbers.
2. One Sonnet/medium agent per original lens with any Critical, Major or Moderate finding works in two steps. Author change logs, response letters and revision notes go in `review/author_claims/`, never in supplements. **(a) Evidence first:** from its old items, `relocation.tsv` and the new sections only, it marks each `Resolved | Partly resolved | Unresolved | Removed with the passage | Now locked | Now pending`, with new anchor and evidence, into `verify/status_<lens>.jsonl`. "Removed with the passage" counts as resolved only if the problem has gone everywhere. It also records new problems and regressions in previously listed strengths. **(b) Then the authors' claims:** only after (a) is written, it reads `author_claims/` and the previous action tracker and adds `claim_match` per item (`matches | overstates | not claimed`). A status may change in (b) only with a new anchor; C2.12 applies. An item the authors marked `will not address` with a reason becomes `declined` if the reason holds; otherwise it stays open and the agent says why.
3. R7 on the whole new manuscript.
4. Stage 5 keeps old final IDs for carried-over items and numbers new ones from the next free ID. It writes a **score change table**: criterion | old | new | finding IDs explaining the change. No score changes without a finding to explain it. If the previous run used a different skill revision or rubric, head the table `Not comparable: skill revision or rubric changed` and do not present the change in totals as progress.
5. Stage 6 writes `out/recheck_report.md`: status table first, then the score change table.

## Incremental recheck (O5)
Instead of re-reviewing the whole paper, run `diff_sections.py --old <PREVIOUS_REVIEW_DIR>/ms --new review/ms --findings <PREVIOUS_REVIEW_DIR>/adjudicated.jsonl --out verify/section_diff.json`. It compares section hashes (`sections.json`) and lists `rerun_sections` = changed or added sections + sections that hold unresolved (`open` or `pending`) findings; `per_lens` gives each original lens its sections. Step 2's per-lens agents read only those sections (plus `relocation.tsv` for their old items); unchanged sections with no unresolved findings are carried over as `unchanged` without an agent. Step 3 (R7) always runs on the whole manuscript. If more than 60% of sections changed, run the normal full recheck instead and log why. Never mark an item Resolved from an unchanged section.

## Status from the action tracker
`tracker_sync.py import <edited.csv> --into out/action_tracker.csv` merges co-authors' owner/status/note. `tracker_sync.py claims out/action_tracker.csv --out author_claims/tracker_done.md` turns `status=done` rows into author claims; they are read only in step 2(b), after the evidence pass, like any other change log.

## Previous review from the Pathfinder
`handoff_in.json` sets `PREVIOUS_REVIEW_DIR` and may carry `AUTHOR_CLAIMS`; write the text to `author_claims/handoff_claims.md`.
