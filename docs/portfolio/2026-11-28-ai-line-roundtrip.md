# AI 대사 왕복 증거 (2026-11-28): 자동 생성 → 협업 편집 → 게임

Status: 실행 기록 (2026-11-28). 대상 장면: 7월 b3 새얀 (`ev.2024-07.summer` · `p3.common.m07.b3`, 선택지 a).
연결 PR: 이 PR (`gen-roundtrip`). 설계도 장: [gen-roundtrip](../design-book/parts/gen-roundtrip.md).

## 한 줄 요약

새 대사 한 줄을 AI가 쓰고, 자동 검토를 거쳐, 협업 사이트에서 사람이 한 어절을 고쳐 통과시켰고, 그 결정이 원고와 게임 화면까지 옮겨졌다. 게임 화면에서 고친 문장이 그대로 보인다(스크린샷 1).

## 흐름

```mermaid
flowchart LR
  P["패킷 v3<br/>dry-run: PACKET ... file=packet.json"] --> G1["generate 1회차<br/>run deb7a86f<br/>F019 형식 실패"]
  G1 --> G2["generate 2회차<br/>run 094ffb19<br/>INGESTED 3 후보"]
  G2 --> AP["review approve 7 8 9<br/>agent-approved 대기열"]
  AP --> GR["gate review (Grok)<br/>run d7898a07<br/>7 pass · 8 fail · 9 pass"]
  GR --> C2["Claude 2차 검토<br/>needs-second: 없음<br/>(8은 Grok fail)"]
  C2 --> EX["gate export<br/>9건 review_queue.json"]
  EX --> DP["deploy.sh<br/>guard 통과, 9건 표시"]
  DP --> BR["협업 사이트 (브라우저)<br/>7: 고쳐서 통과 · 9: 통과"]
  BR --> PL["collab pull --accept-reviews<br/>7 edit_pass · 9 pass → 원고 승격"]
  PL --> SS["seed-scenes → yeardb export → yeardb check<br/>check OK, 3개 시드 byte-identical"]
  SS --> RP["Ren'Py lint 0 → 한 걸음 테스트 roundtrip_b3 PASSED 4/4"]
  RP --> SC["스크린샷: 편집된 줄"]
```

## 단계별 기록

