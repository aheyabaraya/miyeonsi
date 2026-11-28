# 새 히로인 한 바퀴 기록 (2026-11-28): 관계 → 사건 → 대사 → 편집자 읽기 → 협업 검토 → 사람 결정 → 원고 → 게임

Status: 실행 기록. 브랜치 `claude/frosty-tharp-a1e30c`(PR은 본문 참고). 설계도 장: [event-table-cycle](../design-book/parts/event-table-cycle.md). 앞선 기록: [생성 배역](2026-11-28-generated-casts.md), [편집자 읽기](2026-11-28-editor-reading-cycle.md), [AI 대사 왕복](2026-11-28-ai-line-roundtrip.md).

## 한 줄 요약

13명 중 한 명, **모아**(`cast.16`, ESFJ, 동기)의 첫 만남 사건 `ev.2024-04.m16.meet`(4/5 금, 학생회관 축제 부스 준비)를 사건 표에 한 줄 더해 처음부터 끝까지 돌렸다. 장면은 `scene-gen`이, 히로인 반응 6줄은 `generate`가, 자동 검토는 Grok(−5는 Claude 둘째 경로)이, 편집자 읽기는 `gate read`가 했고, 사람 결정 두 줄(통과 1, 고쳐서 통과 1)이 원고와 게임 화면까지 옮겨졌다. **협업 사이트에서 결정을 보내는 단계는 처음에 막혔다**(변경함 제약이 네 사건을 박아 두고 있었다). 처음에는 같은 결정을 CLI로 보냈고, Founder가 마이그레이션을 적용한 뒤 사이트 → 가져오기 → 원고 → 게임을 실제로 다시 돌렸다(아래 「사이트 한 바퀴 다시」).

## 흐름

```mermaid
flowchart LR
  REL["관계 원본<br/>모아 동기 · 첫 만남 4월"] --> ET["사건 표<br/>한 줄 + 템플릿"]
  ET --> SG["scene-gen<br/>run 8ef4e4be"]
  SG --> AP["장면 승인 job 7cac1ac7<br/>→ 시드"]
  AP --> BODY["본문·선택지·손 반응<br/>Claude 초안"]
  BODY --> GEN["generate<br/>6줄 · run e046f57e · b9e99823"]
  GEN --> GR["gate review<br/>Grok fd8b48af<br/>−5 둘 Claude 355e73dd"]
  GR --> RD["gate read<br/>6회"]
  RD --> EX["gate export → deploy"]
  EX --> SITE["협업 사이트<br/>결정 보내기 400"]
  SITE -. 막힘 .-> CLI["CLI 결정<br/>통과 · 고쳐서 통과"]
  CLI --> PR["gate promote → 원고"]
  PR --> SEED["seed-scenes → yeardb export"]
  SEED --> GAME["Ren'Py: 고친 줄이 화면에"]
```

## 처음 시도와 바꾼 일 (사실대로)

처음에는 세이라(`cast.12`)를 3/15 새 날에 놓고 끝까지 돌렸다(scene-gen `49d5806b`, 반응 `37592f16`·`ecd6c382`, 검토 `62364cb3`·Claude `c597df10`, 읽기 6회, 배포, 사이트 결정 시도, CLI 통과·고쳐서 통과 승격까지). 그다음 두 가지가 드러나 **모아·4/5로 처음부터 다시 했다**:

1. **3/15 날이 개발 슬라이스를 깼다.** 루아 개발 슬라이스는 달력 앞 세 날(2/23·3/8·3/29)과 그날의 필수 사건이 정확히 맞아야 한다(`narrative_slice.validate_definition`). 그 사이에 날을 끼우면 `Slice must be an ordered calendar prefix`. 새 날은 3/29 뒤여야 한다.
2. **사이트 결정 보내기가 400으로 막혔다.** Supabase 변경함(`collab_changes`)의 `chapter`·`scene_id` 제약이 `(03|05|07|10)`·`m(03|05|07|10)`을 박아 두고 있었다. 새 사건의 결정은 `collab_changes_chapter_check` 위반(HTTP 400, 응답 본문으로 확인)으로 거절된다. 아무것도 저장되지 않았다.

