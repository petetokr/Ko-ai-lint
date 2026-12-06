# Contributing

Issues and pull requests are welcome, in Korean or English.

## Before anything else

False positives matter more than missing rules. A checker that flags ordinary Korean prose trains people to ignore it, and an ignored checker is worse than none. If a rule fires on correct writing, open an issue with the sentence and why it is correct.

## Set up

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Where things live

| Path | What it holds |
|---|---|
| `src/ko_ai_lint/text.py` | the 48 Korean writing rules, the paragraph aggregates, and the measurements |
| `src/ko_ai_lint/design.py` | the 23 design rules for HTML and CSS |
| `src/ko_ai_lint/cli.py` | argument parsing, file walking, output formats, exit codes |
| `src/ko_ai_lint/model.py` | `Finding`, `FileStats`, severity helpers |
| `tests/` | one test file per module |
| `examples/` | a generated draft, its edited version, a clean page and a sloppy page |

## Adding a rule

1. Add a `TextRule` or `DesignRule` row. IDs are sequential: the next text rule is `T49`, the next design rule is `D24`.
2. Give it a severity. S1 only when one occurrence is decisive. When in doubt use S2.
3. Write the fix in Korean and English, as an instruction a writer can act on. "Delete it" is a valid fix.
4. Add a test that fires it, and a test for a nearby correct sentence that must not fire.
5. Run `python -m pytest` and `ko-ai-lint check examples/edited.md examples/report.html --strict`.

## Rules for rules

- No rule may require rewriting a fact. The checker reports form, never content.
- No rule may match only text written to trip it. Prefer patterns that appear in real drafts.
- Aggregates count, single rules fire. A rule that fires on every paragraph is noise.
- The polite formal register of Korean notices and reports (`-습니다`, `-ㅂ니다`) is normal, not a tell. Do not flag it as monotonous.

## Commit messages

Short imperative subject, one line. Add a body only when the reason is not obvious from the diff.
