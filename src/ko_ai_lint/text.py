"""Korean AI-writing tell checker.

The rules below describe surface habits that make Korean text read as
machine-written: translationese, hedging endings, boilerplate openers,
decorative markup, and rhythm that never varies. Each rule carries a
severity, a category, and one concrete fix.

The checker only marks. It never rewrites a sentence, because deciding
whether a flag is real needs the context a person or an agent has.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Pattern, Sequence, Tuple

from .model import S1, S2, S3, FileStats, Finding

# --------------------------------------------------------------------------- rules


@dataclass(frozen=True)
class TextRule:
    id: str
    ko: str
    en: str
    severity: str
    category: str
    regex: str
    fix_ko: str
    fix_en: str
    flags: int = 0
    weak: bool = False
    note_ko: str = ""
    note_en: str = ""


RULES: Tuple[TextRule, ...] = (
    # -- decoration ---------------------------------------------------------
    TextRule(
        "T01", "긴 줄표", "em dash or en dash", S1, "decoration", "[—–]",
        "쉼표, 콜론, 괄호, 문장 분리로 바꾼다", "Replace with a comma, colon, parenthesis or a full stop",
        note_ko="부가 설명을 한 줄표로 잇는 습관은 한국어 산문에서 거의 쓰지 않는다",
        note_en="A dash-joined aside is rare in Korean prose and reads as translated formatting",
    ),
    TextRule(
        "T02", "본문 볼드", "bold emphasis in body", S2, "decoration", r"\*\*[^*\n]{1,40}\*\*",
        "본문 장식 볼드는 지운다. 표 머리글만 허용", "Drop decorative bold in body text; keep it for table headers only",
        weak=True,
        note_ko="라벨마다 굵게 만드는 습관은 강조가 아니라 서식 소음이다",
        note_en="Bolding every label turns emphasis into noise",
    ),
    TextRule(
        "T03", "이모지", "emoji", S2, "decoration", "[\U0001F300-\U0001FAFF\u2600-\u27BF]",
        "아이콘은 SVG로 바꾸고 본문 이모지는 지운다", "Use an SVG icon, or delete the emoji",
    ),
    TextRule(
        "T04", "장식 기호 제목", "decorated heading", S2, "decoration",
        r"^\s*(?:▶|◆|■|▪|★|●)\s*\S|^#{1,6}\s*(?:▶|◆|■|▪|★|●)",
        "기호를 빼고 제목 글자만 남긴다", "Remove the symbol and keep the heading text",
    ),
    TextRule(
        "T05", "곱은 따옴표", "curly quotes", S3, "decoration", "[\u201C\u201D\u2018\u2019]",
        "곧은 따옴표로 바꾼다", "Use straight quotes",
        weak=True,
    ),
    # -- hedging ------------------------------------------------------------
    TextRule(
        "T06", "단정 회피 어미", "hedging ending", S1, "hedging",
        r"[라다]고\s*할\s*수\s*있(?:습니다|다)",
        "~입니다, ~이다로 단정한다", "State it: use a plain declarative ending",
        note_ko="결론을 미루는 대표적인 문장 형태다", note_en="The classic way to avoid committing to a claim",
    ),
    TextRule(
        "T07", "추정 회피", "appears-to-be hedge", S1, "hedging",
        r"것으로\s*(?:보입니다|보인다|판단됩니다|판단된다|볼\s*수\s*있)",
        "단정하거나, 불확실한 부분만 명시한다", "Commit to the claim, or name exactly what is uncertain",
    ),
    TextRule(
        "T08", "겹친 가능 표현", "stacked possibility", S1, "hedging",
        r"수\s*있(?:을|는)\s*것(?:입니다|으로\s*보)|방향으로\s*검토해\s*볼\s*수\s*있을\s*것",
        "~할 것입니다, ~합니다로 한 번만 쓴다", "Say it once: will, or does",
    ),
    TextRule(
        "T09", "생각됩니다", "opinion hedge", S2, "hedging", r"라고\s*생각됩니다",
        "~라고 생각합니다 또는 ~입니다", "Write either the opinion or the claim, not both",
    ),
    TextRule(
        "T10", "지식 한계 변명", "knowledge-limit disclaimer", S1, "hedging",
        r"(?:제공된|주어진)\s*(?:정보|자료)에\s*따르면|자료가\s*제한적|확인되지\s*않지만|단정하기\s*어렵지만",
        "자료가 무엇을 보여주지 않는지만 적는다", "State what the source does not show, without apologising for it",
    ),
    # -- translationese -----------------------------------------------------
    TextRule(
        "T11", "번역투 ~에 대해", "translationese: e daehae", S2, "translationese",
        r"에\s*대해(?:서)?\s*(?:[가-힣]|\s)",
        "~을, ~을 두고로 바꾼다", "Use the object particle instead of the calque",
    ),
    TextRule(
        "T12", "번역투 ~를 통해", "translationese: reul tonghae", S2, "translationese",
        r"[를을]\s*통해", "~로, ~해서로 바꾼다", "Use a means particle or a verb",
    ),
    TextRule(
        "T13", "번역투 ~에 있어서", "translationese: e isseoseo", S2, "translationese",
        r"에\s*있어서", "~에서, ~할 때로 바꾼다", "Use e-seo or a time clause",
    ),
    TextRule(
        "T14", "이중 피동", "double passive", S1, "translationese",
        r"되어진다|되어진|여겨진다|보여지고\s*있",
        "된다, 여긴다, 보인다로 고친다", "Use the single passive form",
    ),
    TextRule(
        "T15", "번역투 ~에 의해", "translationese: e uihae", S2, "translationese",
        r"에\s*의해", "행위자를 주어로 세운다", "Make the actor the subject",
    ),
    TextRule(
        "T16", "번역투 ~로 인해", "translationese: ro inhae", S3, "translationese",
        r"로\s*인해", "~해서, ~때문에로 바꾼다", "Use a causal connective",
        weak=True,
    ),
    TextRule(
        "T17", "번역투 ~의 경우", "translationese: ui gyeongu", S3, "translationese",
        r"의\s*경우(?:에|에는|는)?\s", "~이면, ~는으로 바꾼다", "Use a conditional or a topic marker",
        weak=True,
    ),
    TextRule(
        "T18", "사물 주어", "inanimate subject with speech verb", S2, "translationese",
        r"(?:데이터|시장|기술|지표|숫자|트렌드)가\s*(?:말|보여|증명|요구|원하)",
        "행위자를 주어로 세운다", "Name the person or team doing the thing",
    ),
    TextRule(
        "T19", "회피 서술 ~역할을 한다", "is-avoidance", S2, "translationese",
        r"(?:역할|구실)을\s*(?:한다|하고\s*있)|특징으로\s*한다|자랑한다",
        "~이다, ~다로 쓴다", "Write it as a plain predicate",
    ),
    TextRule(
        "T20", "-하며 나열", "-myeonseo chain", S2, "translationese",
        r"(?:하며|이며|하면서)\s*[^.。\n]{1,30}?(?:하며|이며|하면서)\s*[,.]?",
        "문장을 끊는다", "Split the chain into separate sentences",
    ),
    TextRule(
        "T21", "모호한 연결", "vague connection", S3, "translationese",
        r"[와과]\s*(?:관련하여|연계하여|함께하는)|[와과]\s*연계된",
        "관계를 이름으로 적는다", "Name the actual relationship",
        weak=True,
    ),
    # -- boilerplate --------------------------------------------------------
    TextRule(
        "T22", "문서 자기 설명", "document self-reference", S1, "boilerplate",
        r"이\s*글에서는|본\s*글은|본\s*절에서는|아래\s*표에서|다음\s*표와\s*같",
        "지우고 내용으로 바로 들어간다", "Delete it and start with the content",
    ),
    TextRule(
        "T23", "준비 동작", "warm-up move", S2, "boilerplate",
        r"살펴보(?:도록|겠|면)|알아보도록|짚어보고자|먼저\s*짚고\s*넘어가|시작해\s*보(?:겠|자)",
        "지우고 본론부터 쓴다", "Delete it and open with the point",
    ),
    TextRule(
        "T24", "의미 부풀리기", "significance inflation", S1, "boilerplate",
        r"시사하는\s*바가|의의가\s*(?:있다|크다)|주목할\s*필요가|귀추가\s*주목|전환점을\s*맞",
        "구체적인 사실로 바꾸거나 지운다", "Replace with a concrete fact, or delete",
    ),
    TextRule(
        "T25", "AI 상투어", "AI cliche", S1, "boilerplate",
        r"새로운\s*패러다임|게임\s*체인저|새로운\s*지평|시대가\s*도래|바야흐로|전환점|패러다임\s*전환",
        "지운다", "Delete it",
    ),
    TextRule(
        "T26", "격언체", "aphorism filler", S2, "boilerplate",
        r"본질적으로|근본적으로\s*따지면|결국\s*[^.。\n]{1,20}(?:셈이다|것이다)|핵심은\s*[^.。\n]{1,20}이라는\s*것",
        "격언 대신 구체적인 주장을 쓴다", "Trade the aphorism for a specific claim",
    ),
    TextRule(
        "T27", "공허한 수식어", "empty modifier", S2, "boilerplate",
        r"혁신적인|획기적인|체계적인|전반적인|포괄적인|심층적인|전략적인|효율적인|지속\s*가능한",
        "근거가 있으면 수치로, 없으면 구절째 지운다", "Give a number if you have one, otherwise delete the phrase",
    ),
    TextRule(
        "T28", "과장 형용사", "inflated adjective", S2, "boilerplate",
        r"놀라운|경이로운|압도적인|완벽한|최고의|강력한\s*(?:성능|효과|도구)",
        "무엇이 얼마나인지로 바꾼다", "Say what it is and by how much",
    ),
    TextRule(
        "T29", "막연한 권위", "vague authority", S1, "boilerplate",
        r"전문가들은|업계에서는|연구에\s*따르면|관계자에\s*따르면|많은\s*사람들이\s*말하",
        "출처를 붙이거나 지운다", "Attach a source, or delete the appeal",
    ),
    TextRule(
        "T30", "공허한 결론", "empty conclusion", S1, "boilerplate",
        r"앞으로의\s*행보|지속적인\s*관심이\s*필요|기대됩니다|도움이\s*되었으면|우리\s*모두\s*함께",
        "마지막 실제 사실에서 끝낸다", "End on the last real fact",
    ),
    TextRule(
        "T31", "챗봇 잔여물", "chatbot residue", S1, "chatbot",
        r"도움이\s*되셨|추가로\s*설명이\s*필요|계속할까요|물론입니다|더\s*궁금한\s*점|말씀해\s*주세요",
        "지운다", "Delete it",
    ),
    TextRule(
        "T32", "영업 문구", "marketing phrase", S1, "boilerplate",
        r"숨겨진\s*보석|완벽한\s*휴식|눈부신|감탄이\s*나오는|잊지\s*못할",
        "무엇인지 그대로 적는다", "Describe the thing itself",
    ),
    # -- structure ----------------------------------------------------------
    TextRule(
        "T33", "부정-긍정 대조", "negative-positive contrast", S1, "structure",
        r"단순(?:히|한)\s*[^.。\n]{0,25}(?:아니라|아니다)|(?:을|를)\s*넘어\s*[^.。\n]{0,20}(?:으로|로)\s",
        "긍정문만 남긴다", "Keep the positive half only",
    ),
    TextRule(
        "T34", "양비론", "both-sides hedge", S2, "structure",
        r"물론\s*[^.。\n]{0,40}(?:측면|반론|지적)[^.。\n]{0,10}(?:있|가능)",
        "반론에 무게가 있을 때만 쓴다", "Keep it only when the counterpoint carries weight",
    ),
    TextRule(
        "T35", "동어반복", "restatement", S3, "structure",
        r"다시\s*말해|이는\s*곧|요약하자면|정리하자면|앞서\s*언급",
        "한 번만 정확히 쓴다", "Say it once, exactly",
        weak=True,
    ),
    TextRule(
        "T36", "공허한 강조", "empty emphasis", S2, "structure",
        r"매우\s*(?:중요|핵심|효과적)|무엇보다도|특히\s*주목할|핵심적인\s*역할",
        "지우고 내용을 바로 쓴다", "Delete it and write the content",
    ),
    TextRule(
        "T37", "한 줄 마무리", "one-line closer", S1, "structure",
        r"이것이\s*(?:핵심|진짜)|가장\s*중요한\s*(?:것|점)은|그게\s*(?:전부|핵심)",
        "지운다", "Delete it",
    ),
    TextRule(
        "T38", "허수아비 논증", "straw man", S2, "structure",
        r"(?:반대|반론)할\s*수도\s*있|아닐까\s*싶|아닌가\s*싶",
        "아무도 제기하지 않은 반론은 뺀다", "Drop the objection nobody raised",
    ),
    TextRule(
        "T39", "3항 나열", "three-item list", S2, "structure",
        r"[가-힣A-Za-z0-9]+,\s*[가-힣A-Za-z0-9]+,\s*(?:그리고|및)\s*[가-힣A-Za-z0-9]+",
        "항목 수를 내용에 맞춘다", "Match the item count to the content",
    ),
)

COMPILED: Tuple[Tuple[TextRule, Pattern[str]], ...] = tuple(
    (rule, re.compile(rule.regex, rule.flags)) for rule in RULES
)

RULE_BY_ID: Dict[str, TextRule] = {rule.id: rule for rule in RULES}

WEAK_IDS = {rule.id for rule in RULES if rule.weak}

CONNECTORS = (
    "따라서", "그러므로", "또한", "게다가", "이를 통해", "나아가", "결과적으로",
    "이에 따라", "이로 인해", "더불어", "아울러", "이러한 맥락에서", "한편",
)

TRIAD_RE = re.compile(r"첫째.{0,200}?둘째.{0,200}?셋째", re.S)

# A comma that follows a Korean clause connective: the shape of a chained sentence.
CLAUSE_COMMA_RE = re.compile(r"(?:고|며|서|나|지만|는데|러|려고|자|든지|여|하고)\s*,")

SENTENCE_SPLIT_RE = re.compile(r"[.。!?]\s*|\n")
HEADING_RE = re.compile(r"^#{1,6}\s+(.{2,60})$")

FRONT_MATTER_MAX_LINES = 60


# --------------------------------------------------------------------- preparing


def strip_front_matter(raw: str) -> str:
    """Blank out a leading YAML block, keeping line numbers intact."""
    if not raw.startswith("---"):
        return raw
    lines = raw.split("\n")
    for idx in range(1, min(len(lines), FRONT_MATTER_MAX_LINES)):
        if lines[idx].strip() == "---":
            return "\n" * (idx + 1) + "\n".join(lines[idx + 1:])
    return raw


def blank_ignored_regions(raw: str, start_marker: str = "ko-ai-lint-ignore-start",
                          end_marker: str = "ko-ai-lint-ignore-end") -> str:
    """Blank out explicit ignore regions, keeping line numbers intact."""
    out: List[str] = []
    skipping = False
    for line in raw.split("\n"):
        if start_marker in line:
            skipping = True
            out.append("")
            continue
        if end_marker in line:
            skipping = False
            out.append("")
            continue
        out.append("" if skipping else line)
    return "\n".join(out)


def blank_code_fences(raw: str) -> str:
    """Blank out fenced code blocks, keeping line numbers intact."""
    out: List[str] = []
    in_fence = False
    for line in raw.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def mask_inline_code(line: str) -> str:
    """Empty inline code spans but keep their width.

    A style guide has to quote the phrase it bans. Text inside backticks is a
    quotation, so it is not the writer's own sentence.
    """
    return re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), line)


def prepare(raw: str, kind: str = "text") -> str:
    """Mask everything that is not the writer's own prose, keeping line numbers."""
    masked = prepare_structure(raw)
    if kind in ("html", "css"):
        masked = blank_markup_blocks(masked)
    return "\n".join(mask_inline_code(line) for line in masked.split("\n"))