세이라 시도의 시드·원고·녹음은 지웠다(시드 행은 사건 표의 소유 접두사 정리로, 날은 손으로). 모아는 관계 원본의 첫 만남 달(2024-04)과 장소(학생회관)가 4/5와 그대로 맞는다(세이라는 3월이라 옮겨야 했다). 모아 선택 이유: 유형 문서 ESFJ 5절 「4월, 학생회관, 축제 부스 준비」.

## 단계별 기록 (모아)

| # | 단계 | 명령 | 종료 코드 | 실행 ID · 결과 | 모델 영수증 · 해시 |
|---|---|---|---|---|---|
| 1 | 사건 표 한 줄 + 템플릿 | 데이터(`event-table.json`, `fixtures/heroine.events.json`, 관계 원본 첫 만남) | — | 결정 비트 2(J/P, T/F), 달력 새 날 `p3.cal.2024-04-05` | — |
| 2 | 등록부 | `agentq persona build` · `check` | 0 | 페르소나 요약 ESFJ, 말투 등록 `voice.type.ESFJ` 0.1.1 | — |
| 3 | 점수 표 | `eventsys score-table` | 0 | 모아 선택지 J +5·P −5·null 0, F +5·T −5·null 0 | — |
| 4 | **장면 생성** | `agentq scene-gen --event ev.2024-04.m16.meet --record …` | 0 | run `8ef4e4be-5ff0-409c-9fe9-38fcb1b0402d`, 140.0 s, 형식 D·장면 S 문제 0, 계산기 R1~R13 PASS, 후보 2 `check=pass`. 패킷에 `heroine`(페르소나·관계·모델 맥락 묶음) | grok-4.6 xhigh, 보고 `grok-4.6-build`(별칭). 입력 해시 `9beb6bf1…` |
| 5 | 장면 승인 | `scenes approve 2 --write-source` (`MIYEONSI_SEED_AUTHORITY=db-seed`) | 0 | job `7cac1ac7-eabf-45c1-830b-140b8965dda9`, 시드 10파일 | — |
| 6 | 본문·선택지·손 반응 | Claude 초안(원고 `ev.2024-04.m16.meet.json`) | — | 도입·비트 2·마무리, 선택지 글, 손으로 쓴 첫 반응 | **모델이 쓰지 않음**(한계 1) |
| 7 | 시드·내보내기·검사 | `seed-scenes` → `yeardb export` → `yeardb check` · `ranges --check` · `voice relations --check` · `scenes` · `modelctx build` | 모두 0 | 이벤트 5, 줄 374(공통 350 + 모아 24), 말투 보고에서 모아 9줄 통과 9 · 실패 0 | — |
| 8 | **반응 생성** | `agentq generate --event p3.m16.meet --cast cast.16 --record …` | 0 | b1 run `e046f57e-8555-447a-acfc-2c60164b6408`(105.3 s), b2 run `b9e99823-1a1b-4726-8776-003e966f9c1f`(112.2 s). 후보 16~21 모두 말투 pass · 점수 match · 꼬리표 ok(첫 시도에 통과) | grok-4.6 xhigh. 입력 해시 `2500a5db…`·`b04b8625…` |
| 9 | 자동 검토 1 | `agentq gate review --ids 16..21 --record …` | 0 | run `fd8b48af-f5fa-478a-812a-5dbe645f4d7f`(200.9 s). 6건 모두 pass, −5 둘(17·19)은 `needs_second_review` | grok-4.6 xhigh, 게이트 해시 `87412f5d…` |
| 10 | 자동 검토 2 (−5) | `agentq --route claude:claude-opus-5-5:xhigh gate review --needs-second --ids … --record …` | 0 | run `355e73dd-b454-45cd-ba41-3ca1ee5924a6`(34.9 s). 17·19 pass → 상태 pass(F127) | `claude-opus-5-5`(보고 일치) |
| 11 | **편집자 읽기** | `agentq gate read --ids 16..21 --record …` | 0 | 6회(49~91 s): 16·20·21 pass, **17·18·19 revise**(제안 줄은 말투·규칙 검사 pass) | run `cb4c48dd`(16) `f56b4af0`(17) `e19a924a`(18) `5ed13c97`(19) `0f3773a3`(20) `0b102260`(21), 모두 grok-4.6 xhigh |
| 12 | 내보내기 · 배포 | `gate export` · `bash tools/collab-site/deploy.sh` | 0 · 0 | 검토 항목 11(공유 대기열의 앞선 승인 5건 포함), 장면 34, 가드 통과, 공개 주소 확인 `https://miyeonsi-collab.vercel.app`, `config-check` OK | — |
| 13 | 사이트에서 결정 | 브라우저 「원고 검토」에서 17 「고쳐서 통과」(편집자 제안 그대로), 20 「통과」, 「검토 결정 보내기」 | — | **HTTP 400** `new row for relation "collab_changes" violates check constraint "collab_changes_chapter_check"`. 결정은 화면에 남고 저장되지 않음(스크린샷 3) | — |
| 14 | 같은 결정을 CLI로 | `agentq --actor new-heroine-cycle-test-2026-11-28 gate decide 20 pass` · `… 17 edit-pass --tier polite --text …` | 0 · 0 | 결정 5·6 (`decisionSource: cli`) | — |
| 15 | 원고 승격 | `MIYEONSI_SEED_AUTHORITY=db-seed agentq gate promote 17 20 --write-manuscript` | 0 | job `08caa789-cd93-4ba7-8439-92486947ed31` done(파일 3개), 승인 대사 2줄이 원고에 `generated` 블록으로 | — |
| 16 | 시드·내보내기·검사 | `seed-scenes` · `yeardb export` · `yeardb check` · `review verify` | 0 · 0 · 0 · 0 | `OK`(이번 사건 줄 시드 = 원고) | — |
| 17 | 게임 | Ren'Py lint → 한 걸음 걷기 (아래 「게임」) | 아래 | 아래 | — |

