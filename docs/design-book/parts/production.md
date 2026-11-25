# 제작 흐름

## 대사가 만들어지는 길

에이전트는 제작할 때만 돈다(F3). 결과는 검사를 통과하고 사람이 승인해야 시드에 들어간다. 시드가 정본이다.

```mermaid
sequenceDiagram
  participant T as 유형·말투 문서
  participant P as 장면 패킷
  participant A as 히로인 에이전트
  participant I as ingest 검사
  participant H as 사람 검토
  participant S as 시드(정본)
  participant G as 게임 파일(판 5)
  T->>P: 성격·말투 판 해시
  P->>A: 사건·비트·선택지 3개·등장·말투 수준
  A->>I: 반응 한 줄 + 감정 꼬리표
  I->>I: 형식 → 말투 → 점수 규칙 대조
  I->>H: 통과한 반응 초안
  H->>S: 승인된 대사만(점수는 적지 않음)
  S->>G: 내보내기(구조 + 글 표, 이름 토큰 풀기)
```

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