def prepare_structure(raw: str) -> str:
    return blank_code_fences(blank_ignored_regions(strip_front_matter(raw)))


MARKUP_BLOCK_RE = re.compile(r"<(style|script|pre|code)\b[^>]*>.*?</\1\s*>", re.S | re.I)


def blank_markup_blocks(raw: str) -> str:
    """Blank out style, script, pre and code blocks in markup.

    CSS declarations and code are not prose, so the writing rules must not
    read them as sentences.
    """

    def blank(match: re.Match) -> str:
        return "\n" * match.group(0).count("\n")

    return MARKUP_BLOCK_RE.sub(blank, raw)


def _paragraphs(lines: Sequence[str]) -> List[List[Tuple[int, str]]]:
    """Group non-empty lines into paragraphs, remembering their line numbers.

    Table rows are not prose: they break the paragraph and take no part in the
    rhythm checks.
    """
    blocks: List[List[Tuple[int, str]]] = []
    buf: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith("|"):
            if buf:
                blocks.append(buf)
                buf = []
            continue
        buf.append((idx, line))
    if buf:
        blocks.append(buf)
    return blocks


def _sentences(body: str) -> List[str]:
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(body) if len(s.strip()) > 1]


# ------------------------------------------------------------------------ checks


def check_text(raw: str, path: str, ignore: Optional[Iterable[str]] = None,
               kind: str = "text") -> Tuple[List[Finding], FileStats]:
    """Check one document. `raw` is the file content, `path` is used for reporting."""
    ignored = set(ignore or ())
    prepared = prepare(raw, kind)
    lines = prepared.split("\n")
    findings: List[Finding] = []

    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        for rule, pattern in COMPILED:
            if rule.id in ignored:
                continue
            match = pattern.search(line)
            if not match:
                continue
            findings.append(
                Finding(path, line_no, rule.id, rule.ko, rule.severity, rule.category,
                        match.group(0)[:60], rule.fix_ko)
            )

    findings.extend(_paragraph_findings(lines, path, ignored))
    findings.extend(_heading_findings(lines, path, ignored))
    stats = _measure(prepared, raw, path, findings)
    findings.extend(_rhythm_findings(stats, path, ignored))
    stats.counts = {S1: 0, S2: 0, S3: 0}
    for finding in findings:
        stats.counts[finding.severity] = stats.counts.get(finding.severity, 0) + 1
    return findings, stats


