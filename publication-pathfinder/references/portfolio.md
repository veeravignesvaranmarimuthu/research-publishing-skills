# Portfolio mode: several papers from one thesis or project

## Why it matters
Most thesis-derived papers fail for portfolio reasons rather than single-paper reasons: two papers that answer the same question (salami slicing), text recycled between papers or from the thesis without disclosure, two papers sent to the same journal at once, or a sequence that does not meet the institution's requirement in time.

## Planning rules
1. **One distinct core question per paper.** Write it as one sentence in `portfolio.csv`. If two questions can be answered by the same results table, merge the papers.
2. **Order by dependency and risk.** Papers that need no new data (reviews, methods, policy analyses) go first. Papers that depend on data not yet collected get a date and a fallback.
3. **One journal per paper at a time.** Do not send two papers from the same project to the same journal in the same period unless they are clearly different and the editor is told. Never submit the same paper to two journals at once.
4. **Cite and disclose.** Later papers cite earlier ones. Every paper states in its cover letter (and, if the journal asks, in the manuscript) that it derives from the author's thesis. Check the university's rules and each journal's prior-publication policy.
5. **Reuse of text.** Methods descriptions may overlap if cited, but introductions, discussions and conclusions must be written fresh. Run `scripts/overlap_check.py` before every submission.
6. **Count against the requirement.** Record which institutional rule each paper meets (e.g. "indexed journal, counts toward graduation"). Confirm with the supervisor or graduate school what counts; rules differ.
7. **Authorship agreed early.** Order and CRediT roles per paper, agreed with co-authors before drafting.

## portfolio.csv columns
`id, title, article_type, core_question, data_source, target_journal, cascade, status, submitted, decision, deadline, counts_for`

Status values: `planned | drafting | internal review | ready | submitted | under review | revise | resubmitted | accepted | published | rejected`.

## Overlap thresholds (guidance, not rules)
`overlap_check.py` reports shared 8-word sequences. Treat a single shared passage of 40 words or more in the introduction, discussion or conclusion as something to rewrite. In methods, shared standard wording is usually acceptable if the earlier work is cited. Journals run their own similarity checks; their editors decide what is acceptable.

## Dashboard and reminders (v3)
- `python scripts/portfolio.py pub_portfolio/portfolio.csv --html pub_portfolio/dashboard.html [--need N] [--overlap pub/readiness/overlap.md]` writes a static page (no network, no scripts): status per paper, deadlines (overdue in red), same-journal clashes, similar core questions and, when given, the text-overlap report. Run it at the start of every portfolio session.
- `python scripts/deadlines.py` lists portfolio deadlines and `pub/decisions.md` follow-ups due within 14 days; show it at the start of every invocation.
- `pub_portfolio/journal_cache.jsonl` (`vet_cache.py`) is shared by all papers in the portfolio, so a journal vetted for one paper is not re-vetted for the next within 90 days.