가져오기(`collab pull --accept-reviews`)는 13단계가 막혀 **하지 못했다.** 그 길의 마지막 칸(결정 기록 → 승격)은 14·15단계의 CLI가 같은 `gate decide`·`gate promote` 코드로 했다.

## 사이트 한 바퀴 다시 (Founder가 마이그레이션을 적용한 뒤, 같은 날)

Founder가 `20261128010000_event_table_chapters.sql`을 `supabase db push`로 적용했다. 그 뒤 사이트 → 가져오기 → 원고 → 게임 쪽을 다시 돌렸다. 후보 17·20은 앞서 CLI로 승격했으므로 이번에는 아직 결정이 없는 후보 **16(통과)과 19(고쳐서 통과)**를 썼다.

| # | 단계 | 명령 | 종료 코드 | 결과 |
|---|---|---|---|---|
| 1 | 다시 배포 | 메인 체크아웃을 이 브랜치 커밋에 분리(detach) → `bash tools/collab-site/deploy.sh` → `main`으로 복원 | 0 | 검토 항목 9(결정 끝난 17·20 빠짐), 가드·공개 주소·config OK |
| 2 | **사이트 결정** | 브라우저 「원고 검토」: 16 「통과」, 19 「제안을 고치기 칸에 넣기」→「고쳐서 통과」, 「검토 결정 보내기」 | — | **HTTP 201**, 「보냈습니다 · 개발자가 확인하고 가져가면 원고에 들어갑니다」(스크린샷 [1](assets/2026-11-28-new-heroine/site2-1-pass-candidate-16.jpg)·[2](assets/2026-11-28-new-heroine/site2-2-edit-candidate-19.jpg)·[3](assets/2026-11-28-new-heroine/site2-3-sent-201.jpg)) |
| 3 | 목록 | `python3 -m db.tools.collab pull --dry-run` (메인 체크아웃, 자격 증명 거기에 있음) | 0 | 변경함 batch `ab558aab…`의 결정 6건 |
| 4 | 가져오기 1차 | `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews` | **1** | `R003: provenance and queue disagree`. 아래 「찾은 문제」 |
| 5 | 고침 뒤 가져오기 | `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews --reject-failed` | 0 | `DECIDED 16 pass`, `DECIDED 19 edit_pass` → 승격. 나머지 4건은 `G020`·`G063`으로 거절 |
| 6 | 시드·내보내기·검사 | `eventsys seed-scenes` · `yeardb export` · `yeardb check` · `review verify` · `voice scene-report --check` · `voice relations --check` | 0 · 0 · 0 · 0(`OK`) · 0 · 0 | 승인 대사 12줄(앞서 10 + 2), 이번 사건 줄 시드 = 원고 |