def _paragraph_findings(lines: Sequence[str], path: str, ignored: set) -> List[Finding]:
    out: List[Finding] = []
    for block in _paragraphs(lines):
        body = "\n".join(text for _, text in block)
        start = block[0][0]

        if "T40" not in ignored:
            connector_hits = sum(body.count(c) for c in CONNECTORS)
            if connector_hits >= 3:
                out.append(Finding(path, start, "T40", "접속부사 남발", S1, "rhythm",
                                   f"문단 안 접속부사 {connector_hits}회", "단락당 1개 이하로 줄인다"))
            elif connector_hits == 2:
                out.append(Finding(path, start, "T40", "접속부사 남발", S3, "rhythm",
                                   "문단 안 접속부사 2회", "하나를 지워도 논리가 유지되는지 본다"))

        if "T41" in ignored:
            pass
        else:
            weak_hits = [
                rule for rule, pattern in COMPILED
                if rule.id in WEAK_IDS and rule.id not in ignored and pattern.search(body)
            ]
            if len(weak_hits) >= 3:
                ids = ", ".join(r.id for r in weak_hits)
                out.append(Finding(path, start, "T41", "약한 신호 중첩", S1, "rhythm",
                                   f"약한 AI 신호 {len(weak_hits)}종 중첩 ({ids})",
                                   "겹친 신호를 하나씩 지운다"))

        sentences = [s for s in _sentences(body) if len(s) > 8]

        if "T42" not in ignored:
            openers = [s.split(" ")[0][:6] for s in sentences if re.match(r"[가-힣A-Za-z]", s)]
            for opener, count in _counter(openers).items():
                if count >= 3 and len(opener) >= 2:
                    out.append(Finding(path, start, "T42", "같은 시작 반복", S2, "rhythm",
                                       f"'{opener}'(으)로 시작하는 문장 {count}개",
                                       "문장을 합치거나 주어를 바꾼다"))
                    break

        if "T43" not in ignored and TRIAD_RE.search(body):
            out.append(Finding(path, start, "T43", "첫째·둘째·셋째 나열", S2, "structure",
                               "첫째·둘째·셋째", "실제 순서일 때만 쓴다"))

        if "T44" not in ignored:
            for line_no, text in block:
                for sentence in SENTENCE_SPLIT_RE.split(text):
                    sentence = sentence.strip()
                    commas = sentence.count(",")
                    # The tell is a chain of clauses held together by commas, not
                    # a list of nouns. In Korean those clauses end in a connective.
                    if commas >= 4 and len(sentence) >= 40 and len(CLAUSE_COMMA_RE.findall(sentence)) >= 3:
                        out.append(Finding(path, line_no, "T44", "쉼표 과다", S2, "rhythm",
                                           f"쉼표 {commas}개", "문장을 끊는다"))
                        break

        if "T45" not in ignored:
            first = next((text.strip() for _, text in block if text.strip()), "")
            question = re.match(r"^(?:왜|어떻게|무엇이)\s[^.。\n]{2,60}\?", first)
            if question:
                out.append(Finding(path, start, "T45", "수사적 질문 시작", S2, "structure",
                                   question.group(0)[:50], "첫 문장에 결론을 쓴다"))

        if "T46" not in ignored:
            finding = _repeated_ending(block, sentences, path, start)
            if finding:
                out.append(finding)
    return out


