# 사건 표 · 새 히로인 한 바퀴

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#event-table-cycle
실행 기록: [docs/portfolio/2026-11-28-new-heroine-cycle.md](../../portfolio/2026-11-28-new-heroine-cycle.md)

## 한눈에

Founder 목표(2026-11-28): 13명 중 한 명으로 **관계 → 사건 → 대사 → 편집자 읽기 → 협업 검토 → 사람 통과 → 원고 → 게임**이 자동으로 한 번 이어지는 것을 보인다. 지금까지는 파이프라인이 공통 사건 4개(`p3.common.m03·m05·m07·m10`)에 박혀 있어 돌 수 없었다.

1. **사건 표.** 파이프라인이 다루는 사건을 코드가 아니라 데이터 한 장(`docs/design/scene-fill/event-table.json`)에 둔다. 사건 ID·게임 사건 ID·비트 접두사·틀 종류·장면 파일·원고 파일·소유 시드 접두사·달력 칸. 도구는 사건 ID를 갖지 않고 표를 읽는다. 기존 네 사건의 출력은 바이트 그대로다.
2. **새 히로인 한 바퀴.** 동기 히로인 모아(`cast.16`, ESFJ)의 첫 만남 사건(4/5 학생회관 축제 부스 준비, 결정 비트 2개)을 표에 한 줄 더해 처음부터 끝까지 돌렸다.

```mermaid
flowchart TB
  ET["사건 표<br/>event-table.json"]
  subgraph TOOLS["표를 읽는 도구 (코드에 사건 ID 없음)"]
    SS["seed-scenes"]
    PK["패킷 v3"]
    GT["gate review · read · export · promote"]
    LR["line-review"]
    SG["scene-gen · approve"]
    VR["말투 보고 · 관계 검사"]
    CO["협업 사이트 · pull"]
  end
  ET --> TOOLS
  TP["히로인 템플릿<br/>heroine.events.json"] --> SG
```

```mermaid
flowchart LR
  REL["관계 원본<br/>모아 동기"] --> SG["scene-gen<br/>grok-4.6 xhigh"]
  SG --> AP["장면 승인<br/>→ 시드"]
  AP --> BODY["본문·선택지<br/>Claude 초안"]
  BODY --> GEN["generate<br/>반응 6줄"]
  GEN --> GR["gate review<br/>Grok + (−5) Claude"]
  GR --> RD["gate read<br/>편집자 읽기"]
  RD --> EX["gate export → deploy"]
  EX --> SITE["협업 사이트<br/>사람: 통과 · 고쳐서 통과"]
  SITE --> PULL["collab pull --accept-reviews<br/>원고 승격"]
  PULL --> SEED["seed-scenes → yeardb export"]
  SEED --> GAME["Ren'Py: 그 줄이 화면에"]
```

## 틀 종류 `heroine_short`

| 칸 | `common_slots` (기존 4개) | `heroine_short` (새) |
|---|---|---|
| 자리 | `@main`·`@a`·`@b` 세 루트 히로인 | `@main` 한 명 |
| 등장 | 사건 도입에서 규칙으로 정함, 줄·효과에 `present` 조건 | 늘 나옴, 조건 없음 |
| 사건 끝 | 결론 줄(좋음·같음·나쁨), 점검, 이탈 | 없음. 완료하면 `introduced`(첫 만남, F39) |
| 달력 | 기존 날의 뒤 칸 | 새 날(`newEntry`) 4/5, 앞선 날 칸 번호 그대로 |
| 템플릿 | 계산기 사건 | `fixtures/heroine.events.json` |
| 점수 확인 | 계산기 R1~R13 | `eventsys budget --heroines` (R11·R12·R3) |

## 바뀐 것

| 파일 | 바뀜 |
|---|---|
| `docs/design/scene-fill/event-table.json`, `db/tools/eventsys/event_table.py` | 새. 표와 읽기 |
| `scene_seed.py` | 소유 접두사·달력·장면·원고·슬롯을 표에서, 종류 분기(`present_always`, `newEntry`, 새 사건 표시 순서) |
| `packet.py`·`gate.py`·`linereview.py`·`scenegen.py`·`persona.py` | 사건 목록·장면 이름·후보 거르기를 표에서. 장면 생성 패킷에 히로인 맥락(`heroine`) |
| `voice/scene_report.py`·`voice/relations.py` | 사건 목록·히로인 목록을 표에서 |
| `collab/site.py`·`collab/__main__.py`·`pull.py` | 같음. 쓰기 검사는 화자 전체 |
| `eventsys/model.py`·`score_table.py`·`agent_rule.py`·`ranges.py`·`budget.py` | 히로인 템플릿, 점수 표·규칙 어댑터·호감 범위·예산 |
| `db/voice/relations.json` | 모아 첫 만남 사건·날짜 |
| 새 사건 자료 | 템플릿, 장면 파일, 원고 `ev.2024-04.m16.meet.json`, 배경 4개 연결, 시드 행 |

## 알아야 할 것

- **이 사건이 모아의 첫 만남이다.** 시드에는 13명의 첫 만남 사건이 없었다. 「첫 만남 날짜 뒤에 둔다」를 「첫 만남 달(2024-04)에 그 사건을 만든다」로 읽었다. 이 해석은 Founder 확인이 필요하다(PR 본문 제안 결정 1).
- **본문과 선택지 글은 모델이 만들지 않았다.** 장면(`scene-gen`)과 히로인 반응 6줄(`generate`)은 `grok-4.6`·`xhigh`이고, 도입·비트 본문·선택지 글·손으로 쓴 첫 반응·마무리는 Claude 초안이다(기존 네 사건과 같다). 본문을 만드는 생성 단계는 아직 없다.
- **계산기 R1~R13은 모아를 보지 않는다.** 루트 세 히로인만 본다. 이 사건을 더한 뒤에도 `eventsys budget` 전체 출력은 기준과 바이트가 같다. 모아는 `budget --heroines`로 따로 본다(시작 0~40, 사건 뒤 0~50, R3 통과).
- **새 날 4/5와 세이브.** 날이 하나 늘었다(추가형). 앞선 날의 칸 번호는 그대로다. 처음 잡은 3/15는 개발 슬라이스(달력 앞 세 날)를 깨서 4/5로 옮겼다. 세이브 구조 지문과 옛 세이브 확인은 「확인」 절과 PR 본문에 적었다.
- **배경은 근사.** 4/5 낮 장면 셋이 같은 그림(학생회관 로비, 해질녘)을 쓴다. 낮 그림이 없다.
- **초상은 흰 배경 그대로**(Founder 결정). 게임 화면에서 흰 상자처럼 보일 수 있다.
- **제작 지도**: 흐름 노드 「사건 표」, 사건 틀 「히로인 첫 만남 사건」, 항상 확인할 것을 갱신했다.

## 확인

실행 기록(명령·종료 코드·실행 ID·영수증)은 [portfolio 문서](../../portfolio/2026-11-28-new-heroine-cycle.md)에 있다.

## 검토할 것

- 위 「첫 만남」 해석과 4/5 날짜.
- 본문 생성 단계(모델이 도입·본문·선택지 글을 쓰는 단계)를 다음 일로 할지.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [사건 표](docs/design/scene-fill/event-table.json)
