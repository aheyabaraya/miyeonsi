# Phase7 개발 검토본

새얀 연간51사건 전체를 명시적 노드 템플릿으로 이행했습니다. 기존 대사/선택/보상은 보존했고, 루아는 별도3날짜·4사건 슬라이스입니다. 전체13명 연간 완성판이 아닙니다.

- [최신 구조·규칙·저장 정책](docs/phase7/ARCHITECTURE.ko.md)
- [루아 집필/설정 재사용](docs/phase7/LUA_SLICE.md)
- [실제 실행 그래프](docs/phase7/runtime-graph.json)
- [변경 이력](docs/phase7/CHANGELOG.md)

플레이어행/상대열,80이상 진입,좁은B 엔딩은 사용자 승인 완료입니다. 공개/Steam 출시와 모든 콘텐츠 검수는 별도입니다. 아래 Phase5/0.5 내용은 이전 단계의 이력으로 보존합니다.

# 새얀 연간 개발 후보 0.5.0

> 2026-10-20 상태 표식. 이 절의 「QA 초기값 0/30/40」, 「후보 비교 >80/≥80을 새 게임에서 선택」, 「엔딩 A/B 미결정」, 「정식 MBTI 축·80점 경계·새얀 정식 엔딩은 사용자 결정 대기」는 0.5.0 당시 문장이다. 2026-10-18 이후 정상 플레이는 승인된 256칸 축, 80 이상(`gte`), `approved-narrow-B`를 쓴다. 문장은 당시 기록으로 둔다. 정본은 저장소 루트 `docs/DECISIONS.md`다.

클라우드 내부 검증용, 새얀 **한 개 연간 이야기**입니다. 2024-02-23부터 2025-02-14까지 14개 날짜, 51사건, 전체 분기 대사 988줄, 선택지 97개입니다. Lua 연간 이야기는 이 후보에 합치지 않았으며 기존 Phase1 MVP로 독립 보존됩니다.

## 승인과 실행 범위

- 완성 원고의 독립 서사·정적 검수 PASS를 바탕으로 개발용 엔진에 연결했습니다.
- 초기 호감 QA 값 0/30/40, 후보 비교 >80/≥80을 새 게임에서 명시적으로 선택합니다. 실제 16개 MBTI 초기값을 승인·구현했다는 뜻이 아닙니다.
- 엔딩은 좁은 B 비교용입니다: 호감100+정체 규명→happy, 호감100+유대100+미규명→hidden, 그 외→bad. 원본 A/B 충돌은 미결정입니다.
- 정식 MBTI 축, 80점 경계, 새얀 정식 엔딩 규칙은 사용자 결정 대기입니다. productionActivated=false, officialEndingsComplete=0을 검증기가 강제합니다.
- 외부 배포·공개·Steam·원격 저장소 쓰기·사용자 Mac/Drive 작업은 하지 않았습니다.

## 정본과 재현

- 원고: `../phase3-saeyan-year/data/saeyan-year.draft.json` (읽기 전용)
- 변환: `python scripts/compile_year.py`
- 실행 카탈로그: `game/data/year.json`
- 변환 증명: `docs/TRANSFORMATION_MANIFEST.json`
- reducer: `game/p2_core.py` (이 파일 이름은 이전 구조의 계승이며 버전은 별도 Phase3)
- 실제 검증 결과: `evidence/` 아래 보고서. 파일이 없거나 NOT_RUN이면 미실행이며 계획은 통과 증거가 아닙니다.

고유 저장 폴더와 schema/content/rules/cast/build 버전을 사용합니다. Phase1/2 저장은 자동 이전하지 않습니다. 원본 슬롯을 보존하고 불일치를 안내합니다. 회상은 최초 해금 회차의 저장된 조건·선택에만 연결됩니다.

## Phase 5: 실제 사건의 설정 기반 그래프 이행 (2026-10-18)

- 정상 게임은 `game/narrative_loader.py`의 annual loader로 `p3.saeyan.a01` 실제 활동을 템플릿/config에서 읽습니다. 원래 기본 설정의 대사·보상·날짜·선택 ID는 보존했습니다. 나머지 50사건은 기존 방식입니다.
- `game/data/narrative/annual-config.json`에서 인물별 설정을 바꾸고 `python scripts/build_annual_module.py`로 bundle을 다시 생성합니다. 캐릭터 ID와 MBTI는 별도입니다.
- 별도 개발 검토 메뉴에서 같은 템플릿의 ENFP/가상 INFP 설정과 재합류 후 선택 기억을 비교합니다. 13명 전체 완성이나 루아 연간 루트 추가가 아닙니다.
- 새 catalog fingerprint 때문에 이전 private0.5 저장은 자동 이전하지 않습니다. 원본 슬롯을 유지하고 새 게임을 시작합니다. 현재 빌드끼리의 저장/복원은 별도 검증합니다.
- 실행용 데이터/모듈은 이 폴더 안에 있습니다. 원래 연간 원고를 다시 생성하려면 형제 `phase3-saeyan-year/` 폴더가 필요합니다. 단독 실행과 원고 재생성 의존성을 혼동하지 않습니다.
- `python tests/phase5/test_modular_graph.py`, `python tests/phase5/test_annual_module.py`, `python tests/phase3/test_year_paths.py`로 Python 검증을 재현합니다. 실제 엔진 검수는 별도 native 보고서를 봅니다. Linux 검증을 Windows/macOS 실기기 검증으로 표현하지 않습니다.
- 상세 역할 분리, 연결도, 우선순위, 유지보수, 저장 정책: [모듈 서사 설계](docs/phase5/MODULAR_NARRATIVE_ARCHITECTURE.ko.md).
