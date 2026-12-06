---
name: ko-ai-lint
description: Catches Korean AI-writing tells and AI-design tells with a local static checker. Use when writing, editing or reviewing Korean text (report, proposal, IR deck, notice, email, blog post, product copy) or an HTML/CSS layout produced with a model, and the result has to read as written by a person. Runs `ko-ai-lint` and fixes what it reports without inventing facts.
---

# ko-ai-lint

`ko-ai-lint` marks the surface habits that make Korean text read as machine-written and the layout habits that make a page look generated. It never rewrites anything. You read the findings, decide which are real, and fix them.

## When to run it

Run it on any Korean text you are about to hand to a person. Reports, proposals, IR decks, notices, emails, product copy, blog posts. Run it on HTML and CSS you generated for a landing page, slide deck, or report template.

Do not run it on code, data files, or text in another language. The writing rules are Korean-specific.

## Install and run

```bash
python -m pip install -e .              # from a checkout of this repository
ko-ai-lint check draft.md               # text rules for .md, text + design for .html
ko-ai-lint text draft.md --strict       # exit 1 on any S1
ko-ai-lint design page.html
ko-ai-lint rules                        # every rule, severity and fix
```

Without installing: `PYTHONPATH=src python -m ko_ai_lint check draft.md`.

## Workflow

1. Write or receive the draft.
2. Run `ko-ai-lint check <file> --json` when you need to process the findings, or plain text when you are reading them.
3. Fix every S1 first. These read as generated on a single occurrence.
4. Then look at S2 as a density question: two bold spans are fine, ten are a pattern. Look at how many the file reports before touching any single one.
5. Leave S3 unless several of them stack in the same paragraph.
6. Re-run until S1 is zero and S2 is small. Report the remaining counts instead of pretending they are gone.

## How to fix a finding

Delete first, rewrite second. Most S1 findings are filler the sentence survives without.

| Finding | Do | Do not |
|---|---|---|
| T01 em dash | use a comma, colon, parenthesis or a new sentence | keep the dash and add words around it |
| T06 `~라고 할 수 있습니다` | state the claim: `~입니다`, `~이다` | soften it another way |
| T11 `~에 대해` | use the object particle | swap in another calque |
| T20 `-하며` chain | split into separate sentences | merge into one longer sentence |
| T24 significance inflation | replace with the concrete fact it was hiding | invent a fact to fill the space |
| T29 vague authority | add the actual source, or delete the appeal | write "many experts agree" |
| T30 empty conclusion | end on the last real fact | add a call to action nobody asked for |
| T40 connector density | keep one connector per paragraph | delete all of them and lose the logic |
| T46 repeated ending | vary the ending and the sentence length | write everything as a short declarative |
| T48 uniform length | mix one short sentence with longer ones | pad sentences to make them differ |

What must survive your edit unchanged: numbers, dates, units, names, quotations, citations, legal wording, and the register of the document. A formal report stays formal. A notice stays a notice. Do not raise `-했-` to `-하였-` or drop a report into casual speech.

If a rule would force you to change a fact, leave the finding and say so. A visible finding is better than a quiet factual error.

## Ignoring a finding on purpose

A style guide must quote the phrasing it forbids. Wrap quoted bad examples:

```markdown
<!-- ko-ai-lint-ignore-start -->
이 문장은 일부러 나쁘게 썼다 — 그리고 이것도.
<!-- ko-ai-lint-ignore-end -->
```

Per rule: `--ignore T01,T05`. Per line inside code: fenced code blocks are already skipped.

## Design findings

D01 to D04 are the generated-look signature: purple to blue gradient, gradient text, glass panels, neon glow. Replace with one hue and tone steps. D07 large radii, D08 shadows: use 0 to 2px and hairlines. D09: name a Korean typeface before a Latin default. D13 repeated identical cards: move the content into a table. D17 and D18: text under 11px or under 4.5:1 contrast is not a style choice, it is unreadable. D20 to D23: alt text, page language, heading order, tabindex.

Design fixes change the page, so keep the content and the information hierarchy intact. Removing a card grid means the same facts appear in a table, not fewer facts.

## What the tool cannot see

The checker reads surface form only. Whether a claim is true, whether a source exists, whether the argument holds, whether the tone fits the audience: none of that is in scope. Structure is judged only as ordering habit. Read the findings, then decide.
