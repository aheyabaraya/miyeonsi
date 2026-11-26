# 파일 하나 파트 하나

그림·기획·소리 담당이 동시에 일할 때, 원고 파일 하나는 한 파트만 쓴다는 규칙. 이번 구현은 `art.json`·`lines/*.json`·`audio.json`을 분리했다. 배경·소리 등록표의 항목별 분할은 다음 단계다.

- 코드 이름: `collab check --part art|writing|sound --guard` (코드 반영, 실행 검증 대기)
- 정본 위치: [Unity 협업 설계](../../design/unity-collab/README.md) 3절
- 결정: 제안 ADR-0002 (커맨더 번호 전)
- 쓰지 않는 말: 리소스, 에셋 담당자

## 설명
그림은 `art.json`·배경 등록표·게임 그림 사본, 기획은 `lines/<사건>.json`과 `scenes.json`의 글 칸, 소리는 `audio.json`·소리 등록표·게임 소리 사본만 쓴다. 등장·선택 축·선택지 수·점수는 Unity에서 읽기만 하고 사건 설계·계산기 PR로 바꾼다. 시드 장면 사건 행·`year.json`·말투 보고·범위 CSV는 아무도 손으로 쓰지 않고 `collab sync`가 다시 만든다. `--guard`를 켠 파트 범위 검사에서 파트 밖 파일이 바뀌어 있으면 실패한다. 예: 기획 담당이 5월 대사를 고치면서 배경도 바꾸고 싶으면, 배경은 그림 PR로 따로 낸다.

## 관련
- [장면 맥락](scene-context.md)
- [자산](../data/assets.md)
- [말투 검사](voice-check.md)
