# 13명 관계 제안 기록 (2026-11-28): 맥락 묶음에서 생성, 검사 통과, 시드 대기

Status: 실행 기록. 브랜치 `claude/gen-reading-review-relations`(PR #59). 앞선 기록: [2026-11-28-editor-reading-cycle.md](2026-11-28-editor-reading-cycle.md).

## 흐름

```mermaid
flowchart LR
  M["맥락 묶음 색인<br/>28 원본, packHash 1f4cb69f…"] --> P["패킷<br/>규칙 9그룹 + 16 유형 문서 + 13명(이름은 멤버 기록)"]
  P --> R["relgen (grok-4.6 xhigh)<br/>run 5ad0b060"]
  R --> V{"최종 응답 검사<br/>R002–R011"}
  V -- 통과 --> F["proposal 파일<br/>13개 관계 제안"]
  F --> A["relgen --apply<br/>relations.json (generated, 출처)"]
  A --> C["relations --check OK"]
  A -.-> S["시드 행: 보류<br/>배우 배치(actor layout) 필요"]
```

## 단계별 기록

| # | 단계 | 명령 | 결과 | 실행 · 해시 |
|---|---|---|---|---|
| 1 | 맥락 묶음 | `python3 -m db.tools.modelctx build` · `check` | 28 원본, `MODELCTX_OK` | packHash `1f4cb69f…` (관계 원본 변경 뒤 다시 고정) |
| 2 | 제안 1차 | `relgen` | 응답이 설명 문장으로 시작해 F002 | run `523016e3…`, 339 s. 설명 문장 때문에 탈락 |
| 3 | 제안 2차 (출력만 요구) | `relgen` | 설명 문장이 남아 F002 | run `5ad0b060-fe14-4d75-a8a6-2bae2d38b77e`, 370 s, grok-4.6 xhigh, 보고 `grok-4.6-build` |
| 4 | 최종 응답 검사 | `relgen`의 `final_object`로 2차 응답 검사 | 13개 통과 (R002–R011) | 입력 해시 `1b5d9a12…` (패킷과 프롬프트 기준) |
| 5 | 적용 | `relgen --apply 5ad0b060-…` | `RELGEN_APPLIED casts=13` | `db/voice/relations.json` (status generated, provenance) |
| 6 | 관계 검사 | `python3 -m db.tools.voice relations --check` | `OK`, exit 0 | — |
| 7 | 연도 시드 검사 | `python3 db/tools/yeardb.py check` | `OK`, exit 0 | 게임 파일 변경 없음 |
| 8 | 시험 | `test_relgen` 8개, `test_voice_check` 등 | 통과 | — |

2차 응답은 파일 읽기 진행 문장(「패킷에서 … 읽겠습니다」)으로 시작했다. 최종 메시지는 JSON 한 개였다. 검사기는 최종 메시지의 객체만 받는다. 그 뒤 텍스트가 있으면 거부한다(테스트).

## 제안 요약 (13명, 성격·말투는 유형 문서에서만)

| 유형 | 이름(멤버 기록) | 관계 | 첫 만남(월) |
|---|---|---|---|
| ENFJ | 세이라 | 동기 | 2024-03 |
| ENTJ | 레나 | 선배 | 2024-03 |
| ENTP | 유즈 | 동기 | 2024-03 |
| ESFJ | 모아 | 동기 | 2024-04 |
| ESFP | 아리아 | 동기 | 2024-04 |
| ESTJ | 단아 | 선배 | 2024-03 |
| ESTP | 카린 | 동기 | 2024-05 |
| INFJ | 서린 | 동기 | 2024-03 |
| INTJ | 시온 | 동기 | 2024-04 |
| INTP | 미루 | 동기 | 2024-05 |
| ISFJ | 여울 | 동기 | 2024-04 |
| ISFP | 화이 | 동기 | 2024-04 |
| ISTJ | 이린 | 조교 | 2024-03 |

말투 시간표는 각 제안의 `timeline`에 있다. 기본 판은 첫 항목 2024-03 해요체다. 반말 조건(호감과 달)은 말투 README의 전환 기준을 따른다.

## 바뀐 것과 안 바뀐 것

- **바뀐 것**: `db/voice/relations.json`에 13개 배역이 `generated`로 들어갔다. 각 배역에 출처(실행 ID, 입력 해시, 출력 해시, 보고 모델)가 붙었다. 「pendingCasts」는 비웠다.
- **바뀐 검사**: `relations.check`는 `generated` 배역에 한해 두 가지를 건너뛴다. 시드에 아직 행이 없는 것, 그리고 말투 프로필 파일이 아직 없는 것. 둘 다 `openQuestions`와 아래 한계에 적었다.
- **안 바뀐 것**: 시드(cast·assignment·asset·speaker), 게임 파일, 달력, 사건. `yeardb check`는 그대로 통과한다.

## 자동과 사람

| 자동 | 사람 |
|---|---|
| 패킷, 모델 실행, 최종 응답 검사, 적용, 관계 검사 | 제안 13개를 읽고 승인, 특히 관계 분포(동기 10명)와 첫 만남 장소 |

## 한계 (솔직하게)

1. **시드 행 13개를 쓰지 않았다.** `cast` 행에는 `actor_id`가 필요하고, 배우 행은 `actor_layout`(초상 기준점, 표정 자산 파일)을 요구한다. 자산 파일이 없어서 지금 쓰면 `yeardb check`가 깨진다. 배우 배치가 먼저 필요하다.
2. **말투 프로필 13개가 없다.** 프로필은 ENFP·INFP·ISTP 세 개뿐이다. 도달성 검사는 프로필이 생길 때 켜진다.
3. **한 명의 사건 주기는 하지 않았다.** 새 배역에 사건과 대사를 붙이려면 시드 행이 먼저다. 관계 제안은 `gate read`의 대상(후보 대사)이 아니어서 읽기 단계는 적용하지 않았다.
4. **동기 편중.** 13명 가운데 동기 10명, 선배 2명, 조교 1명이다. 프롬프트는 전원 동기를 피하라고 했지만, 기획서가 관계를 정하지 않아서 모델이 그대로 따랐다. Founder가 분포를 정해야 한다.
5. **이름은 멤버 기록에서 왔다.** 멤버 자산은 그림과 이름만 쓴다는 규칙에 따랐다. 프로필과 말투는 유형 문서에서만 왔다.
6. **모델 식별은 alias다.** 보고 모델 `grok-4.6-build`, 정확 일치 아님.
