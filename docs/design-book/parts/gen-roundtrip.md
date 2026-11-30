# 생성 → 협업 편집 → 게임 왕복 시험 (2026-11-28)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#gen-roundtrip
증거 문서: [docs/portfolio/2026-11-28-ai-line-roundtrip.md](../../portfolio/2026-11-28-ai-line-roundtrip.md)

## 한눈에

> **현재 상태(2026-11-30):** 아래 왕복은 2026-11-28 시험 때의 길이다(`review approve` → 승인 원본 → `gate review`). 지금 기본 길은 사건 표 → 장면 패킷 v3 → 생성 `heroine_reaction.v5`(히로인 × 비트마다 초안 하나) → 형식·말투·점수 검사 → 자동 검토 `manuscript_gate.v3`(걸러내기만, −5는 Claude도, F127) → 읽기 `editor_reading.v7`(판마다 고친 줄 전체, 사이트의 제안 줄) → `gate export` → 협업 사이트 → `collab pull --accept-reviews` → `gate promote` → 원고 `lines/*.json` → `seed-scenes` → `yeardb export` → 게임이고, 줄 그래프(#66)가 생성부터 승격까지 감싼다. 줄 그래프 길에는 `review approve`(승인 원본) 단계가 없다. [줄 그래프 장](docs/design-book/parts/line-graph.md) · [원고 검토 관문 장](docs/design-book/parts/review-gate.md) · [제작 흐름](docs/design-book/parts/production.md)

Founder 결정(2026-11-28): **관계·말투 시점은 히로인 16명 모두 미리 지정하고, 생성 앞단에서 처리한다**(F132). 이 PR은 두 가지를 한다.

1. 관계 원본(`db/voice/relations.json`)에 확인된 세 배역(새얀·루아·나츠)만 적고, 나머지 13명은 **`pendingCasts`에 `unknown`과 질문으로** 둔다. 기획서·시드에 관계가 없어 추측하지 않았다.
2. 생성 → 자동 검토 → 협업 편집 → 가져오기 → 원고 → 게임까지 한 줄(7월 b3 새얀 선택지 a)이 실제로 이어진다는 것을 증거로 남긴다.

F113·F114(새얀 이탈 막기, 그대로 둠)는 마스터 플랜 상태만 확인됨으로 바꿨다. 코드 변경은 없다.

## 흐름

```mermaid
flowchart LR
  REL["관계 원본<br/>3명 확정 · 13명 pendingCasts"] -.-> PK["패킷 v3"]
  PK --> GEN["generate<br/>grok-4.6 xhigh"]
  GEN --> CHK["형식 · 말투 · 점수 검사"]
  CHK --> APR["review approve<br/>승인 원본 대기"]
  APR --> AR["gate review<br/>Grok (−5면 Claude 2차)"]
  AR --> EXP["gate export"] --> SITE["협업 사이트<br/>고쳐서 통과 · 통과"]
  SITE --> PULL["collab pull --accept-reviews"]
  PULL --> MS["원고 승격<br/>lines/*.json"] --> SEED["seed-scenes → yeardb export → check"]
  SEED --> GAME["Ren'Py 게임<br/>편집된 줄 표시"]
```

## 자동과 사람

```mermaid
flowchart TB
  subgraph AUTO["자동 (기계)"]
    A1["패킷 · 생성 · 형식 · 말투 · 점수"]
    A2["자동 검토 (Grok, 필요 시 Claude)"]
    A3["내보내기 · 배포 가드 · 승격 · 시드 · 게임 빌드"]
  end
  subgraph HUMAN["사람"]
    H1["승인 결정 (review approve)"]
    H2["협업 사이트: 통과 · 고쳐서 통과 · 거절"]
    H3["가져오기 확인 (pull --accept-reviews)"]
    H4["게임 화면 확인"]
  end
  A1 --> H1 --> A2 --> H2 --> H3 --> A3 --> H4
```

## 바뀐 것

| 파일 | 바뀜 |
|---|---|
| `db/voice/relations.json` | `pendingCasts` 13명 추가(`relation`·`firstMeeting`·`timeline` = `unknown`, 질문 기록). `openQuestions` 재정리(F132 확인됨). 확정 3명 값은 그대로. |
| `docs/plans/2026-11-25-event-system-master-plan.md` | F113·F114·F132 상태 칸만: 「확인됨 2026-11-28」 |
| `docs/specs/FUNCTIONAL_SPEC.md` | FS-GATE-01 설명에 F132와 미정 13명 |
| `docs/specs/REQUIREMENTS.md` | FR-GATE-05 상태를 「부분 충족」(3명 확정, 13명 미정) |
| `docs/ARCHITECTURE.md` | 관계 원본 행에 `pendingCasts` 추가 |
| `docs/design-book/parts/gen-roundtrip.md` | 이 장 |
| `docs/portfolio/…` | 왕복 증거 문서와 스크린샷 |
| 시드·원고·게임 데이터 | 왕복 과정이 만든 생성 결과: `ev.2024-07.summer.json`, `db/seed/event_line.jsonl`, `db/seed/content_provenance.jsonl`, `year.json`, `text.ko.json`, `annual-bundle.json` (승인된 두 줄) |

## 알아야 할 것

- **13명의 관계는 아직 없다.** 기획서 3쪽은 16명이 「선배·동기·조교」라고만 적고, 누가 어느 관계인지는 적지 않는다. 이 13명(ENFJ·ENTJ·ENTP·ESFJ·ESFP·ESTJ·ESTP·INFJ·INTJ·INTP·ISFJ·ISFP·ISTJ)의 생성은 관계 값이 정해질 때까지 멈춘다(`RelationGap`). Founder가 정해야 한다.
- **원고 「통과」는 기존 줄을 바꾼다.** 생성 줄을 「통과」하면 원고의 손으로 쓴 줄이 그 생성 줄로 바뀐다(F131 잠금). 이번 시험에서 「그래, 억지로 끌고 가는 건 재미없지.」가 「음, 그럼 각자 정하자…」로 바뀌었다. 의도인지 확인 필요.
- **−5 두 번째 검토는 이번에 돌지 않았다.** 후보 8은 Grok이 이미 실패라서 두 번째 경로를 고르지 않았다. 「두 경로 모두 통과」는 이번 증거에 없다.
- **첫 생성은 형식에서 실패했다.** 모델이 `lines`를 목록으로 냈다(F019). 재시도로 통과했다. 자동 복구는 없다.
- **모델 식별은 alias다.** 보고 모델 `grok-4.6-build`, 정확 일치 아님.
- **가져오기는 승격까지 한다.** `pull --accept-reviews` 한 번에 원고 승격이 끝난다. 별도 `gate promote`는 할 일이 없었다.
- **시험 한 줄, 걷기 한 번.** 증거는 한 줄의 왕복이다. 성공률이나 한 해 전체 흐름은 말하지 않는다.
- **기록에 남은 것.** 승인 시각(2026-11-27T19:10:23Z), 생성 종료(19:10:06Z), 자동 검토 종료(19:12:31Z). 배포·가져오기·게임 실행의 시각은 로그에 없어 순서만 기록했다.

## 확인한 것

- `python3 -m db.tools.voice relations --check`: exit 0, 「OK relation source agrees…」
- `python3 -m unittest db.tests.test_voice_check`: 32 tests OK
- `python3 -m unittest db.tests.test_agentq_packet`: 9 tests OK
- Ren'Py lint: exit 0
- Ren'Py `roundtrip_b3`(임시 시험 파일, 저장소에는 넣지 않음): 4/4 assertions passed, `Status: PASSED`
- `yeardb check`: 세 시드 내보내기 byte-identical

각 명령의 종료 코드와 실행 ID는 증거 문서 표에 있다.