def _repeated_ending(block, sentences, path: str, start: int) -> Optional[Finding]:
    """Flag five sentences in a row that end in the same form.

    The polite formal style (`-습니다`, `-ㅂ니다`) is the normal register of Korean
    notices and reports, and every such sentence ends in the same two letters.
    Those runs are skipped; a run of five identical plain endings is the one
    that reads as generated.
    """
    forms: List[str] = []
    for _, text in block:
        for sentence in SENTENCE_SPLIT_RE.split(text):
            sentence = sentence.strip().rstrip(".。!?\"'”’)")
            if len(sentence) < 6:
                continue
            forms.append(sentence[-2:])
    run, best, best_form = 0, 0, ""
    previous = None
    for form in forms:
        if form == previous:
            run += 1
        else:
            run = 1
        previous = form
        if run > best:
            best, best_form = run, form
    if best >= 5 and best_form and not best_form.endswith("니다"):
        return Finding(path, start, "T46", "종결어미 반복", S2, "rhythm",
                       f"'{best_form}'(으)로 끝나는 문장 {best}개 연속",
                       "종결 형태와 문장 길이를 섞는다")
    return None


def _heading_findings(lines: Sequence[str], path: str, ignored: set) -> List[Finding]:
    """Flag a heading whose first sentence repeats it (H24)."""
    if "T47" in ignored:
        return []
    out: List[Finding] = []
    for idx, line in enumerate(lines):
        head = HEADING_RE.match(line.strip())
        if not head:
            continue
        title = head.group(1).strip()
        nxt = next((x.strip() for x in lines[idx + 1:] if x.strip()), "")
        if not nxt or nxt.startswith(("#", "-", "*", "|", "<", ">", "1.")):
            continue
        if len(title) >= 6 and title[:10] in nxt:
            out.append(Finding(path, idx + 2, "T47", "제목 되풀이", S2, "structure",
                               f"{title[:24]} / {nxt[:24]}", "제목이 한 일을 첫 문장이 되풀이하지 않게"))
    return out


