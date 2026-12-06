# ko-ai-lint

A small static checker for two things Korean teams keep fixing by hand: text that reads as machine-written, and generated layouts that look like every other generated layout.

The writing rules run on Markdown and plain text, the design rules on HTML and CSS. Every problem is marked with a line number and a concrete fix. Nothing is rewritten for you: deciding whether a flag is real needs the context the writer holds.

48 text rules, 23 design rules, no dependencies outside the Python standard library.

## Why it exists

Korean text produced by a coding agent or a chat model has a recognisable surface: translated sentence structure, endings that refuse to commit, boilerplate openers, and visual decoration standing in for emphasis. The same models produce layouts with the same purple-blue gradient, the same six rounded cards, the same grid of icons over labels. Editors and reviewers catch these one at a time, in review comments, after the draft is already out.

A regex cannot judge whether a claim is true. It can say that a paragraph uses four hedges, that a sentence runs 60 characters with six commas, or that the accent colour sits at 2.1:1 contrast. That is enough to stop the most common problems before a person spends their attention on them.

## Install

From a checkout:

```bash
python -m pip install -e .
ko-ai-lint --version
```

Without installing:

```bash
PYTHONPATH=src python -m ko_ai_lint check draft.md
```

Python 3.9 or newer. No runtime dependencies.

## Use

```bash
ko-ai-lint check docs/                  # every .md, .html, .css under the directory
ko-ai-lint check report.md slides.html  # pick the rules by file extension
ko-ai-lint text draft.md                # writing rules only
ko-ai-lint design page.html             # design rules only
ko-ai-lint stats draft.md               # measurements, no findings
ko-ai-lint rules                        # every rule with severity and fix
```

Output:

```
examples/ai-draft.md
  17 lines / 612 chars / 7 paragraphs
  S1 10 · S2 11 · S3 3
  S1 7 [T01] 긴 줄표 | —
      -> 쉼표, 콜론, 괄호, 문장 분리로 바꾼다
  S1 7 [T06] 단정 회피 어미 | 라고 할 수 있습니다
      -> ~입니다, ~이다로 단정한다
```

Severity, borrowed from the way style guides rank tells:

| Level | Meaning | What to do |
|---|---|---|
| S1 | One occurrence is already enough to read as generated | Fix it |
| S2 | Suspicious when it repeats | Look at the count and the paragraph |
| S3 | Only matters when several weak signals stack | Fix the stack, not each one |

Exit codes: `0` finished, `1` a finding at or above the threshold (with `--strict` or `--fail-on`), `2` a file was not found.

### Options that matter in CI

```bash
ko-ai-lint check docs/ --strict                    # fail the build on any S1
ko-ai-lint check docs/ --fail-on S2                # stricter: fail on S2 too
ko-ai-lint check docs/ --format github             # annotations inline on the diff
ko-ai-lint check docs/ --format json               # machine readable
ko-ai-lint check docs/ --ignore T01,T05            # skip rules a project disagrees with
```

The `github` format prints `::error` and `::warning` lines with `file`, `line` and the rule ID, which GitHub Actions renders on the pull request.

### Excluding text on purpose

A style guide has to quote the bad example it forbids. Wrap it:

```markdown
<!-- ko-ai-lint-ignore-start -->
이 문장은 일부러 나쁘게 썼다 — 그리고 이것도.
<!-- ko-ai-lint-ignore-end -->
```

Fenced code blocks and a leading YAML front matter block are skipped automatically.

## Using it as an agent skill

`skills/ko-ai-lint/SKILL.md` is a skill file for Claude Code and Codex. Copy the folder into your skills directory and the agent gets the run commands, the severity order, and the rule that matters most: delete the filler, never invent facts to fill the hole.

```bash
mkdir -p ~/.claude/skills && cp -r skills/ko-ai-lint ~/.claude/skills/
```

## What the rules cover

Writing rules come in six groups:

- translationese
- hedging
- boilerplate
- decoration
- structure
- rhythm

A few of them:

| ID | Rule | Fix |
|---|---|---|
| T01 | em dash or en dash | comma, colon, parenthesis or a full stop |
| T06 | hedging ending (`~라고 할 수 있습니다`) | state it |
| T11 | translationese `~에 대해` | use the object particle |
| T24 | significance inflation (`시사하는 바가 크다`) | a concrete fact, or nothing |
| T29 | vague authority (`전문가들은`) | a source, or nothing |
| T40 | four or more connectors in one paragraph | one per paragraph |
| T46 | five sentences in a row with the same plain ending | vary the ending and the length |
| T48 | sentence lengths barely vary | mix short and long |

Design rules also come in six groups:

- palette
- shape
- typography
- layout
- decoration
- accessibility basics that generated markup usually misses

| ID | Rule | Fix |
|---|---|---|
| D01 | purple to blue gradient | one hue, or a paper background |
| D02 | gradient-filled text | a single colour |
| D03 | glassmorphism (`backdrop-filter`) | tone steps and hairlines |
| D07 | corner radius of 8px or more | 0 to 2px |
| D09 | Inter, Roboto, Arial or Helvetica first | name a Korean typeface first |
| D13 | six identical rounded cards | a table, or fewer cards |
| D18 | text contrast under 4.5:1 | raise it |
| D20 | image without alt text | alt text, or `alt=""` if decorative |

`ko-ai-lint rules` prints the full list.

## Design decisions

The checker marks and never edits. Auto-rewriting a sentence to satisfy a regex produces text that is neither yours nor natural, and it can quietly change a fact.

Fixed rules, not learned ones. Every rule is a line in a table you can read, disagree with, and ignore by ID. There is no model, no network call, no data leaving the machine.

Counts over single hits, except where one hit is decisive. `T46` needs five sentences in a row. `T01` needs one dash, because in Korean prose a dash-joined aside is almost always translated formatting.

Facts stay out of scope. The checker says nothing about whether a number is right, whether a source exists, or whether an argument holds. Read the finding, then judge.

## Prior art

The pattern families come from public writing about how generated text reads, including Wikipedia's editors' guide to signs of AI writing, and from Korean copy-editing practice around translationese. Rule text, severities and fixes here are written for this tool. If you maintain a Korean style checker, additions and disagreements are welcome.

## Contributing

```bash
python -m pip install -e ".[dev]"
python -m pytest
ko-ai-lint check examples/edited.md examples/report.html --strict
```

A new rule needs five things.

- an ID and a severity
- a pattern or an aggregate condition
- a fix in Korean and English
- a test that fires it
- a nearby sentence that must not fire

Rules that only fire on specially written text are worse than no rules.

## License

MIT. See [LICENSE](LICENSE).
