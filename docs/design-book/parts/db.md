# 제작 DB

## 한눈에
게임 콘텐츠의 정본은 git에 있는 표별 시드(JSONL)다. 시드에서 SQLite `content.db`를 매번 다시 만들어 검사하고, 게임이 읽는 `year.json`과 그림 배치 파일(actor JSON)을 내보낸다. 게임은 SQLite를 열지 않는다. 내보낸 파일이 지금 게임 파일과 바이트까지 같은지 매번 확인하므로, 이 PR은 플레이 화면과 세이브를 바꾸지 않는다. 시드 판은 12다.

```mermaid
flowchart LR
  seed["시드 db/seed<br/>(정본, git)"] -->|만들기| cdb["content.db<br/>검사"]
  mig["마이그레이션<br/>001~011"] -->|판 1→12| seed
  cdb -->|내보내기| year["year.json<br/>actor JSON"]
  cdb -->|CSV| csv["설계 CSV<br/>(Founder용)"]
  year --> game["게임"]
  agent["반응 초안 대기열<br/>agent.db (git 밖)"] -->|사람이 승인| seed
```

## 콘텐츠 표
사건 → 비트 → 선택 → 선택지 3개 → 반응 대사·효과. 이름·그림은 멤버가 가지고 배역에 앉힌 이력을 남긴다. 함정은 유형 × 상황 태그 × 하는 일의 값이다. 표 89개의 뜻·키·근거는 [DB 아키텍처](docs/DB_ARCHITECTURE.md) 1절에 있다.

```mermaid
erDiagram
  member ||--o{ cast_member_assignment : "앉힌 이력"
  cast ||--o{ cast_member_assignment : ""
  event ||--|{ template_beat : "비트"
  template_beat ||--o| choice : "선택"
  choice ||--|{ choice_option : "선택지 3개"
  choice_option ||--o{ event_line : "반응"
  event_line ||--o{ line_variant : "말투 변형"
  choice_option }o--o| option_intent : "하는 일"
  option_intent ||--o{ type_trap : "함정 값"
  event ||--o| event_presence_rule : "등장"
  event ||--o| relationship_checkpoint : "점검"
  ladder_template ||--o{ ladder_rung : "사다리 층"
```

## 플레이 쪽 표
> 2026-11-30 생성 틀 PR 9(DB-09, F145·F153): 아래 거울 표는 마이그레이션 018(시드 판 19)로 은퇴했다. 세이브의 정의는 런타임 세이브 계약 한 곳(`save_contract.py`, `p2_core.validate_state`)이다. [frame-mirror](frame-mirror.md). 아래는 그때의 기록이다.

회차 상태는 Ren'Py 세이브 안에 있다. 이 표들은 그 모양을 적은 계약이고, 검수 때 세이브를 풀어 조회하는 데 쓴다. 게임은 쓰지 않는다.

```mermaid
erDiagram
  profile ||--o{ run : "회차"
  run ||--|{ relationship : "배역마다 호감"
  run ||--o{ event_occurrence : "사건 발생"
  run ||--o{ decision_receipt : "명령 영수증"
  profile ||--o{ profile_unlock : "본 엔딩"
```

## 에이전트 대기열
히로인 에이전트가 낸 반응 초안은 git 밖 `agent.db`에 쌓인다. 검사(형식 → 말투 → 점수 규칙) 뒤 사람이 하나씩 승인하면, 그 반응만 출처와 함께 시드로 간다. 승인 점수는 언제나 규칙 점수다. 에이전트 점수는 표시만 한다. 함정은 미리 정한 표 값이고 에이전트 의견이 아니다.

```mermaid
flowchart LR
  pkt["장면 패킷<br/>입력 해시"] -->|같으면 다시 씀| run["에이전트 실행"]
  run --> ing["ingest<br/>형식·말투·점수 검사"]
  ing --> q["agent.db<br/>반응 초안"]
  q -->|승인| seed["시드 + 출처"]
  q -->|거절·함정 후보 제안| log["검토 기록"]
```

## 검사 목록
- 바이트 일치: `year.json`과 actor JSON 3개(`yeardb.py check`, `scripts/local_verify.sh`).
- 스키마: 호감 0~100, 변화 −5/0/+5, 호감 단계 0·20·40·60·80, 배역 MBTI 하나씩, 함정 값 −5/0/+5, 말투 단계 해요체·반말.
- 선택지 3개(호감 선택), 기억 읽기 ≤2·쓰기 ≤3, 준비 안 된 플래그 금지.
- 함정: 이길 길(자리·배역 쌍마다 +5 하나), 예상과 반대(경고), 개수 상한, 근거.
- 이름 토큰이 남으면 실패, 출시 채널은 권리 미확인 자산 실패, 지운 ID 재사용 실패.
- 코드와 문장 전체: [DB 아키텍처](docs/DB_ARCHITECTURE.md) 1절 「제약과 검사」.

