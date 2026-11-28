## 무엇
1. **사건 표.** 파이프라인이 다루는 사건을 코드가 아니라 데이터 한 장(`docs/design/scene-fill/event-table.json`)에 둔다. `seed-scenes`·패킷 v3·원고 관문(`gate review·read·export·promote`)·`line-review`·`scene-gen`·말투 장면 보고·관계 검사·협업 사이트·`collab`·`eventsys`가 모두 표를 읽는다. **기존 네 사건의 출력은 바이트 그대로**다(`ranges`·`score-table`·계산기 전체 출력·패킷 해시·말투 보고·장면 맥락 비교).
2. **새 히로인 한 바퀴.** 13명 중 **모아**(`cast.16`, ESFJ, 동기)의 첫 만남 사건 `ev.2024-04.m16.meet`(4/5, 학생회관 축제 부스 준비, 결정 비트 2개)를 표에 한 줄 더해, 관계 → 사건(`scene-gen`) → 반응 6줄(`generate`) → 두 경로 자동 검토 → 편집자 읽기(`gate read`) → 협업 사이트 → 사람 결정 → 원고 → 게임을 처음부터 끝까지 돌렸다. **사이트 결정 보내기만 막혔다**(아래).

## 설계도
- 펼쳐 보기(비공개 페이지): https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#event-table-cycle
- 저장소 안 장: `docs/design-book/parts/event-table-cycle.md`
- 실행 기록(명령·종료 코드·실행 ID·영수증·스크린샷·원고 diff): `docs/portfolio/2026-11-28-new-heroine-cycle.md`

```mermaid
flowchart TB
  ET["사건 표<br/>event-table.json"] --> T1["seed-scenes"]
  ET --> T2["패킷 v3 · gate · line-review"]
  ET --> T3["scene-gen · 말투 보고 · 관계 검사"]
  ET --> T4["협업 사이트 · collab"]
  TP["히로인 템플릿"] --> T3
```

```mermaid
flowchart LR
  REL["관계 원본"] --> SG["scene-gen"] --> AP["승인 → 시드"] --> BODY["본문 Claude 초안"] --> GEN["generate 6줄"]
  GEN --> GR["gate review<br/>Grok + (−5) Claude"] --> RD["gate read"] --> EX["export → 배포"] --> SITE["사이트 결정<br/>400 막힘"]
  SITE -.-> CLI["CLI 결정 2줄"] --> PR["promote → 원고"] --> GAME["seed → export → Ren'Py"]
```

