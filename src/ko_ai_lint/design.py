"""Design tells checker for HTML and CSS.

These are the habits a generated layout falls into: a purple-to-blue gradient,
gradient-filled text, glass panels, neon glows, six identical rounded cards,
numbers in pill badges, an uppercase eyebrow label over every section, and text
too small or too faint to read. A few accessibility checks (image alt text, page
language, heading order) sit alongside them because the same generated markup
usually slips on those too.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from .model import S1, S2, S3, FileStats, Finding

PURPLE = r"#(?:7c3aed|8b5cf6|a855f7|9333ea|6d28d9|6366f1|4f46e5|818cf8|c084fc|d946ef)"
BLUE = r"#(?:3b82f6|60a5fa|2563eb|1d4ed8|0ea5e9|38bdf8)"

DEFAULT_FONTS = ("Inter", "Roboto", "Arial", "Helvetica", "system-ui")


@dataclass(frozen=True)
class DesignRule:
    id: str
    ko: str
    en: str
    severity: str
    category: str
    fix_ko: str
    fix_en: str


RULES: Tuple[DesignRule, ...] = (
    DesignRule("D01", "보라-파랑 그라데이션", "purple to blue gradient", S1, "palette",
               "한 색조 또는 종이 바탕으로 바꾼다", "Use one hue or a paper background"),
    DesignRule("D02", "그라데이션 글자", "gradient text", S1, "palette",
               "단색 글자로 바꾼다", "Use a single text colour"),
    DesignRule("D03", "유리 효과", "glassmorphism", S1, "palette",
               "명도 단차와 괘선으로 깊이를 만든다", "Build depth with tone steps and hairlines"),
    DesignRule("D04", "네온 글로우", "neon glow", S1, "palette",
               "그림자를 지우거나 오프셋 그림자로 바꾼다", "Remove the glow or use an offset shadow"),
    DesignRule("D05", "보라 계열 그라데이션", "purple gradient", S2, "palette",
               "강조색 하나로 정리한다", "Pick one accent colour"),
    DesignRule("D06", "글자 그림자", "text shadow", S2, "palette", "지운다", "Remove it"),
    DesignRule("D07", "큰 모서리", "large corner radius", S2, "shape",
               "0~2px로 줄인다", "Reduce to 0-2px"),
    DesignRule("D08", "그림자 사용", "box shadow", S2, "shape",
               "괘선과 명도로 대체한다", "Replace with a hairline and a tone step"),
    DesignRule("D09", "기본 라틴 글꼴", "default Latin font", S2, "typography",
               "한국어 서체를 먼저 지정한다", "Name a Korean typeface first"),
    DesignRule("D10", "!important", "!important", S2, "css",
               "선택자를 정리한다", "Fix the selectors instead"),
    DesignRule("D11", "중앙 정렬 남발", "centred text overuse", S2, "layout",
               "본문은 왼쪽 정렬", "Left-align body text"),
    DesignRule("D12", "그라데이션 남발", "gradient overuse", S2, "palette",
               "색면은 단색으로, 강조는 한 곳에", "Use flat fills and one accent"),
    DesignRule("D13", "획일적 카드 격자", "uniform card grid", S2, "layout",
               "카드 반복을 줄이고 표·괘선으로 바꾼다", "Replace repeated cards with a table or rules"),
    DesignRule("D14", "숫자 배지 남발", "numeric badge spam", S2, "decoration",
               "숫자는 표나 문장 안에 둔다", "Put numbers in the table or the sentence"),
    DesignRule("D15", "장식 eyebrow 라벨", "decorative eyebrow label", S2, "decoration",
               "라벨을 빼고 문장형 소제목으로", "Drop the label and use a sentence heading"),
    DesignRule("D16", "아이콘 카드 반복", "repeated icon cards", S2, "decoration",
               "아이콘 세트를 하나로 줄이거나 없앤다", "Cut the icon set down or drop it"),
    DesignRule("D17", "작은 글자", "tiny text", S2, "typography",
               "본문 11px, 인쇄물 9pt 이상", "At least 11px on screen, 9pt in print"),
    DesignRule("D18", "글자 대비 부족", "low text contrast", S1, "typography",
               "4.5:1 이상 (큰 글자는 3:1)", "At least 4.5:1, or 3:1 for large text"),
    DesignRule("D19", "구획 라벨 반복", "repeated section label", S2, "decoration",
               "한 장에 한 번만", "Once per page"),
    DesignRule("D20", "이미지 대체 텍스트 없음", "image without alt", S2, "accessibility",
               "alt를 채우거나 장식이면 alt=\"\"", "Add alt text, or alt=\"\" if decorative"),
    DesignRule("D21", "문서 언어 없음", "missing page language", S2, "accessibility",
               "<html lang=\"ko\">를 넣는다", "Add lang on the html element"),
    DesignRule("D22", "제목 단계 건너뜀", "skipped heading level", S2, "accessibility",
               "h1에서 한 단계씩 내려간다", "Step down one heading level at a time"),
    DesignRule("D23", "양수 tabindex", "positive tabindex", S2, "accessibility",
               "tabindex는 0 또는 -1만", "Only use tabindex 0 or -1"),
)

RULE_BY_ID: Dict[str, DesignRule] = {rule.id: rule for rule in RULES}


def _lum(hex_value: str) -> float:
    value = hex_value.lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]

    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio between two hex colours."""
    a, b = _lum(foreground), _lum(background)
    high, low = max(a, b), min(a, b)
    return (high + 0.05) / (low + 0.05)


