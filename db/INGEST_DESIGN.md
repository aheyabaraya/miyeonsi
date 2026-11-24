# 에이전트 결과 → SQLite 파이프라인 설계

작성 2026-11-25 · 상태 **설계안 승인(Founder, 2026-11-25), 함정 정의 수정 반영, 구현 명세 검토됨, 도구 구현됨** · 근거 [마스터 플랜](../docs/plans/2026-11-25-event-system-master-plan.md) F2·F3·F6·F12·F13, 4절

이 문서는 히로인 에이전트의 출력(JSON)을 검사해 SQLite 대기열에 넣고, 사람이 승인한 것만 콘텐츠 시드로 옮기는 흐름을 정한다. 구현은 [INGEST_SPEC.md](INGEST_SPEC.md)와 `db/tools/agentq.py`다. 진행 순서는 8절이다(2026-11-25 Founder 지시로 F12 순서를 바꿈).

에이전트 반응, 다른 히로인 영향, 함정 점수, 에이전트 제작은 모두 **기획서에 없는 확장**이다. 기획서 14–15쪽 호감 시스템은 고른 히로인 한 명의 ±5만 다룬다.

## 1 결정 (Founder, 2026-11-25 이 세션)

| ID | 결정 |
|---|---|
| G1 | 대기열은 git 밖의 별도 SQLite `agent.db`에 둔다. 다시 만들지 않는다. 승인된 것만 출처와 함께 git 시드로 옮긴다. 거절된 초안은 git에 남지 않는다 |
| G2 | 검토 단위는 반응 하나(히로인 1 × 선택지 1 × 비트 1). 검사를 모두 통과한 것은 일괄 승인할 수 있다 |
| G3 | 점수는 항상 규칙표가 정한다. **함정**은 MBTI 조사의 「대표 교차 주의」다(mbti 02 요약표, 04 2절). 히로인별로 미리 정한 목록이고, 상황 태그가 맞는 비트에서 그 히로인에게만 두 극 결과가 맞바뀐다(04 T1). 맞바꿈은 규칙표 계산 안에 들어간다. 에이전트 점수가 규칙과 다르면 검토 때 표시만 하고, 검토자는 「함정 후보 제안」 기록을 남길 수 있다. 제안은 점수를 바꾸지 않는다. 함정 목록은 mbti-criteria가 페르소나 정본에서 정한다 |
| G3 수정 이력 | 2026-11-25 첫 설계는 「불일치를 함정으로 표시해 에이전트 점수로 승인」이었다. 함정을 잘못 이해한 것이어서 Founder 지적 뒤 위처럼 고쳤다 |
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
review.py   list · show · approve · reject · edit · propose-trap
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
| 승인 점수 = 규칙 점수 (함정 맞바꿈 포함). 규칙이 없으면 승인 불가 | 에이전트 점수로 승인 → 거부, 함정 맞바꿈 규칙 점수로 승인 → 통과, 규칙 없음 승인 → 거부 |
| 말투 fail은 승인 불가. 사람이 고친 문장은 다시 검사한 결과로 판단 | fail 승인 → 거부됨 |
| 한 칸(사건·비트·선택지·히로인)에 승인된 반응은 하나 | 부분 UNIQUE 인덱스 |
| 검토 이력은 지우거나 고칠 수 없음 | 트리거 |

새 실행의 반응을 승인하면 같은 칸의 이전 승인은 `superseded`가 된다(review.py가 같은 트랜잭션에서 처리).

**시드로 옮길 때:** 반응 대사는 `event_line(section='response')`, 점수는 `effect(kind='affection', amount=승인 점수)`로 간다. 함정 후보 제안은 시드로 가지 않고 mbti-criteria에 넘길 목록으로 뽑는다. `content_provenance`가 각 시드 행에 후보 ID, 실행 ID, 입력 해시를 붙인다. 그 뒤 `yeardb.py check`가 통과해야 커밋한다.

## 6 새 콘텐츠 칸 (자리만, 모양은 형제 세션 결과로 맞춤)