**찾은 문제와 고침(코드).** 사이트는 아직 보내지 못한 결정을 브라우저에 남겨 둔다(이전에 400으로 막힌 17·20 같은 것). 마이그레이션이 적용되자 그 낡은 결정이 새 결정과 한 묶음으로 갔고, 이미 승격된 후보 20의 결정이 대기열에 또 기록돼 `review verify`가 `promoted_without_decision`으로 어긋났다(가져오기 중간 실패, 다른 결정은 남음). 고침: `gate.apply_collab`이 (1) 이미 원고에 올라간 후보의 결정(`G063`), (2) 사건 표에 없는 사건의 후보 결정(`G020`, 앞서 버린 세이라 후보)을 거절한다. 가져오기 중간에 기록된 결정 3건은 그 파이프라인이 만든 잘못된 줄이라 `agent.db`에서 지우고(공유 대기열, 내 시도의 줄) 다시 돌렸다. 시험은 `test_new_heroine_cycle.SiteList`.

**원고 차이(사이트 결정 두 줄)** — `generated.decisionSource: collab`:

| 자리 | 결정 | 전 | 후 |
|---|---|---|---|
| b1 선택지 a, 모아 첫 반응 | 통과(후보 16, run `e046f57e`) | 그렇죠, 정해 둔 걸 지키는 게 안전하긴 해요. 그럼 그 순서로 갈게요. | **그래요, 원래 순서대로면 저도 마음이 놓여요. 적어 둔 대로 같이 가요.** |
| b2 선택지 a, 모아 첫 반응 | 고쳐서 통과(후보 19, 편집자 제안 그대로) | 아, 그 부분은 저도 걸렸어요. 고쳐 볼게요. | **제가 간격을 잘 못 봤나 봐요. 다시 맞춰 볼게요.** (모델이 만든 「덜 봤나」를 읽기 제안대로 고침) |

한계: 기록된 결정자(`decidedBy`)는 사이트에 적은 검토자 이름이 아니라 가져온 사람의 OS 사용자(`yuminseog`)다(`record_decision`의 actor). 사이트 이름은 변경함 행(`author`)에만 남는다. 이 가져오기는 `collab pull`에 필요한 Supabase 자격 증명이 메인 체크아웃의 `.env.local`에만 있어 **메인 체크아웃을 이 브랜치 커밋에 분리해서 돌렸고**, 커밋은 그 체크아웃에서 하지 못해(권한 거절) 결과 변경을 패치로 떠서 이 작업 폴더에 적용했다. 메인 체크아웃은 변경을 되돌리고 `main`으로 복원했다.

## 생성한 사건과 대사 (발췌)

