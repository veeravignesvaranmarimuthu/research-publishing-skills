# Source ledger: time-sensitive facts these skills state (shared, rev 3.1)

Every fact below appears in a skill file and can go out of date. **Rule (contract C2):** a fact whose `Verified on` is blank, or more than 12 months old, is presented to the author as "verify" with its URL, never as settled. When you confirm one on its official page, update the date here (maintainer) or say in the run log that it was confirmed in this run (agent). Journal facts are separate: they live in `vet_cache.py` with a 90-day limit. Reporting guidelines are in `reporting_guidelines.json` with their own dates.

| ID | Fact as the skills use it | Where used | Official source | Verified on |
|---|---|---|---|---|
| F01 | Clarivate Master Journal List has a "Match Manuscript" tool (free account) | journal-finders.md | https://mjl.clarivate.com | |
| F02 | JANE matches title/abstract to PubMed journals, no login | journal-finders.md | https://jane.biosemantics.org | |
| F03 | Elsevier Journal Finder covers Elsevier journals and shows speed and APC | journal-finders.md | https://journalfinder.elsevier.com | |
| F04 | Springer Nature journal and funding finder lives at link.springer.com/journals; journalsuggester.springer.com redirects | journal-finders.md | https://link.springer.com/journals | |
| F05 | Wiley, Taylor & Francis, Sage and IEEE publication finders exist at the addresses listed | journal-finders.md | publisher author-services pages | |
| F06 | Scimago quartiles update yearly from Scopus data | journal-vetting.md, journal-finders.md | https://www.scimagojr.com | |
| F07 | ESCI journals received a JIF from the 2023 JCR release (2022 data) onwards | journal-vetting.md | https://jcr.clarivate.com | |
| F08 | DOAJ "Without fees" filter identifies diamond OA journals | journal-finders.md, prompts.md | https://doaj.org | |
| F09 | NLM Catalog shows "Currently indexed for MEDLINE" | journal-vetting.md | https://www.ncbi.nlm.nih.gov/nlmcatalog | |
| F10 | Scopus publishes a list of discontinued titles | SKILL.md G3, journal-vetting.md | https://www.elsevier.com/products/scopus/content/content-policy-and-selection | |
| F11 | Elsevier's usual highlights rule: 3-5 bullets, at most 85 characters each (journal guide overrides) | stages.md (Stage 6) | the target journal's Guide for Authors | |
| F12 | Think. Check. Submit. checklist for journal screening | journal-vetting.md | https://thinkchecksubmit.org | |
| F13 | Sherpa Romeo / Open policy finder lists repository deposit permissions | discoverability.md | https://openpolicyfinder.jisc.ac.uk | |
| F14 | ICMJE Recommendations were updated in January 2026 (AI transparency, human accountability) | human-voice.md, submission.md | https://www.icmje.org/recommendations/ | 2026-07-24 (via K-Dense ledger; reconfirm) |
| F15 | COPE retired its 2017 Core Practices in 2024; a replacement Code of Conduct was announced for 2026. "COPE member" remains a valid vetting check | journal-vetting.md, D5 | https://publicationethics.org | 2026-07-24 (via K-Dense ledger; reconfirm) |
| F16 | CRediT has 14 contributor roles (ANSI/NISO Z39.104-2022); it records contributions and does not define authorship | submission.md, declarations_check.py | https://credit.niso.org | |
| F17 | ORCID iDs are 16 characters with an ISO 7064 11-2 check digit | declarations_check.py | https://support.orcid.org | |
| F18 | Crossref REST API: works, `updated-by` notices, `relation.is-preprint-of` | ref_check.py | https://api.crossref.org | |
| F19 | DataCite REST API resolves dataset and repository DOIs (`/dois/<doi>`) | ref_check.py | https://support.datacite.org/docs/api | |
| F20 | OpenAlex API key (`OPENALEX_API_KEY`) is needed by journal_finder.py | README, journal_finder.py | https://docs.openalex.org | |
| F21 | EQUATOR Network is the index of health reporting guidelines | triage, field packs | https://www.equator-network.org | |
| F22 | GRADE certainty levels: high, moderate, low, very low; downgrade domains risk of bias, inconsistency, indirectness, imprecision, publication bias | L4 brief, health-medicine pack | https://www.gradeworkinggroup.org | |
| F23 | PROSPERO registers systematic review protocols | health-medicine pack | https://www.crd.york.ac.uk/prospero/ | |
| F24 | Add-on tool names in addons.md (connector prefixes, plugin skill names) | addons.md | the session's tool list | checked each run by detection |

Maintainer routine (once a year, or before a release): open each URL, confirm the fact, write the date. Remove or rewrite facts that no longer hold, in the file that uses them as well as here.
