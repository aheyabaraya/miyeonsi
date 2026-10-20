# Phase7 현재 상태 (2026-10-18)

이 작업본의 최신 기준은 [Phase7 설계](docs/phase7/ARCHITECTURE.ko.md)다. 새얀51사건 전체 명시적 그래프 이행, 루아 별도3날짜/4사건 슬라이스, 사용자 승인된 플레이어행/상대열·80이상·좁은B 규칙을 적용한다. 과거 아래의 1사건/정책pending 설명은 Phase6 이력이다. 콘텐츠/자산/출시 승인은 별개이며 productionActivated=false다.

# 현재 프로젝트 맥락

현재는 0.5.0 private annual development candidate입니다. 한 개 새얀 연간 루트를 별도 Phase3 저장 계약으로 실행하며, Phase1/Phase2 형제 폴더는 불변입니다. 원고 기준과 변환은 README 및 docs/TRANSFORMATION_MANIFEST.json에 기록합니다.

초기값 QA0/30/40 및 비교 gt/gte는 명명된 개발용 입력이며 MBTI 정식 승인이 아닙니다. 좁은 엔딩 B 비교만 구현하며 A/B 결정은 보류합니다. productionActivated=false / officialEndingsComplete=0입니다. 대본 승인 상태를 엔진 실행 여부와 혼동하지 않습니다.

> 2026-10-20 상태 표식. 바로 위 문장의 「MBTI 정식 승인이 아닙니다」와 「A/B 결정은 보류합니다」는 0.5.0 당시 문장이다. 이 파일 맨 위의 Phase7 문단이 현재다. 정본은 저장소 루트 `docs/DECISIONS.md`다.

## 2026-10-18 모듈 그래프 중간 구현

정상 실행은 `narrative_loader.build_annual_catalog`를 통해 실제 선택 활동 `p3.saeyan.a01` 한 개를 명시적 템플릿/설정 방식으로 읽는다. 50개 다른 사건은 기존 컴파일 방식이다. 원문 year.json은 보존하며 annual-config.json → build_annual_module.py → annual-bundle.json으로 생성한다. 기존 private0.5 저장과 신규 실행은 contractFingerprint가 다르며 자동 이전하지 않는다. 별도 성향 비교 메뉴의 INFP 새얀은 가상 설정 검토이고 정식 캐릭터 변경이 아니다. [구현 계약](docs/phase5/MODULAR_NARRATIVE_ARCHITECTURE.ko.md), [ADR](docs/phase5/ADR-005-configurable-event-graphs.md), [변경 이력](docs/phase5/CHANGELOG.md)을 따른다.
