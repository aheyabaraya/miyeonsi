# 관계 표

호감 단계(0·20·40·60·80)마다 붙는 관계 이름. 모든 히로인에게 같다.

- 코드 이름: 시드 `stage_meaning.relation_ko`, `relations.spec()`의 `relationStages`·`currentRelation`(`db/tools/voice/relations.py`), 생성 칸 `relationRead`(계획 PR 4, `agent_run.relation_read`)
- 정본 위치: 시드 `db/seed/stage_meaning.jsonl`(마이그레이션 015, 시드 판 16). 규칙은 [설계서 4절](../../design/generation-frame/README.md), 그림은 [설계도 장](../../design-book/parts/relation-table.md)
- 다시 만드는 것: `docs/design/event-system/data/stages.csv`의 `relation_ko` 열(`python3 -m db.tools.voice relations --stages-csv`, 어긋나면 `relations --check` 실패)
- 결정: F134, F151, EV37
- 쓰지 않는 말: 반말 단계, 친밀도 등급

## 설명
0 처음 보는 사이 · 20 얼굴과 이름을 아는 사이 · 40 편한 친구 · 60 호감 있는 친구 · 80 썸(고백 루트 자격). 관계는 지나온 선택의 요약이다: 점수가 단위이고, 모델과 사람에게는 관계 이름으로 보인다. 말투 수준(해요체·반말)은 이 표와 따로 정한다(F33~F43). 「40 편한 친구」는 관계의 느낌이지 반말을 시작하라는 규칙이 아니다. 표는 모든 히로인에게 같은 5행이고 관계 종류별 문장이 붙지 않는다. 선배·조교라는 것이 이 사건에서 그녀의 자리를 어떻게 바꾸는지는 고정 문장이 아니라 **그 히로인의 줄을 쓰는 히로인 × 사건 호출이 생성한다**: 관계 종류(`peer`·`senior`·`ta`)·달·단계 범위는 데이터로만 들어가고, 호출이 `relationRead` 한 줄(이 사건에서 그녀가 플레이어 앞에 어떻게 서 있나)을 내고 그것을 줄로 표현한다. `relationRead`는 실행과 함께 저장되고, 협업 사이트가 줄 옆에 보이며, 검토·읽기가 줄을 그것에 비춰 본다([설계서 4절](../../design/generation-frame/README.md)). 첫 만남 전에는 점수와 상관없이 「처음 보는 사이」다(F151).

`relations.spec(cast, month, before_meeting, affection=None)`은 말투 칸(`baseTier` 등)은 그대로 두고 `relationStages`(5행: 단계·호감 범위·이름)와 `currentRelation`을 더해 준다. `currentRelation`은 첫 만남 전이면 점수와 상관없이 0단계, 뒤에는 `affection` 점수 이하의 가장 높은 단계, 점수를 주지 않으면 없음(비트의 단계로 고른다). 지금 쓰는 생성 v5·읽기 v7 패킷은 이 두 칸을 넣지 않아 입력 해시가 그대로다. 표를 모델에 넣는 것은 줄 맥락 v10(PR 4)부터다.

예: 7월 공통 사건에서 루아(선배)의 호감이 40~59이면 줄 맥락에는 「지금 관계: 편한 친구」와 데이터 `relation = senior`가 들어간다. 루아의 7월 호출이 이번 사건에서 자신이 어떻게 서 있는지 `relationRead`로 적고 그에 맞게 줄을 쓴다. 말투는 선배 규칙(40 + 5월 이후)대로 정해진다.

## 관련
- [단계 비트](stage-beat.md)
- [말투 수준](../terms/speech-level.md)
- [카드](../data/context-card.md)
