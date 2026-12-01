# 감정 고침은 규칙이 읽는 데이터 (생성 틀 PR 10 · F175)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-emotion
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 19절 「감정은 모델이 묶어 검토하고 고친다」
결정: F175 · 앞 장: [frame-mirror](frame-mirror.md) · [db](db.md)

## 한눈에

묶은 검토가 고친 감정(선택지 × 히로인 칸)을 **시드 표 `emotion_override`** 에 두고, **`rules.score`가 다른 모든 태그보다 먼저** 읽는다. 명시 none은 기본값(관계 선택의 감동·삐짐, 성격 표 등)을 막는다. 점수는 바꾸지 않는다. 게임은 `seed-scenes`가 내보내는 `emotionShift`로 결과만 읽고, 모델을 부르지 않는다. 마이그레이션 019(시드 판 20), 지금은 빈 표라 게임·세이브·내보내기 바이트가 같다.

```mermaid
flowchart LR
  R[묶은 검토 v5<br/>PR 11] -->|고침: 칸 · 새 감정 · 이유| O[(시드 emotion_override)]
  O --> A[emotion_override.annotate<br/>계산기 사건의 emotionOverride]
  A --> S[rules.score<br/>고침 → 함정 → 선택지 태그 → 질투 → 성격 표 → 관계 표 → 기본값]
  S --> C[카드 사실 · C012]
  S --> T[score-table]
  S --> E[seed-scenes emotionShift] --> G[게임]
```

## 고침이 이기는 순서

| 차례 | 태그 | 고침이 있으면 |
|---|---|---|
| 0 | **고침(F175)** | 이 값을 쓴다. `none`이면 아무 감정도 켜지 않는다 |
| 1~9 | 함정 태그, 선택지 태그, 질투, 성격 표, 관계 표, 달램 감동, 관계 선택 삐짐·감동, 실망, 경계 | 읽지 않는다 |

감정은 그 점수를 허락할 때만 켜진다(`emotion.allowed_deltas`, 예: 설렘은 +5만). 고침도 같다.

## 알아야 할 것

- 쓰는 곳은 agentq 묶은 검토의 자동 반영 하나다(PR 11). 사람이 태그를 손으로 고치지 않는다.
- 고침이 생기면 `seed-scenes`와 `yeardb export`를 다시 돌려야 게임 파일에 실린다(내보내기는 자동으로 돌지 않는다).
- `emotion_override.unplaced()`는 어느 칸에도 맞지 않는 남은 고침을 찾는다(선택지가 바뀌었을 때).
- 복사본 대기열에서 시험할 때는 `MIYEONSI_SEED_DIR`이 복사본 시드를 가리킨다(agentq가 `--seed-dir`로 맞춘다, PR 11).

## 확인

- `db/tests/test_emotion_override.py`: 고침이 이김 · none이 기본값을 막음 · 다른 칸 그대로 · 점수 그대로 · 허락하지 않는 점수에서는 켜지지 않음 · `emotionShift` 행에 실림 · 남은 고침 찾기 · 마이그레이션 019.
- `db.tools.verify` 28단계 PASS(2026-12-01).
