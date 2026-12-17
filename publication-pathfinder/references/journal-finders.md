# Journal finder tools by field

Tools change names and layouts often. Before giving steps, open the page in this run if a browser or fetch tool is available; if a button has moved, look for the same words. Record the date checked.

## 1. Tools that take a title and abstract (use 2-4 per paper)

| Tool | Address | Covers | Login | Best for |
|---|---|---|---|---|
| Clarivate Manuscript Matcher (inside Master Journal List) | mjl.clarivate.com -> "Match Manuscript" | Web of Science journals, all publishers | free account | Any field where WoS indexing matters |
| JANE (Journal/Author Name Estimator) | jane.biosemantics.org | PubMed/MEDLINE journals | none | Medicine, nursing, health, life sciences, biomedical engineering |
| Elsevier Journal Finder | journalfinder.elsevier.com | Elsevier only | none | Any field; shows acceptance rate, speed, APC |
| Springer Nature Journal and funding finder | link.springer.com/journals (old journalsuggester.springer.com redirects) | Springer, BMC, Nature Portfolio | none | Any field; shows if the institution pays the OA fee |
| Wiley Journal Finder | journalfinder.wiley.com | Wiley only | none | Any field |
| Taylor & Francis Journal Suggester | authorservices.taylorandfrancis.com | T&F, Routledge | none | Social sciences, humanities, education, engineering |
| Sage Journal Recommender | journal-recommender.sagepub.com | Sage only | none | Social sciences, health, education, management |
| IEEE Publication Recommender (Find a Journal) | IEEE Author Center -> Find a Journal | IEEE journals and conferences | none | Electrical, electronic, computing, biomedical engineering |
| Other publisher finders | e.g. MDPI, Frontiers, Cambridge, Oxford, ACS, IOP, Emerald, De Gruyter author pages | that publisher | varies | Use when a publisher is already preferred |
| `scripts/journal_finder.py` | OpenAlex + DOAJ APIs | ~250k sources, all publishers | free OpenAlex API key | Every field; automated first list |

Steps for an abstract-matching tool (common pattern): open the site -> choose "match abstract" -> paste title and abstract (most limit to ~5,000 characters) -> pick the field if asked -> search -> apply filters (open access, indexing, fees) -> open each result's journal page from the tool's own link (avoids hijacked sites) -> note name, ISSN, why it matched.

## 2. Tools for subject search and ranking (no abstract needed)

| Tool | Address | Use |
|---|---|---|
| Scimago Journal & Country Rank (SJR) | scimagojr.com -> Journal Rankings | Quartile by Scopus category; tick "Only Open Access Journals"; filter region |
| Scopus Sources | scopus.com/sources (free view) | Confirm current Scopus coverage; CiteScore |
| Journal Citation Reports | jcr.clarivate.com (institutional) | Journal Impact Factor and JCR quartile |
| DOAJ | doaj.org -> Journals | Quality-checked open access; "Without fees" = diamond OA (no APC) |
| NLM Catalog | ncbi.nlm.nih.gov/nlmcatalog | "Currently indexed for MEDLINE" |
| ERIC journal list | eric.ed.gov | Education |
| Field and regional indexes | APA PsycINFO coverage list, Inspec, CAB Abstracts, EconLit, SciELO, Redalyc, J-STAGE, MyJurnal/MyCite, Garuda, CNKI, Latindex | Field or regional journals |
| Professional societies | the field's main society's journal list | Often the most trusted venues in the field |

## 3. Which tools by field (starting points; combine with MJL Manuscript Matcher and the script)

| Field family | Abstract finders | Ranking and indexing checks |
|---|---|---|
| Medicine, nursing, health professions, public health | JANE, Elsevier, Springer/BMC, Wiley, T&F, Sage | Scimago (Medicine, Nursing, Health Professions), NLM Catalog, JCR, DOAJ |
| Education (incl. medical and engineering education) | T&F, Sage, Springer, Elsevier, Wiley, JANE for health-professions education | Scimago (Social Sciences > Education), ERIC, JCR (SSCI) |
| Engineering, computing, physical sciences | IEEE, Elsevier, Springer, Wiley, T&F, publisher finders (ACS, IOP, ASME, ASCE, MDPI) | Scimago (Engineering, Computer Science...), Inspec, JCR (SCIE) |
| Biomechanics, sport and exercise science | JANE, Elsevier, Springer, T&F, Wiley | Scimago (Health Professions; Medicine; Engineering > Biomedical), NLM Catalog |
| Psychology and behavioural sciences | Sage, T&F, Wiley, Springer, Elsevier, APA journals list | Scimago (Psychology), PsycINFO, JCR (SSCI) |
| Biology, botany, agriculture, ecology, environment | Elsevier, Springer, Wiley, T&F | Scimago (Agricultural and Biological Sciences; Environmental Science), CAB Abstracts |
| Business, economics, management | Elsevier, Emerald, T&F, Sage, Wiley, Springer | Scimago, JCR (SSCI), field lists (e.g. ABDC, ABS/AJG, FT50) |
| Humanities, law, arts | T&F/Routledge, Sage, Cambridge, Oxford, De Gruyter, Brill | Scopus/A&HCI, ERIH PLUS, national lists, the field's society |

## 4. Making the shortlist

1. Put the abstract through the script plus 2-4 tools above. Journals suggested by two or more sources are strong candidates.
2. Add the author's own suggestions and journals that published the papers they cite most.
3. Remove journals that fail hard filters (fee, indexing, language).
4. Vet every remaining journal (`journal-vetting.md`), then rate fit.
5. Choose one first choice and two backups in a cascade: ambitious, realistic, safe.
