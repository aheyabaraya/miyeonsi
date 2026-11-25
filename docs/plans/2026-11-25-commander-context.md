# 커맨더 세션 인계 맥락

Status: current · 2026-11-25
Owner: 커맨더 세션. 하위 세션은 읽기만 하고, 고칠 점은 커맨더에게 보고한다.

하위 세션이 프롬프트만으로 일하지 않도록, 커맨더 세션에서 확인하고 정한 것을 모은다. 계획과 세션 배치는 [마스터 플랜](2026-11-25-event-system-master-plan.md)이다.

## 1. 사용자(Founder)와 이 프로젝트

- 기획서 「두근두근 새내기」(원본 `docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf`, 텍스트 `docs/sources/derived/*.extracted.txt`)를 Ren'Py 8.5.3 PC 게임으로 만든다. 목표는 Steam 출시.
- 쪽수는 추출문의 `===== PAGE n =====` 표시로 확인한다. 기획서에 없는 장치를 기획서 근거인 것처럼 내놓지 않는다. 각색은 「확장」이라고 분명히 쓴다. Founder는 이 점에 민감하다.
- Founder 방향: 기획서를 바꾸지 않고 디벨롭한다. 결정은 Founder가 한다. 설계안은 구현 전에 Founder에게 먼저 보여 준다.
- 질문은 적게, 쉬운 한국어로, 기획서 근거부터. 화면 이름 같은 용어는 설명하고 묻는다.
- 새얀 연간 본편은 Founder가 2026-11-24까지 실제로 플레이해 잘 돈다고 확인했다.

## 2. 지금 코드 (main `ddde144`)

