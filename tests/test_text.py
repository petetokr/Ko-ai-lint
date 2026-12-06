"""Tests for the Korean text checker."""
from __future__ import annotations

from pathlib import Path

import pytest

from ko_ai_lint import S1, S2, S3
from ko_ai_lint.text import RULES, check_text, rule_catalog

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def ids(findings):
    return {f.rule_id for f in findings}


def check(body: str):
    findings, stats = check_text(body, "t.md")
    return findings, stats


@pytest.mark.parametrize(
    "body, expected",
    [
        ("결론은 하나다 — 속도다.", "T01"),
        ("이 문장은 **아주 중요하다**고 본다.", "T02"),
        ("이 문장은 **아주 중요하다**", "T02"),
        ("좋았다 😀", "T03"),
        ("## ▶ 개요", "T04"),
        ("그는 “좋다”고 말했다.", "T05"),
        ("이 방식이 낫다고 할 수 있습니다.", "T06"),
        ("비용은 줄어들 것으로 보입니다.", "T07"),
        ("내년에는 늘어날 수 있을 것으로 보인다.", "T08"),
        ("좋은 선택이라고 생각됩니다.", "T09"),
        ("제공된 정보에 따르면 매출은 늘었다.", "T10"),
        ("이 기능에 대해 설명한다.", "T11"),
        ("로그를 통해 확인한다.", "T12"),
        ("운영에 있어서 중요한 항목이다.", "T13"),
        ("결과가 정리되어진다.", "T14"),
        ("위원회에 의해 결정되었다.", "T15"),
        ("지연으로 인해 일정이 밀렸다.", "T16"),
        ("야간의 경우에는 배포하지 않는다.", "T17"),
        ("데이터가 말해주는 것은 분명하다.", "T18"),
        ("이 화면은 안내 역할을 한다.", "T19"),
        ("비용을 줄이며 속도를 높이며 품질을 지킨다.", "T20"),
        ("보안과 관련하여 논의했다.", "T21"),
        ("이 글에서는 세 가지를 다룬다.", "T22"),
        ("먼저 살펴보도록 하겠습니다.", "T23"),
        ("이 결정이 시사하는 바가 크다.", "T24"),
        ("새로운 패러다임이 시작됐다.", "T25"),
        ("본질적으로 이 문제는 구조의 문제다.", "T26"),
        ("혁신적인 방식으로 접근한다.", "T27"),
        ("놀라운 성과를 냈다.", "T28"),
        ("전문가들은 이 선택이 옳다고 본다.", "T29"),
        ("앞으로의 행보에 지속적인 관심이 필요하다.", "T30"),
        ("도움이 되셨으면 좋겠습니다.", "T31"),
        ("이 도시는 숨겨진 보석이다.", "T32"),
        ("단순히 도구가 아니라 문화다.", "T33"),
        ("물론 반대 측면도 있을 수 있다.", "T34"),
        ("다시 말해 같은 이야기다.", "T35"),
        ("무엇보다도 실행이 중요하다.", "T36"),
        ("이것이 핵심이다.", "T37"),
        ("반대할 수도 있겠지만 우리는 간다.", "T38"),
        ("속도, 비용, 그리고 품질을 모두 잡았다.", "T39"),
    ],
)
def test_each_rule_fires(body, expected):
    findings, _ = check(body)
    assert expected in ids(findings), f"{expected} not reported for {body!r}"


def test_clean_example_has_no_findings():
    raw = (EXAMPLES / "edited.md").read_text(encoding="utf-8")
    findings, stats = check_text(raw, "edited.md")
    assert findings == []
    assert stats.sentences >= 8


def test_draft_example_reports_errors():
    raw = (EXAMPLES / "ai-draft.md").read_text(encoding="utf-8")
    findings, stats = check_text(raw, "ai-draft.md")
    severities = {f.severity for f in findings}
    assert S1 in severities
    assert stats.counts[S1] >= 5


def test_code_fence_is_skipped():
    body = "```\n결론은 하나다 — 속도다.\n```\n"
    findings, _ = check(body)
    assert "T01" not in ids(findings)


def test_ignore_region_is_skipped():
    body = "<!-- ko-ai-lint-ignore-start -->\n결론은 하나다 — 속도다.\n<!-- ko-ai-lint-ignore-end -->\n"
    findings, _ = check(body)
    assert findings == []


def test_front_matter_is_skipped():
    body = "---\ntitle: 새 패러다임 — 정리\n---\n본문은 짧다.\n"
    findings, _ = check(body)
    assert findings == []


def test_rule_can_be_ignored():
    findings, _ = check_text("결론은 하나다 — 속도다.", "t.md", ignore={"T01"})
    assert "T01" not in ids(findings)


def test_connector_density():
    body = "따라서 검토했다. 또한 확인했다. 게다가 정리했다. 나아가 배포했다."
    findings, _ = check(body)
    hits = [f for f in findings if f.rule_id == "T40"]
    assert hits and hits[0].severity == S1


def test_repeated_ending():
    body = (" 이 문장은 비용을 줄인다. 다음 문장도 비용을 줄인다. 세 번째 문장도 비용을 줄인다. "
            "네 번째 문장도 비용을 줄인다. 다섯 번째 문장도 비용을 줄인다.")
    findings, _ = check(body)
    assert "T46" in ids(findings)


def test_formal_polite_register_is_not_repeated_ending():
    body = "비용은 줄었습니다. 속도도 올랐습니다. 품질은 그대로였습니다. 다음 분기에 다시 봅니다."
    findings, _ = check(body)
    assert "T46" not in ids(findings)


def test_comma_overload():
    body = "이번 분기에는 비용을 줄이고, 속도를 높이고, 품질을 유지하고, 조직을 정비하고, 보고 체계도 바꿔야 한다."
    findings, _ = check(body)
    assert "T44" in ids(findings)


def test_short_noun_list_is_not_comma_overload():
    body = "규칙은 번역투, 완곡 표현, 상투 문장, 장식, 구조, 리듬으로 나뉜다."
    findings, _ = check(body)
    assert "T44" not in ids(findings)


def test_uniform_sentence_length():
    sentence = "이 항목은 지난 분기와 같은 기준으로 측정한 값이다. "
    body = sentence * 10
    findings, _ = check(body)
    assert "T48" in ids(findings)


def test_heading_restated_in_first_sentence():
    body = "# 결제 실패 로그 조사 결과\n\n결제 실패 로그 조사 결과는 아래와 같다.\n"
    findings, _ = check(body)
    assert "T47" in ids(findings)


def test_rhetorical_question_opener():
    body = "왜 이 방식이 느린가? 원인은 세 가지다. 큐가 하나다. 캐시가 없다. 재시도가 잦다."
    findings, _ = check(body)
    assert "T45" in ids(findings)


def test_stats_are_measured():
    findings, stats = check("짧은 문장이다. 조금 더 긴 문장이 여기 있다.\n\n둘째 문단이다.\n")
    assert stats.chars > 0
    assert stats.paragraphs == 2
    assert stats.sentences == 3
    assert stats.mean_sentence_length > 0


def test_rule_catalog_is_complete():
    catalog = rule_catalog()
    catalog_ids = [row["id"] for row in catalog]
    assert len(catalog_ids) == len(set(catalog_ids))
    for rule in RULES:
        assert rule.id in catalog_ids
        assert rule.severity in (S1, S2, S3)
        assert rule.fix_ko and rule.fix_en


def test_rule_ids_are_unique_and_ordered():
    numbers = [int(rule.id[1:]) for rule in RULES]
    assert numbers == sorted(numbers)
    assert len(numbers) == len(set(numbers))
