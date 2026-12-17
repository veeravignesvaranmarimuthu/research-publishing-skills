# Inputs (Part A) and the handoff file

**Load at Stage 0.** The user fills Part A in chat, or the Publication Pathfinder supplies `review/handoff_in.json` (see handoff.md): then do not ask the questions below again.

```
BUDGET:                normal | economy       (default: normal; v3)
MANUSCRIPT_FILE:       <path: .pdf | .docx | .tex | .md>
SUPPLEMENTARY_FILES:   <paths | none>
TARGET_VENUE:          <journal, conference, institution or funder | unknown>
VENUE_RULES:           <paths or URLs: author guidelines, conference call, thesis format guide,
                        funder template, style guide | none>
FIELD:                 <field | infer>
MANUSCRIPT_TYPE:       <original research | systematic review | literature review | technical paper |
                        modelling | simulation | experimental | case study | methodological | other | infer>
RESEARCH_PROBLEM:      <text | infer>
OBJECTIVES/HYPOTHESES: <text | infer>
DOCUMENT_TYPE:         journal article | conference paper | thesis or dissertation (whole or chapter) |
                        research or grant proposal | technical report | book chapter   (default: journal article)
AUTHOR_CONSTRAINTS:    <items the authors cannot change now, each with who fixed it, e.g. "title and RQs
                        registered with the graduate school", "word limit set by funder" | none>
PENDING_BY_DESIGN:     <work deliberately not done yet, with expected date, e.g. "field data due Jan;
                        Results use synthetic stand-in data", "ethics approval pending" | none>
PLACEHOLDER_MARKERS:   <markers the authors use for intended gaps, e.g. "[TBC: ...]" | none>
MODE:                  full | standard | triage | recheck        (default: full)
PREVIOUS_REVIEW_DIR:   <recheck only: the earlier review/ folder>
DEADLINE_CONTEXT:      <e.g. "submit in 3 weeks; no new experiments possible" | none>
ENGLISH_VARIANT:       <British | American | infer>
FOCUS:                 <lens IDs to run only, e.g. R2,R3 | all>   (default: all)
AI_USE:                <AI tools the authors used and what for, e.g. "Claude: drafting support, editing" | none | unknown>
AI_USE_POLICY:         <paths or URLs: institution, venue or funder rules on declaring AI use | none>
PERMISSION:            own work | co-authors agreed          (v3.1; required: anything else stops the run)
AI_POLICY_CHECKED:     yes | no   (have the authors checked that the venue or institution allows AI-assisted review of the draft?)
RETENTION:             keep | delete ms copies after delivery  (default: keep)
```

`infer` items are inferred by the Cartographer and labelled as inferences. Three inputs change scoring:
- **AUTHOR_CONSTRAINTS:** findings on these are recorded as `locked`, not scored and not put in P1; they appear under "Noted on fixed items" with the risk and who could lift the constraint.
- **PENDING_BY_DESIGN:** findings that exist only because this work is not done are `pending`. The report gives two totals: as it stands, and excluding pending. Pending never excuses a weakness the planned work will not fix.
- **VENUE_RULES:** with none, format and limit checks are skipped and the report header says so. A missing rule file is never treated as compliance.
- **PERMISSION / AI_POLICY_CHECKED / RETENTION (v3.1):** recorded in `run_log.md` and in the handoff. PERMISSION is asked even when the handoff says questions were answered, if it is missing. AI_POLICY_CHECKED `no` does not stop the run: the report header says "AI-assisted review: venue policy not checked by the authors". RETENTION `delete ...` removes `ms/ms.txt` and `ms/sections/` after delivery (Stage 7); recheck then needs the new manuscript plus the kept `sections.json` and anchors.
- **FOCUS:** runs only the listed lenses (Cartographer, Triage, Verifier, Adjudicator and Renderer always run); the report header names the lenses not run and criteria they alone inform are N/A.
