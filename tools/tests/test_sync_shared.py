"""Tests for tools/sync_shared.py. Run from the repository root: python -m pytest tools/tests"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sync_shared as ss  # noqa: E402


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    (tmp_path / "shared" / "scripts").mkdir(parents=True)
    (tmp_path / "shared" / "references" / "fields").mkdir(parents=True)
    (tmp_path / "shared" / "scripts" / "a.py").write_text("print('a')\n", encoding="utf-8")
    (tmp_path / "shared" / "references" / "fields" / "f.md").write_text("# f\n", encoding="utf-8")
    for skill in ss.SKILLS:
        (tmp_path / skill).mkdir()
        (tmp_path / skill / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    return tmp_path


def test_sync_then_check_is_clean(repo: Path) -> None:
    copied, removed, notes = ss.sync(repo)
    assert (copied, removed, notes) == (4, 0, [])
    assert ss.check(repo) == []
    assert json.loads((repo / ss.LOCK_NAME).read_text())["version"] == ss.LOCK_VERSION


def test_second_sync_copies_nothing(repo: Path) -> None:
    ss.sync(repo)
    assert ss.sync(repo)[0] == 0


def test_missing_skill_folder_is_an_error_and_writes_nothing(repo: Path) -> None:
    (repo / ss.SKILLS[1] / "SKILL.md").unlink()
    with pytest.raises(ss.SyncError):
        ss.sync(repo)
    assert not (repo / ss.LOCK_NAME).exists()
    assert not (repo / ss.SKILLS[0] / "scripts").exists()


def test_deleted_shared_file_removes_unchanged_copies(repo: Path) -> None:
    ss.sync(repo)
    (repo / "shared" / "references" / "fields" / "f.md").unlink()
    _, removed, notes = ss.sync(repo)
    assert removed == 2 and notes == []
    for skill in ss.SKILLS:
        assert not (repo / skill / "references").exists()  # empty folders pruned
    assert ss.check(repo) == []


def test_deleted_shared_file_keeps_hand_edited_copy(repo: Path) -> None:
    ss.sync(repo)
    edited = repo / ss.SKILLS[0] / "scripts" / "a.py"
    edited.write_text("print('mine')\n", encoding="utf-8")
    (repo / "shared" / "scripts" / "a.py").unlink()
    _, removed, notes = ss.sync(repo)
    assert removed == 1 and len(notes) == 1 and edited.exists()
    assert any("kept (hand-edited)" in pr for pr in ss.check(repo))  # still reported later
    assert len(ss.sync(repo)[2]) == 1
    edited.unlink()
    ss.sync(repo)
    assert ss.check(repo) == []


def test_crlf_copy_is_not_drift(repo: Path) -> None:
    (repo / "shared" / "scripts" / "a.py").write_bytes(b"print('a')\n")
    ss.sync(repo)
    (repo / ss.SKILLS[0] / "scripts" / "a.py").write_bytes(b"print('a')\r\n")
    assert ss.check(repo) == []


def test_binary_files_are_hashed_exactly(tmp_path: Path) -> None:
    a, b = tmp_path / "x.png", tmp_path / "y.png"
    a.write_bytes(b"\x89PNG\r\n")
    b.write_bytes(b"\x89PNG\n")
    assert ss.digest(a) != ss.digest(b)


def test_hand_edit_and_missing_copy_are_reported(repo: Path) -> None:
    ss.sync(repo)
    (repo / ss.SKILLS[0] / "scripts" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (repo / ss.SKILLS[1] / "references" / "fields" / "f.md").unlink()
    problems = ss.check(repo)
    assert any("differs" in p for p in problems) and any("missing" in p for p in problems)


@pytest.mark.parametrize("content", ["{bad", "[]", '{"files": []}', '{"other": 1}'])
def test_unreadable_lock_is_reported_not_crash(repo: Path, content: str) -> None:
    ss.sync(repo)
    (repo / ss.LOCK_NAME).write_text(content, encoding="utf-8")
    assert any("unreadable" in p for p in ss.check(repo))
    ss.sync(repo)  # sync recovers
    assert ss.check(repo) == []


def test_stale_lock_names_the_changed_file(repo: Path) -> None:
    ss.sync(repo)
    (repo / "shared" / "scripts" / "a.py").write_text("print('b')\n", encoding="utf-8")
    assert any("changed: scripts/a.py" in p for p in ss.check(repo))


def test_cache_folders_are_skipped(repo: Path) -> None:
    cache = repo / "shared" / "scripts" / "__pycache__"
    cache.mkdir()
    (cache / "a.pyc").write_bytes(b"\0")
    assert all("__pycache__" not in rel for rel in ss.shared_files(repo / "shared"))


def test_main_check_exit_codes(repo: Path) -> None:
    assert ss.main(["--root", str(repo), "--check"]) == 1
    assert ss.main(["--root", str(repo)]) == 0
    assert ss.main(["--root", str(repo), "--check"]) == 0
    assert ss.main(["--root", str(repo / "nowhere")]) == 1


def test_crlf_text_is_copied_as_lf(repo: Path) -> None:
    (repo / "shared" / "scripts" / "run.sh").write_bytes(b"echo hi\r\n")
    ss.sync(repo)
    assert (repo / ss.SKILLS[0] / "scripts" / "run.sh").read_bytes() == b"echo hi\n"
    assert ss.sync(repo)[0] == 0


def test_unsafe_paths_in_lock_are_ignored(repo: Path, tmp_path: Path) -> None:
    ss.sync(repo)
    victim = repo / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    lock = json.loads((repo / ss.LOCK_NAME).read_text(encoding="utf-8"))
    lock["files"]["../victim.txt"] = ss.digest(victim)
    (repo / ss.LOCK_NAME).write_text(json.dumps(lock), encoding="utf-8")
    ss.sync(repo)
    assert victim.exists()


def test_extensionless_text_ignores_line_endings(tmp_path: Path) -> None:
    lf, crlf = tmp_path / "a" / "LICENSE", tmp_path / "b" / "LICENSE"
    lf.parent.mkdir(); crlf.parent.mkdir()
    lf.write_bytes(b"MIT\nLicense\n")
    crlf.write_bytes(b"MIT\r\nLicense\r\n")
    assert ss.digest(lf) == ss.digest(crlf)
    blob = tmp_path / "a" / "BLOB"
    blob.write_bytes(b"\0\r\n")
    assert ss.content(blob) == b"\0\r\n"
