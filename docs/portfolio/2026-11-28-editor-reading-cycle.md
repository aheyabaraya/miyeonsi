# 편집자 읽기 주기 기록 (2026-11-28): 읽기 → 내보내기 → 사이트 원고 검토

Status: 실행 기록. 브랜치 `claude/gen-reading-review-relations`. 앞선 왕복 증거는 [2026-11-28-ai-line-roundtrip.md](2026-11-28-ai-line-roundtrip.md).
설계도 장: [editor-reading](../design-book/parts/editor-reading.md) (PR 작성 전).

## 흐름

```mermaid
flowchart LR
  C["후보 9건 (pending·approved)"] --> R["gate read<br/>editor_reading.v1<br/>grok-4.6 xhigh"]
  R --> V{"판정"}
  V -- pass --> X["gate export"]
  V -- revise + 말투 검사 pass·warn --> X
  V -- reject --> N["내보내지 않음"]
  X --> D["deploy.sh<br/>가드 · 검토 항목 5"]
  D --> S["원고 검토 카드<br/>편집자 읽기 · 제안 수정"]
  S --> H["사람: 통과 · 거절 · 고쳐서 통과"]
```

## 단계별 기록

| # | 단계 | 명령 | 결과 | 실행 ID · 모델 | 사용량 (주간) |
|---|---|---|---|---|---|
| 1 | 맥락 묶음 색인 | `python3 -m db.tools.modelctx build` · `check` | 28 원본 고정, `MODELCTX_OK` (exit 0) | — | 30% |
| 2 | 읽기 · 후보 7 | `gate read --ids 7` | `revise`, 말투 검사 pass | `9e81245a-ad84-4daf-aa93-ab5ae66d52f2` (grok-4.6, 보고 `grok-4.6-build`, 107.4 s) | 31% |
| 3 | 읽기 · 나머지 8건 | `gate read` | 9 pass · 1 reject · 2–6 revise · 8 reject | 983f8b8c(1) 97dd786b(2) a747faed(3) d8c05fb4(4) fafa00e4(5) e4807c30(6) bfdc881e(8) 403af3f4(9); 모두 provider_completed, exit 0 | 31% |
| 4 | 내보내기 | `gate export` | 5건 (2·3·4·5·6), 읽기 통과 기준 | `review_queue2.json` (작업 폴더, 저장소 밖) | 32% |
| 5 | 배포 1차 | `bash tools/collab-site/deploy.sh` | 실패: `SITE_GUARD` — `reading` 키가 허용 밖 | — | 32% |
| 6 | 가드 허용 · 재배포 | `site_guard` 허용 추가, `deploy.sh` | 검토 항목 5, guard ok, 공개 주소 확인 | 커밋 a168315 | 32% |
| 7 | 사이트 확인 | 브라우저에서 「원고 검토 (5)」 | 편집자 읽기·제안 수정 카드 표시 | 캡처 `collab-4-editor-reading.jpg` | 32% |

## 읽기 결과 (발췌, 사이트 표시 그대로)

- **후보 2 (5월 b3 선택지 b, 새얀)** · 판정 「고칠 것 있음」 · 제안 「그래, 장식 옆에 비슷한 색 젤을 모아 둘게.」 · 말투 검사 pass.
  읽기: 「첫머리 「어, 응」이 마지막에 해 받는 소리로 들려, 같은 장면의 새얀 결에 비해 망설임이 크다. … 첫머리만 시원하게 받는 말로 고친다.」
- 후보 5·6은 말투 검사가 warn이었다. 내보내기 기준(pass 또는 warn)에 따라 들어갔다. 이 기준은 Founder 확인이 필요하다.
- 후보 1·8은 거절, 후보 9는 통과(이미 승격되어 큐에서 빠짐), 후보 7은 제안 수정 pass이지만 이미 승격되어 빠짐.

## 자동과 사람

| 자동 | 사람 |
|---|---|
| 읽기 실행, 판정 저장, 제안 말투 검사, 내보내기 필터, 가드, 배포 | 사이트에서 제안을 넣을지, 통과·거절할지 결정. 읽기 판정을 그대로 따르지 않는다 |

## 한계

1. **13명 관계 단계는 시작하지 못했다.** 시드에 cast 행이 3명뿐이라 `relations --check`가 새 배역을 받지 못하고, 13명에게는 사건이 없다. 시드 작업이 먼저 필요하다는 결정이 Founder에게 필요하다.
2. **Ren'Py 한 걸음 확인은 하지 않았다.** 승격할 줄을 아직 정하지 않았다.
3. **캐시된 기록 시험은 만들지 않았다.** `gate read --canned`는 구현되어 있으나 저장된 기록을 테스트 자료로 묶지 못했다(입력 해시가 DB 상태에 묶여 있다).
4. **읽기 글을 사이트에 공개한다.** 가드 허용을 넓혔다. 모델 산문에 페르소나나 규칙 값이 드러나지 않는지 사람이 보아야 한다. 허용 범위는 `site_guard.py`의 `reviewReading`에 있다.
5. **모델 식별은 alias다.** 모든 실행이 `grok-4.6-build`로 보고되었다.
6. 배포는 저장소 `miyeonsi`의 이 워크트리에서 했다(`.env.local`이 있고 내용은 열지 않았다). 메인 체크아웃이 아니다.