| # | 단계 | 명령 (요약) | 종료 코드 | 실행 ID / 결과 | 모델 영수증 · 해시 |
|---|---|---|---|---|---|
| 1 | 패킷 dry-run | `agentq generate --event p3.common.m07 --cast cast.01 --beats p3.common.m07.b3 --dry-run` | 0 | 패킷 `bb0de076…`, `inputHash` 동일 | 모델 호출 없음 |
| 2 | 생성 1회차 | 같은 명령, `--record` | 1 | run `deb7a86f-b80b-4022-b952-3f75bcc4e204`, `FORMAT_FAILED F019: lines tiers differ from packet` | 실행 기록 `provider_completed`, 113.2 s. 영수증 파일은 2회차가 덮어써서 남지 않음 |
| 3 | 생성 2회차 (재시도, `--sample 2`) | 같은 명령 + `--sample 2 --record` | 0 | run `094ffb19-e473-4caa-adf9-540570a79dbb`, `INGESTED … candidates=3` | host `null`, provider `grok`, model `grok-4.6`, effort `xhigh`, 보고된 모델 `grok-4.6-build`, `exact_model_match: false`(alias). 프롬프트 sha256 `6400ad8c…`, 출력 기록(events.jsonl) sha256 `6e1e13b6…`, 패킷 sha256 `259402d6…`, 종료 2026-11-27T19:10:06Z, 150.2 s |
| 4 | 형식·말투·점수 검사 | ingest 과정에서 자동 | — | 3 후보 모두 `voice=pass` · `tags` 정상 | — |
| 5 | 승인 (대기열 → 승인 원본) | `agentq review approve 7 8 9` | 0 | 후보 7·8·9 `approved` (`approvedAt 2026-11-27T19:10:23Z`). 시드 쓰기 없음(`--write-seed` 안 씀) | — |
| 6 | 자동 검토 (Grok) | `agentq gate review --ids 7,8,9 --record …` | 0 | run `d7898a07-69c8-47e6-a3ad-c58c36c22e8f`, 종료 2026-11-27T19:12:31Z, 116.4 s, 게이트 해시 `7f04f0c7…` | 같은 모델 표기(`grok-4.6-build`, alias). 프롬프트 sha256 `bf837fe3…`, 출력 기록 sha256 `90d1e0c5…` |
| 7 | 자동 검토 판정 | 위 6단계 출력 | — | 7 `pass` (점수 4, 「더운 오후에 노래방을 반기는 +5」) · 8 `fail` (점수 2, `tone:misfit`, 「−5인데 양보로 들린다」) · 9 `pass` (점수 5) | — |
| 8 | 2차 검토 (Claude Opus, −5만) | `--route claude:claude-opus-5-5:xhigh gate review --needs-second --ids 8` | 0 | `GATE_NEEDS_SECOND none` → 호출 없음 | 해당 없음 (아래 「한계」 참고) |
| 9 | 내보내기 | `agentq gate export --out <scratch>/review_queue.json` | 0 | `miyeonsi.review_queue.v1`, 9건 | — |
| 10 | 사이트 배포 | `bash tools/collab-site/deploy.sh` | 0 | 가드 통과, 검토 항목 9, 자산 30, 공개 주소 확인 `https://miyeonsi-collab.vercel.app` | — |
| 11 | 협업 편집 (브라우저) | 「원고 검토」에서 7 「고쳐서 통과」, 9 「통과」, 「검토 결정 보내기」 | — | 아래 「사람 단계」 | — |
| 12 | 가져오기 | `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews` | 0 | `DECIDED 7 edit_pass by roundtrip-test-haiku-2026-11-28`, `DECIDED 9 pass`; `PROMOTED 7`, `PROMOTED 9`; 작업 `21b8f6f3…` done (파일 3개) | — |
| 13 | 원고 승격 | `MIYEONSI_SEED_AUTHORITY=db-seed agentq gate promote --write-manuscript` | 0 | `PROMOTE nothing to promote` (12단계에서 이미 승격됨) | — |
| 14 | 시드 장면 | `python3 -m db.tools.eventsys seed-scenes` | 0 | 승인된 대사 8줄 시드 기록 | — |
| 15 | 내보내기 | `python3 db/tools/yeardb.py export` | 0 | `year.json` 기록. 경고 `A102`(나츠 기존 경고, 이번 변경과 무관) | — |
| 16 | 검사 | `python3 db/tools/yeardb.py check` | 0 | `OK: seed export is byte-identical` (story.json, text.ko.json, story.notes.json) | — |
| 17 | 관계 원본 검사 | `python3 -m db.tools.voice relations --check` | 0 | `OK relation source agrees with seed, profiles and manuscript` | — |
| 18 | 게임 lint | `renpy.sh renpy/phase3-year-runtime lint` | 0 | lint 보고서 생성 | — |
| 19 | 게임 한 걸음 | `renpy.sh <project> test roundtrip_b3 --overwrite-screenshots` | 0 | `Assertions 4 passed`, `Status: PASSED` | — |

## 생성 → 검토 → 편집 → 원고 → 게임 (글 변화)

| 단계 | 7월 b3 선택지 a (새얀, 「다 같이 노래방 들어가자」) |
|---|---|
| 생성 후보 (run 094ffb19) | 와, 더운데 거긴 딱이지! 지금 다 같이 들어가자. |
| 자동 검토 (run d7898a07) | pass, 점수 4 — 「와로 시작하는 새얀 말투도 유지된다」 |
| 협업 편집 (사람) | 와, 더운데 거긴 딱이지! **자**, 지금 다 같이 들어가자. (「자,」 한 어절 추가) |
| 원고 승격 전 (원고 `registers`) | 좋아! 첫 곡은 내가 고를게. 다들 들어와! |
| 원고 승격 후 (`lines/ev.2024-07.summer.json`) | 와, 더운데 거긴 딱이지! 자, 지금 다 같이 들어가자. |
| `text.ko.json` · 시드 `event_line` | 같은 문장 (byte-identical 검사 통과) |
| 게임 화면 | 스크린샷 1 |

같은 사이클의 7월 b3 선택지 c (새얀, 「가고 싶은 사람만 가자」, 점수 0)는 편집 없이 「통과」만 했다. 원고 승격 전 `그래, 억지로 끌고 가는 건 재미없지.` → 승격 후 `음, 그럼 각자 정하자. 난 저 간판 쪽에서 기다릴게.` (기존 원고 줄이 생성 줄로 바뀌었다, 아래 「한계」).

## 사람 단계 (협업 사이트)

- 스크린샷 1: 편집 전 — 7월 b3 선택지 a 카드, 후보 문장과 자동 검토 「통과」 (`collab-1-before-edit.jpg`)
- 스크린샷 2: 편집 후 — 「반말 고치기」 칸에 「자,」를 넣은 문장, 「고쳐서 통과」 대기 (`collab-2-after-edit.jpg`)
- 스크린샷 3: 제출 상태 — 「검토 결정 보내기」 뒤 화면 (`collab-3-submitted.jpg`)
- 선택지 c는 「통과」로 표시(보낼 결정: 통과)

