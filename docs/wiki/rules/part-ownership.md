# 파일 하나 파트 하나

그림·기획·작가·소리 담당이 동시에 일할 때, 원고 파일 하나는 한 파트만 쓴다는 규칙. 협업 도구(웹)의 변경 묶음 `part`가 이 경계를 따른다.

- 코드 이름: 변경 묶음 `part`(`writing`·`art`·`planning`·`sound`·`mixed`), `collab check --part art|writing|sound --guard`
- 정본 위치: [협업 도구 설계](../../design/collab-tool/README.md) 「데이터와 권위」
- 결정: 제안 ADR-0003 (ADR-0002 Unity는 rejected)
- 쓰지 않는 말: 리소스, 에셋 담당자

## 설명
기획·작가는 `lines/<사건>.json`(줄별 `voiceOff` 포함)과 `scenes.json`의 글 칸, 그림은 `art.json`(배경·영상)·`backgrounds.json`·게임 그림·영상 사본, 소리는 `audio.json`·게임 소리 사본만 쓴다. 등장·선택 축·선택지 수·점수는 읽기만 하고 사건 설계·계산기 PR로 바꾼다. 시드 장면 사건 행·자산 행·`year.json`·annual bundle·말투 보고·범위 CSV는 아무도 손으로 쓰지 않고 `collab sync`가 다시 만든다. 변경 묶음의 `part`가 한 파트이면 그 파트 연산만 넣을 수 있고, 여러 파트를 한 번에 보내면 `mixed`다. 예: 작가가 5월 대사를 고치면서 배경도 바꾸고 싶으면, 배경은 그림 묶음으로 따로 보내거나 `mixed`로 보낸다.

## 관련
- [장면 맥락](scene-context.md)
- [자산](../data/assets.md)
- [말투 검사](voice-check.md)
