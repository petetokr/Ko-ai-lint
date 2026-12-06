"""Tests for the command line interface."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from ko_ai_lint.cli import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

DIRTY = "결론은 하나다 — 속도다.\n"
CLEAN = "결론은 하나다.\n"


@pytest.fixture()
def workdir(tmp_path):
    (tmp_path / "dirty.md").write_text(DIRTY, encoding="utf-8")
    (tmp_path / "clean.md").write_text(CLEAN, encoding="utf-8")
    (tmp_path / "page.html").write_text(
        "<html>\n<body><p style=\"border-radius: 16px\">x</p></body>\n</html>\n", encoding="utf-8"
    )
    return tmp_path


def test_default_command_checks_text(workdir, capsys):
    code = main([str(workdir / "dirty.md")])
    out = capsys.readouterr().out
    assert code == 0
    assert "T01" in out


def test_clean_file_has_no_findings(workdir, capsys):
    assert main(["check", str(workdir / "clean.md")]) == 0
    assert "T01" not in capsys.readouterr().out


def test_strict_fails_on_s1(workdir, capsys):
    assert main(["check", str(workdir / "dirty.md"), "--strict"]) == 1
    assert "T01" in capsys.readouterr().out


def test_fail_on_s2(workdir):
    (workdir / "warn.md").write_text("본문은 **굵게** 한다.\n", encoding="utf-8")
    assert main(["check", str(workdir / "warn.md"), "--fail-on", "S2"]) == 1
    assert main(["check", str(workdir / "warn.md"), "--fail-on", "S1"]) == 0


def test_ignore_rule(workdir):
    assert main(["check", str(workdir / "dirty.md"), "--strict", "--ignore", "T01"]) == 0


def test_json_output(workdir, capsys):
    assert main(["check", str(workdir / "dirty.md"), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["tool"] == "ko-ai-lint"
    assert payload["files"][0]["findings"][0]["rule_id"] == "T01"
    assert payload["total"]["S1"] >= 1


def test_github_output(workdir, capsys):
    assert main(["check", str(workdir / "dirty.md"), "--format", "github"]) == 0
    out = capsys.readouterr().out
    assert "::error file=" in out
    assert "title=T01" in out


def test_text_command_skips_design_rules(workdir, capsys):
    main(["text", str(workdir / "page.html")])
    assert "D07" not in capsys.readouterr().out


def test_design_command(workdir, capsys):
    main(["design", str(workdir / "page.html")])
    assert "D07" in capsys.readouterr().out


def test_missing_file_exits_2(tmp_path):
    assert main(["check", str(tmp_path / "nope.md")]) == 2


def test_empty_input_prints_help(capsys):
    assert main([]) == 0
    assert "usage" in capsys.readouterr().out.lower()


def test_rules_command(capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "T01" in out and "D01" in out


def test_rules_markdown(capsys):
    assert main(["rules", "--markdown"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("| ID |")
    assert "T48" in out


def test_stats_command(workdir, capsys):
    assert main(["stats", str(workdir / "clean.md")]) == 0
    out = capsys.readouterr().out
    assert "lines" in out


def test_directory_walk_skips_vendor_dirs(workdir, capsys):
    vendor = workdir / "node_modules" / "pkg"
    vendor.mkdir(parents=True)
    (vendor / "bad.md").write_text(DIRTY, encoding="utf-8")
    assert main(["check", str(workdir)]) == 0
    out = capsys.readouterr().out
    assert "node_modules" not in out


def test_directory_walk_reports_each_file(workdir, capsys):
    main(["check", str(workdir)])
    out = capsys.readouterr().out
    assert "dirty.md" in out and "page.html" in out


def test_findings_are_sorted_by_line(workdir, capsys):
    target = workdir / "multi.md"
    target.write_text("첫 줄은 깨끗하다.\n둘째 줄은 새 패러다임이다.\n셋째 줄은 — 이렇다.\n", encoding="utf-8")
    main(["check", str(target), "--quiet"])
    lines = [line for line in capsys.readouterr().out.splitlines() if "[T" in line]
    assert lines == sorted(lines, key=lambda line: int(line.split()[1]))


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["-V"])
    assert excinfo.value.code == 0
    assert "ko-ai-lint" in capsys.readouterr().out
