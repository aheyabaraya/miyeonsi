# 한마디 · 히로인 1회 (생성 틀 PR 8)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-aside
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 9.1·13.2·17절(PR 순서 8), 한마디의 말투 규칙 [docs/design/voice/README.md](docs/design/voice/README.md) 3.5
결정: F144, F155 · 앞 장: [gate-context](gate-context.md)
실행 기록: [포트폴리오 2026-11-30](docs/portfolio/2026-11-30-frame-aside.md)

## 한눈에

**한마디(`aside`)는 반응 대사에 붙는 그녀의 짧은 말 한 문장**이다. 한 사건의 대본에 묶이지 않고, 칸에 적힌 때가 오면 여러 사건에서 다시 나온다. 한 호출이 **한 히로인의 한마디 전부**를 쓴다: 감정 × 단계, 기억, 단계 한마디(단계 × 반응 결과). 줄 맥락의 바깥 블록(계약 · 성격 · 관계)을 같은 함수로 읽고, 사건 카드 · 선택지 카드 · 대본은 없다. 한마디마다 대기열 후보 한 칸이 되어 **줄 맥락의 줄과 같은 길**(말투 검사 → 검토 `manuscript_gate.v4` → 읽기 `editor_reading.v8`)을 지난다.

```mermaid
flowchart TB
  B1["1 계약 · 반응 형태 목록 · 출력 판 6"] --> B2["2 성격 · 페르소나 요약 · 말투 프로필<br/>(줄 맥락과 같은 글)"]
  B2 --> B3["3 관계 · F134 5행 + 관계 종류 · 1년의 달"]
  B3 --> CH(["contextHash = 블록 1~5 + heroine_aside.v1<br/>(4·5 없음)"])
  B3 --> REQ["7 요청 · 한마디 목록<br/>감정 7 × 단계 5 · 기억 · 단계 5 × 결과 3<br/>칸마다 붙는 때 · 말투 판 · 한 문장 · 글자 한도"]
  REQ --> CALL["grok-4.6 xhigh · 히로인 1회"]
  CALL --> CHK{"칸 검사 · 출력 판 6<br/>요청한 칸 그대로 · 말투 판 · 이름 토큰 없음 · 반응 형태 ID"}
  CHK --> V["말투 검사기<br/>lineKind aside · asideKind · 단계 · 감정"]
  V --> CAND[("candidate 한 칸씩<br/>unit_kind aside · 사건 없음 · slot = 한마디 ID")]
  CAND --> REV["검토 manuscript_gate.v4<br/>그녀의 한마디 1회 · 같은 contextHash"]
  CAND --> RD["읽기 editor_reading.v8<br/>후보마다 · --unit event는 그녀의 한마디 1회"]
```

## 한마디 목록 (설계서 9.1)

| 종류 | 칸 | slot | 붙는 때(요청에 적힘) | 말투 검사 맥락 | 시드 표(쓰지 않음) |
|---|---|---|---|---|---|
| 감정 한마디 | 히로인 × 감정 7 × 단계 5 | `emotion.<감정>.s<단계>` | 그 감정이 켜져 있고 관계가 그 단계 이름일 때 | `asideKind emotion` · 단계 하나 · 그 감정 | `emotion_line` |
| 기억 한마디 | 히로인 × 기억 | `memory.<키>` | 그 일(사건 · 그때 상황 · 플레이어가 한 말)을 기억할 때 | `asideKind memory` · 모든 단계 | `memory_line` |
| 단계 한마디 | 히로인 × 단계 5 × 결과 3 | `stage.s<단계>.r<결과>` | 관계가 그 단계 이름이고 반응 결과가 +5 · 0 · −5일 때 | `asideKind stage` · 단계 하나 | `stage_tail_line` |

- 기억 키는 계산기 사건 모델에서 그녀가 묶이는 사건의 선택지가 쓰는 키(`writes`)다. 새얀은 3개(`mem.m03_walk` · `mem.m05_concert` · `mem.m10_study`).
- 말투 판은 그 단계에서 1년 중 어느 달에든 쓸 수 있는 판이다(말투 검사기의 `tier_for`). 새얀은 모든 단계 반말(F35).
- 한 문장, 25자 경고 · 35자 실패(말투 설계 3.5)는 요청 칸의 데이터이고 말투 검사기가 정한다.
- 감정 이동 한마디(`emotionShift`, 히로인 × 감정 × 이동 6줄)는 설계서 17절 8행의 범위가 아니라 만들지 않는다.

## 같은 길

- 관문은 줄 맥락 줄과 같은 `gatectx`가 맡는다: 블록 1~5를 지금 다시 만들어(`asidegen.context_now`) 생성 해시와 다르면 `CONTEXT_MISMATCH`, 같으면 검토 v4(그녀의 한마디 1회) · 읽기 v8. 블록 4~6은 비어 있고(사건 카드 `null` · 선택지 카드 `[]` · 대본 자리에 고정 안내 한 줄), 후보마다 `asideKo`(어느 한마디이고 언제 붙는지)를 데이터로 싣는다. 검토 · 읽기 프롬프트는 PR 5 글 그대로다.
- 대기열 항목은 사건 · 장면이 없고(`chapter` null) `asideKo`를 더한다.
- 한마디를 시드 표에 쓰는 승격은 이 PR에 없다(설계서 17절 8행: 「같은 길로 후보가 된다」까지).

## 실제 실행

2026-11-30, grok-4.6 xhigh, 새얀 1회(시험 사본 `ab-pr8/agent.db`). 자세한 표는 [실행 기록](docs/portfolio/2026-11-30-frame-aside.md).

| 실행 | 호출 | 칸 | 입력 · 캐시 읽기 · 출력 | 호출 시간 | 결과 |
|---|---|---|---|---|---|
| 생성 `heroine_aside.v1` | 1 | 53 | 11,700 · 11,520 · 19,060 | 193초 | 후보 53, 말투 pass 42 · warn 1 · fail 10 |
| 검토 v4 | 1 (+ 답이 깨진 1) | 53 | 29,505 · 512 · 22,672 | 317초 (+612초) | 모델 pass 51 · fail 2 |
| 읽기 v8 후보마다 | 6 | 6 | 64,062 · 360,320 · 19,209 | 1,225초 | pass 4 · revise 2 |
| 읽기 v8 한마디 1회 | 1 | 53 | 257 · 90,368 · 12,037 | 331초 | pass 42 · revise 11 |

- 생성 · 검토 · 두 읽기의 `contextHash`가 모두 `e4b20c23fc07`로 같다.
- 말투 실패 10칸은 ASCII 「...」(7) · 두 문장(3) · 느낌표 넘침(2) · 애교 금지(1)이고, 같은 검사기가 한마디 규칙을 그대로 적용했다.
- 검토 첫 호출은 답 도중에 출력이 다시 시작되어 깨졌다(F002). 파서를 느슨하게 하지 않고 한 번 새로 불렀다.
