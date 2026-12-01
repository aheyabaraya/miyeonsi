# 위키 입구

Status: 뼈대 · 2026-11-25

설계 PR이 모두 병합된 뒤 페이지를 채운다([진행 방식](../process/DESIGN_REVIEW_PROCESS.md)). 그 전까지 용어는 [용어 사전 초안](../plans/2026-11-25-term-dictionary-draft.md), 정본은 [정본 지도 초안](../plans/2026-11-25-canon-map-draft.md), 그림은 [설계도](../design-book/index.html)를 본다.

## 구조

| 폴더 | 내용 | 양식 |
|---|---|---|
| `terms/` | 용어 한 장씩 | [WIKI_PAGE](../templates/WIKI_PAGE.md) |
| `rules/` | 규칙 한 장씩(점수, 감정, 결론, 열림, 사다리, 점검·이탈, 등장, 함정) | 같음 |
| `data/` | 표 한 장씩(정본 시드·스키마로 연결) | 같음 |
| `decisions.md` | F·EV·J·RC 결정 목록과 링크 | — |
| `canon-map.md` | 정본 지도 | — |

## 페이지 목록

사건 시스템(PR 3):

- [비트](rules/beat.md) — 사건 안 한 토막. 대화 단락 → 결정 1개 → 반응. 비트 수와 넓히는 법
- [사건 결론](rules/event-outcome.md) — 사건이 끝날 때 등장한 히로인마다 내리는 판정: 좋음·보통·나쁨, 끝 감정, 기억.
- [열림 조건](rules/open-condition.md) — 어떤 사건이 열리는지 정하는 조건.
- [사다리 사건](rules/ladder.md) — 한 히로인의 호감 문턱으로 열리는 개인 사건. 층마다 하나.
- [점검과 이탈](rules/checkpoint-dropout.md) — 5·7월 호감 점검으로 빠지는 「탈락」과, 나쁨 결론이 이어져 떠나는 「이탈」.
- [등장](rules/presence.md) — 사건 도입에서 한 번 정해지는, 그 사건에 나오는 히로인.
- [단계 비트](rules/stage-beat.md) — 반응을 호감 단계(0·20·40·60·80)별로 따로 쓰는 비트. 공통 사건마다 하나.

말투(PR 4)·성격 연구(PR 2)·런타임·세이브(PR 6):

- [말투 수준](terms/speech-level.md) — 해요체·반말 두 칸과 전환 (PR 4)
- [한마디](terms/aside.md) — 감정·기억·단계·감정 이동 한마디 (PR 4)
- [말투 검사](rules/voice-check.md) — 말투 프로필과 검사 순서 (PR 4)
- [감정 꼬리표](rules/emotion-tag.md) — 반응 한 줄에 붙는 감정 하나 (PR 2)
- [함정](rules/trap.md) — 관계 품질 선택지의 유형별 미리 정한 값 (PR 2)
- [유형 문서](terms/type-document.md) — 성격의 유일한 근거 (PR 2)
- [상황 태그](data/situation-tag.md) — 함정 판정용 상황 표시와 하는 일 (PR 2)
- [유형 반응표](data/type-reaction-tag.md) — 유형 × 반응 종류 → 꼬리표 (PR 2)
- [구조 지문](terms/structure-fingerprint.md) — 세이브가 비교하는 유일한 값 (PR 6)
- [문장 지문](terms/text-fingerprint.md) — 보이는 글의 해시, 비교하지 않음 (PR 6)
- [세이브 이전](rules/save-migration.md) — 구조가 바뀐 빌드에서 옛 세이브 열기 (PR 6)
- [명령 확정](rules/command-commit.md) — 한 선택 한 묶음 (PR 6)
- [사건별 기록](rules/event-record.md) — 시작·점수 합·끝·결론 (PR 6)
- [말투 수준 기록](rules/speech-level-state.md) — 해요체 → 반말 → 애교, 내려가지 않음 (PR 6)
- [판 5 콘텐츠 형식](data/content-format-5.md) — 구조 파일 + 글 표 (PR 6)
- [카사노바의 눈](rules/casanova-eye.md) — 언제 열리고 무엇을 보여 주나 (PR 7)

루아 등장(PR 8):