def _measure(prepared: str, raw: str, path: str, findings: Sequence[Finding]) -> FileStats:
    body = prepared
    lengths: List[int] = []
    for paragraph in _paragraphs(body.split("\n")):
        for sentence in _sentences("\n".join(t for _, t in paragraph)):
            if len(sentence) > 1:
                lengths.append(len(sentence))
    mean = sum(lengths) / len(lengths) if lengths else 0.0
    if len(lengths) > 1:
        variance = sum((x - mean) ** 2 for x in lengths) / len(lengths)
        stdev = math.sqrt(variance)
    else:
        stdev = 0.0
    return FileStats(
        path=path,
        chars=len(raw),
        lines=len(raw.split("\n")),
        paragraphs=len([p for p in re.split(r"\n\s*\n", body) if p.strip()]),
        sentences=len(lengths),
        bold_pairs=len(re.findall(r"\*\*[^*\n]{1,60}\*\*", raw)),
        commas_per_100_chars=round(raw.count(",") / max(1, len(raw)) * 100, 2),
        mean_sentence_length=round(mean, 1),
        sentence_length_stdev=round(stdev, 1),
    )


def _rhythm_findings(stats: FileStats, path: str, ignored: set) -> List[Finding]:
    """Flag prose whose sentence lengths barely vary."""
    if "T48" in ignored:
        return []
    if stats.sentences < 8 or stats.mean_sentence_length < 18:
        return []
    ratio = stats.sentence_length_stdev / max(1.0, stats.mean_sentence_length)
    if ratio >= 0.25:
        return []
    return [Finding(path, 1, "T48", "문장 길이 균일", S2, "rhythm",
                    f"평균 {stats.mean_sentence_length}자, 표준편차 {stats.sentence_length_stdev}자 (비율 {ratio:.2f})",
                    "짧은 단정문과 긴 설명문을 섞는다")]


