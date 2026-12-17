# Changelog

## 3.1.1 (2026-12-17)
Shared-script fixes (from `shared/`):
- `intake.py`: word counts work in any script (Greek, Cyrillic, Arabic, ...); BOM-saved .md/.tex keep their first heading; .docx keeps tabs, line breaks and non-breaking hyphens, skips tracked deletions and citation field codes, and reads text boxes once; captions such as "Figure 1A." and "**Figure 2**:" are recognised, while "Figure 2a-c show" stays an in-text mention; re-intake deletes only its own old section files; `--reuse-from` reuses only when manuscript, supplements, markers, engine and intake version all match (new `intake_key.json`). pandoc/pdftotext output decoded as UTF-8.
- `_text.py`: same .docx reader as intake; pdftotext failures reported instead of returning empty text.
- `estimate_cost.py`: calibration no longer counts the fixed per-run overhead twice (estimates from past runs were up to ~45% high).
- `metrics.py` / `handoff.py`: one rule for counting findings (open or pending, any letter case; `out/adjudicated.jsonl` read by both); BOM-saved CSV/JSONL read correctly; malformed lines skipped with a warning; re-running `summary` no longer duplicates the run record. `--check-hash` fails when the manuscript file is missing and reads relative paths from the handoff file's folder.
- `state.py`: atomic writes and a lock, so agents updating status in parallel no longer lose updates; corrupt `state.json` reported (`init --force` sets it aside); `--budget` on resume updates the budget; stages stored as integers.
- `tools/sync_shared.py` (repo kit): line-ending-independent lock, copies only changed files, removes copies of deleted shared files, refuses to run without both skill folders, tests in `tools/tests/`.

## 3.1 (2026-12-17)
Shared with the sibling skill (from `shared/`, checked by `tools/sync_shared.py --check`):
- `references/reporting_guidelines.json` (dated catalogue, 29 entries; 7 still marked unverified) and `scripts/select_guidelines.py`.
- `references/source_ledger.md` (24 time-sensitive facts with source URL and check date).
- `references/addons.md`: added a "Leaves the machine?" column. New rows for venue-templates, citation-management, literature-review, scientific-critical-thinking, research-grants, hypothesis-generation and the poster and slide skills. A note on citation requests. A rule against AI-generated images.
- `ref_check.py`: DataCite fallback; preprint to published-version notice; user agent 3.1.
- `tracker_sync.py export --no-quotes`.
- Handoff contract 1.1: optional `part_a` PERMISSION, AI_POLICY_CHECKED, RETENTION (1.0 files remain valid). Default skill version in `handoff.py` and `state.py` is 3.1.
- `fields/health-medicine.md`: guideline versions, selector, GRADE certainty.
- Contract: human-accountability label and dated-facts rule.
- Frontmatter: trigger-first description; license, compatibility, metadata.version.
- Tests under `tests/`; `shared.lock.json` sha256 lock.

Orchestrator only:
- New scripts: `claims_check.py` (R4 claim matrix), `numbers_check.py` (repeated-number pre-pass), `claim_language.py` (causal/proof/superlative pre-pass).
- `score_totals.py`: `r2-proposal` rubric; `--sensitivity PCT`.
- `lint_report.py`: decision-wording and accountability-line errors, Major-comment actionability check, tone warnings, `--no-actionability-check`.
- Briefs: Triage and R8 use the selector; R8 states compliance never changes methodological severity; R2 estimand/unit/prespecification/missing data and bias cards; R3 analysis sets and subgroups; R4 writes `ledger/R4_claims.csv`; R7 and R3 start from `numbers_check.md`; Cartographer writes `map_numbers.json`.
- New references: `bias_cards.md`, `venues/` (five venue-type packs).
- Inputs: PERMISSION, AI_POLICY_CHECKED, RETENTION; Stage 7 deletion of manuscript copies when asked.
- New `README.md` (defect fix: the skill had none).