모두 `db/schema.sql` 콘텐츠 쪽에 추가한다. 기획서에 근거가 있는 행과 확장인 행을 구분하는 칸 `origin`(`planning_doc` / `extension`)과 `source_page`를 둔다. 기획서 쪽수는 추출문의 `===== PAGE n =====` 표시로 적는다.

| 테이블 | 내용 | 모양을 정하는 곳 |
|---|---|---|
| `beat` | 사건의 도입·전개·결말 비트. `phase`, 순서, 확장 칸 표시, 상황, 장소 | event-system (마스터 플랜 2절) |
| `appearance_rule` | 히로인 등장 규칙: 사건·비트, 히로인, 장소, 조건, 우선순위 | event-system, ref-cast |
| `location` (기존 자리 확장) | 장소. 기획서 장소와 확장 장소 구분 | event-system, ref-cast |
| `emotion`, `emotion_trigger`, `heroine_emotion_profile`, 선택지 `soothe_for_emotion` | 감정 종류(삐짐 등, 한 칸 이동 E1)와 생기는 계기, 히로인별 사용 | mbti-criteria 04 3절 초안, event-system |
| `cross_heroine_rule` | 다른 히로인 영향: 계기, 누가 아는가(그 자리/소문), 크기(±5 안), 시점(즉시/다음 만남) | event-system (mbti 메모 4절) |
| `situation_tag`, `beat_situation`, `heroine_trap` | 함정(대표 교차 주의): 상황 태그 목록, 비트의 상황 태그(0~1개), 히로인 + 축 + 태그 + 교차 주의 근거 + 힌트·수첩 문구 | mbti-criteria 04 3절 초안 (T1~T3 결정됨, T4·T5 열림) |
| `choice_option_appeal` (기존) | 선택지 극 태그 | mbti-criteria (기존 반영) |
| `voice_profile_ref` | 히로인 → voice 프로필 ID·버전·sha256·경로 | voice-rules |
| `persona_version` | 히로인 → 페르소나 정본 ID·버전·sha256·경로·승인일 | mbti-criteria |
| `content_provenance` | 시드 행 → 후보·실행·입력 해시 | 이 설계 |

새 칸은 지금 `year.json`으로 내보내지 않는다. 게임이 읽는 모양은 event-system이 런타임 구조를 정한 뒤 정한다. 그때까지 `yeardb.py check`의 바이트 일치는 그대로 유지된다.

## 7 외부 계약 (형제 세션에 요청할 것)

- **voice-rules 검증기:** 함수 하나, `validate(text: str, profile_id: str, profile_version: str) -> list[Finding]`. `Finding = {ruleID, severity: 'error'|'warning', span: [start, end], message}`. error가 하나라도 있으면 `fail`, warning만 있으면 `warn`이다. 순수 함수여야 한다(같은 입력에 같은 결과). 버전 문자열을 돌려줄 수 있어야 한다.
- **점수 규칙표 (mbti-criteria / event-system):** 함수 하나, `rule_delta(option_id, cast_id, beat_id, state) -> (delta | None, trap_id | None)`. 극 태그 규칙, 비트 상황 태그와 `heroine_trap`에 따른 맞바꿈, 감정 한 칸 이동을 모두 적용한 값이다. 규칙이 없으면 None(`no_rule`)이다.
- **페르소나·voice 파일:** 버전과 sha256을 읽을 수 있는 고정 경로.

## 8 구현 진행 순서 (Founder 지시 2026-11-25, F12 순서 변경)

이 세션이 뼈대를 쓰고, Codex가 살을 붙이고, Grok이 마무리한다.

1. **뼈대 (이 세션):** [INGEST_SPEC.md](INGEST_SPEC.md). 모듈, 명령, 함수 모양, 데이터 흐름, 오류, 승인 기준을 정한다. 살을 붙일 자리는 `TODO(codex)`로 표시한다.
2. **구체화 (Codex Sol `gpt-6-sol`, effort medium):** `TODO(codex)` 자리를 채운다. 정확한 JSON 스키마, 패킷 필드, 오류 메시지, 경계 사례, 시험 목록이다. Codex는 HQ 등록부에 live unverified다. 먼저 `--dry-run`과 짧은 시험으로 확인하고, 안 되면 다른 경로로 바꾸지 않고 보고한다.
3. **검토 (이 세션):** 구체화된 명세를 이 문서·스키마와 대조해 고친다.
4. **구현 (Grok 4.6 effort xhigh):** 명세대로 코드와 시험을 쓴다.
5. **검토 (이 세션):** diff를 읽고 시험을 직접 돌린다.

