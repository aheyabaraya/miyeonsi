# 감정은 모델이 묶어 검토하고 고친다 (생성 틀 PR 11 · F175)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#emotion-review
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 19절
결정: F175 · 앞 장: [frame-emotion](frame-emotion.md)(규칙이 읽는 고침, PR 10) · [gate-context](gate-context.md) · [card-stage](card-stage.md)

## 한눈에

줄이 다 나온 뒤 **묶은 검토 `manuscript_gate.v5`**(히로인 × 사건 1회)가 줄 판정과 함께 **그 히로인의 선택지 칸마다 규칙 감정이 장면에 맞는지** 판정한다. 안 맞으면 고침(새 감정 또는 none, 이유)을 내고, 고침은 **승인 없이 바로 반영**된다(시드 `emotion_override`). 고침마다 run · 이전 → 새 · 이유 · 되돌리기가 남는다. 고친 칸만 카드와 줄을 다시 만들고 한 번 더 검토한다. 두 번째도 다르면 **Founder 칸**이다.

```mermaid
flowchart TD
  L[사건의 줄 다 나옴] --> R[묶은 검토 v5<br/>히로인 × 사건 1회]
  N[카드 검토 v3의 감정 지적<br/>K102 메모, 카드를 막지 않음] --> R
  R -->|keep| K[그대로]
  R -->|change| C{코드: 값·허용 점수}
  C -->|맞음| A[applied<br/>시드 emotion_override 쓰기]
  C -->|아님| X[rejected<br/>기록만]
  A --> D[emotion redo<br/>고친 비트 카드 다시 · emotion-review 승인<br/>고친 칸 줄만 다시]
  D --> R2[두 번째 검토]
  R2 -->|keep| OK[끝]
  R2 -->|change| F[founder<br/>Founder가 정함]
```

## 칸과 답

| 칸(`emotionCells`) | 모델 답(`emotions`) |
|---|---|
| 선택지, 플레이어 행동, 점수(`ruleDelta`), 규칙 감정, 그 점수가 허락하는 감정 + none, 카드 메모 | `keep`(지금 감정) 또는 `change`(새 감정 또는 none), 이유 한 줄 |

- 그녀가 점수를 받는 칸만(`closedByFocus` 아님). 감정이 없는 칸에 감정을 더할 수도 있다.
- 점수는 바꾸지 않는다. 줄이 감정을 못 실은 것은 줄 문제(지적)이지 감정 문제가 아니다.

## 명령

```bash
python3 db/tools/agentq.py emotion list --event p3.common.m07
python3 db/tools/agentq.py emotion revert 12
python3 db/tools/agentq.py emotion redo --event p3.common.m07
```

## 알아야 할 것

- 코드는 모양만 본다: 값이 7개 감정과 none 중 하나인지, 그 칸 점수를 허락하는지. 의미는 판단하지 않는다.
- 저장소 시드에 쓰려면 시드 권한(`MIYEONSI_SEED_AUTHORITY=db-seed`)이 필요하다. 복사본 시험은 `--seed-dir`로 복사본 시드에 쓴다.
- 다시 쓴 카드는 고침의 일부라서 `emotion-review`가 승인한다(앞 카드는 superseded). 검사에 실패한 카드는 승인하지 않고 Founder에게 넘긴다.
- 다시 쓴 카드는 같은 비트의 다른 히로인 줄의 맥락도 바꾼다. 그 줄은 다음 관문에서 다시 만들 대상이 된다.
- 고침이 게임 파일에 실리려면 `seed-scenes`·`yeardb export`를 다시 돌린다(PR 10).

## 확인

- `db/tests/test_emotion_review.py`, `db/tests/test_gate_context.py`(v5), `db/tests/test_card_stage.py`(v3).
- Grok 시험(복사본 대기열): [docs/portfolio/2026-12-01-emotion-review-grok.md](docs/portfolio/2026-12-01-emotion-review-grok.md).
