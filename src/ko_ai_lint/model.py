"""Shared data model for ko-ai-lint.

A checker never rewrites text. It reports what it saw, at which line, under
which rule, and what a writer could do about it. The judgement about whether a
finding is real stays with the person or agent reading it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

S1 = "S1"  # decisive tell: one occurrence is already enough
S2 = "S2"  # suspicious when it repeats
S3 = "S3"  # only matters when several weak signals stack

SEVERITIES = (S1, S2, S3)

SEVERITY_LABEL = {
    S1: "error",
    S2: "warning",
    S3: "info",
}


@dataclass
class Finding:
    """One reported occurrence."""

    path: str
    line: int
    rule_id: str
    rule: str
    severity: str
    category: str
    snippet: str
    fix: str

    def as_dict(self) -> Dict[str, object]:
        return {
            "path": self.path,
            "line": self.line,
            "rule_id": self.rule_id,
            "rule": self.rule,
            "severity": self.severity,
            "category": self.category,
            "snippet": self.snippet,
            "fix": self.fix,
        }


@dataclass
class FileStats:
    """Measured values for one file, independent of any single rule."""

    path: str
    chars: int = 0
    lines: int = 0
    paragraphs: int = 0
    sentences: int = 0
    bold_pairs: int = 0
    commas_per_100_chars: float = 0.0
    mean_sentence_length: float = 0.0
    sentence_length_stdev: float = 0.0
    counts: Dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, object]:
        return {
            "path": self.path,
            "chars": self.chars,
            "lines": self.lines,
            "paragraphs": self.paragraphs,
            "sentences": self.sentences,
            "bold_pairs": self.bold_pairs,
            "commas_per_100_chars": self.commas_per_100_chars,
            "mean_sentence_length": self.mean_sentence_length,
            "sentence_length_stdev": self.sentence_length_stdev,
            "counts": self.counts,
        }


def count_by_severity(findings: List[Finding]) -> Dict[str, int]:
    out = {S1: 0, S2: 0, S3: 0}
    for f in findings:
        out[f.severity] = out.get(f.severity, 0) + 1
    return out


def sort_findings(findings: List[Finding]) -> List[Finding]:
    order = {S1: 0, S2: 1, S3: 2}
    return sorted(findings, key=lambda f: (f.path, f.line, order.get(f.severity, 9), f.rule_id))


def severity_at_least(severity: str, threshold: Optional[str]) -> bool:
    """True when `severity` is at or above `threshold` (S1 is the strongest)."""
    if threshold is None:
        return False
    order = {S1: 1, S2: 2, S3: 3}
    return order.get(severity, 9) <= order.get(threshold, 0)
