# Author interview (Stage 2, after the Stage 1 profile)

The Profiler has already read the manuscript. Do not ask what `pub/profile.md` answers. Ask in batches, number the questions, offer a default for each, and accept "skip" or "not sure". Write answers to `pub/inputs.md` using the Part A form below (`KEY: value` lines; `build_handoff.py` and `score_shortlist.py --goals` read it).

## Step 1: confirm what the profile inferred (one short list)
Show: field and subfield, article type, study design, current title, where the paper seems to be (draft state), declarations present or missing (ethics, consent, registration, funding, conflicts, data, AI use), language and variant. Ask: "Correct anything that is wrong." Skip questions 1-4 below for items they confirm. With no manuscript (planning path) there is no profile: ask questions 1-4 in full.

## Step 2: round 1, only what the profile cannot answer (one message)
1. **What are you publishing?** (journal article, review, case report, conference paper, thesis chapter, short communication, other.) Only if the profile is unsure.
2. **Field and topic in one line, in your words** (e.g. "nursing education - simulation training"). Only if the profile is unsure.
3. **Study design.** Only if unsure.
4. **Where is the paper now?** idea | data collected | rough draft | full draft | already submitted or rejected (attach the letter and reviews).
5. **What matters most? Rank your top three:** indexing (Scopus, Web of Science, MEDLINE, other) | quartile or impact factor | speed to decision | free or low fee | open access | reaching a specific audience | a requirement from your university, employer or funder (state it exactly, e.g. "Scopus-indexed Q1-Q2 for PhD graduation").
6. **Budget for publication fees:** none | up to an amount | institution or funder pays | do not know.
7. **Deadline:** date and reason, or none.
8. **Journals already in mind?** Names, or "none".

## Step 3: round 2, only for gaps that change the outcome
- **Institution and country** (read-and-publish agreements, country fee waivers, funder mandates such as Plan S) and **funder** rules.
- **Co-authors and supervisor:** who must approve the target journal and final text; agreed author order.
- **Ethics and consent:** approval body and number, consent type, trial or protocol registration (when the profile shows them missing).
- **Data and code:** can they be shared? Where (repository with DOI)?
- **AI use so far:** tools and purpose (decides the AI-use statement).
- **Preprint:** posted already, or wanted?
- **Things that cannot change:** registered title, thesis rules, a sponsor's wording.
- **Reference manager:** Zotero, Mendeley, or neither? (Library check in Stage 0 and 7; an export is enough.)
- **Experience:** first paper, or how many before? (Sets how much to explain.)

## Planning path (no manuscript yet)
Ask: the research question; what was done (design, sample or system, main measures); the three most important results with numbers; why it matters and to whom; what is new compared with the closest published work. Then propose the article type, a draft title and abstract for journal finding, and an outline. Stop until a draft exists.

## Part A form (`pub/inputs.md`)
```
MANUSCRIPT_FILE:      <path .docx | .pdf | .tex | .md | none yet (idea or thesis chapter)>
DOCUMENT_TYPE:        journal article | conference paper | thesis chapter -> article | review | case report |
                      short communication | book chapter | preprint | other
FIELD / SUBFIELD:     <author's words, e.g. "biomechanics - running gait"; infer if blank>
STUDY_DESIGN:         <e.g. RCT, survey, qualitative, simulation, field experiment, systematic review, theory>
CAREER_STAGE:         student | early career | mid | senior   (changes tone and how much is explained)
GOALS (ranked):       e.g. indexed in Scopus/WoS | quartile Q1-Q2 | speed | low or no fee | open access |
                      specific audience | institutional requirement (e.g. "Scopus Q2 for graduation")
BUDGET_FOR_FEES:      <amount and currency | none | institution pays | unknown>
INSTITUTION/FUNDER:   <for read-and-publish agreements, APC waivers, OA mandates (e.g. Plan S)>
DEADLINE:             <date and reason | none>
TARGET_JOURNAL:       <name | none>
PREVIOUS_ATTEMPTS:    <journals already tried, decisions, reviewer comments files | none>
CONSTRAINTS:          <things that cannot change: registered title, thesis rules, co-author agreements>
AI_USE:               <tools used and for what | none | unknown>
PERMISSION:           <own work | co-authors agreed>   (v3.1; asked in the first batch; anything else: stop and explain)
AI_POLICY_CHECKED:    <yes | no>   (has the author checked that the venue and institution allow AI-assisted help with the draft?)
RETENTION:            <keep | delete ms copies after delivery>   (default keep)
LANGUAGE:             <publication language; British or American English>
```

Optional extra lines used by the handoff: `PENDING_BY_DESIGN: text | due date; ...`, `PLACEHOLDER_MARKERS: [AUTHOR TO COMPLETE]; ...`, `FOCUS: ...`. CONSTRAINTS may carry `(fixed by X)` after each item. `GOALS (ranked)` should be a numbered list in the author's order: `score_shortlist.py --goals` turns it into weights (no fee budget gives fee weight 30).

## After the interview
Repeat back a five-line summary ("You want a Scopus Q1-Q2 open access journal in sport science, fee under USD 1,500, decision before June...") and ask for a yes or corrections before Stage 3. Then explain in two lines what happens next.
