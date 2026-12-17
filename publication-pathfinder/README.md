# Publication Pathfinder rev3.1

A field-agnostic publishing assistant that takes a draft (or thesis) through to a submitted and published paper. It works alone, or with `peer-review-orchestrator` for the deep readiness review.

## Install
Copy the whole `publication-pathfinder/` folder into your skills folder (e.g. `~/.claude/skills/`), or install it as part of a plugin, so `SKILL.md`, `references/`, `scripts/`, `assets/` and `tests/` stay together. If you keep both skills in one repository, edit shared files only under `shared/` and run `python tools/sync_shared.py` (see the repo kit's `SHARED.md`).

## Stage order
0 Intake, 1 Profile, 2 Interview, 3 Parallel tracks (3A scout, 3B triage, 3C discoverability), 4 Readiness (4B benchmark, 4R recheck), 5 Vetting and fit, 6 Tailor (6F figures), 7 Submission pack, 8 After the decision.

Modes:
- `full`: stages 0-8.
- `find`: 0, 1, 2, 3, 5.
- `ready`: 0, 1, 2, 4.
- `pack`: 0, 1, 2, 6, 7.
- `visuals`: 0, 1, 2, 6F.
- `respond`: 8.
- `present` (new): posters and talks.
- `portfolio`.

Working files go to `pub/`. Readiness outputs are in `pub/readiness/` (renamed from `pub/review/` in rev3.1). The orchestrator's own folder is still `review/`.

## New in rev3.1
- **Reporting guidelines** come from a dated catalogue (`references/reporting_guidelines.json`) through `select_guidelines.py`. `references/source_ledger.md` lists the other time-sensitive facts; any fact not checked in the last 12 months is shown as "verify".
- **`rules.md`** opens with a compliance note and a "submission stages" block. Where a journal accepts a format-free first submission, the draft moves down the cascade without being reformatted.
- **Official templates** are used at Stage 6. `pdf_check.py` checks page count, page size and font embedding.
- **Framing numbers:** every number the framing editor writes carries a source anchor, and `pack_numbers_check.py` confirms each one against the manuscript.
- **Declarations:** `assets/declarations_template.json` is checked by `declarations_check.py`. It covers CRediT roles, ORCID check digits, a single corresponding author, the AI-use fields and the required statements. ICMJE authorship and COPE wording checks were added to the checklist.
- **Stage 8** sorts each reviewer comment as fix, clarify, partly, disagree with evidence, or out of scope. Each reply is kept in proportion to its comment.
- **Gate G4** offers the `literature-review` add-on when a review article lacks a documented search, with a warning about the data it sends.
- **Review grading:** L4 and the health pack use GRADE certainty. L2 adds the estimand, unit of inference, prespecification and missing data.
- **Planning path:** the `hypothesis-generation` add-on is used for rival hypotheses.
- **Interview:** now records PERMISSION, AI_POLICY_CHECKED and RETENTION, which are passed to the orchestrator (contract v1.1).
- **Reference check:** `ref_check.py` looks up dataset DOIs at DataCite and flags preprints that now have a published version.
- **Action board:** `tracker_sync.py export --no-quotes` writes it for cloud sheets.
- **Labelling and frontmatter:** every draft is labelled "Draft for the authors". The frontmatter now leads with the trigger and adds license, compatibility and version fields.
- **Fixes:** `briefs.md` is in order (D1-D8, L1-L4); the duplicate "Field packs" item is removed; the dangling `MIGRATION.md` reference is gone (see `CHANGELOG.md`).
- **Tests:** `python -m pytest tests`.

## Needs
Python 3.9+ (standard library only). Optional:
- network access to api.crossref.org and api.datacite.org for the reference check;
- an OpenAlex API key (`OPENALEX_API_KEY`) for the journal finder;
- matplotlib for figures (Stage 6F);
- poppler (`pdfinfo`, `pdffonts`) or pypdf for an exact PDF check;
- pytest for the tests.

## Credits
rev3.1 adapts ideas, and the reporting-guideline entries marked in the catalogue, from Scientific Agent Skills by K-Dense Inc. (MIT). All text is rewritten.