def _counter(items: Iterable[str]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for item in items:
        out[item] = out.get(item, 0) + 1
    return out


def rule_catalog() -> List[Dict[str, str]]:
    """Return every text rule as plain data, for `ko-ai-lint rules`."""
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
    ] + [
        {"id": "T40", "name": "접속부사 남발", "name_en": "connector density", "severity": f"{S1}/{S3}",
         "category": "rhythm", "fix": "단락당 1개 이하로 줄인다", "fix_en": "Keep one per paragraph"},
        {"id": "T41", "name": "약한 신호 중첩", "name_en": "stacked weak signals", "severity": S1,
         "category": "rhythm", "fix": "겹친 신호를 하나씩 지운다", "fix_en": "Remove the stacked signals one by one"},
        {"id": "T42", "name": "같은 시작 반복", "name_en": "repeated sentence opener", "severity": S2,
         "category": "rhythm", "fix": "문장을 합치거나 주어를 바꾼다", "fix_en": "Merge sentences or change the subject"},
        {"id": "T43", "name": "첫째·둘째·셋째 나열", "name_en": "enumerated triad", "severity": S2,
         "category": "structure", "fix": "실제 순서일 때만 쓴다", "fix_en": "Use it only for a real sequence"},
        {"id": "T44", "name": "쉼표 과다", "name_en": "comma overload", "severity": S2,
         "category": "rhythm", "fix": "문장을 끊는다", "fix_en": "Split the sentence"},
        {"id": "T45", "name": "수사적 질문 시작", "name_en": "rhetorical question opener", "severity": S2,
         "category": "structure", "fix": "첫 문장에 결론을 쓴다", "fix_en": "Open with the conclusion"},
        {"id": "T46", "name": "종결어미 반복", "name_en": "repeated ending", "severity": S2,
         "category": "rhythm", "fix": "종결 형태와 문장 길이를 섞는다", "fix_en": "Vary endings and lengths"},
        {"id": "T47", "name": "제목 되풀이", "name_en": "heading restated", "severity": S2,
         "category": "structure", "fix": "제목이 한 일을 첫 문장이 되풀이하지 않게",
         "fix_en": "Do not restate the heading in the first sentence"},
        {"id": "T48", "name": "문장 길이 균일", "name_en": "uniform sentence length", "severity": S2,
         "category": "rhythm", "fix": "짧은 단정문과 긴 설명문을 섞는다", "fix_en": "Mix short and long sentences"},
    ]
