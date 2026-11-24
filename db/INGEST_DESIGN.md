# 에이전트 결과 → SQLite 파이프라인 설계

작성 2026-11-25 · 상태 **설계안, Founder 선택 4건 반영, 전체 승인 대기** · 근거 [마스터 플랜](../docs/plans/2026-11-25-event-system-master-plan.md) F2·F3·F6·F12·F13, 4절

이 문서는 히로인 에이전트의 출력(JSON)을 검사해 SQLite 대기열에 넣고, 사람이 승인한 것만 콘텐츠 시드로 옮기는 흐름을 정한다. 구현은 아직 없다. 승인되면 Grok 4.6 xhigh가 구현 명세를 쓰고 Codex(Sol, medium)가 구현한다(F12).

에이전트 반응, 다른 히로인 영향, 함정 점수, 에이전트 제작은 모두 **기획서에 없는 확장**이다. 기획서 14–15쪽 호감 시스템은 고른 히로인 한 명의 ±5만 다룬다.

## 1 결정 (Founder, 2026-11-25 이 세션)

| ID | 결정 |
|---|---|
| G1 | 대기열은 git 밖의 별도 SQLite `agent.db`에 둔다. 다시 만들지 않는다. 승인된 것만 출처와 함께 git 시드로 옮긴다. 거절된 초안은 git에 남지 않는다 |
| G2 | 검토 단위는 반응 하나(히로인 1 × 선택지 1 × 비트 1). 검사를 모두 통과한 것은 일괄 승인할 수 있다 |
| G3 | 점수는 규칙표가 정한다. 에이전트 점수가 다르면, 사람이 규칙 점수로 승인하거나 **함정**(F6 예측 어려운 점수)으로 표시해 에이전트 점수로 승인한다. 함정은 사건당 개수 제한과 80점 예산 검사를 받는다 |
| G4 | 같은 입력은 기본 1번 돌리고 결과를 다시 쓴다. 안정성을 볼 때만 명시적으로 여러 번(예: 3번) 돌린다 |

## 2 흐름

```text
packet.py   장면 패킷 만들기 (content.db 읽기) ─ 입력 해시 계산
   │          └ agent.db에 (해시, sample) 있음 → 끝 (재사용, 에이전트 안 돌림)
   ▼
bin/loom-agent run  히로인마다 깨끗한 세션, 고정 host·model·effort
   ▼  JSON
ingest.py <run_id>  (한 트랜잭션, 같은 run_id 재실행은 아무것도 안 함)
   1 형식 검사     출력 스키마, 패킷과 ID 일치, 점수 ∈ {-5,0,+5}, 반응 종류, 근거 항목이 페르소나에 있음
   2 말투 검사     voice-rules 검증기 호출 → pass / warn / fail
   3 점수 규칙 검사 규칙표 점수 계산 → 에이전트 점수와 일치 / 불일치 / 규칙 없음
   ▼
agent.db  agent_run 1행 + candidate N행 (대기)
   ▼
review.py   list · show · approve · approve-trap · reject · edit
   ▼  승인분만
db/seed/*.jsonl  (+ content_provenance 행) → yeardb.py check/export → year.json
```

- 형식 검사에 실패하면 `agent_run.format_status = failed`와 오류만 남고 후보는 만들지 않는다. 재사용 대상도 아니다. 같은 입력으로 다시 돌릴 수 있다.
- 말투·점수 검사에 걸려도 후보는 대기열에 들어간다. 검토 화면에서 이유를 보여 준다.

## 3 입력 해시 (같은 입력 재사용)

`input_hash = sha256(정규화 JSON)`. 정규화는 `json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',':'))`이다. 들어가는 것:

- 장면 패킷: 사건·비트 ID와 상황, 장소, 같이 있는 히로인, 그 비트가 읽는 상태 종류, 선택지 3개와 극 태그, 패킷 스키마 버전
- 페르소나 ID·버전·내용 sha256 (mbti-criteria 정본)
- voice 프로필 ID·버전·sha256 (voice-rules)
- 프롬프트 템플릿 ID·sha256, 출력 스키마 버전
- host, provider, model, effort

