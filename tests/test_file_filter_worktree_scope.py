"""Regression tests for project-relative file filtering (PLF-22346)."""
from __future__ import annotations

from pathlib import Path

from code2llm.core.config import FilterConfig
from code2llm.core.file_filter import FastFileFilter


def _populate_project(root: Path) -> list[str]:
    files = [
        "pkg/mod.py",
        "pkg/helper.py",
        "vendor/third_party.py",
        "ignored.log",
        "sub/build_note.py",
    ]
    for rel in files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# sample\n", encoding="utf-8")
    (root / ".gitignore").write_text("*.log\n", encoding="utf-8")
    return files


def _kept_files(root: Path, rel_files: list[str], config: FilterConfig) -> list[str]:
    flt = FastFileFilter(config, project_path=root)
    return [rel for rel in rel_files if flt.should_process(str(root / rel))]


def test_worktree_and_subactor_ancestors_match_plain_project(tmp_path: Path) -> None:
    config = FilterConfig(
        exclude_patterns=[".worktrees", ".subactor", "vendor/**"],
        gitignore_enabled=True,
    )
    plain = tmp_path / "plain" / "app"
    worktree = tmp_path / ".worktrees" / "ticket-123--demo" / "app"
    subactor = tmp_path / ".subactor" / "cache" / "app"

    plain_files = _populate_project(plain)
    wt_files = _populate_project(worktree)
    sub_files = _populate_project(subactor)

    expected = ["pkg/mod.py", "pkg/helper.py", "sub/build_note.py"]
    assert _kept_files(plain, plain_files, config) == expected
    assert _kept_files(worktree, wt_files, config) == expected
    assert _kept_files(subactor, sub_files, config) == expected


def test_relative_excludes_still_filter_inside_project(tmp_path: Path) -> None:
    config = FilterConfig(
        exclude_patterns=[".worktrees/**", "vendor/*"],
        gitignore_enabled=False,
    )
    root = tmp_path / ".worktrees" / "ticket-456--nested" / "app"
    nested_wt = root / ".worktrees" / "inner.py"
    nested_wt.parent.mkdir(parents=True, exist_ok=True)
    nested_wt.write_text("# nested\n", encoding="utf-8")
    normal = root / "pkg" / "ok.py"
    normal.parent.mkdir(parents=True, exist_ok=True)
    normal.write_text("# ok\n", encoding="utf-8")

    flt = FastFileFilter(config, project_path=root)
    assert flt.should_process(str(normal)) is True
    assert flt.should_process(str(nested_wt)) is False
