"""Regression tests for estimate_cost, metrics, handoff write-out/check-hash and state (shared)."""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
from pathlib import Path

import pytest

import estimate_cost
import handoff
import metrics
import state


def jsonl(path: Path, rows: list, bom: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows) + "\n"
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return path


# ---------- estimate_cost ----------
def test_calibration_does_not_count_base_twice(tmp_path: Path) -> None:
    m = jsonl(tmp_path / "metrics.jsonl", [{"type": "run", "skill": "orchestrator", "mode": "standard",
                                             "budget": "normal", "words": 5000, "tokens": 65_000}], bom=True)
    e = estimate_cost.estimate(5000, "orchestrator", "standard", metrics=[m])
    assert e["calibrated"] and e["tokens_estimate"] == 65_000


def test_calibration_ignores_bad_records(tmp_path: Path) -> None:
    m = jsonl(tmp_path / "metrics.jsonl", ["[1]", "{bad", {"type": "run", "skill": "orchestrator", "mode": "standard",
                                                           "words": "x", "tokens": None}])
    assert not estimate_cost.estimate(1000, "orchestrator", "standard", metrics=[m])["calibrated"]


# ---------- metrics ----------
def test_metrics_missing_fields_and_bom(tmp_path: Path) -> None:
    jsonl(tmp_path / "metrics.jsonl", [{"type": "agent", "tokens": 100}, {"type": "agent", "seconds": None},
                                      "not json", "[]"], bom=True)
    s = metrics.summarize(tmp_path)
    assert s["agents"] == 2 and s["tokens"] == 100 and s["minutes"] == 0


def test_tracker_csv_bom_and_precedence(tmp_path: Path) -> None:
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "roadmap.csv").write_bytes(b"\xef\xbb\xbfpriority,x\nP1,a\nP1,b\n")
    (tmp_path / "roadmap.csv").write_text("priority,x\nP9,z\n", encoding="utf-8")
    assert metrics.summarize(tmp_path, "pathfinder")["items_by_priority"] == {"P1": 2}


def test_severity_rules_shared_by_metrics_and_handoff(tmp_path: Path) -> None:
    jsonl(tmp_path / "out" / "adjudicated.jsonl", [
        {"severity": "critical", "status": "open"}, {"severity": "Major"}, {"severity": "MAJOR", "status": "Pending"},
        {"severity": "Minor", "status": "locked"}, {"severity": "Minor", "status": "resolved"}])
    s = metrics.summarize(tmp_path)
    assert s["findings_by_severity"] == {"Critical": 1, "Major": 2, "Moderate": 0, "Minor": 0}
    items, _ = metrics.findings(tmp_path)
    assert handoff.count_findings(items) == {"critical": 1, "major": 2, "moderate": 0, "minor": 0}


def test_summary_twice_appends_once(tmp_path: Path) -> None:
    jsonl(tmp_path / "metrics.jsonl", [{"type": "agent", "tokens": 10, "seconds": 60}])
    args = ["summary", str(tmp_path), "--mode", "standard", "--words", "100"]
    assert metrics.main(args) == 0 and metrics.main(args) == 0
    runs = [r for r in metrics.read_jsonl(tmp_path / "metrics.jsonl") if r["type"] == "run"]
    assert len(runs) == 1
    assert len((tmp_path / "run_log.md").read_text(encoding="utf-8").splitlines()) == 1


# ---------- handoff ----------
def write_out_args(rd: Path, **kw) -> argparse.Namespace:
    base = dict(review_dir=str(rd), mode="standard", status="complete", gate=None, gate_reason=None,
                reporting_guideline=None, skill_version="3.1", decision=None, readiness=None, out=None)
    return argparse.Namespace(**{**base, **kw})


def test_write_out_reads_findings_from_out_folder(tmp_path: Path) -> None:
    jsonl(tmp_path / "out" / "adjudicated.jsonl", [{"severity": "Major"}, {"severity": "Minor"}])
    dest, errs = handoff.write_out(write_out_args(tmp_path))
    assert errs == []
    counts = json.loads(dest.read_text(encoding="utf-8"))["counts"]
    assert counts["major"] == 1 and counts["minor"] == 1


def handoff_in(tmp_path: Path, file_value: str, sha: str) -> Path:
    doc = {"contract_version": "1.1", "caller": {"skill": "publication-pathfinder", "version": "3.1", "stage": "4"},
           "mode": "standard", "budget": "normal", "manuscript": {"file": file_value, "sha256": sha},
           "part_a": {"TARGET_VENUE": "unknown", "FIELD": "x", "DOCUMENT_TYPE": "journal article"}}
    p = tmp_path / "review" / "handoff_in.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