## 알아야 할 것
- **플레이어에게 보이는 변화:** 4/5에 새 날이 하나 생기고(필수 사건 하나, 활동 없음) 모아를 처음 만난다(결정 2개, 호감 −5·0·+5, 끝나면 `introduced`). 다른 날·사건·점수는 그대로. 그 사건의 대사는 아직 Claude 초안이고, 반응 2줄만 생성 줄(고쳐서 통과 1, 통과 1)이다.
- **사이트 결정 보내기가 HTTP 400으로 막혔다.** Supabase 변경함 제약이 네 사건을 박아 두었다(`collab_changes_chapter_check`, 응답 본문으로 확인, 저장 없음, 스크린샷). 마이그레이션 `20261128010000_event_table_chapters.sql`을 더했지만 **적용하지 않았다**(접근 토큰이 `.env.local`의 비밀이라 열지 않았다). 같은 결정을 CLI(`gate decide`·`gate promote`)로 보냈다. `collab pull --accept-reviews`는 못 했다. 적용 뒤 사이트 한 바퀴를 다시 확인해야 한다.
- **처음 시도(세이라, 3/15)는 버렸다.** 3/15 새 날이 개발 슬라이스(달력 앞 세 날)를 깼다. 새 날은 3/29 뒤여야 한다. 모아·4/5로 처음부터 다시 했다. 기록은 portfolio 문서 「처음 시도」.
- **본문은 모델이 쓰지 않았다.** 장면(`scene-gen`)과 반응(`generate`)만 모델(`grok-4.6`·`xhigh`, −5 둘째 경로 `claude-opus-5-5`)이고 도입·비트 본문·선택지 글·마무리는 Claude 초안이다.
- **계산기 R1~R13은 모아를 보지 않는다.** 전체 출력은 기준과 바이트가 같다. 모아는 `eventsys budget --heroines`(R11·R12·R3 PASS, 시작 0~40, 사건 뒤 0~50)로 따로 본다.
- **세이브:** 구조 지문이 바뀐다(날·사건 추가형, 앞선 ID·칸 번호 그대로). **`save_compat.py check`는 main에서 이미 실패한다**(#59의 13명 추가). 이 PR은 인벤토리를 만들지 않았다(Founder 승인 줄 필요).
- **배포는 메인 체크아웃에서** 했다: 메인 체크아웃을 잠깐 이 브랜치 커밋에 분리(detach)해 `deploy.sh`를 돌리고 `main`으로 되돌렸다(두 번, 지금 사이트는 이 브랜치 내용). 사이트에는 공유 대기열의 앞선 승인 5건도 같이 보인다.
- **Ren'Py:** lint 0, 한 걸음 걷기 하나 통과(7 단언). 한 해 전체·소리·옛 세이브는 보지 않았다.
- **제작 지도:** 흐름 노드 「사건 표」, 사건 틀 「히로인 첫 만남 사건」, 항상 확인할 것 갱신.

## 바뀐 것
- 설계·코드: `event_table.py`(새)와 위 도구들의 사건 목록 제거, `heroine_short` 틀(`model.heroine_events`, 시드 분기, `ranges.heroine_rows`, `budget.heroine_report`), 장면 생성 패킷의 히로인 맥락, 페르소나 요약·등록부, 관계 원본(모아 첫 만남), 변경함 마이그레이션.
- 기능명세 `FS-EVT-01~07` / 요구사항 `FR-EVT-01~04`·`NFR-EVT-01` / 아키텍처 「사건 표 구조」 / DB 아키텍처 3-3.
- 새 자료: 템플릿, 장면 파일, 원고 `ev.2024-04.m16.meet.json`, 시드 행, 녹음(`agentq_canned/`).
- 시험: `test_event_table`(9), `test_new_heroine_cycle`(녹음 재생), `test_generation_pipeline`의 줄 수 단언.

## 확인
실행한 것(종료 코드):
- 0: `yeardb.py check`, `eventsys ranges --check`(79행 = 기존 76 + 모아 3), `score-table --check`, `voice relations --check`, `voice scene-report --check`(모아 9줄 통과 9·실패 0), `modelctx check`, `agentq persona check`, `agentq review verify`, `eventsys scenes`(5사건 34장면).
- **기존 네 사건 출력 비교**(기준 커밋 d2d3a46 작업 폴더와 같은 명령 출력): `eventsys budget --json` 전체 md5 동일(R1~R13 숫자 그대로), `ranges --json` 기존 76행 동일, `scenes --block m05.b3` 동일, `generate … --dry-run` 패킷 해시 동일, `voice scene-report` 4사건 시점 출력 동일, `relations` 표 동일, `seed-scenes`가 4사건만일 때 시드 바이트 동일.
- 시험(Python, 좁게): `test_eventsys_*`·`test_agentq_packet·review`·`test_gate_reading`·`test_voice_check`·`test_relgen`·`test_f20_packet`·`test_collab`·`test_collab_pull`·`test_format5_export`·`test_event_table`·`test_new_heroine_cycle` 173개 OK(1 건너뜀). Ren'Py 쪽 `test_all_event_modules`·`test_annual_continuity`의 개수 상수를 새 날·사건·선택지(+1 날, +1 사건, +6 선택)에 맞췄다.
- 모델 실행(실제): `scene-gen` 1, `generate` 2, `gate review` 2(Grok, Claude), `gate read` 6 — 모두 exit 0, 영수증은 portfolio 문서.
- 배포: `bash tools/collab-site/deploy.sh` exit 0, 사이트 가드 통과·공개 주소·config 확인. 브라우저로 「원고 검토」 확인, 결정 보내기는 400.
- Ren'Py 8.5.3: `lint` exit 0, 한 걸음 걷기 `m16_first_meeting` PASSED(7 단언), PID로 종료.

**main에서 이미 실패하는 것(이 PR이 만든 것이 아님, 기준 작업 폴더에서 같은 명령으로 확인):** `test_review_gate`(6)·`test_generation_pipeline`(4), `save_compat.py check`, `tests/phase3/test_presentation·year_paths`, `tests/phase7/test_all_event_modules`의 한 건(`Annual module source changed`), `tests/phase9/*` 대부분(`Duplicate registry ID: cast.02` 등 13명 추가 뒤 낡은 시험). 이 PR에서 그 실패 이름 집합은 늘지 않았고, 개수 상수가 깨진 시험만 고쳤다.
**하지 않은 것:** 풀 시험 묶음, 한 해 전체 Ren'Py 걷기, `collab pull --accept-reviews`(사이트 400), 마이그레이션 적용, 저장 호환 인벤토리.

## 제안 결정 (Founder가 정한다)
1. 새 히로인 사건은 그 히로인의 첫 만남 사건으로 읽고(시드에 13명의 첫 만남 사건이 없다), 첫 만남 달에 새 날을 만든다(모아 4/5). 「첫 만남 날짜 뒤」라는 지시를 이렇게 풀었다.
2. `heroine_short`를 사건 표의 정식 틀로 인정하고, 나머지 12명은 표 한 줄 + 템플릿 + 장면·원고로 더한다.
3. 마이그레이션 `20261128010000_event_table_chapters.sql`을 적용(`supabase db push`, 커맨더)하고 사이트 결정 → `collab pull --accept-reviews` 한 바퀴를 다시 확인한다.
4. 저장 호환 검사(main에서 이미 실패)를 풀 승인(13명 add 정책 + 이 PR의 새 날·사건)을 준다.
5. 본문(도입·비트·선택지·마무리)을 모델이 쓰는 단계를 다음 일로 한다.
6. 모아 이름과 동사 「모아」가 겹쳐 새얀 줄 「젤 색을 모아 둘게」에 `NAME_LITERAL` 경고가 새로 생겼다. 경고로 둘지, 줄을 고칠지.
7. 낮 장면 배경이 해질녘 그림 하나뿐이다. 낮 그림을 만들지.
8. 배포는 메인 체크아웃에서만 되는 상태다(`.env.local`). 작업 폴더에서 배포하는 정식 경로를 정할지.

## 기대는 PR
#59(병합됨). 병합 순서에 주의할 것: 없음. 다른 PR과 겹치는 파일은 `docs/specs/*`, `docs/ARCHITECTURE.md`, `docs/DB_ARCHITECTURE.md` 끝에 더한 절뿐이다.
