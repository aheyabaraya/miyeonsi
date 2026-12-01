# 검토 한 번이 편집까지 한다 (생성 틀 PR 12 · F176)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#one-review
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 20절
결정: F176(v10 길에서 F127 대체) · 앞 장: [emotion-review](emotion-review.md) · [gate-context](gate-context.md)

## 한눈에

v10 줄은 **`manuscript_gate.v6` 한 번**(히로인 × 사건)이 줄 판정, **편집자의 고친 줄**, 칸마다 **감정 판정**을 한 답에 낸다. 따로 읽기(⑥)와 −5 줄의 Claude 두 번째 검토(⑤)는 이 길에서 없어졌다.

```mermaid
flowchart LR
  G[줄 생성 v10<br/>히로인 × 사건] --> R[검토 v6 한 번<br/>판정 · 고친 줄 · 감정]
  R --> V{코드: 모양 · 말투}
  V -->|맞음| E[고친 줄 기록<br/>원래 줄과 함께]
  V -->|아님| O[원래 줄 유지 · 이유 기록]
  R -->|감정 change| D[emotion redo<br/>비트의 모든 히로인 줄 다시 · 검토 한 번 더]
  E --> F[⑦ Founder 승인]
  O --> F
```

## 알아야 할 것

- 고친 줄은 `gate_reading`(prompt `manuscript_gate.v6`)에 원래 줄과 함께 남는다. 사이트와 대기열이 둘 다 보여 준다.
- 모양(판이 다 있음, 200자 이하, 자리 토큰 없음, 원래 줄과 다름)에 걸리면 `rejected:` 이유를 남기고 원래 줄을 쓴다. 말투 검사 결과는 `revision_check`다.
- `gate read`는 v10 줄에서 건너뛴다. 다툼이 있는 한 줄만 `--unit candidate`로 다시 읽는다.
- F127(−5 두 경로)은 v1~v9 줄에는 그대로다.
- 승인은 Founder가 한다(⑦): 대기열 `python3 db/tools/agentq.py gate list`로 보고, `gate decide <후보> pass`(원래 줄) · `gate decide <후보> edit-pass --tier casual --text '<고친 줄>'`(고친 줄을 쓸 때, 판마다) · `gate decide <후보> reject`, 또는 협업 사이트.

## 확인

- `db/tests/test_emotion_review.py`(OneReviewTest), `test_gate_context`(v6 · 읽기 생략), `test_aside`.
