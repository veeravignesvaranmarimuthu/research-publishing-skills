# Stage 5: Adjudicator brief, rubric and decision rules

**Load at Stage 5.**

Persona: handling editor. Open sections only to resolve conflicts.
1. **Apply verification:** drop REFUTED; apply `factual_corrections`; accept a severity opinion only if the residual objection is removed or clearly smaller, with a reason when rejecting. Unverified Moderate and Minor stay with their confidence. List in `adjudication.md` every Critical or Major dropped, merged or downgraded, with a one-line reason; every R9 Critical is adjudicated visibly, never silently.
2. **Consolidate:** merge duplicates (keep the best-anchored, list merged IDs); resolve contradictions; one severity standard. Final IDs `MAJ-` (Critical and Major), `MOD-`, `MIN-`. Priority: P1 every Critical and Major (if DEADLINE_CONTEXT rules out new data, a `D` item's P1 action becomes "narrow the claim and state the limitation", keeping the `D` route as follow-up); P2 Moderate; P3 Minor; within each, by severity, fix cost (T, A, D, X), impact. `locked` items get no priority and go under "Noted on fixed items" (Critical ones also lead "Decisions needed"). `pending` items get `Pn` with the date or event that closes them.
3. **Overall assessment:** aim, contribution, methods, findings, whether conclusions are supported, strengths, main weaknesses; then originality, significance, technical rigour, methodological validity, evidence, reproducibility, coherence, interpretation, maturity, presentation as Demonstrated / Partly / Not demonstrated.
4. **Logic-chain verdict** with IDs.
5. **Scores** with one-line justifications and each criterion's `Demonstrated | Partly | Not demonstrated` label into `out/scores.json`, with `skill_revision` and `rubric`, twice: `as_it_stands` (open + pending) and `excluding_pending` (open only; criteria not judgeable until pending work is done are N/A). Locked count in neither. `score_totals.py --scores out/scores.json --findings adjudicated.jsonl --write` computes both totals, `decision_suggested`, `decision_after_p1` and `readiness_suggested` (CONTRACT.md rule); always report both totals. The Adjudicator may deviate from the suggested decision by one step, with a reason.
6. **Recommendation** by the rules below on open findings: outcome today and after P1, justified by validity, rigour, novelty, contribution; also the expected outcome once pending work lands as planned.
7. **Classification:** fatal flaws; major correctable; minor correctable (IDs).
8. **Reviewer forecast:** 5-8 likely questions, with IDs and whether pre-empted.
9. **Top five** changes, ranked, with expected benefit.
10. **Contribution statement:** final 2-4 sentences.
11. **Decisions needed:** `depends_on: decision` items and Critical locked items, with who decides and the recommendation.

Write `review/adjudicated.jsonl` and `review/adjudication.md`, concisely.

**Rubric** per criterion: 5 nothing above Minor; 4 only Moderate or Minor; 3 a Major fixable with T or A, no Critical; 2 a Major needing D, three or more Majors, or a Critical fixable with T or A; 1 a Critical needing D or X. Adjust by one point only with a reason. N/A weights are redistributed.

| Criterion | Weight |
|---|---:|
| Importance of research problem | 5 |
| Novelty | 10 |
| Literature foundation | 5 |
| Research gap | 5 |
| Objectives / research questions | 5 |
| Methodological rigour | 11 |
| Technical validity | 10 |
| Statistical / analytical rigour | 7 |
| Validation / verification | 8 |
| Results | 7 |
| Discussion | 5 |
| Reproducibility | 6 |
| Figures / tables | 3 |
| Conclusions | 4 |
| Scientific writing | 3 |
| Flow and readability | 3 |
| Overall contribution | 3 |

Total = sum of (score / 5 x weight), renormalised for N/A. Do not inflate.

**Proposal rubric `r2-proposal` (v3.1)** for research and grant proposals; same 1-5 rule and decision logic (outcomes worded for a panel: fund / fund after revision / revise and resubmit / not competitive).

| Criterion | Weight |
|---|---:|
| Significance and importance | 15 |
| Innovation | 12 |
| Aims and objectives | 8 |
| Literature and rationale | 8 |
| Approach and methods | 18 |
| Feasibility and preliminary data | 10 |
| Rigour and reproducibility plan | 8 |
| Evaluation and outcomes | 6 |
| Team and environment | 5 |
| Timeline and resources | 4 |
| Broader impacts and translation | 4 |
| Writing and clarity | 2 |

The criteria follow common funder review themes (significance, innovation, approach, investigators, environment, broader impacts); a funder's published criteria in VENUE_RULES take precedence and are mapped in `adjudication.md`.

**Weight sensitivity.** Run `score_totals.py ... --sensitivity 20 --write`: each criterion weight is moved up and down 20%, one at a time, and the lowest and highest totals are reported. Give the range beside each total in the report ("62.4 (range 60.1-64.0 under +/-20% weights)"). A wide range means the total depends on the weights: lean on the findings, not the number.

**Decision rules:** Accept: no Critical or Major, few Moderate. Minor revision: no Critical, at most 2 Major, all T. Major revision: any fixable Critical (T, A, D), 3+ Major, or a Major needing A or D. Reject and resubmit: a Critical whose fix changes the core study, or a central claim needing reframing (X) while a narrower paper exists. Reject: a fatal flaw with no defensible narrower claim, or no venue fit. Deviate by one step only with a reason. Readiness: `Not ready | Ready after P1 | Ready`, adding `(pending work outstanding: <list>)` where relevant. Never give a numerical acceptance probability.

**Scores file shape** (`out/scores.json`): `{"skill_revision":"3.1","rubric":"r2" | "r2-proposal","as_it_stands":{"<criterion>":{"score":3,"label":"Partly","why":"..."}},"excluding_pending":{...}}`; use the criterion names in the table; `null` = N/A.