- 게임 코드 `renpy/phase3-year-runtime/game/`. 중앙 처리기 `p2_core.py`(`execute` 하나가 선택·이동·엔딩을 확정). 화면은 선택 ID만 넘긴다.
- 콘텐츠 `game/data/year.json`: 14개 날짜(2024-02-23~2025-02-14), 사건 51개(필수 25, 활동 22, 엔딩 4), 선택 101개. 히로인은 새얀(`cast.01`, ENFP) 한 명. 그림은 멤버 M01 자산이지만 성격·말투는 ENFP 유형 문서에서 온다(F14).
- 효과 종류: `affection`(−5/0/+5), `bond`(−10~+10, 5단위), `flag`, `clue`. 조건 종류 12개. `personality` 조건은 있지만 0건 사용.
- 효과 대상은 사건의 `effectTargets`(`p2_core._target`). 여러 명을 적으면 한 선택이 여러 히로인에게 적용될 수 있다.
- 10월 경계: 중간고사 사건 뒤, 호감 80 이상만 후보(승인 D01). 엔딩: 해피 = 호감100+정체 공개, 히든 = 호감100+유대100+미공개, 그 외 배드(승인 `approved-narrow-B`).
- 저장: Ren'Py 네이티브 세이브(schema 4). 게임 실행 중 DB 없음. **이 Mac의 Ren'Py 8.5.3 내장 Python에는 `sqlite3`가 없다**(직접 확인).
- 히로인 16명 모두 최종 초상이 있다(loom PR #29, 2026-11-25. [프로토타입 규모](2026-11-25-prototype-scale.md) 7절). 이름: 새얀 ENFP, 서린 INFJ, 여울 ISFJ, 루아 INFP, 화이 ISFP, 이린 ISTJ, 레나 ENTJ, 나츠 ISTP, 아리아 ESFP, 카린 ESTP, 유즈 ENTP, 세이라 ENFJ, 시온 INTJ, 미루 INTP, 단아 ESTJ, 모아 ESFJ(cast.01–16, 코드 M01–M16). 게임 안에 지금 들어간 그림은 새얀·루아·나츠의 옛 그림뿐이다.

## 3. 기획서 대비 호감 시스템 감사 (2026-11-24)

| 기획서 규칙 | 상태 |
|---|---|
| 호감 0~100, ±5/0 | 구현 |
| MBTI 궁합 시작 호감(14쪽 16×16, 행=플레이어, 열=히로인) | 구현. 전사 정확. 의미 조사는 없었다 |
| 10월 전 80 미만 → 배드 직행, 80 이상만 특별 이벤트 | 구현(공통 조기 종료) |
| 선택지 3개 | 새얀 원고 호감 선택 9개가 위반(2지선다 8, 7지선다 1) |
| 15쪽 히로인 MBTI(E/I)에 따른 반응 | 없음 → mbti-criteria가 16유형 극 태그 규칙으로 설계 |
| 20점마다 표정, 80 홍조+음성 | 없음. Founder 결정: 0/20/40/60/80, 100은 80 얼굴 |
| 카사노바의 눈 | casanova-eye 완료(`f5b978f`) |

새얀(ENFP) 시작 호감: INFJ·INTJ 플레이어 40, 그 밖의 NF·NT 30, S가 들어간 8유형 0.

## 4. Founder 결정 모음

[마스터 플랜](2026-11-25-event-system-master-plan.md) 1절 F1~F14가 정본이다. 요약:
- 콘텐츠 DB는 SQLite(정본은 테이블별 JSONL, `content.db` 재생성). Postgres는 쓰지 않는다.
- 히로인 에이전트는 제작할 때만 돌린다. 출력은 py가 검증해 SQLite에 넣는다. 같은 입력은 재사용한다.
- 사건은 달마다 1개, 약 8개, 사건마다 세부 스토리 5~7개. 첫 달을 도입→전개(확장)→결말로 먼저 짠다.
- 감정은 삐짐 외에도 검토한다. 예측 어려운 점수는 함정으로 쓰되 10월 80점 계획 안에 둔다.
- **성격과 말투는 MBTI 유형 문서에서만 나온다(F14).** 웹 조사 → 02 기준표 → 유형 문서 16개(성격 특징 + 예시 + 조사된 말투) → 유형 말투 문서. 조사에 말투가 없으면 성격 특징과 기획서 배경으로 초안을 잡는다. Loom 멤버 자산은 그림(과 이름)만 쓰고 멤버 프로필은 섞지 않는다. 기존 새얀 대사는 말투의 근거가 아니라 검사 대상이다. 말투 검증 규칙은 Claude가 만든다.
- 미니게임은 범위 밖.

## 5. 하위 세션 산출물 위치 (push 안 됨)

| 세션 | 브랜치 · 커밋 | 내용 |
|---|---|---|
| mbti-criteria | `claude/mbti-trait-criteria-7e168f` · `9f6f77d` | `docs/research/mbti/01-framework.md`(판단 틀: 4축 극 태그 + Big Five 의미 + 인지기능 메모, 선택지당 태그 1개), `02-type-criteria.md`(16유형 기준표), `03-reaction-rule-design.md`(극 태그 호감 규칙, 열린 결정 D1~D7). 나무위키 원자료와 Grok 분석은 git 밖 `/Users/yuminseog/loom_hq/.work/miyeonsi-mbti/` |
| db-schema | `claude/db-schema-design-43edee` · `76b2b48` | `db/schema.sql`, `db/README.md`, `db/tools/yeardb.py`(import/build/export/check), 시드 32개 테이블. `yeardb.py check`가 `year.json` 바이트 일치를 확인하고 `scripts/local_verify.sh`에 연결됨 |
| casanova-eye | `claude/casanova-eye-564f3d` · `f5b978f` | 호감 막대를 눈 뒤로, 밤 요약·수첩 표시, MBTI 전체 공개, 새 저장 필드 없음. 테스트 12건 통과 |

세션 인계 메모: `/Users/yuminseog/Library/Application Support/Claude/side-session-notes/local_f1baa71e-df2c-4aeb-bac2-71694ae2b204/`(`db-schema.md`, `casanova-eye.md`, `mbti-trait-criteria.md`, `mbti-to-commander-2026-11-25.md`).

## 6. 도구 경로

- **Grok(네이티브):** `/Users/yuminseog/loom_hq`에서
  `bin/loom-agent run --profile grok --model grok-4.6 --effort <high|xhigh> --workdir <작업 폴더> [--read-only-root /Users/yuminseog/loom_hq/miyeonsi] --prompt-file <loom_hq 안의 파일>`.
  지시서는 영어로 `/Users/yuminseog/loom_hq/.work/miyeonsi-command-chat/` 아래에 둔다. 작업 폴더는 read-only root 안에 둘 수 없다. 보고서는 `.work/agent-runs/<run_id>/events.jsonl`의 `type: text` 이벤트 `data`를 이어 붙인다. 2026-11-24 실행에는 웹 도구가 없었다. 웹이 필요하면 먼저 확인한다.
- **Codex:** `bin/loom-agent run --profile codex --model <정확한 모델 id> --effort medium ...`. HQ 등록부(`/Users/yuminseog/loom_hq/config/layout.json`)는 Codex를 「live unverified」로 적는다. 처음에 `--dry-run`과 짧은 시험 실행으로 확인한다. Sol의 모델 id는 `canon/skills/loom-delegation/SKILL.md`에 `gpt-6-sol`로 적혀 있다. 안 되면 다른 경로로 조용히 바꾸지 말고 보고한다.
- Grok·Codex 결과는 후보다. 받는 세션이 diff와 테스트로 직접 확인한다.
- Ren'Py SDK: `/Users/yuminseog/tooling/renpy-8.5.3-sdkarm/renpy.sh`.

## 7. 레퍼런스 자료 다루기

- 조사할 때는 원자료를 가져와서 Founder와 작가가 직접 보고 쓰게 한다. 원자료는 git 밖 `/Users/yuminseog/loom_hq/.work/miyeonsi-references/`에 둔다.
- 배포하는 게임 텍스트와 장면은 우리가 새로 쓴다. 원작 대사 문장과 고유 설정을 그대로 옮기지 않는다. 이 기준은 사람이 쓰든 AI가 쓰든 똑같이 적용된다.
