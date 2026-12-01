# 모델 맥락 묶음 (model-context pack)

Status: 2026-11-28 (Founder). 생성기(`gate read`, 관계 시나리오 생성)가 읽는 규칙의 목록과 고정 해시.

## 무엇인가

- `index.json`(`miyeonsi.model_context.v1`): 규칙 원본 30개의 경로, sha256, 바이트 수, 그룹, 메모.
- 묶음은 복사본이 아니다. 각 원본은 소유자가 두는 곳에 그대로 있고, 색인은 그 내용을 고정할 뿐이다.
- 묶음 해시(`packHash`)는 원본 id·경로·sha256을 이어 붙인 값이다.

## 그룹

| 그룹 | 원본 | 쓰는 곳 |
|---|---|---|
| planning | 기획서 추출문(PAGE 마커, 3쪽 16명 관계) | 모든 생성 |
| rules.decisions | 마스터 플랜 F표, 결정 색인 | 관계·말투·사건 결정(F33–F43, F42, F72, F91, F132) |
| rules.events | 사건 틀, 점수, 지는 비트 없애기 | 장면·비트·점수 |
| rules.voice | 말투 README, 전역 말투 프로필 | 말투 수준(해요체·반말) |
| rules.relations | 관계 원본 `db/voice/relations.json` | 관계와 첫 만남, 말투 시간표 |
| rules.calendar | 달력 칸·항목 | 시간 배치 |
| personas | 유형 문서 16개와 틀 | 히로인 성격·말버릇 |
| rules.editing | [`editing-rules.md`](editing-rules.md) | 편집자 읽기(`gate read` v3 · v4)와 반응 생성 v6 · v7이 같은 글을 읽는다: 국소 수정, 행동 유지, 같은 행동의 낱말로만, 모든 판 같은 수정, 초안 우선, −5 서운함. E6(낱말 고르기)은 `word-choice`를 가리키고, 이 그룹을 읽는 곳은 `rules.wording`도 받는다 |
| rules.wording | [`word-choice.md`](word-choice.md) (F177) | 생성 틀에서 한국어를 쓰거나 검사하는 프롬프트 여섯(사건 카드 v2 · 본문 계획 v2 · 선택지 카드 v3 · 카드 검토 v4 · 대사 v11 · 검토 v7)이 `modelctx.rule('word-choice')`로 받는다: 사람들이 그 순간 부르는 명사, 흔한 외래어, 동사, 높임 |

## 쓰는 법

```bash
python3 -m db.tools.modelctx check   # 원본이 고정 뒤 바뀌었는지 본다
python3 -m db.tools.modelctx build   # 원본을 바꾼 뒤 색인을 다시 쓴다(변경을 검토한 뒤에만)
```

생성기는 `modelctx.load(groups)`로 그룹 텍스트를 읽는다. 묶음이 어긋나 있으면 `MODELCTX_DRIFT`로 멈춘다. 패킷에 싣는 쪽은 `modelctx.block(groups)`(`{packHash, groups, pinned, rules}`)를 쓴다. 편집자 읽기 패킷의 `modelContext`와 생성 패킷의 `sceneContext.modelContext`가 `rules.editing`을 이렇게 싣고, 프롬프트(`editor_reading.v3`·`v4`, `heroine_reaction.v6`·`v7`)는 규칙을 되풀이하지 않고 그 글을 가리킨다. **지금의 기본 프롬프트(`heroine_reaction.v5`, `editor_reading.v7`)는 이 묶음을 읽지 않는다**(줄 그래프 PR 되돌림, 2026-11-29: 규칙 블록과 묶음 호출이 줄을 덜 자연스럽게 만든 것으로 보여 v5 때의 길로 돌아갔다). 규칙을 읽는 프롬프트의 읽기는 `gate_reading.rules_hash`로 만든 시점의 규칙 해시를 남긴다.

## 알아야 할 것

- 묶음에 없는 규칙은 모델에 주지 않는다. 새 규칙을 넣으려면 원본을 먼저 정하고 `SOURCES`에 한 줄을 더한다.
- 규칙을 바꿀 때는 그 절의 지금 글을 읽고 다시 쓴다. 옛 문장 옆에 새 문장을 덧붙이지 않는다(Founder 2026-12-01). 프롬프트는 규칙을 되풀이하지 않고 가리킨다.
- `editing-rules.md`의 예시는 지어낸 줄이다. Founder가 짚은 줄을 그대로 예시로 넣으면 모델이 「예시와 같은 줄」이라며 그대로 두기 때문이다(`test_model_context`가 막는다).
- 13명 관계는 이 묶음만으로 확정되지 않는다. 기획서·시드에 관계가 없다. 생성 결과는 `generated`로 표시하고 검토를 거쳐야 한다.
