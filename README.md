# Research publishing skills for Claude Code

Two companion [Claude Code skills](https://docs.claude.com/en/docs/claude-code/skills) for researchers taking their own work from draft to publication:

| Skill | What it does |
|---|---|
| [`publication-pathfinder`](publication-pathfinder/README.md) | Field-agnostic publishing assistant: profiles the manuscript, interviews the author, finds and vets journals, checks readiness, tailors the paper to a venue, builds the submission pack, and helps after the decision (reviewer responses, presenting, planning several papers from one project). |
| [`peer-review-orchestrator`](peer-review-orchestrator/README.md) | Multi-agent pre-submission review of your own manuscript, run like a demanding review panel: editor-style triage, up to nine lens reviewers in parallel, verification of every finding against the text, adjudication, scores, and a prioritised revision roadmap. |

Each skill works on its own. Together, Pathfinder hands the manuscript to the Orchestrator for the deep readiness review through a versioned handoff file (`shared/references/handoff/CONTRACT.md`).

> **Use them only on your own work,** or on work whose authors agree. Never on a manuscript you received in confidence as a reviewer. Both skills keep manuscript content on your machine unless you choose an add-on that sends it elsewhere (see `shared/references/addons.md`).

## Install

Copy one or both skill folders into your skills folder, keeping each folder whole (`SKILL.md`, `references/`, `scripts/`, `tests/`, and `assets/` for Pathfinder):

```bash
git clone https://github.com/veeravignesvaranmarimuthu/research-publishing-skills.git
cp -r research-publishing-skills/publication-pathfinder research-publishing-skills/peer-review-orchestrator ~/.claude/skills/
```

On Windows (PowerShell):

```powershell
Copy-Item -Recurse research-publishing-skills\publication-pathfinder, research-publishing-skills\peer-review-orchestrator $HOME\.claude\skills\
```

**Needs:** Claude Code (subagents that accept a model and effort setting, file access and a shell), Python 3.9+ (scripts use the standard library only). Optional extras for each skill are listed in its `SKILL.md` (`compatibility`) and README.

## Repository layout

```
publication-pathfinder/      skill (self-contained once copied)
peer-review-orchestrator/    skill (self-contained once copied)
shared/                      canonical copies of the files both skills ship (scripts, references, tests)
tools/sync_shared.py         copies shared/ into both skills and keeps shared.lock.json; tests in tools/tests/
shared.lock.json             sha256 of every shared file
SHARED.md                    how the shared files are maintained
```

Each skill folder already contains its copy of the shared files, so it works when copied alone. Edit shared files only under `shared/`, then run `python tools/sync_shared.py`. See [SHARED.md](SHARED.md).

## Development

```bash
python -m pip install pytest
python tools/sync_shared.py --check                  # skill copies match shared/ and the lock
python -m pytest shared/tests tools/tests
(cd publication-pathfinder && python -m pytest tests)
(cd peer-review-orchestrator && python -m pytest tests)
```

CI runs the same checks on Linux, Windows and macOS (`.github/workflows/tests.yml`).

Time-sensitive facts (reporting-guideline versions, publisher policies) carry a source URL and a check date in `shared/references/reporting_guidelines.json` and `shared/references/source_ledger.md`. Entries with no date have not been checked yet; please verify them before relying on them, and pull requests that add a date are welcome.

## Credits and licence

See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) for the licence and for the projects whose ideas these skills adapt.