`sample_index`는 해시에 넣지 않고 따로 둔다. 캐시 키는 `(input_hash, sample_index)`다. 페르소나나 voice가 바뀌면 해시가 바뀌므로 자동으로 다시 돌린다(마스터 플랜 4절 「언제 돌리나」).

## 4 에이전트 출력 형식 (초안, 출력 스키마 v1)

```json
{
  "outputSchemaVersion": 1,
  "packetHash": "<input_hash>",
  "castID": "cast.01",
  "beatID": "ev.m03.b2",
  "reactions": [
    {
      "optionID": "ev.m03.b2.opt.a",
      "reactionClass": "match | opposite | neutral | sulk | unexpected",
      "affectionDelta": 5,
      "line": "반응 대사 초안",
      "otherHeroines": [],
      "emotion": [],
      "rationale": ["persona:cast.01#love.approach"]
    }
  ]
}
```

- `reactions`는 패킷의 선택지 3개와 정확히 같은 ID 집합이어야 한다.
- `otherHeroines`, `emotion`의 모양은 event-system과 mbti-criteria가 정한다. 그때까지는 JSON 그대로 후보에만 보관하고 시드로 옮기지 않는다.
- 반응 종류 다섯 가지는 mbti-criteria 메모 3절의 출력 스키마 안이다.

## 5 승인 규칙 (스키마로 막는 것)

[agent_schema.sql](agent_schema.sql)의 CHECK로 막는다. 메모리 DB에서 직접 확인했다.

| 규칙 | 확인 |
|---|---|
| 승인하면 승인 점수가 있어야 한다 | — |
| 함정이 아니면 승인 점수 = 규칙 점수 | 불일치를 그냥 승인 → 거부됨 |
| 함정은 점수 불일치일 때만, 승인 점수 = 에이전트 점수 | 함정 승인 → 통과 |
| 말투 fail은 승인 불가. 사람이 고친 문장은 다시 검사한 결과로 판단 | fail 승인 → 거부됨 |
| 한 칸(사건·비트·선택지·히로인)에 승인된 반응은 하나 | 부분 UNIQUE 인덱스 |
| 검토 이력은 지우거나 고칠 수 없음 | 트리거 |

새 실행의 반응을 승인하면 같은 칸의 이전 승인은 `superseded`가 된다(review.py가 같은 트랜잭션에서 처리).

**시드로 옮길 때:** 반응 대사는 `event_line(section='response')`, 점수는 `effect(kind='affection', amount=승인 점수)`, 함정은 `trap_marker`로 간다. `content_provenance`가 각 시드 행에 후보 ID, 실행 ID, 입력 해시를 붙인다. 그 뒤 `yeardb.py check`가 통과해야 커밋한다.

## 6 새 콘텐츠 칸 (자리만, 모양은 형제 세션 결과로 맞춤)

모두 `db/schema.sql` 콘텐츠 쪽에 추가한다. 기획서에 근거가 있는 행과 확장인 행을 구분하는 칸 `origin`(`planning_doc` / `extension`)과 `source_page`를 둔다. 기획서 쪽수는 추출문의 `===== PAGE n =====` 표시로 적는다.