**장면(scene-gen, 모델)**: 제목 「축제 부스 준비」. 흐름 근거 「며칠 뒤인 4월 5일 금요일은 … 봄낮」. 도입은 13:10 학생회관 1층 로비 게시판 앞 탁자(「탁자 앞에 {slot:@main}이 이름 적는 종이와 이름표를 한 장씩 맞추고 있다」), b1은 13:25 「부스 콘셉트와 준비 순서가 적힌 종이 … 장식과 멘트 방향을 다른 쪽으로 바꾸자고 말하고」(J/P), b2는 16:10 「가벽에 붙인 표지판 시안 … 비뚤어진 글씨 간격」(T/F), 마무리는 21:40 기숙사에서 나인기만. 배경 연결은 사람(학생회관 로비 해질녘 그림 3장면, 기숙사 밤 1장면).

**반응(generate, 모델)** — 선택지 → 점수 → 만들어진 줄:

| 후보 | 선택지 | 점수 | 만든 줄 | 편집자 읽기 |
|---|---|---|---|---|
| 16 | b1.a 원래 순서(J) | +5 | 「그래요, 원래 순서대로면 저도 마음이 놓여요. 적어 둔 대로 같이 가요.」 | pass |
| 17 | b1.b 새 안(P) | −5 | 「지금 바꾸면 손이 꼬일 것 같아서요. 적어 둔 순서부터 가면 안 될까요?」 | **revise** → 제안 「지금 바꾸면 일이 꼬일 것 같아서요. 적어 둔 순서대로 가면 안 될까요?」 |
| 18 | b1.c 말없이 읽기 | 0 | 「천천히 보셔도 돼요. 어느 쪽이 나을지, 같이 정해 주면 좋겠어요.」 | revise |
| 19 | b2.a 간격 지적(T) | −5 | 「제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요.」 | revise |
| 20 | b2.b 따뜻함(F) | +5 | 「손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니 정말 고마워요!」 | pass |
| 21 | b2.c 가만히 보기 | 0 | 「이 쪽에서 보니까 또 다르네요. 천천히 보셔도 괜찮아요.」 | pass |

**편집자 읽기 인용(사이트 표시 그대로)**
- 후보 17: 「「손이 꼬일」은 일이 어긋난다는 뜻으로 읽히나 동사가 어색하고, 「순서부터 가면」도 조사가 덜 자연스럽다.」(스크린샷 2) — 점수 규칙·형식 검사는 이 어색함을 못 잡았고, 읽기가 잡았다.
- 후보 18: 「「같이 정해 주면」은 함께 고르자는 말과 정해 달라는 말이 겹쳐 조사가 어색하다.」
- 후보 19: 「「간격을 덜 봤다」만 동사가 어색해서, 같은 뜻으로 「잘 못 봤다」로 고치면 흐름이 더 자연스럽다.」
- 후보 20(통과): 「붙인 티를 걱정했다는 말은 이미 풀린 마음을 돌아보는 과거형이라, 고마움이 커지는 흐름을 막지 않는다.」

**자동 검토(−5 두 경로, 사이트 표시)**: 후보 17 — grok 「손이 꼬인다는 걱정은 -5로 읽히나, 원래 순서를 되물어 선택 가지가 조금 흔들린다.」 | claude 「-5에 맞게 새 안을 에둘러 거절하고 원래 순서를 부탁한다. 해요체와 장면 흐름에 맞고, 양보하던 원문보다 반응이 분명하다.」(스크린샷 1)

## 원고 차이 (사람 결정 두 줄)

`docs/design/scene-fill/lines/ev.2024-04.m16.meet.json`, 손으로 쓴 첫 반응 → 생성 줄(F131 「통과」가 손 줄을 바꾼다):

| 자리 | 결정 | 전 (Claude 초안) | 후 (원고) |
|---|---|---|---|
| b1 선택지 b, 모아 첫 반응 | 고쳐서 통과(편집자 제안 그대로) | 바꾸면 다시 맞춰야 할 게 많아요. 그래도 해 볼 수는 있겠네요. | **지금 바꾸면 일이 꼬일 것 같아서요. 적어 둔 순서대로 가면 안 될까요?** (후보 17, run `e046f57e`, 모델이 만든 「손이 꼬일」을 읽기 제안대로 고침) |
| b2 선택지 b, 모아 첫 반응 | 통과 | 그렇게 봐 주시니 고마워요. 만든 사람들도 좋아할 거예요. | **손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니 정말 고마워요!** (후보 20, run `b9e99823`) |

