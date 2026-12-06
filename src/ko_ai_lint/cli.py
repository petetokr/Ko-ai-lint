"""Command line interface for ko-ai-lint."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import design as design_mod
from . import text as text_mod
from .model import S1, S2, S3, Finding, FileStats, count_by_severity, severity_at_least, sort_findings

VERSION = "0.1.0"

TEXT_SUFFIXES = {".md", ".markdown", ".mdx", ".txt", ".rst"}
HTML_SUFFIXES = {".html", ".htm"}
CSS_SUFFIXES = {".css"}
SKIP_DIRS = {".git", ".hg", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".mypy_cache", ".pytest_cache"}

COMMANDS = ("check", "text", "design", "stats", "rules")

STRINGS: Dict[str, Dict[str, str]] = {
    "ko": {
        "no_findings": "걸린 항목이 없다. 다만 검사기는 표현만 보고, 사실·구조·논리는 판단하지 않는다.",
        "summary": "파일 {files}개 · S1 {s1} · S2 {s2} · S3 {s3}",
        "strict_failed": "S1 항목이 있어 종료코드 1로 끝낸다.",
        "missing": "파일 없음: {path}",
        "hint": "고칠 방향",
        "rules_title": "규칙 목록",
        "stats_title": "측정값",
        "ignored": "무시한 규칙: {ids}",
    },
    "en": {
        "no_findings": "No findings. The checker reads surface form only; facts, structure and logic are yours to judge.",
        "summary": "files {files} · S1 {s1} · S2 {s2} · S3 {s3}",
        "strict_failed": "S1 findings present, exiting with code 1.",
        "missing": "File not found: {path}",
        "hint": "fix",
        "rules_title": "Rules",
        "stats_title": "Measurements",
        "ignored": "Ignored rules: {ids}",
    },
}


def _t(lang: str, key: str, **kwargs: object) -> str:
    template = STRINGS.get(lang, STRINGS["ko"]).get(key, key)
    return template.format(**kwargs) if kwargs else template


def _version() -> str:
    try:
        from importlib.metadata import version

        return version("ko-ai-lint")
    except Exception:  # pragma: no cover - only when running from a checkout
        return VERSION


# ------------------------------------------------------------------ file walking


def expand_paths(paths: Sequence[str], command: str) -> List[Path]:
    """Turn file and directory arguments into a sorted list of files to check."""
    out: List[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in child.parts):
                    continue
                if not child.is_file():
                    continue
                suffix = child.suffix.lower()
                if suffix in TEXT_SUFFIXES or suffix in HTML_SUFFIXES or suffix in CSS_SUFFIXES:
                    if command == "text" and suffix in HTML_SUFFIXES | CSS_SUFFIXES:
                        continue
                    if command == "design" and suffix in TEXT_SUFFIXES:
                        continue
                    out.append(child)
        else:
            out.append(path)
    return out


def kind_of(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in HTML_SUFFIXES:
        return "html"
    if suffix in CSS_SUFFIXES:
        return "css"
    return "text"


def check_file(path: Path, command: str, ignore: Iterable[str]) -> Tuple[List[Finding], FileStats]:
    """Run the rules that fit this file and command."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    kind = kind_of(path)
    findings: List[Finding] = []
    stats = FileStats(path=str(path))
    if command == "text":
        if kind == "css":
            return findings, stats
        return text_mod.check_text(raw, str(path), ignore, kind)
    if command == "design":
        if kind == "text":
            return findings, stats
        return design_mod.check_design(raw, str(path), set(ignore), kind)
    # check: pick per file type
    if kind == "css":
        return design_mod.check_design(raw, str(path), set(ignore), "css")
    findings, stats = text_mod.check_text(raw, str(path), ignore, kind)
    if kind == "html":
        more, stats = design_mod.check_design(raw, str(path), set(ignore), "html")
        findings += more
    return findings, stats


# ---------------------------------------------------------------------- output


def _print_text(results: List[Tuple[Path, List[Finding], FileStats]], lang: str,
                quiet: bool, show_stats: bool) -> None:
    for path, findings, stats in results:
        if not quiet:
            print(f"\n{path}")
            if show_stats:
                print(f"  {stats.lines} lines / {stats.chars} chars / {stats.paragraphs} paragraphs")
                if stats.sentences:
                    print(f"  sentences {stats.sentences} · mean {stats.mean_sentence_length} chars"
                          f" · stdev {stats.sentence_length_stdev} · commas/100 chars {stats.commas_per_100_chars}")
            counts = count_by_severity(findings)
            print(f"  S1 {counts[S1]} · S2 {counts[S2]} · S3 {counts[S3]}")
            if not findings:
                print(f"  {_t(lang, 'no_findings')}")
        for finding in findings:
            location = f"{finding.line}" if finding.line else "-"
            print(f"  {finding.severity} {location} [{finding.rule_id}] {finding.rule} | {finding.snippet}")
            if not quiet:
                print(f"      -> {finding.fix}")
    all_findings = [f for _, findings, _ in results for f in findings]
    counts = count_by_severity(all_findings)
    print("\n" + _t(lang, "summary", files=len(results), s1=counts[S1], s2=counts[S2], s3=counts[S3]))


