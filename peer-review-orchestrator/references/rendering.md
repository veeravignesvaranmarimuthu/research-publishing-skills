# Stage 6: Renderer brief and outputs

**Load at Stage 6.**

Write `out/review_report.md`:
0. **Header:** manuscript, venue, mode, date, models; readiness; outcome today and after P1; both totals; venue rules used or `Format and limit checks skipped: no venue rules supplied`; declared fixed items and pending work; lenses not run (FOCUS); the weight-sensitivity range for each total; the line `Scores are uncalibrated: compare only with runs of the same skill revision and rubric.`; and the line `Draft for the authors: check every statement before acting on it or sending it.` State outcomes as suggestions ("suggested outcome"), never as a prediction of what the venue will do.
1. Overall assessment and logic-chain verdict.
2. Contribution statement.
3. Strengths, then the strongest counter-argument (R9, if run).
4. Fatal flaws / major correctable / minor correctable (IDs, one line each); **Decisions needed**; **Noted on fixed items**.
5. **Major comments:** Issue / Why it matters / Action (concrete: what to add, change or test, and where) / Priority / Fix cost / Depends on / Status / Location (section, heading, quote) / Example / Working (computed only).
6. Moderate comments (same fields, compact).
7. Minor comments, grouped by type.
8. **Section notes** (cite IDs, do not repeat text): title, abstract and keywords (with proposals); introduction; literature; methods (V&V, reproducibility, assumptions); results (recomputation with working); figures and tables; flow (key-message table); discussion; limitations; conclusions; references; writing (revision pairs); voice and authorship (voice table, AI-use declaration result).
9. Claim-evidence table.
10. Consistency discrepancies.
11. Compliance (if R8 ran).
12. Scores: both columns and both totals.
13. Likely reviewer questions.
14. **Roadmap:** P1, P2, P3, Pn lists, then | Priority | Section | Problem | Action | Benefit | Fix cost | Depends on | IDs |.
15. Top five changes.

Appendix: verification counts; what could not be assessed and why; agents and models.

**Tone.** Critique the work, not the people: no "the authors fail to", "sloppy", "obviously"; give each Major an action the authors can take. `lint_report.py` enforces decision wording, the accountability line and Major-comment fields, and warns on tone.

**After the Renderer (scripts):** `lint_report.py --report out/review_report.md --findings adjudicated.jsonl --ms ms` (failures go back to the Renderer); `tracker_sync.py export --items adjudicated.jsonl --out out/action_tracker.csv [--keep <older tracker>] [--no-quotes]` (`--no-quotes` drops verbatim manuscript text: use it whenever the board goes to a cloud sheet) (the co-author board: columns id, priority, severity, fix_cost, depends_on, finding_status, section, location, quote, problem, action, author_decision, reason, done, owner, status, due, note; `author_decision` = `will address | will not address | not on point` and `owner/status/due/note` are left blank for the authors).