각 줄에 `generated` 블록: 후보 ID, 생성 실행·입력 해시, 검토 경로 영수증, 결정 종류·검토자·출처(`cli`), 바뀌기 전 줄. 원고 전체 diff는 PR의 해당 파일.

## 게임 (Ren'Py 8.5.3)

- **lint**: `renpy.sh renpy/phase3-year-runtime lint` exit 0 (`SDL`·`RENPY` 환경 덮어쓰기 없음).
- **한 걸음 걷기** 하나(풀 시험 아님): 4/5 달력 상태를 주입(`make_state_m16.py`: 같은 `p2_core` 명령으로 4/5까지 중립 선택, 플레이어 「새내기」) → 달력 카드 「시작」 → 도입 → b1 선택지 b → b2 선택지 b → 마무리 → 사건 완료. 선택은 `commit_captured(command_for(...))`, 대사는 화면 클릭으로 진행. 결과 `Test cases 1 passed, Assertions 7 passed, Status: PASSED`(15.3 s). 끝 상태(`qa-m16.json`): 완료한 사건 `p3.common.m03`·`p3.m16.meet`, 고른 선택 `p3.m16.meet.b1.choice.b`·`b2.choice.b`, `cast.16` 관계 플래그 `introduced`, 날짜 2024-04-05 밤. 걷기가 끝난 뒤 Ren'Py 프로세스는 PID로 직접 종료했다(실행은 한 번에 하나).
- **스크린샷**: [고친 줄](assets/2026-11-28-new-heroine/game-m16-b1-edited-line.jpg) — 「지금 바꾸면 일이 꼬일 것 같아서요. 적어 둔 순서대로 가면 안 될까요?」(편집자 제안으로 고친 줄, 화자 모아, 2024년 4월 5일 금 · 13:25 · 학생회관). [통과한 줄](assets/2026-11-28-new-heroine/game-m16-b2-passed-line.jpg), [도입](assets/2026-11-28-new-heroine/game-m16-entry.jpg). 초상은 흰 배경 그대로라 배경 그림 위에 흰 상자처럼 보인다(Founder 결정으로 둠).
- 걷기 파일: `renpy/phase3-year-runtime/evidence/new-heroine-cycle/`(상태 만들기·걸음 만들기·테스트 케이스는 `.txt`, 결과 JSON, lint 끝부분). 테스트는 저장소 밖 임시 복사본에서 돌렸다.
- 이번에 보지 않은 것: 한 해 전체 걷기, 소리, 옛 세이브 불러오기, 이 사건 앞뒤 날(3/29·4/19) 통과.

## 계산기와 호감 (거짓 없이)

- `eventsys budget` **전체 출력은 기준 커밋과 바이트가 같다**(R1~R13 모두 이전과 같은 값, R1~R3·R9~R10 PASS, R11·R12·R13 PASS). 계산기는 루트 세 히로인(새얀·루아·나츠)만 본다. 모아 사건은 그 달력 실행에 들어가지 않는다.
- 모아는 `eventsys budget --heroines`로 따로 본다: 결정 비트 2, R11(그 히로인을 올리는 선택지가 비트마다 있음) 참, R12(결정 비트 2 이상) 참, 시작 값 {0·10·20·30·40}(궁합표 열 ESFJ), 한 사건 뒤 호감 0~50, R3(첫 80이 창보다 앞서지 않음) PASS. 한 사건만으로는 80에 닿을 수 없어 R9(10월 안에 80에 닿을 수 있음)와 R10(점수 기회 간격)은 이 히로인에게 해당하지 않는다. 그 규칙을 적용하려면 사건이 더 필요하다. 배분을 고칠 일은 없었다.
- 호감 범위·말투 수준(`ranges`): 기존 76행은 그대로, 모아 3행(도입·b1·b2, 해요체 한 판) 추가.

