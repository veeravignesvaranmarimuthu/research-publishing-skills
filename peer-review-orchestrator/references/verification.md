# Stage 4: Verification

**Load at Stage 4.** Order: (1) `quote_check.py` on every `ledger/*.jsonl` (rule B1.13); failures go back to that lens once; second failure: rerun with `--mark` (sets `quote_unverified`, which sends the finding to verification). (2) `batch_findings.py` writes `verify/todo_batch_<n>.jsonl` (at most 10 findings, grouped by section; selection = rule B1.7; `locked` never verified). (3) One Verifier per batch, all launched in one message; each writes `verify/batch_<n>.jsonl`.

Brief for the Verifier (send: "Read `review/contract.md` first. Then:" + brief + its `todo_batch_<n>.jsonl` path + the sections it cites):

Try to refute each finding in your batch:
1. Is the quote verbatim, unique, and under the stated heading?
2. Search the whole manuscript and supplements, with synonyms, for contrary evidence (thoroughly for `absent`).
3. Recompute numbers where possible and check `working` adds up.
4. Is `status` right? `pending` that planned work would not fix is `open`; a fixed item is `locked`.
5. Is severity proportionate under C3?
6. For Critical and Major: is `norm_source` real and does it apply here (C2.11)? Judge the claim, not its wording (C2.13).

One line per finding to `verify/batch_<n>.jsonl`:
`{"id":"...","verdict":"CONFIRMED|RESCOPED|REFUTED","factual_corrections":{...},"severity_opinion":{"proposed":"...","residual_objection":"what a reviewer would still object to","removed":"yes|partly|no"},"evidence":"locations and quotes"}`
A wrong location or overstated severity on a real issue is `RESCOPED`. "Partly addressed" is not by itself a reason to downgrade: name the remaining objection. Propose upgrades when worse than stated.
