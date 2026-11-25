# 카사노바의 눈 설계

상태: 2026-11-24 Founder 대화 합의. 구현 대상은 `renpy/phase3-year-runtime/game/`.
이 문서는 설계다. 결정 정본(`docs/DECISIONS.md`)은 고치지 않았다. 결정 후보는 맨 아래에 둔다.

## 기획서 근거

원본: `docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf`. 텍스트 추출본의 쪽 표시로 확인했다.

| 쪽 | 내용 |
|---|---|
| 5 법칙 1 | 플레이어는 나인기의 영향으로 여자들이 자신에게 갖는 호감도를 「일부」 볼 수 있다 |
| 6 시놉시스 | 나인기의 도움으로 상대방의 호감도와 MBTI를 보는 「카사노바의 눈」을 얻는다 |
| 15 호감도 시스템 4 | 호감도는 UI 창에서 확인한다. 20pt마다 표정이 조금씩 달라진다. 0은 눈과 고개를 돌림, 20은 무표정, 40은 살짝 웃음, 80은 홍조 |
| 17 방 허브 5) | 호감도가 높으면 더 많은 정보를 볼 수 있다. 방 허브 구현 때 다룬다. 이번 범위 밖 |

현재 원고에서는 프롤로그 `p3.common.prologue.line.010`에서 나인기가 카사노바의 눈을 준다. 이 사건이 끝나면 월드 플래그 `naingi_introduced`가 켜진다.

## 합의한 설계

| 항목 | 결정 | 근거 |
|---|---|---|
| 열리는 조건 | 월드 플래그 `naingi_introduced`가 참이고, 해당 히로인의 관계 플래그 `introduced`가 참일 때 | 6쪽 (나인기에게서 얻음). 히로인별 조건은 각색이다. 만나지 않은 사람은 볼 수 없다 |
| 보여주는 것 | 호감 숫자와 막대, 20점 단계, MBTI 네 글자 전부 | 6쪽, 15쪽 |
| 호감 단계 이름 | 다섯 단계(0/20/40/60/80, 100은 80 단계). 0–19 눈과 고개를 돌림, 20–39 무표정, 40–59 살짝 웃음, 80–100 홍조. 60–79는 이름 없이 구간만 | 15쪽. 60은 원문에 없어 비운다. 다섯 단계는 용어 사전 「호감 단계」(2026-11-25 맞춤) |
| 열리기 전 | 숫자·막대·MBTI 대신 「카사노바의 눈: 아직 보이지 않음」과 이유를 표시 | Founder 결정: 항상 보이던 막대를 눈 뒤로 옮긴다 |
| 표시 위치 | 밤 요약(`night_summary`), 수첩(`journal`) | Founder 결정 |
| 인물 상세(`candidate_details`) | 기획서 6쪽 규칙을 따른다. 호감과 MBTI는 눈이 열린 히로인에게만 보인다 | Founder 지시 「기획서대로」 |
| 대화 중 표시 | 넣지 않는다. 「대화창에는 숫자를 붙이지 않는다」 원칙 유지 | Founder 결정 |
| 표정 그림 | 이번에는 글로만 표시. 20점 단계별 표정 자산은 아직 없다 (새얀 프레임은 neutral·blink·talk·smile) | 자산 빈칸 |

버린 안: 호감 단계에 따라 MBTI 글자를 하나씩 공개하는 안. 기획서에 없는 각색이라 뺐다.

## 상태와 저장

- 새로 저장하는 필드는 없다. 공개 여부는 저장된 회차 상태(RunState)에서 매번 계산한다.
  - 입력: `state.flags.naingi_introduced`, `state.relationships[gameCastID].flags.introduced`, `state.relationships[gameCastID].affection`, 카탈로그의 `casts[gameCastID].roleMBTI`.
- `schemaVersion`은 4 그대로다. 기존 저장은 그대로 열린다. ProfileState도 바뀌지 않는다.
- DB 스키마 쪽에 필요한 것: 공개 상태 전용 필드는 없다. 위 네 입력값이 스키마에 있으면 된다. 방 허브의 「호감이 높을수록 더 많은 정보」를 넣을 때 다시 정한다.

## 코드 경계

- `p2_core.casanova_eye(state, catalog, game_cast_id)`: 읽기 전용 순수 함수. 상태를 바꾸지 않는다.
  반환값: `{'gameCastID', 'visible', 'lockReason', 'affection', 'affectionStage', 'mbti'}`.
  `visible`이 거짓이면 `affection`, `affectionStage`, `mbti`는 `None`이다. `lockReason`은 `eye_not_granted` 또는 `not_introduced`다.
- `p2_presentation`이 단계 이름과 잠김 문구를 만든다.
- 화면(`screens.rpy`)은 결과를 읽어 그리기만 한다. 상태 변경은 계속 `p2_core.execute`만 한다.

## 결정 후보 (Founder 확인 필요, `docs/DECISIONS.md` 미반영)

1. 60–79 구간의 표정 이름.
2. 히로인별 조건(`introduced`)이 기획서 의도에 맞는지.
3. 방 허브에서 호감이 높을 때 더 보여줄 정보의 목록.
4. 20점 단계별 표정 자산 제작.