## 마이그레이션
| 번호 | 판 | 내용 |
|---|---|---|
| 001~004 | 1→5 | 시드 판, 배역·멤버 이력과 이름, 이름 → 조사 토큰, 자산·초상 16장 |
| 005~009 | 5→10 | 감정 꼬리표·단계, 비트(옛 51사건 b0), 흐름·감정 7개, 결론·이탈·점검·사다리·등장, 진행 플래그 |
| 010 | 10→11 | 상황 태그 21·하는 일 63·함정 44(mbti 등록부) |
| 011 | 11→12 | 말투 변형(해요체·반말), 배역 관계 칸(비움), 감정 허용 점수, 앞 비트 칸 |

매 단계 바이트 일치를 확인했다.

## 이번에 바뀐 점
- (2026-11-27) DB-08: 출력이 바뀌는 마이그레이션 표시(`OUTPUT_CHANGE`)와, 마이그레이션 바이트 비교를 판 5 파일까지 넓힘. 남은 검토 항목 정리(위 「검토할 것」).
- 마이그레이션 시험이 살아 있는 `year.json` 대신 얼려 둔 판 1 출력(`db/tests/fixtures/phase1_runtime/`)과 비교한다. 콘텐츠 PR(예: PR 8 루아 등장)이 시험을 깨지 않는다.
- 독립 검토(Codex Sol high)의 지적 4건을 고쳤다: 바이트 일치를 바이트로 비교(DB-12), 빈 값이 CHECK를 빠져나가는 구멍과 감정 그림의 감정 ID 확인(DB-07), 장면 패킷 판 2에 상황 태그·장소·하는 일·등록부 판(DB-04), 승인 직전 규칙 점수 다시 계산(DB-05). 남은 7건은 「검토할 것」.
- 제작 지도 페이지([db-graph.html](docs/design-book/db-graph.html))를 더했다.

처음 판이다. 2026-10-10의 「데모에는 DB를 두지 않는다」를 Founder가 2026-11-24에 바꿨다. `docs/DECISIONS.md` 기록은 커맨더가 한다.

## 검토할 것
- 아키텍처 검토의 남은 일(2026-11-27 정리, 프로토타입 기준):
  - DB-02 판 5 내보내기: **끝남**(#39, `yeardb.py export`가 `story.json`·`text.ko.json`까지 쓴다). 시드 비트에서 바로 여러 비트 사건을 만드는 일은 DB-01과 함께 간다.
  - DB-01 비트별 대사 연결: F16 여러 비트 런타임 세션 몫(사건·비트 구조를 다시 짠다).
  - DB-08 형식 전환 마이그레이션 기준: **이번에 만듦**. 마이그레이션이 `OUTPUT_CHANGE = True`를 적으면 지금 게임 파일과의 바이트 비교를 건너뛰고, 개발자가 `yeardb.py export`로 게임 파일을 다시 만들어 같은 PR에 올린다. 표시가 없으면 판 5 파일까지 바이트 비교한다. F16 여러 비트 작업이 이 길을 쓴다.
  - DB-03 템플릿 사건 승인·DB-06 승인 중단 복구: Founder가 생성 파이프라인 시연을 위해 앞당김(2026-11-27). 공통 사건은 lines-only(승인 대사 원본 → `seed-scenes`), 중단은 job 되돌리기. [`#generation-pipeline`](docs/design-book/parts/generation-pipeline.md) 3절.
  - DB-09 플레이 거울 표·DB-10 impact 분류: 언제 할지 정하는 제안(F78)이 따로 열린 PR로 남아 있다. 정해질 때까지 그대로 남은 일이다.
- 「새얀이」처럼 주격인지 애칭인지 사람이 확인할 곳 76줄: [003_review.jsonl](db/migrations/003_review.jsonl)
- 호감 선택인데 선택지가 3개가 아닌 기존 원고 9건: [pending_rule_exceptions.json](db/pending_rule_exceptions.json) (event-system·ref-cast 작업과 함께 고친다)
- 시작 호감 색표 256칸(기획서 14쪽)이 아직 비어 있다
- 사다리 문턱(EV26)과 배역 관계(EV38)가 정해지면 행을 넣는다

## 문서
- [제작 DB 지도](docs/design-book/db-graph.html): 전체 흐름 노드 그래프, 사건과 비트가 퍼지는 구조, 표 92개 묶음 그래프, 항상 확인할 것
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [사용법](db/README.md)
- [스키마](db/schema.sql), [대기열 스키마](db/agent_schema.sql)
- [에이전트 대기열 설계](db/INGEST_DESIGN.md), [변경 관리 설계](db/CHANGE_MGMT_DESIGN.md), [F16 표 결정](db/F16_SCHEMA_DESIGN.md)
- [year.json 구조 검토](db/YEAR_JSON_REVIEW.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md), [요구사항](docs/specs/REQUIREMENTS.md), [아키텍처](docs/ARCHITECTURE.md)