- [등장한 히로인의 호감 변화](rules/present-heroine-affection.md) — 한 사건에 등장한 히로인 모두에게 같은 선택지의 호감 변화가 적용된다 (PR 8)

계산기(제작 1단계):

- [예산 검사](rules/budget-check.md) — 글자대로 집중한 플레이어가 10월까지 80에 닿는지, 너무 이르지 않은지, 이탈이 작동하는지 R1~R8로 본다 (계산기)
- [호감 속도](rules/affection-cap.md)
- [단계 범위](rules/stage-ranges.md) — 공통 사건 장면마다 히로인 호감이 될 수 있는 범위와 얼굴 단계, 닿는 말투 수준. 말투 검사·대사 생성이 읽는다 (계산기 `ranges`)

장면 채우기(제작 2단계):

- [장면 맥락](rules/scene-context.md) — 비트마다 시각·날씨·장소·상황·배경, 줄 생성 에이전트에 넘기는 장면 맥락 (장면 채우기)

협업 도구(웹, 제안 ADR-0003):

- [파일 하나 파트 하나](rules/part-ownership.md) — 그림·기획·작가·소리 담당이 각자 자기 파일만 쓰고, 시드·year.json은 명령이 다시 만든다 (협업 도구)
- [협업 변경함](data/collab-change-store.md) — Supabase 운송함의 행·상태·권한과 개발자 가져오기, 카드 고침·결정 op (협업 사이트 v2)

제작 DB(PR 5):

- [시드](data/seed.md) — 게임 콘텐츠의 정본, 표별 JSONL
- [반응 초안 대기열](data/agent-queue.md) — 에이전트 반응·생성 줄 칸과 카드 초안을 검사·승인하는 곳
- [원고 검토 관문](data/review-gate.md) — 생성 대사를 자동 검토·사람 결정(CLI·협업 사이트)을 거쳐 원고로 올리는 길과 관계 원본
- [자산](data/assets.md) — 그림·음성 파일의 판·출처·권리

화면 정리(2026-11-27):

- [화면 디자인 토큰](rules/ui-design-tokens.md) — 모든 플레이어 화면이 쓰는 색·판·버튼 한 벌 (화면 정리)

프로토타입 마무리(2026-11-27):

- [짧은 결말](rules/quick-ending.md) — 루트 히로인이 모두 떠났을 때 남은 히로인(호감 80 이상)과 맺는 짧은 엔딩. 공통 조기 종료의 예외 길 (프로토타입 마무리)

줄 그래프(2026-11-29):

- [줄 그래프](rules/line-graph.md) — 사건 하나에서 반응 대사 전부를 한 번에(LangGraph), 기존 검사를 그대로 부르고 호출 수를 노드별로 남긴다 (줄 그래프)

공유 모델 맥락·확장 생성 틀(설계 PR 0, 2026-11-30):

- [관계 표](rules/relationship-table.md) — 호감 단계마다 관계 이름(처음 보는 사이 … 썸). 말투 규칙과 따로 (F134)
- [카드](data/context-card.md) — 사건 카드·선택지 카드: 대사 전에 모델이 초안하고 사람이 승인하는 상황 설명 (F135)
- [변형 키](terms/variant-key.md) — 한 반응 칸 안에서 단계·실제 준 점수로 달라지는 줄을 가리키는 글 (F140)
- [relationRead](terms/relation-read.md) — 히로인 × 사건 호출이 줄과 함께 내는 「이 사건에서 그녀의 자리」 한 줄 (F151)
- [contextHash · scriptHash](terms/context-hash.md) — 줄이 쓰인 맥락(블록 1~5)과 대본의 해시: 다르면 관문이 멈추고, 대본만 다르면 「대본 바뀜」 (F141)
- [감정 이동](rules/emotion-shift.md) — 켜진 감정이 뒤 선택 점수를 옮기는 규칙 ③. 게임이 시드가 내보낸 `rules.score` 표를 찾아 적용 (F149, 생성 틀 PR 6)
- [세이브 정의](rules/save-definition.md) — 세이브 모양과 규칙은 런타임 세이브 계약 한 곳. 플레이 거울 표는 은퇴 (DB-09, F153, 생성 틀 PR 9)
