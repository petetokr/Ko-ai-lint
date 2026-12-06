"""Tests for the design checker."""
from __future__ import annotations

from pathlib import Path

import pytest

from ko_ai_lint import S1, S2
from ko_ai_lint.design import RULES, check_design, contrast_ratio, resolve_color, rule_catalog

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def ids(findings):
    return {f.rule_id for f in findings}


def css(body: str):
    findings, _ = check_design(body, "t.css", set(), "css")
    return findings


def html(body: str):
    findings, _ = check_design(body, "t.html", set(), "html")
    return findings


def test_contrast_ratio_extremes():
    assert round(contrast_ratio("#000000", "#ffffff"), 1) == 21.0
    assert round(contrast_ratio("#ffffff", "#ffffff"), 1) == 1.0


def test_contrast_ratio_short_hex():
    assert round(contrast_ratio("#000", "#fff"), 1) == 21.0


def test_resolve_color_follows_var():
    assert resolve_color("var(--ink)", {"--ink": "#1b1b18"}) == "#1b1b18"
    assert resolve_color("var(--missing)", {}) == ""


@pytest.mark.parametrize(
    "body, expected",
    [
        ("background: linear-gradient(135deg, #7c3aed 0%, #3b82f6 100%);", "D01"),
        ("-webkit-background-clip: text;", "D02"),
        ("backdrop-filter: blur(12px);", "D03"),
        ("box-shadow: 0 0 24px #a855f7;", "D04"),
        ("background: linear-gradient(90deg, #a855f7, #f5f5f5);", "D05"),
        ("text-shadow: 0 1px 2px #000;", "D06"),
        ("border-radius: 16px;", "D07"),
        ("box-shadow: 0 2px 4px #ddd;", "D08"),
        ("font-family: Inter, sans-serif;", "D09"),
        ("color: red !important;", "D10"),
        ("font-size: 9px;", "D17"),
    ],
)
def test_css_rules_fire(body, expected):
    assert expected in ids(css(body))


def test_gradient_overuse():
    body = "\n".join(["background: linear-gradient(90deg, #111, #222);"] * 3)
    assert "D12" in ids(css(body))


def test_uniform_card_grid():
    body = "\n".join(["  border-radius: 16px;"] * 6)
    assert "D13" in ids(css(body))


def test_centered_text_overuse():
    body = "\n".join(["text-align: center;"] * 4)
    assert "D11" in ids(css(body))


def test_low_contrast_is_error():
    body = "p { color: #bbbbbb; background: #ffffff; }"
    findings = css(body)
    hits = [f for f in findings if f.rule_id == "D18"]
    assert hits and hits[0].severity == S1


def test_medium_contrast_is_warning():
    body = "p { color: #8b8b8b; background: #ffffff; }"
    hits = [f for f in css(body) if f.rule_id == "D18"]
    assert hits and hits[0].severity == S2


def test_contrast_through_css_variables():
    body = ":root { --ink: #cccccc; --paper: #ffffff; }\np { color: var(--ink); background: var(--paper); }"
    assert "D18" in ids(css(body))


def test_html_rules_fire():
    body = (
        '<html>\n<body>\n<img src="a.png">\n'
        '<p tabindex="4">x</p>\n<h1>a</h1>\n<h4>b</h4>\n'
        "</body>\n</html>\n"
    )
    found = ids(html(body))
    assert {"D20", "D21", "D22", "D23"} <= found


def test_badge_and_eyebrow_spam():
    body = (
        '<p class="badge">1</p><p class="badge">2</p><p class="badge">3</p>\n'
        '<div class="eyebrow">A</div><div class="eyebrow">B</div>\n'
    )
    found = ids(html(body))
    assert "D14" in found and "D15" in found


def test_image_with_alt_is_fine():
    body = '<img src="a.png" alt="결제 실패 화면">\n'
    assert "D20" not in ids(html(body))


def test_clean_html_example_has_no_findings():
    raw = (EXAMPLES / "report.html").read_text(encoding="utf-8")
    findings, _ = check_design(raw, "report.html", set(), "html")
    assert findings == []


def test_sloppy_html_example_is_caught():
    raw = (EXAMPLES / "sloppy-page.html").read_text(encoding="utf-8")
    findings, stats = check_design(raw, "sloppy-page.html", set(), "html")
    found = ids(findings)
    assert {"D01", "D02", "D03", "D04", "D07", "D09", "D17", "D20", "D21", "D22", "D23"} <= found
    assert stats.counts[S1] >= 5


def test_rule_can_be_ignored():
    findings, _ = check_design("border-radius: 16px;", "t.css", {"D07"}, "css")
    assert "D07" not in ids(findings)


def test_rule_catalog_is_complete():
    catalog = rule_catalog()
    catalog_ids = [row["id"] for row in catalog]
    assert len(catalog_ids) == len(set(catalog_ids))
    assert len(catalog_ids) == len(RULES)
    for rule in RULES:
        assert rule.severity in (S1, S2)
        assert rule.fix_ko and rule.fix_en
