"""ko-ai-lint: a static checker for Korean AI-writing tells and AI-design tells.

    from ko_ai_lint import check_text, check_design

    findings, stats = check_text(open("draft.md").read(), "draft.md")
    for finding in findings:
        print(finding.severity, finding.line, finding.rule, finding.snippet)

The checker only marks. It never rewrites the text, because the decision about
whether a flag is real depends on context that a person or an agent holds.
"""
from __future__ import annotations

from .design import check_design, contrast_ratio, rule_catalog as design_rules
from .model import S1, S2, S3, FileStats, Finding
from .text import check_text, rule_catalog as text_rules

__version__ = "0.1.0"

__all__ = [
    "S1",
    "S2",
    "S3",
    "Finding",
    "FileStats",
    "check_design",
    "check_text",
    "contrast_ratio",
    "design_rules",
    "text_rules",
    "__version__",
]
