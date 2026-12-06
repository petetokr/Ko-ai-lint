# Before and after

A payment failure notice, as a model tends to write it, and as it reads after the reported findings are fixed. The facts, the numbers and the register are identical in both. Only the surface changed.

## Before

<!-- ko-ai-lint-ignore-start -->

> 결제 실패 안내
>
> 최근 결제 실패가 증가하고 있다는 점을 먼저 말씀드립니다. 데이터가 보여주는 것은 명확하며 — 실패의 62%는 카드 한도 초과로 인해 발생했다고 할 수 있습니다. 이는 곧 사용자 경험에 시사하는 바가 크다고 판단됩니다.
>
> 무엇보다도 **전반적인** 결제 흐름을 **체계적으로** 개선하는 것이 중요합니다. 이를 통해 우리는 지속 가능한 성장을 만들어낼 수 있을 것으로 보입니다. 전문가들은 이러한 접근이 효과적이라고 말합니다.
>
> 앞으로의 행보에 지속적인 관심이 필요합니다. 도움이 되셨으면 좋겠습니다.

<!-- ko-ai-lint-ignore-end -->

Findings: 12 S1, 9 S2. The failures, the 62%, and the four sentences of substance are buried under three paragraphs that say nothing.

## After

> 결제 실패 안내
>
> 지난 3일 동안 결제 실패가 1,240건 발생했다. 62%는 카드 한도 초과였고, 나머지는 은행 점검 시간과 겹쳤다.
>
> 한도 초과는 결제 금액을 낮추면 바로 풀린다. 점검 시간대 실패는 다음 날 오전에 다시 시도된다.
>
> 이번 배포에서 오류 문구를 원인별로 나눈다. 한도 초과에는 금액 조정 안내를, 점검 시간에는 재시도 시각을 넣는다.

Findings: 0 S1, 0 S2.

## What changed

| Before | After | Rule |
|---|---|---|
| `먼저 말씀드립니다` | deleted | T23 |
| `데이터가 보여주는 것은 명확하며` | `1,240건 발생했다` | T18 |
| `—` | split into two sentences | T01 |
| `~로 인해 발생했다고 할 수 있습니다` | `62%는 …였다` | T06, T16 |
| `이는 곧` | deleted | T35 |
| `시사하는 바가 크다고 판단됩니다` | deleted | T07, T24 |
| `무엇보다도` | deleted | T36 |
| `**전반적인**`, `**체계적으로**` | deleted | T02, T27 |
| `이를 통해`, `지속 가능한`, `~할 수 있을 것으로 보입니다` | `이번 배포에서 … 넣는다` | T12, T27, T08 |
| `전문가들은 … 말합니다` | deleted | T29 |
| `앞으로의 행보에 지속적인 관심이 필요합니다` | deleted | T30 |
| `도움이 되셨으면 좋겠습니다` | deleted | T31 |

The last paragraph is new information, so it stays. The two closing paragraphs carried none, so they are gone and the notice ends where the content does.
