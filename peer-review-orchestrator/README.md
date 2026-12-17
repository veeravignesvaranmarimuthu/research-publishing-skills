# Peer Review Orchestrator rev3.1

A multi-agent pre-submission review of your own manuscript: a journal or conference paper, thesis, proposal or report. It works like a demanding review panel: it maps the manuscript, screens it as an editor would, runs up to nine lens reviewers in parallel, verifies their findings against the text, adjudicates, scores, and writes a report with a prioritised revision roadmap and a co-author action board. It runs alone or is called by `publication-pathfinder` through a handoff file.

**Use it only on your own work,** or on work whose authors agree. Never on a manuscript you received in confidence as a reviewer.

## Install
Copy the whole `peer-review-orchestrator/` folder into your skills folder (e.g. `~/.claude/skills/`), or install it as part of a plugin, so `SKILL.md`, `references/`, `scripts/` and `tests/` stay together. If you keep both skills in one repository, edit shared files only under `shared/` and run `python tools/sync_shared.py` (see the repo kit's `SHARED.md`).

## Needs
- A host whose subagents accept a model and effort setting and can read and write files and run a shell (Claude Code).
- Python 3.9+, standard library only.
- Optional: network access to api.crossref.org and api.datacite.org for the reference check; markitdown, pandoc or pdftotext for conversion; pytest to run the tests.

## How to start
Ask for a pre-submission review and give the manuscript path. The skill asks the Part A questions once (venue, venue rules, field, fixed items, pending work, mode, permission, retention), or reads them from `review/handoff_in.json`. Modes: `full`, `standard`, `triage`, `recheck`; `BUDGET: economy` for a cheaper run. Output goes to `review/out/`: `review_report.md`, `action_tracker.csv`, `scores.json`, `handoff_out.json`, and in full mode `cover_letter_points.md`.

## What it will not do
- Give an acceptance probability or predict a venue's decision. Outcomes are suggestions.
- Estimate whether text was written by AI, or rewrite text to pass a detector.
- Invent references, checklist items or venue rules. Reporting guidelines come from a dated catalogue and are opened at their official source in the run.
- Send manuscript text to search engines or outside tools (see `references/addons.md`, column "Leaves the machine?").

## New in rev3.1
- Dated reporting-guideline catalogue (`references/reporting_guidelines.json`) and `select_guidelines.py`, used by Triage and R8; compliance never changes methodological severity.
- Claim-evidence matrix file (`ledger/R4_claims.csv`) checked by `claims_check.py`.
- Script pre-passes: `numbers_check.py` (repeated numbers that disagree) and `claim_language.py` (causal, proof and superlative wording).
- R2/R3: estimand, unit of inference, prespecification, missing data and subgroups; `references/bias_cards.md` (biases, fallacies, GRADE certainty).
- Intake records PERMISSION, AI_POLICY_CHECKED and RETENTION; optional deletion of manuscript copies after delivery.
- `lint_report.py` checks decision wording, the "Draft for the authors" line and Major-comment fields, and warns on tone.
- `r2-proposal` rubric for research and grant proposals; `score_totals.py --sensitivity` for weight sensitivity.
- Venue-type packs (`references/venues/`): high-impact journal, specialty journal, conference, thesis, funding panel.
- `ref_check.py`: DataCite lookup for dataset DOIs; preprints flagged with the published version when Crossref records one.
- `tracker_sync.py export --no-quotes` for boards shared through cloud sheets.
- `references/source_ledger.md`: every time-sensitive fact with its source and check date.
- Tests: `python -m pytest tests`.
See `CHANGELOG.md` for details.

## Credits
rev2.1 adapts ideas from Academic Research Skills by Cheng-I Wu (CC BY-NC 4.0). rev3.1 adapts ideas and the reporting-guideline entries marked in the catalogue from Scientific Agent Skills by K-Dense Inc. (MIT). All text is rewritten.