넘길 때는 프롬프트만 주지 않고 다음 파일을 함께 준다.

- [커맨더 맥락](../docs/plans/2026-11-25-commander-context.md), [마스터 플랜](../docs/plans/2026-11-25-event-system-master-plan.md)
- 이 문서, [INGEST_SPEC.md](INGEST_SPEC.md), [agent_schema.sql](agent_schema.sql), [schema.sql](schema.sql), [README.md](README.md), [tools/yeardb.py](tools/yeardb.py)
- mbti 02·04 문서
- 지시서는 영어로 `/Users/yuminseog/loom_hq/.work/miyeonsi-command-chat/db-ingest/`에 둔다.

## 8-1 F15 반영 (2026-11-25)

Founder 결정 F15에 따라 반응 행은 (사건, 비트, 선택지, 히로인) 한 줄이고, 감정은 그 줄의 꼬리표 하나(7개 중 하나 또는 없음)다.
- 에이전트 출력의 `emotion` 목록을 `emotionTag` 하나로 바꾼다.
- 대기열에는 꼬리표와 「꼬리표가 규칙 점수와 맞는가」(`tag_status`)를 둔다. 맞지 않으면 승인할 수 없다.
- 기억·감정·호감 단계를 읽도록 지정된 비트에서만 갈래 행이 생긴다. 칸 키에 `branch_key`를 더하고, 비트가 읽는 것은 최대 2개다.
- 점수는 저장하지 않고 규칙으로 계산한다(R4).
- 계절·날씨·시간대·장소는 비트의 속성 열, 등장은 사건 도입의 등장 이벤트 하나다. 둘 다 event-system의 비트 표가 들어올 때 스키마에 넣는다.

명세는 [INGEST_SPEC.md](INGEST_SPEC.md) 12절이고, 변경 관리 구현이 끝난 뒤 같은 순서(Codex 구체화 → 검토 → Grok 구현 → 검토)로 구현한다.

## 8-2 F16 반영 (2026-11-25, 8-1의 갈래 부분 대체)

Founder 결정 F16: 대사는 사건 안에서 한 갈래다. 점수·감정·기억은 사건 끝의 결론으로만 다음 길(사건 열림, 등장, 이탈, 80 특별 이벤트·엔딩 자격)을 정한다.
- 8-1의 갈래 행(`branch_key`, 지정 비트 읽기)은 만들지 않는다. 반응 칸은 (사건, 비트, 선택지, 히로인) 네 칸 키, 감정 꼬리표 하나, 「다음 비트로 / 사건 끝」 표시다.
- 「다음 비트로 / 사건 끝」(기획서 15쪽)은 작가가 정하는 구조다. 패킷이 에이전트에 알려 주고, 에이전트는 거기에 맞는 반응을 쓴다.
- 사건 결론, 열림 조건, 단계 사건 사다리, 이탈 기록은 ingest가 아니라 콘텐츠 표다. event-system의 F16 표 모양이 나오면 맞추고 Founder에게 먼저 보인다.

명세는 [INGEST_SPEC.md](INGEST_SPEC.md) 13절이다.

## 9 열린 것

- 감정 종류, 다른 히로인 영향, 등장 규칙, 비트의 구체 모양: 형제 세션 결과 대기.
- 함정 상한은 mbti 04 T2로 정해졌다(비트당 1, 사건·히로인당 1, 10월 전 히로인당 2). 글자만 따르는 플레이어도 80에 닿아야 하는지(T4)는 event-system 검사 결과로 정한다.
- 3지선다 위반 9건은 ref-cast·event-system 작업과 겹치므로 고치지 않고 `pending_rule_exceptions.json`에 유지한다(커맨더 지시 2026-11-25).
- `DECISIONS.md` 기록은 커맨더가 쓴다.