def resolve_color(value: str, vars_map: Dict[str, str]) -> str:
    """Follow a `var(--x)` reference one or more levels into a hex value."""
    seen = 0
    current = value.strip()
    while current.startswith("var(") and seen < 5:
        name = current[4:].split(",")[0].rstrip(")").strip()
        if name not in vars_map:
            return ""
        current = vars_map[name].strip()
        seen += 1
    return current if re.fullmatch(r"#[0-9a-fA-F]{3,6}", current) else ""


def _findings(path: str, rule_id: str, line: int, snippet: str, severity: str = "") -> Finding:
    rule = RULE_BY_ID[rule_id]
    return Finding(path, line, rule.id, rule.ko, severity or rule.severity, rule.category,
                   snippet[:70], rule.fix_ko)


def collect_css_vars(lines: Sequence[str]) -> Dict[str, str]:
    """Map custom properties to their first literal value."""
    out: Dict[str, str] = {}
    for line in lines:
        for match in re.finditer(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6})", line):
            out.setdefault(match.group(1), match.group(2))
    return out


def check_css(lines: Sequence[str], path: str, ignore: set) -> List[Finding]:
    out: List[Finding] = []
    total_gradients = 0
    radii: List[int] = []
    shadows = 0
    centered = 0
    eyebrows = 0

    for index, line in enumerate(lines, start=1):
        low = line.lower()

        if re.search(r"(?:linear|radial|conic)-gradient", low):
            total_gradients += 1
            has_purple = bool(re.search(PURPLE, low))
            if "D01" not in ignore and has_purple and re.search(BLUE, low):
                out.append(_findings(path, "D01", index, line.strip()))
            elif "D05" not in ignore and has_purple:
                out.append(_findings(path, "D05", index, line.strip()))

        if "D02" not in ignore and "background-clip" in low and "text" in low:
            out.append(_findings(path, "D02", index, line.strip()))

        if "D03" not in ignore and ("backdrop-filter" in low or "-webkit-backdrop-filter" in low):
            out.append(_findings(path, "D03", index, line.strip()))

        if "D04" not in ignore and re.search(r"box-shadow:[^;]*\b0\s+0\s+\d{2,}px", low):
            out.append(_findings(path, "D04", index, line.strip()))

        if "D06" not in ignore and "text-shadow" in low:
            out.append(_findings(path, "D06", index, line.strip()))

        for match in re.finditer(r"border-radius:\s*(\d+)px", low):
            radius = int(match.group(1))
            radii.append(radius)
            if "D07" not in ignore and radius >= 8:
                out.append(_findings(path, "D07", index, line.strip()))

        if "box-shadow" in low:
            shadows += 1
            if "D08" not in ignore and not re.search(r"\b0\s+0\s+\d{2,}px", low):
                out.append(_findings(path, "D08", index, line.strip()))

        if "D09" not in ignore:
            for font in DEFAULT_FONTS:
                if re.search(r"font-family[^;]*\b" + re.escape(font) + r"\b", line, re.I):
                    out.append(_findings(path, "D09", index, line.strip()))
                    break

        if "D10" not in ignore and "!important" in low:
            out.append(_findings(path, "D10", index, line.strip()))

        if "text-align: center" in low:
            centered += 1

        if "D15" not in ignore and re.search(r"text-transform:\s*uppercase", low):
            eyebrows += 1

        if "D17" not in ignore:
            for match in re.finditer(r"font-size:\s*(\d+(?:\.\d+)?)px", low):
                if float(match.group(1)) < 11:
                    out.append(_findings(path, "D17", index, line.strip()))

    if "D12" not in ignore and total_gradients > 2:
        out.append(_findings(path, "D12", 0, f"그라데이션 {total_gradients}회"))
    if "D11" not in ignore and centered >= 4:
        out.append(_findings(path, "D11", 0, f"text-align: center {centered}회"))
    if "D13" not in ignore and len(radii) >= 6:
        top = max(set(radii), key=radii.count)
        count = radii.count(top)
        if count >= 6 and top >= 4:
            out.append(_findings(path, "D13", 0, f"모서리 {top}px x {count}, 그림자 {shadows}회"))
    if "D15" not in ignore and eyebrows >= 2:
        out.append(_findings(path, "D15", 0, f"uppercase 변환 {eyebrows}회"))
    return out


