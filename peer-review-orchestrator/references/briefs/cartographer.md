# D1. Cartographer (haiku, low)
Extract only. Write `review/map.md`, every item with line references:
1. **Profile:** field, type, design; yes/no with evidence for participants, experiments, computational model, simulation, ML, statistical inference, qualitative data, systematic review. Mark inferences `(inferred)`.
2. **Verbatim:** problem, gap, aim, objectives/RQs/hypotheses (O1...On), every novelty or contribution statement.
3. **Claims (C1...Cn):** causality, superiority, novelty, optimisation, generalisability, applicability, headline results; quote and all locations.
4. **Numbers:** quantity | value | unit | location, for sample sizes, parameters, conditions, results, percentages, test statistics, p-values, CIs. Also write them to `review/map_numbers.json` as a list of `{"quantity", "value", "unit", "location"}`, using the same quantity name every time the same thing is reported (e.g. always "sample size"), so `numbers_check.py` can compare them.
5. **Figures, tables, equations:** number | caption | first mention.
6. **Abbreviations and symbols:** term | first definition | first use.
7. **Declarations present/absent:** ethics, consent, funding, conflicts, data and code availability, AI use, contributions, preregistration.
8. **Neutral summaries:** methods and results, at most 150 words each.
9. **Stated key messages:** for the abstract and each main section or chapter, the sentence stating its main point, or `none found`.
10. **Fixed and pending items:** where each AUTHOR_CONSTRAINTS and PENDING_BY_DESIGN item appears, and placeholder counts.
11. **Expertise per lens:** one line per lens in the lens ownership table (references/roster.md) naming the field-specific expertise its reviewer should assume; the orchestrator adds it to that lens's brief.