## 자동과 사람

| 자동 | 사람 |
|---|---|
| 장면 만들기·검사, 반응 생성·형식·말투·점수 검사, 두 경로 자동 검토, 편집자 읽기, 내보내기, 배포 가드·배포, 승격·시드·내보내기·게임 자료, Ren'Py 걷기 | 사건 표 행·템플릿·배경 연결, **본문·선택지·마무리 글(Claude 초안)**, 장면 승인, 사이트에서 읽고 결정 시도, CLI 결정(검토자 이름은 시험 표식), 한계·해석 판단 |

## 한계 (솔직하게)

1. **본문은 모델이 만들지 않았다.** 장면(`scene-gen`)과 반응 6줄(`generate`)만 모델이다. 도입·비트 본문·선택지 글·마무리·손으로 쓴 첫 반응은 Claude 초안이다(기존 네 사건과 같은 방식). 「자동 생성 한 바퀴」는 장면과 반응에서만 그렇다.
2. **사이트 결정은 처음에 막혔고 나중에 돌았다.** 변경함 제약 마이그레이션 `20261128010000_event_table_chapters.sql`을 Founder가 적용한 뒤 사이트(HTTP 201) → `collab pull --accept-reviews`(1차 실패로 가져오기 코드의 구멍 두 개를 찾아 고침, 2차 성공) → 원고 → 시드 → 게임 자료까지 돌았다. 처음 두 줄(후보 17·20)은 CLI 결정이다.
3. **첫 만남 해석.** 시드에 13명의 첫 만남 사건이 없어, 「첫 만남 날짜 뒤」를 「첫 만남 달(4월)에 그 사건을 만든다」로 읽었다. 관계 원본 `firstMeeting.event`가 이 사건을 가리킨다.
4. **저장 호환 검사는 이 PR 전에도 실패한다.** `save_compat.py check`는 main에서 이미 `current structure has no inventory`·`released structure has no path to current`(새얀·루아)로 실패한다(#59의 13명 추가 때 구조가 바뀌었는데 검토한 이전 줄이 없다). 이 PR은 날 하나와 사건 하나를 더해 새얀 구조를 한 번 더 바꾼다. 인벤토리 스냅샷은 만들지 않았다(Founder 승인 줄이 필요).
5. **배경은 근사.** 낮 장면 셋이 같은 해질녘 로비 그림이다.
6. **모델 식별은 별칭.** 모든 Grok 실행이 `grok-4.6-build`로 보고된다(`exact_model_match: false`).
7. **사이트 검토 항목 11건 중 6건(모아)만 이번 사건이다.** 나머지 5건은 공유 대기열에 남은 앞선 승인 원본이다.
8. **배포는 메인 체크아웃에서** 했다(저장소의 `.env.local`이 거기 있어서). 메인 체크아웃을 잠깐 이 브랜치 커밋에 분리(detach)해 `deploy.sh`를 돌리고 `main`으로 되돌렸다(두 번).
9. **표본 한 사건, 한 히로인.** 성공률을 말하지 않는다. 읽기가 17·18·19를 고쳐 보라고 했는데 사람은 17만 받아들였다.

## 파일

- 스크린샷: [docs/portfolio/assets/2026-11-28-new-heroine/](assets/2026-11-28-new-heroine/)
- 재생 시험: `db/tests/test_new_heroine_cycle.py`, 녹음 `db/tests/fixtures/agentq_canned/<입력 해시>/`
- 사건 표: `docs/design/scene-fill/event-table.json`

## 비밀과 식별자

이 문서와 자산에는 비밀 값, 토큰, 키, 서비스 식별자를 넣지 않았다. `.env.local`은 열거나 복사하지 않았다. 공개 주소는 `https://miyeonsi-collab.vercel.app` 하나다.
