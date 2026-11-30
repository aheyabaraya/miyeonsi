# 제작 흐름

## 대사가 만들어지는 길

에이전트는 제작할 때만 돈다(F3). 결과는 검사·자동 검토·읽기를 지나 사람이 결정해야 원고(`lines/*.json`)에 올라가고, 시드는 원고에서 다시 만든다. 시드가 정본이다. 점수는 언제나 규칙 값이고 대사만 올라간다.

지금 기본 길(2026-11-29 되돌림 뒤, [줄 그래프 장](docs/design-book/parts/line-graph.md)): 줄 그래프(#66)가 생성부터 승격까지를 한 번의 실행으로 감싼다.

```mermaid
flowchart TB
  ET["사건 표<br/>event-table.json"] --> CTX["장면 패킷 v3<br/>장면 맥락 · 규칙 점수 · 관계 · 페르소나 · 말투"]
  subgraph LG["줄 그래프 (#66, LangGraph)"]
    GEN["생성 · 히로인 × 비트마다 1회<br/>heroine_reaction.v5 · 초안 하나"] --> CHK["검사<br/>형식 · 말투 · 점수 · 꼬리표"]
    CHK --> REV["자동 검토 · manuscript_gate.v3<br/>걸러내기만 · −5는 Claude도 (F127)"]
    REV --> RD["읽기 · editor_reading.v7<br/>판마다 고친 줄 전체 = 제안 줄"]
    RD --> EXP["gate export"]
    EXP --> SITE["협업 사이트<br/>사람: 통과 · 고쳐서 통과 · 거절"]
    SITE --> PULL["collab pull --accept-reviews"]
    PULL --> PRO["gate promote job"]
  end
  CTX --> GEN
  PRO --> MS["원고<br/>lines/*.json"]
  MS --> SS["seed-scenes → 시드(정본)"]
  SS --> YX["yeardb export<br/>구조 + 글 표(판 5)"]
  YX --> G["게임"]
```

다음 틀(**계획**, 설계만 #67 병합 · 구현 전 PR 1~9): [공유 모델 맥락 · 확장 생성 틀](docs/design-book/parts/model-context.md). 사건 카드 → 선택지 카드 → 히로인 × 사건 생성으로 바뀐다.

## 바꿀 때

정보 종류마다 고칠 곳은 한 곳이고, 나머지는 다시 만들거나 검사가 잡는다.

```mermaid
flowchart LR
  E[정본 하나 고침] --> V[판 올림]
  V --> R[다시 만듦<br/>문서 표·게임 파일]
  V --> C[검사<br/>바이트 일치·규칙·말투]
  V --> O[오래된 반응 칸 목록]
```

## 문서

- [정본 지도 초안](docs/plans/2026-11-25-canon-map-draft.md)
- [변경 관리](docs/plans/2026-11-25-change-management.md)
- [유지보수성 검토](docs/plans/2026-11-25-maintainability-review.md)
