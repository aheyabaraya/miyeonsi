# 모델 맥락 묶음 (model-context pack)

Status: 2026-11-28 (Founder). 생성기(`gate read`, 관계 시나리오 생성)가 읽는 규칙의 목록과 고정 해시.

## 무엇인가

- `index.json`(`miyeonsi.model_context.v1`): 규칙 원본 28개의 경로, sha256, 바이트 수, 그룹, 메모.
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

## 쓰는 법

```bash
python3 -m db.tools.modelctx check   # 원본이 고정 뒤 바뀌었는지 본다
python3 -m db.tools.modelctx build   # 원본을 바꾼 뒤 색인을 다시 쓴다(변경을 검토한 뒤에만)
```

생성기는 `modelctx.load(groups)`로 그룹 텍스트를 읽는다. 묶음이 어긋나 있으면 `MODELCTX_DRIFT`로 멈춘다.

## 알아야 할 것

- 묶음에 없는 규칙은 모델에 주지 않는다. 새 규칙을 넣으려면 원본을 먼저 정하고 `SOURCES`에 한 줄을 더한다.
- 13명 관계는 이 묶음만으로 확정되지 않는다. 기획서·시드에 관계가 없다. 생성 결과는 `generated`로 표시하고 검토를 거쳐야 한다.