사이트가 보여 준 것: 「보낼 결정: 고쳐서 통과」와 「취소」 버튼, 「결정을 보낼 목록에 넣었습니다」 안내. 「보낸 변경」 목록에는 이번 결정이 보이지 않았다(그 목록은 장면 변경용). 실제 도착은 **가져오기(12단계)의 `DECIDED 7 edit_pass`, `DECIDED 9 pass`로 확인했다.**

검토자 이름 칸에는 개인 이름 대신 `roundtrip-test-haiku-2026-11-28`을 넣었다.

## 자동과 사람의 구분

| 자동 (기계) | 사람 (Founder 또는 개발자) |
|---|---|
| 패킷 만들기, 생성(Grok), 형식·말투·점수 검사 | 승인 결정 (`review approve 7 8 9`): 이번 시험은 개발자(Haiku 세션)가 실행 |
| 자동 검토 두 번 (Grok, 필요 시 Claude) | 협업 사이트에서 「고쳐서 통과」와 「통과」 결정 (시험용 제출) |
| 내보내기, 배포 가드, 배포 | 가져오기 `pull --accept-reviews`와 시드 권한 (개발자) |
| 원고 승격, 시드, 내보내기, 검사, Ren'Py lint·걷기 | 게임 화면 확인 (스크린샷 확인은 개발자) |

개발자 확인 없이 원고에 올라간 줄은 없다. 사이트 결정은 `pull --accept-reviews`를 거쳐야 기록된다(F130).

## 한계 (솔직하게)

1. **첫 생성 실패.** 1회차 (run `deb7a86f`)는 형식 F019 실패. 모델이 `lines`를 탭별 딕셔너리 대신 목록으로 냈다. 2회차에서 통과했다. 실패 영수증은 덮어써져 남지 않았다. 이 실패는 형식 재시도로 흡수된다는 것 말고는 자동 복구가 없다.
2. **모델 식별은 alias.** 두 실행 모두 보고된 모델이 `grok-4.6-build`(`exact_model_match: false`)다. 등록부 값은 `grok-4.6`·`xhigh`로 요청했다. 정확한 모델 확인은 이번 증거로 못 한다.
3. **−5 두 번째 검토가 실행되지 않았다.** 후보 8은 Grok 검토가 이미 `fail`이어서, `--needs-second`가 두 번째 경로를 고르지 않았다(`GATE_NEEDS_SECOND none`). 사이트는 「second review missing: claude」라고 적었지만 판정은 이미 실패다. 두 경로가 모두 필요한 것은 「통과」 후보에 한한다는 F127 해석과 맞는다. 다만 「−5 두 경로가 모두 돌았다」는 주장은 이번 시험에서 할 수 없다.
4. **「통과」가 기존 원고 줄을 바꿨다.** 선택지 c의 「통과」는 원고의 손으로 쓴 줄(`그래, 억지로 끌고…`)을 생성 줄로 바꿨다(F131 잠금 규칙을 따른 결과). Founder가 이 동작을 원하는지 확인해야 한다.
5. **가져오기가 승격도 했다.** `pull --accept-reviews`가 원고 승격까지 했다. 따라서 `gate promote --write-manuscript`는 할 일이 없었다(`nothing to promote`).
6. **검토자 표시.** 사이트 결정은 익명이다(F130). 이름 칸은 시험 표식이고, 실제 사람 이름이 아니다.
7. **게임 걷기는 한 줄 확인.** `roundtrip_b3`는 7/19 상태 주입 → 선택지 a → 편집된 줄 한 번만 확인했다. 전체 한 해 걷기나 음성은 하지 않았다.
8. **시각 기록.** 생성·검토·승인의 시각은 로그에 있는 것만 적었다. 배포·가져오기·Ren'Py 실행의 시각은 기록이 없어 순서만 적었다.
9. **표본 1건.** 이 증거는 한 줄의 왕복이다. 성공률을 말하지 않는다.

## 파일

- 스크린샷: [docs/portfolio/assets/2026-11-28-roundtrip/](assets/2026-11-28-roundtrip/)
  - `collab-1-before-edit.jpg` · `collab-2-after-edit.jpg` · `collab-3-submitted.jpg` (협업 사이트)
  - `game-7jul-b3-edited-line.jpg` (Ren'Py, 편집된 줄 화면)
- 검토 대기열 내보내기: 작업 폴더 밖(스크래치패드), 저장소에는 넣지 않음.
- 관련 설계도: [gen-roundtrip](../design-book/parts/gen-roundtrip.md)

## 비밀과 식별자

이 문서와 자산에는 비밀 값, 토큰, 키, 서비스 식별자를 넣지 않았다. 공개 주소는 `https://miyeonsi-collab.vercel.app` 하나다.
