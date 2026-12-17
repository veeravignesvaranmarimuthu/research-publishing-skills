# Modes, document types, field packs and economy

**Load at Stage 0 (document types, economy) and Stage 1 (field pack).**

## Document-type adaptations (B5)

- **Journal article, conference paper:** as written.
- **Proposal, thesis or dissertation:** the venue is the examining panel; VENUE_RULES is the institution's format guide and regulations. Describe outcomes in plain words (e.g. "approve with minor corrections"). Without results, R3 reviews the analysis plan, thresholds and pilot numbers, and Results and Discussion are N/A. Fix cost reads: `T` wording or reporting; `A` redesign of a planned analysis or redone search; `D` new access, data, permissions or a pilot; `X` the research question must change. Missing proposal elements (timeline, resources, data access, ethics status) are triage findings unless declared in PENDING_BY_DESIGN, when triage checks only that a plan is stated.
- **Whole thesis:** each chapter is a section for splitting and the key-message test. Registered title, aim or RQs are typical AUTHOR_CONSTRAINTS.
- **Draft on placeholder, synthetic or stand-in data:** review Results, Discussion and Conclusions for logic, method and honest framing (stand-in numbers labelled, claims conditional), not final values. What real data will settle is `pending`; framing, labelling and method issues are `open`.
- **Technical report, book chapter:** as a journal article, the venue being the commissioning body or editor; skip the desk-reject screen if there is no screening, and say so.

## Field packs (O6)
After Stage 1 pick the pack: handoff `field_pack` if present, else map FIELD / the map's profile: clinical, public health, nursing, medical education -> `health-medicine`; biology, chemistry, physics, earth and environmental science, maths -> `natural-sciences`; engineering, computer science, data science, ML -> `engineering-computing`; psychology, sociology, economics, education, political science -> `social-sciences-education`; history, philosophy, literature, arts, law -> `humanities-arts`. No match: no pack, and say so in the run log. Load `references/fields/<pack>.md` in the main session; hand its path to Triage (registration, ethics, reporting guidelines, common desk rejections), R2 (design and reproducibility norms) and R8 (compliance items). A pack never replaces the venue's own rules; a norm cited from a pack is a `norm_source` only if the pack names the guideline or standard.

## Venue-type packs (v3.1)
After the field pack, pick a venue-type pack from TARGET_VENUE and DOCUMENT_TYPE: high-impact general journal (`references/venues/high-impact.md`), specialty or society journal (`specialty-journal.md`), selective conference (`conference.md`), thesis examination (`thesis.md`), funding panel (`funding-panel.md`). Unknown venue: `specialty-journal.md`. Hand its path to Triage and the Adjudicator. A pack describes what that kind of reviewer usually weighs; it never states a rule of a named venue and never changes a severity on its own.

## Proposals (v3.1)
When DOCUMENT_TYPE is `research or grant proposal`, the Adjudicator scores with the `r2-proposal` rubric (adjudication-rubric.md) and writes `"rubric": "r2-proposal"` in `scores.json`. If the funder's own criteria are in VENUE_RULES, map each to the nearest rubric criterion in `adjudication.md` and say where they differ. Applicants' own draft only: never rank or compare applicants.

## Standard mode merges
In standard mode, brief merged R2 with R3's checklist and merged R4 with R6's, and give R1 items 1 and 3 of R9's brief. R9 is folded into R1; R5 and R8 do not run unless triage activated R8.

## Economy mode (`BUDGET: economy`)
Suggest it when the user mentions limits or cost. Every Opus agent (R1, R2, Adjudicator) runs on Sonnet at the same effort; standard roster only (even if MODE is full: say so in the Stage 2 summary); R5 checks at most 8 references; R9 folded into R1; Cartographer, Verifier and Renderer unchanged. Log the substitution in `run_log.md`. Show `estimate_cost.py` output before Stage 1 in every mode.

## FOCUS
Only the listed lenses run (Cartographer, Triage, Verifier, Adjudicator and Renderer always run); the report header names the lenses not run and the criteria they alone inform are N/A.
