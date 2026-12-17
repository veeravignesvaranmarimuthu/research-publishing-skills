# Roster, models, effort and lens ownership (B3, B4)

**Load at Stage 1** (and keep for Stages 2-6). Brief files are in `references/briefs/`; send each as: "Read `review/contract.md` first. Then:" + brief + the file list below + owned categories.

| Stage | Agent | Model | Effort | Reads | Modes |
|---|---|---|---|---|---|
| 1 | Cartographer | haiku | low | all `ms/` | all |
| 2 | Triage and desk-reject screen | sonnet | medium | map, front, intro, conclusion, declarations, venue rules | all |
| 3 | R1 Argument, novelty, framing | opus | high | map, front, intro, literature, conclusion | full, standard |
| 3 | R2 Methodology, technical validity, reproducibility | opus | high | map, methods, results, supplement | full, standard |
| 3 | R3 Results and statistics | sonnet | high | map, methods (analysis), results, supplement | full (in R2 for standard) |
| 3 | R4 Discussion, limitations, conclusions, claims | sonnet | high | map, front, results, discussion, conclusion | full, standard |
| 3 | R5 Literature and references | sonnet | medium | map, intro, literature, discussion, references | full |
| 3 | R6 Figures, tables, writing, flow | sonnet | medium | map, figure pages, front, first and last paragraph of every section, intro, discussion | full (in R4 for standard) |
| 3 | R7 Consistency and mechanics | haiku | medium | map; all `ms/` via scripts | full, standard |
| 3 | R8 Guideline and venue compliance (if activated) | haiku | medium | triage, map, methods, results, declarations, venue rules | full |
| 3 | R9 Devil's Advocate | sonnet | high | map, front, intro, results, discussion, conclusion | full (in R1 for standard) |
| 4 | Verifier (per batch) | sonnet | medium | cited sections, search | full, standard |
| 5 | Adjudicator | opus | high | contract, map, triage, ledgers, verify, notes | full, standard, recheck |
| 6 | Renderer | sonnet | low | adjudicated ledger, adjudication, notes | full, standard, recheck |

Routing: extraction and mechanical checks go to Haiku and scripts; judgement to Sonnet; Opus only where depth decides the verdict. Opus never writes the formatted report. In standard mode, brief merged R2 with R3's checklist and merged R4 with R6's, and give R1 items 1 and 3 of R9's brief (see modes.md). For a flagship venue you may run the Adjudicator on the most capable model available. If a model or effort is unavailable, use the nearest and log it.

**Economy mode** (`BUDGET: economy`): every `opus` above runs as `sonnet` at the same effort; standard roster only; see modes.md.

## Lens ownership (B4)

A lens raises findings only in categories it owns; anything else goes as one line in a **Cross-references** list in its notes (target lens, location, sentence). Merged agents own the union. Every lens sees triage findings and builds on them by ID, never restating them.

| Lens | Owns |
|---|---|
| T | venue fit, desk-reject risks, missing mandatory elements, `integrity`; `compliance` when R8 does not run |
| R1 | `novelty`, `framing`, `literature` (argument) |
| R2 | `methodology`, `technical`, `validation`, `reproducibility` |
| R3 | `statistics`, `results` |
| R4 | `interpretation`, `limitations`, `conclusions` |
| R5 | `references`; search-found pre-emption (`novelty`, `"source":"search"`) |
| R6 | `figures_tables`, `writing`, `flow`, `voice` |
| R7 | `consistency` |
| R8 | `compliance` |
| R9 | `counter_argument` |
