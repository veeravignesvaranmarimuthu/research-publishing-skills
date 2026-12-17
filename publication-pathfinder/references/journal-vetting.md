# Journal vetting

Every fact needs its source URL and the date checked. Metrics change every year (Scimago and JCR update annually), so AI memory is never a source.

## Checks for each journal

| Check | Where | What you want |
|---|---|---|
| Scopus coverage and quartile | scimagojr.com; Scopus Sources | Listed, coverage current (not discontinued), quartile in the best-matching category; note that a journal can be Q1 in one category and Q2 in another |
| Web of Science | mjl.clarivate.com | Listed in SCIE, SSCI, AHCI or ESCI (ESCI has no impact factor before 2023 data, check JCR) |
| Impact factor | JCR via the library | Current JIF and JCR quartile; never trust a JIF printed on a site without checking JCR |
| Field index | NLM Catalog (MEDLINE), ERIC, PsycINFO, Inspec, CAB, EconLit, regional indexes | Listed currently |
| Open access and fees | Journal's own fees page; DOAJ record | APC stated before submission; waivers; licence (CC BY common); hybrid vs full OA; whether the author's institution has a read-and-publish agreement |
| DOAJ | doaj.org | Listed (good sign for OA journals); DOAJ Seal a bonus |
| Ethics | publicationethics.org members | Journal or publisher is a COPE member |
| Peer review | Journal site | Type stated (single, double-blind, open); editor and board names verifiable at real institutions |
| Speed and acceptance | Journal site or publisher finder | Time to first decision and to publication; acceptance rate only if published by the journal |
| Policies | Author guidelines | Preprints, data sharing, AI use, article types, limits |
| General screen | thinkchecksubmit.org | Passes the checklist |

## Red flags (any one = `avoid` unless clearly explained)

- Promises acceptance, or peer review in a few days.
- Unsolicited emails inviting submissions, especially flattering ones outside your field.
- Fees hidden, or revealed only after acceptance.
- An "impact factor" from an unknown source (anything other than Clarivate JCR), or fake Scopus/WoS claims.
- **Hijacked journal:** the website differs from the address listed in Scopus, Web of Science, the NLM Catalog or DOAJ. Always reach the journal from the index's own link.
- Editorial board not verifiable, or scope absurdly broad ("medicine, engineering and management").
- Title imitating a famous journal; poor-quality published papers; no archiving (e.g. no CLOCKSS/Portico/LOCKSS) or no DOIs.
- Listed in Scopus's discontinued titles list.

## Verdict
`safe` (all core checks pass), `doubtful` (something unclear: list what the author must confirm), `avoid` (any red flag). Doubtful journals stay off the first-choice slot.

## Cache (v3)
Check `scripts/vet_cache.py get --journal <name>` before vetting: facts younger than 90 days are reused with their stored URL and date; only missing or stale facts are re-checked. Store each newly verified fact with `vet_cache.py put ... --source <official URL>`. Never cache a fact without a source URL, and never cache a `verify`-flagged fact as confirmed.
