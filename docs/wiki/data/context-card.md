# 카드 (사건 카드 · 선택지 카드)

대사를 쓰기 전에 모델이 초안하고 사람이 승인하는 상황 설명. 줄 생성·검토·읽기가 같은 카드를 읽는다.

- 코드 이름: `event_card.v1`, `option_card.v1`, agent DB `card_candidate`, 시드 표 `event_card`·`option_card`(마이그레이션 016, 내보내지 않음), 검사 `db/tools/yeardb/cards.py`, 대기열·승격 `db/tools/agentq/cards.py`(`agentq.py card add·list·show·decide·check·promote`). 카드 단계 `db/tools/agentq/cardgen.py`(`agentq.py card gen`, PR 3), 줄 그래프 문 `cards.gate`(`graph run --cards`), 사이트 `db/tools/collab/site_cards.py`·`card_ops.py`(op `card.set`·`card.decision`, PR 7)
- 정본 위치: [설계서 5·11절](../../design/generation-frame/README.md)
- 결정: F135, F142, F152, F155, F158, F159
- 쓰지 않는 말: 프롬프트 메모, 장면 설명(장면은 따로 있다)

## 설명
**사건 카드**는 사건마다 하나: 물려받는 맥락 `carryIn`(앞 사건이 끝난 모습, 히로인별 닿는 지난 결론·끝 감정·꺼낼 수 있는 기억·관계 범위), 진행(비트마다 무슨 일이 일어나고 다음 비트에 무엇을 넘기나), 장면 목적, 감각(열기·소음·빛), 히로인별 상태와 바람(`carryIn`과 상황에서), 발화 계획(본문 차례마다 말할 자리와 요지). **선택지 카드**는 선택 비트마다 하나이고 등장 히로인을 모두 담는다: 선택 앞에서 히로인이 하는 말(`leadIn`, 발화 계획에서), 플레이어가 실제로 하는 말·행동, 장면과 맞는가(ok · tangled · off_scene), 히로인마다 이 선택지가 묻는 것과 이유. 카드는 점수도 감정도 정하지 않는다. 규칙 점수(`ruleDelta`)와 그 선택지가 그녀에게 켜는 감정(`emotion`: 삐짐·질투·서운함·실망·경계·설렘·감동 중 하나 또는 없음, 게임의 감정 기준 그대로, F173)을 읽기만 하고 그 이유를 설명한다(`option_card.v2`; 처음 판 v1은 편함/부담 `feel`을 모델이 썼다). 카드의 감정이 규칙과 다르면 승인되지 않는다. 승인된 카드는 시드 표에 들어가고(시드가 하나의 정본) 게임으로 내보내지 않는다. 카드는 `extra_json`과 원고(lines) 파일에 두지 않는다. 카드 문장에는 「ENFP라서」 같은 유형 설명을 쓰지 않는다. 성격은 줄 호출의 성격 블록이 따로 준다.

저장과 검사(생성 틀 PR 2): 초안은 `card_candidate`에 검사 결과(ok · hold · fail)와 함께 쌓인다. fail(칸이 틀림, 감정이 규칙 꼬리표와 다름(v1 초안은 편함/부담 방향이 규칙 점수와 다름), `leadIn`이 발화 계획과 다름, 사건 카드 해시가 다름, 카드 문장에 유형 글자·점수 말, 결정적 칸이 계산기와 다름, 만든 뒤 뼈대·장면·원고가 바뀜)은 승인되지 않는다. hold는 `fit`이 ok가 아닌 선택지가 있다는 뜻이고 카드 승인은 되지만 그 선택지의 줄은 멈춘다. 사람이 승인한 카드만 `card promote` job이 시드에 쓰고, `yeardb check`가 시드 카드를 다시 검사한다. 사건 카드 새 판이 승인되면 옛 사건 카드에 묶인 선택지 카드는 `stale`이 된다.

만드는 길(생성 틀 PR 3): `card gen`이 사건마다 사건 카드 → 사건 본문 계획(발화 계획) → 선택지 카드를 차례로 쓰고 카드 검토가 걸러낸다. 카드는 대기로만 들어가고 사람이 승인할 때까지 줄 그래프(`--cards`)는 그 사건에서 멈춘다.

사이트에서(생성 틀 PR 7): 협업 사이트가 장마다 사건 카드, 선택 비트마다 선택지 카드를 대사 목록 아래에 보인다(`collab card-export` → `collab site --card-queue`). 팀원은 모델이 쓴 칸만 고치고(`card.set`) 승인·거절한다(`card.decision`). 규칙 점수·해시·출처는 사이트에 나오지 않는다. 개발자의 `collab pull --accept-cards`가 고친 카드마다 새 판 하나(`revision_of`)를 대기열에 넣고 결정한 뒤, 승인된 카드는 `card promote` job이 시드에 쓴다. 사이트를 만든 뒤 바뀐 카드에 대한 결정은 낡아서 거절된다(`CARD_STALE`). 카드 글은 원고 파일에 들어가지 않는다.

예: 7월 b3 선택지 b 「우리끼리 조용한 데 갈까?」는 셋이 있는 자리에서 「우리」가 누구인지 모호하므로 선택지 카드에서 `tangled`가 되고, 그 선택지의 줄 생성은 사람이 고칠 때까지 멈춘다.

## 관련
- [관계 표](../rules/relationship-table.md)
- [변형 키](../terms/variant-key.md)
- [장면 맥락](../rules/scene-context.md)