| 테이블 | 내용 | 모양을 정하는 곳 |
|---|---|---|
| `beat` | 사건의 도입·전개·결말 비트. `phase`, 순서, 확장 칸 표시, 상황, 장소 | event-system (마스터 플랜 2절) |
| `appearance_rule` | 히로인 등장 규칙: 사건·비트, 히로인, 장소, 조건, 우선순위 | event-system, ref-cast |
| `location` (기존 자리 확장) | 장소. 기획서 장소와 확장 장소 구분 | event-system, ref-cast |
| `emotion_kind`, `emotion_effect_rule` | 감정 종류(삐짐 등)와 점수·대사 영향 | event-system, mbti-criteria (마스터 플랜 9절 열림) |
| `cross_heroine_rule` | 다른 히로인 영향: 계기, 누가 아는가(그 자리/소문), 크기(±5 안), 시점(즉시/다음 만남) | event-system (mbti 메모 4절) |
| `trap_marker` | 함정(교차 주의): 선택지 × 히로인, 이유, 승인 출처 | mbti-criteria 기준, 이 파이프라인이 기록 |
| `choice_option_appeal` (기존) | 선택지 극 태그 | mbti-criteria (기존 반영) |
| `voice_profile_ref` | 히로인 → voice 프로필 ID·버전·sha256·경로 | voice-rules |
| `persona_version` | 히로인 → 페르소나 정본 ID·버전·sha256·경로·승인일 | mbti-criteria |
| `content_provenance` | 시드 행 → 후보·실행·입력 해시 | 이 설계 |

새 칸은 지금 `year.json`으로 내보내지 않는다. 게임이 읽는 모양은 event-system이 런타임 구조를 정한 뒤 정한다. 그때까지 `yeardb.py check`의 바이트 일치는 그대로 유지된다.

## 7 외부 계약 (형제 세션에 요청할 것)

- **voice-rules 검증기:** 함수 하나, `validate(text: str, profile_id: str, profile_version: str) -> list[Finding]`. `Finding = {ruleID, severity: 'error'|'warning', span: [start, end], message}`. error가 하나라도 있으면 `fail`, warning만 있으면 `warn`이다. 순수 함수여야 한다(같은 입력에 같은 결과). 버전 문자열을 돌려줄 수 있어야 한다.
- **점수 규칙표 (mbti-criteria / event-system):** 함수 하나, `rule_delta(option_id, cast_id, state_kinds) -> int | None`. 규칙이 없으면 None(`no_rule`)이다.
- **페르소나·voice 파일:** 버전과 sha256을 읽을 수 있는 고정 경로.

## 8 구현 넘기기 (승인 뒤, F12)

1. Grok 4.6 effort xhigh에 구현 명세 작성을 맡긴다. 함께 넘기는 것은 다음과 같다.
   - 이 문서, [agent_schema.sql](agent_schema.sql), [schema.sql](schema.sql), [README.md](README.md), [tools/yeardb.py](tools/yeardb.py)
   - [커맨더 맥락](../docs/plans/2026-11-25-commander-context.md), [마스터 플랜](../docs/plans/2026-11-25-event-system-master-plan.md)
   - mbti 메모, 형제 세션 결과물(나와 있으면)
   - 지시서는 영어로 `/Users/yuminseog/loom_hq/.work/miyeonsi-command-chat/db-ingest/`에 둔다.
2. 명세를 이 세션이 검토한 뒤 Codex(Sol, `gpt-6-sol`, effort medium)에 구현을 맡긴다. Codex는 HQ 등록부에 live unverified다. 먼저 `--dry-run`과 짧은 시험으로 확인하고, 안 되면 다른 경로로 바꾸지 않고 보고한다.
3. 결과 diff와 테스트는 이 세션이 직접 확인한다. 최소 확인 항목은 다음과 같다.
   - 같은 입력 재사용(에이전트를 다시 부르지 않음)
   - 같은 run_id를 두 번 ingest하면 아무것도 바뀌지 않음
   - 형식 실패 시 후보 0개
   - 5절 승인 규칙
   - 승인 → 시드 → `yeardb.py check` 통과

## 9 열린 것

- 감정 종류, 다른 히로인 영향, 등장 규칙, 비트의 구체 모양: 형제 세션 결과 대기.
- 함정 개수 상한(사건당 몇 개): event-system의 80점 예산 검사와 함께 정한다.
- 3지선다 위반 9건은 ref-cast·event-system 작업과 겹치므로 고치지 않고 `pending_rule_exceptions.json`에 유지한다(커맨더 지시 2026-11-25).
- `DECISIONS.md` 기록은 커맨더가 쓴다.