def check_contrast(lines: Sequence[str], path: str, ignore: set) -> List[Finding]:
    """Compare colour and background inside the same CSS block."""
    if "D18" in ignore:
        return []
    out: List[Finding] = []
    variables = collect_css_vars(lines)
    body = "\n".join(lines)
    for index, block in enumerate(re.split(r"\}", body), start=1):
        foreground = re.search(r"(?<!-)color:\s*(#[0-9a-fA-F]{3,6}|var\([^)]*\))", block)
        background = re.search(r"background(?:-color)?:\s*(#[0-9a-fA-F]{3,6}|var\([^)]*\))", block)
        if not foreground or not background:
            continue
        fg = resolve_color(foreground.group(1), variables)
        bg = resolve_color(background.group(1), variables)
        if not fg or not bg:
            continue
        ratio = contrast_ratio(fg, bg)
        if ratio < 3.0:
            out.append(_findings(path, "D18", index, f"{fg} on {bg} = {ratio:.1f}:1"))
        elif ratio < 4.5:
            out.append(_findings(path, "D18", index, f"{fg} on {bg} = {ratio:.1f}:1", severity=S2))
    return out


def check_html(lines: Sequence[str], path: str, ignore: set) -> List[Finding]:
    """Markup-level checks: icons, decorative labels, accessibility basics."""
    out: List[Finding] = []
    body = "\n".join(lines)
    low = body.lower()

    if "D16" not in ignore:
        icons = len(re.findall(r"<svg\b.*?</svg>", body, re.S | re.I))
        radii = len(re.findall(r"border-radius:\s*\d+px", low))
        if icons >= 6 and radii >= 6:
            out.append(_findings(path, "D16", 0, f"인라인 SVG {icons}개"))

    if "D14" not in ignore:
        badges = re.findall(r'class="[^"]*(?:badge|pill|count|chip)[^"]*"[^>]*>\s*\d{1,3}\s*<', body, re.I)
        if len(badges) >= 3:
            out.append(_findings(path, "D14", 0, f"숫자 배지 {len(badges)}개"))

    if "D15" not in ignore:
        eyebrow_classes = re.findall(r'class="[^"]*(?:eyebrow|overline|kicker|pretitle|label-upper)[^"]*"', body, re.I)
        if len(eyebrow_classes) >= 2:
            out.append(_findings(path, "D15", 0, f"eyebrow 클래스 {len(eyebrow_classes)}개"))

    if "D19" not in ignore and body.count("section-label") >= 4:
        out.append(_findings(path, "D19", 0, "section-label 4회 이상"))

    if "D20" not in ignore:
        for index, line in enumerate(lines, start=1):
            for match in re.finditer(r"<img\b[^>]*>", line, re.I):
                tag = match.group(0)
                if not re.search(r"\balt\s*=", tag, re.I):
                    out.append(_findings(path, "D20", index, tag))

    if "D21" not in ignore and "<html" in low:
        html_tag = re.search(r"<html\b[^>]*>", low)
        if html_tag and not re.search(r"\blang\s*=", html_tag.group(0)):
            out.append(_findings(path, "D21", 1, html_tag.group(0)))

    if "D22" not in ignore:
        levels = [int(m.group(1)) for m in re.finditer(r"<h([1-6])\b", body, re.I)]
        previous = None
        for index, level in enumerate(levels):
            if previous is not None and level > previous + 1:
                out.append(_findings(path, "D22", 0, f"h{previous} -> h{level}"))
                break
            previous = level

    if "D23" not in ignore:
        for index, line in enumerate(lines, start=1):
            match = re.search(r'tabindex\s*=\s*"?([1-9]\d*)', line, re.I)
            if match:
                out.append(_findings(path, "D23", index, match.group(0)))
    return out


def check_design(raw: str, path: str, ignore: set, kind: str = "html") -> Tuple[List[Finding], FileStats]:
    """Run every design rule that applies to `kind` ("html" or "css")."""
    prepared = raw
    lines = prepared.split("\n")
    findings: List[Finding] = []
    if kind == "css":
        findings += check_css(lines, path, ignore)
        findings += check_contrast(lines, path, ignore)
    else:
        findings += check_css(lines, path, ignore)
        findings += check_contrast(lines, path, ignore)
        findings += check_html(lines, path, ignore)
    stats = FileStats(path=path, chars=len(raw), lines=len(lines),
                      paragraphs=len([p for p in re.split(r"\n\s*\n", prepared) if p.strip()]))
    stats.counts = {S1: 0, S2: 0, S3: 0}
    for finding in findings:
        stats.counts[finding.severity] = stats.counts.get(finding.severity, 0) + 1
    return findings, stats


def rule_catalog() -> List[Dict[str, str]]:
    return [
        {
            "id": rule.id,
            "name": rule.ko,
            "name_en": rule.en,
            "severity": rule.severity,
            "category": rule.category,
            "fix": rule.fix_ko,
            "fix_en": rule.fix_en,
        }
        for rule in RULES
    ]
