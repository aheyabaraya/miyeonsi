# Phase3A · 새얀 한 해 파일럿

2026-10-11 UTC · 콘텐츠 계약 검토본 0.1 · **DRAFT / 미승인 / 런타임 비활성**

이 폴더는 `phase1-fix`와 `phase2-two-route`를 수정하지 않는 형제 작업물이다. 2024-02-23~2025-02-14의 14개 중요 날짜 안에서 새얀 M01 / 임시 `cast.01`의 연간 서사 하나를 검토한다. 16개 완성 루트, 48개 결말, Steam 빌드 또는 실행 가능한 새 카탈로그가 아니다.

## 먼저 검토할 것

1. `docs/01_STORY_ARC.md`: 인물 목표, 공통 미스터리, 선택의 기능, 결말 논리
2. `docs/02_CONTENT_BUDGET.md`: 작성 범위, 날짜별 기회, 선택·대사 예산
3. `contracts/year-contract.json`: 일정, 사건·선택·조건·효과·반환 계약
4. `docs/03_ENGINE_HANDOFF.md`: 실제 Phase2 인터페이스와 필요한 작은 확장
5. `docs/04_REVIEW_GATE.md`: 불일치/도달성/조건부 회상 검토 항목과 보류 결정
6. `contracts/source-register.json`: 보존 입력, 원본 사실과 각색의 출처

줄거리와 계약을 먼저 검토한 뒤 전체 장면 대사를 작성했다. `data/saeyan-year.draft.json`은 51사건 전체 분기를 모은 비활성 대본 합본이고, `docs/05_FULL_SCRIPT_KO.md`는 읽기용 파생본이다. 엔진·자산·원격 파일은 변경하지 않는다. 실제 조건부 도달성과 게임 실행은 별도 검수다.

## 상태를 섞지 않는다

- structure: draft_contract
- authored: full_scene_draft (전체 51사건 분기 대사 작성, 독립 서사·정적 계약 검토 PASS)
- approval: unapproved
- runtimeEnabled: false
- contentQA: static_contract_checked; independent narrative/static review PASS (see qa/PHASE3A_GATE_RESULT.json)
- engineQA / nativeQA / humanPlaytest: NOT_RUN
- production MBTI 초기값/80 경계/새얀 최종 결말 규칙: 승인 대기

Phase2 PASS는 짧은 두 배역 구조 시험의 증거다. 본 폴더에 그대로 승계하지 않는다. `qa/immutable-input-hashes.json`은 읽기 전용 입력의 보존 기준이며 게임 검수 결과가 아니다.

최종 콘텐츠 게이트: `qa/PHASE3A_GATE_RESULT.json`. 독립검토 보고서의 보존 사본은 `qa/independent/NARRATIVE_CONTENT_REVIEW.md`. 본 결과는 대본/정적계약 한정이며 연간 게임 실행 PASS가 아니다.