def _print_json(results: List[Tuple[Path, List[Finding], FileStats]]) -> None:
    payload = {
        "tool": "ko-ai-lint",
        "version": _version(),
        "files": [
            {"stats": stats.as_dict(), "findings": [f.as_dict() for f in findings]}
            for _, findings, stats in results
        ],
        "total": count_by_severity([f for _, fs, _ in results for f in fs]),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _print_github(results: List[Tuple[Path, List[Finding], FileStats]], lang: str) -> None:
    """Annotations GitHub Actions renders inline on the diff."""
    level = {S1: "error", S2: "warning", S3: "notice"}
    for path, findings, _ in results:
        for finding in findings:
            line = max(1, finding.line)
            message = f"{finding.rule_id} {finding.rule}: {finding.fix}".replace("\n", " ")
            print(f"::{level.get(finding.severity, 'notice')} file={path},line={line},"
                  f"title={finding.rule_id}::{message}")
    counts = count_by_severity([f for _, fs, _ in results for f in fs])
    print(_t(lang, "summary", files=len(results), s1=counts[S1], s2=counts[S2], s3=counts[S3]))


def _print_rules(markdown: bool) -> None:
    rows = text_mod.rule_catalog() + design_mod.rule_catalog()
    if markdown:
        print("| ID | 한국어 | English | Severity | Category | Fix |")
        print("|---|---|---|---|---|---|")
        for row in rows:
            print(f"| {row['id']} | {row['name']} | {row['name_en']} | {row['severity']} | {row['category']} | {row['fix']} |")
        return
    current = None
    for row in rows:
        if row["category"] != current:
            current = row["category"]
            print(f"\n[{current}]")
        print(f"  {row['id']} {row['severity']:<6} {row['name']} ({row['name_en']}) -> {row['fix']}")


def _print_stats_only(results: List[Tuple[Path, List[Finding], FileStats]], lang: str) -> None:
    print(f"{'file':<40} {'lines':>6} {'chars':>7} {'sents':>6} {'mean':>6} {'stdev':>6} {'cm/100':>7} {'S1':>3} {'S2':>3} {'S3':>3}")
    for path, findings, stats in results:
        counts = count_by_severity(findings)
        print(f"{str(path)[:40]:<40} {stats.lines:>6} {stats.chars:>7} {stats.sentences:>6} "
              f"{stats.mean_sentence_length:>6} {stats.sentence_length_stdev:>6} "
              f"{stats.commas_per_100_chars:>7} {counts[S1]:>3} {counts[S2]:>3} {counts[S3]:>3}")


# ------------------------------------------------------------------------ parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ko-ai-lint",
        description="Static checker for Korean AI-writing tells and AI-design tells. "
                    "Marks problems, never rewrites text.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"ko-ai-lint {_version()}")
    sub = parser.add_subparsers(dest="command")

    def add_common(target: argparse.ArgumentParser) -> None:
        target.add_argument("paths", nargs="+", help="Files or directories to check")
        target.add_argument("--strict", action="store_true", help="Exit 1 when any S1 finding exists")
        target.add_argument("--fail-on", choices=["none", S1, S2, S3], default=None,
                            help="Exit 1 when a finding at or above this severity exists")
        target.add_argument("--format", choices=["text", "json", "github"], default="text",
                            help="Output format. 'github' prints GitHub Actions annotations")
        target.add_argument("--ignore", default="", help="Comma separated rule IDs to skip, e.g. T01,D07")
        target.add_argument("--quiet", action="store_true", help="Findings only, no per-file header")
        target.add_argument("--stats", action="store_true", help="Show measurements per file")
        target.add_argument("--lang", choices=sorted(STRINGS), default="ko", help="Language of the output labels")

    for name, help_text in (
        ("check", "Check text and design rules, chosen by file extension"),
        ("text", "Check Korean AI-writing tells only"),
        ("design", "Check HTML and CSS design tells only"),
    ):
        add_common(sub.add_parser(name, help=help_text))

    stats_parser = sub.add_parser("stats", help="Print measurements without the rule findings")
    stats_parser.add_argument("paths", nargs="+")
    stats_parser.add_argument("--lang", choices=sorted(STRINGS), default="ko")
    stats_parser.add_argument("--ignore", default="")

    rules_parser = sub.add_parser("rules", help="List every rule with its severity and fix")
    rules_parser.add_argument("--markdown", action="store_true", help="Print a Markdown table")

    return parser


def _ignored(args: argparse.Namespace) -> Dict[str, str]:
    raw = getattr(args, "ignore", "") or ""
    return {item.strip().upper() for item in raw.split(",") if item.strip()}


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if not raw_argv:
        build_parser().print_help()
        return 0
    if raw_argv[0] not in COMMANDS and raw_argv[0] not in ("-h", "--help", "-V", "--version"):
        raw_argv.insert(0, "check")

    parser = build_parser()
    args = parser.parse_args(raw_argv)

    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "rules":
        _print_rules(args.markdown)
        return 0

    ignore = _ignored(args)
    files = expand_paths(args.paths, args.command)
    if not files:
        print(_t(getattr(args, "lang", "ko"), "missing", path=", ".join(args.paths)), file=sys.stderr)
        return 2

    results: List[Tuple[Path, List[Finding], FileStats]] = []
    for path in files:
        if not path.exists():
            print(_t(args.lang, "missing", path=path), file=sys.stderr)
            return 2
        findings, stats = check_file(path, args.command, ignore)
        findings = sort_findings(findings)
        results.append((path, findings, stats))

    if args.command == "stats":
        _print_stats_only(results, args.lang)
        return 0

    if args.format == "json":
        _print_json(results)
    elif args.format == "github":
        _print_github(results, args.lang)
    else:
        _print_text(results, args.lang, args.quiet, args.stats)

    threshold = args.fail_on
    if args.strict and threshold in (None, "none"):
        threshold = S1
    if threshold and threshold != "none":
        if any(severity_at_least(f.severity, threshold) for _, fs, _ in results for f in fs):
            if args.format == "text":
                print(_t(args.lang, "strict_failed"))
            return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
