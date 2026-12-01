# 낱말 고르기 · 감정 스위치

## 한눈에
두 가지를 바꾼다. **낱말**: 카드 · 대사 · 검토가 같은 낱말 고르기 규칙 하나(`word-choice`)를 읽는다. 사람들이 그 순간 실제로 부르는 명사(소품 · 간판 · 그릇이 아니라 그 물건 자체), 흔히 쓰는 외래어, 자연스러운 동사, 관계에 맞는 높임(F177). **감정**: 서운함 · 설렘만 켠다. 다른 다섯 감정은 시드 스위치 `emotion.enabled`로 꺼 두고, 정의와 줄은 남겨 다시 켤 수 있게 한다(F178).

```mermaid
flowchart LR
  WC["모델 맥락 원본 하나<br/>word-choice.md"] --> EC["사건 카드 v2"]
  WC --> BP["본문 계획 v2"]
  WC --> OC["선택지 카드 v3"]
  WC --> CR["카드 검토 v4"]
  WC --> HR["대사 v11<br/>(블록 1, contextHash)"]
  WC --> MG["검토 v7<br/>(natural 축 · 고친 줄)"]
  E6["편집 규칙 E6"] -. 가리킴 .-> WC
```

## 낱말 고르기 (F177)
- 정본 한 곳: [`docs/design/model-context/word-choice.md`](docs/design/model-context/word-choice.md) (묶음 그룹 `rules.wording`). 프롬프트는 이 글을 `wordChoice`로 그대로 받고 되풀이하지 않는다.
- 옛 E6 「장면이 보여 주는 물건의 구체적인 낱말」은 지우고 다시 썼다(덧붙이지 않음). E6은 이제 이 원본을 가리킨다.
- 카드 호출은 묶음에 규칙의 sha256을 고정하고, 대사는 블록 1(contextHash)에 규칙을 싣는다. 규칙이 바뀌면 새 호출이 되고, 옛 맥락의 줄은 검토에서 `CONTEXT_MISMATCH`로 멈춘다.
- 이미 있는 장면 글 · 원고 줄: 모델이 사건마다 한 번 읽고 고칠 낱말을 **제안만** 했다([제안 기록](docs/design/scene-fill/noun-proposals/README.md)). 바꾸기는 Founder가 고른 뒤.

## 감정 스위치 (F178)

```mermaid
flowchart LR
  SW["시드 emotion.enabled<br/>서운함 · 설렘 = 1"] --> R["rules.score<br/>꺼진 감정 → none"]
  R --> G["emotionShift → 게임"]
  R --> C["선택지 카드 emotion (C012)"]
  SW --> V["검토 allowed · 감정 정의 · 한마디 칸"]
```

| 칸 | 전 | 후 |
|---|---|---|
| 7월 b4 a 루아 · 나츠 | 삐짐 | 없음 |
| 7월 b4 b 루아 | 감동 | 없음 |
| 모아 b2 b 모아 | 감동 | 없음 |

다시 켜는 데 필요한 것: [감정 스위치 검토](docs/design/generation-frame/emotion-switch.md) — 데이터 한 줄 + sync · 세이브 목록 · 카드와 줄 다시 만들기. 코드 고침 없음.

## 이번에 바뀐 점
- 프롬프트 새 판: `event_card.v2` · `event_body_plan.v2` · `option_card.v3` · `card_review.v4` · `heroine_reaction.v11` · `manuscript_gate.v7`. 카드 계약 판(`event_card.v1` · `option_card.v2`)은 그대로다(프롬프트 판과 따로 센다).
- `heroine_reaction.v10` 줄의 v6 검토는 그 줄에 대해 계속 유효하다(`gatectx.gate_id_for`).
- 마이그레이션 020(시드 판 21), `year.json` · `story.json`의 감정 이동 행이 서운함 · 설렘만 남음, 세이브 구조 목록 하나 더함.
- 진행 방식: 규칙이 바뀌면 그 절을 다시 쓴다(덧붙이지 않음). 모델 맥락 묶음 · 프롬프트도 같은 PR에서 고친다.

## 검토할 것
- 낱말 제안 중 어느 것을 원고 · 장면 글에 반영할지(제안 기록의 표).
- 새 카드(7월 · 모아) 승인.

## 문서
- [낱말 고르기 규칙](docs/design/model-context/word-choice.md)
- [감정 스위치 검토](docs/design/generation-frame/emotion-switch.md)
- [설계서 21 · 22절](docs/design/generation-frame/README.md)
- [결정 기록](docs/decisions/DECISION_LOG.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
