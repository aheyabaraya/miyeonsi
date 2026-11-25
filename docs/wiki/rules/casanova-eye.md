# 카사노바의 눈

나인기에게서 받은 능력. 인사한 히로인의 호감, 호감 단계, MBTI를 보여 준다.

- 코드 이름: `p2_core.casanova_eye`, `p2_presentation.eye_rows`
- 정본 위치: [p2_core.py](../../../renpy/phase3-year-runtime/game/p2_core.py) `casanova_eye`, 설계 [CASANOVA_EYE.md](../../design/CASANOVA_EYE.md)
- 결정: Founder 지시 2026-11-24(밤 요약·수첩, 막대를 눈 뒤로, 인물 상세는 기획서대로, 대화창 숫자 없음). F1(20점 표정은 기획서대로)
- 쓰지 않는 말: 호감 창, 정보 해금(방 허브 기능과 섞임), 표정 단계(→ 호감 단계)

## 설명
기획서 5쪽(호감을 「일부」 본다)과 6쪽(호감과 MBTI를 보는 「카사노바의 눈」)에서 왔다.
열리는 조건은 둘이다: 프롤로그에서 나인기를 만났다(`naingi_introduced`), 그 히로인과 첫 만남을 마쳤다(`introduced`).
열리면 밤 요약과 수첩에 호감 숫자·막대, 호감 단계 이름, MBTI 네 글자가 나온다. 열리기 전에는 「카사노바의 눈: 아직 보이지 않음」과 이유가 나온다.
공개 여부는 저장하지 않고 매번 계산한다. 세이브 구조는 바뀌지 않는다.
예: 새얀과 첫 만남을 마친 밤, 호감 45 → 「새얀 호감 45 / 100 · 40–59점 · 살짝 웃음 · MBTI ENFP」.

## 관련
- [호감 단계](../../plans/2026-11-25-term-dictionary-draft.md) (용어 사전 「점수와 관계」)
- [설계도 #casanova](../../design-book/index.html#casanova)
