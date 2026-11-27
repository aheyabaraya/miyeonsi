# 옛 세이브 불러오기 오류 고침 (마무리 녹화에서 발견)

## 한눈에

마무리 녹화(main `35cebe5`)에서 0.6.1 세이브 10개 중 `fx-prefinale` 하나가 불러오기에서 멈췄다(`NameError: last_audio_event`). 비트 소리(#47)보다 먼저 만든 세이브에는 이 값이 없고, 스크립트 위치가 사라진 세이브가 타는 `year_load_failed` 길은 Ren'Py의 `default` 단계를 건너뛰기 때문이다. 모든 불러오기가 지나가는 `year_prepare_loaded_state`에서 값을 비운다.

```mermaid
flowchart LR
  L["세이브 불러오기"] --> N{"스크립트 위치 있음?"}
  N -->|있음| D["default 단계 → year_after_load"]
  N -->|없음| F["year_load_failed<br/>(default 건너뜀)"]
  D --> P["year_prepare_loaded_state<br/>last_audio_event = None (이번)"]
  F --> P
  P --> R["year_resume → 이야기 고리"]
```

## 확인

- 플레이어 빌드와 같은 깨끗한 `game/` 사본(개발 파일 제외)에서 `tests/phase9/native_old_saves.rpy`를 그대로 실행: 고치기 전 5번째 불러오기 뒤 멈춤 → 고친 뒤 **12/12 통과**, 세이브 10개 모두 열림, 원본 바이트 그대로, 숨은 백업 있음.
- `fx-prefinale` 단독: 「현재 개입을 어떻게 기록할까?」 피날레 선택 화면으로 열림.
- Ren'Py lint 오류 없음.
- 안 한 것: `native_old_saves.rpy`의 글 패치·새 세이브 왕복 시험, 다른 빌드의 세이브.

## 이번에 바뀐 점

- `renpy/phase3-year-runtime/game/script.rpy` `year_prepare_loaded_state`에 한 줄.