def test_check_hash_missing_file_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = handoff_in(tmp_path, "nowhere.docx", "0" * 64)
    assert handoff.check_file(p, "handoff_in.schema.json", "in")[1] == []
    monkeypatch.chdir(tmp_path)
    assert handoff.main(["validate-in", str(p), "--check-hash"]) == 1


def test_check_hash_relative_to_handoff_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    p = handoff_in(tmp_path, "m.docx", hashlib.sha256(b"manuscript").hexdigest())
    (p.parent / "m.docx").write_bytes(b"manuscript")
    assert handoff.check_file(p, "handoff_in.schema.json", "in")[1] == []
    monkeypatch.chdir(tmp_path)  # file is beside the handoff, not in the current folder
    assert handoff.main(["validate-in", str(p), "--check-hash"]) == 0


# ---------- state ----------
def test_state_corrupt_file(tmp_path: Path) -> None:
    (tmp_path / "state.json").write_text("{bad", encoding="utf-8")
    with pytest.raises(ValueError, match="corrupt"):
        state.init(tmp_path, "standard", "abc")
    act, st = state.init(tmp_path, "standard", "abc", force=True)
    assert act == "fresh" and (tmp_path / "state.json.old").exists()


def test_state_resume_updates_budget_only_when_given(tmp_path: Path) -> None:
    state.init(tmp_path, "standard", "abc", budget="normal", agents=["R1"])
    assert state.init(tmp_path, "standard", "abc")[1]["budget"] == "normal"
    act, st = state.init(tmp_path, "standard", "abc", budget="economy")
    assert act == "resume" and st["budget"] == "economy"


def test_state_check_restart_lists_no_done(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    state.init(tmp_path, "standard", "abc", agents=["R1"])
    state.set_agent(tmp_path, "R1", "done")
    assert state.main(["check", str(tmp_path), "--mode", "standard", "--sha", "other"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "restart" and out["done"] == []


def test_state_stage_is_int(tmp_path: Path) -> None:
    state.init(tmp_path, "standard", "abc")
    assert state.main(["stage", str(tmp_path), "3"]) == 0
    assert state.load(tmp_path)["stage"] == 3


def test_state_parallel_agent_updates_are_not_lost(tmp_path: Path) -> None:
    names = [f"A{i}" for i in range(12)]
    state.init(tmp_path, "standard", "abc", agents=names)
    threads = [threading.Thread(target=state.set_agent, args=(tmp_path, n, "done")) for n in names]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    st = state.load(tmp_path)
    assert all(st["agents"][n]["status"] == "done" for n in names)
    assert not (tmp_path / "state.json.lock").exists()


def test_summary_logs_again_when_findings_change(tmp_path: Path) -> None:
    jsonl(tmp_path / "metrics.jsonl", [{"type": "agent", "tokens": 10, "seconds": 60}])
    args = ["summary", str(tmp_path), "--mode", "standard", "--words", "100"]
    metrics.main(args)
    jsonl(tmp_path / "adjudicated.jsonl", [{"severity": "Major"}])
    metrics.main(args)
    assert len((tmp_path / "run_log.md").read_text(encoding="utf-8").splitlines()) == 2
    assert sum(r["type"] == "run" for r in metrics.read_jsonl(tmp_path / "metrics.jsonl")) == 1


def test_write_out_survives_malformed_verify_lines(tmp_path: Path) -> None:
    jsonl(tmp_path / "verify" / "batch_1.jsonl", ["{bad", "[1]", {"id": "R1-1", "verdict": "REFUTED"}])
    dest, errs = handoff.write_out(write_out_args(tmp_path))
    assert errs == [] and json.loads(dest.read_text(encoding="utf-8"))["counts"]["refuted"] == 1


def test_stale_lock_is_broken_and_foreign_lock_kept(tmp_path: Path) -> None:
    import os, time
    state.init(tmp_path, "standard", "abc", agents=["R1"])
    lock = tmp_path / "state.json.lock"
    lock.write_text("crashed-process", encoding="utf-8")
    old = time.time() - state.LOCK_STALE_S - 5
    os.utime(lock, (old, old))
    state.set_agent(tmp_path, "R1", "done")
    assert state.load(tmp_path)["agents"]["R1"]["status"] == "done" and not lock.exists()
    with state.locked(tmp_path):
        lock.write_text("someone-else", encoding="utf-8")  # lock taken over: must not be deleted by us
    assert lock.read_text(encoding="utf-8") == "someone-else"
