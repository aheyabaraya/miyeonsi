# 현재 맥락 (2026-11-24)

현재 상태 요약은 [README.md](README.md) 맨 위 절이다. 대상 저장소는 기존 비공개 `aheyabaraya/miyeonsi`이며, 아래에 나오는 새 저장소 `loomhq-miyeonsi-game`은 과거 준비 계획이다. 규칙 상태의 정본은 [docs/DECISIONS.md](docs/DECISIONS.md), 다음 작업 순서는 [로드맵](docs/plans/2026-11-23-pc-vn-roadmap.md), 이름 뜻은 [용어집](docs/GLOSSARY.md)이다. 아래 절들은 단계별 기록이다.

## (기록) 2026-10-20 저장소 반영 대상 정정

사용자가 기존 비공개 `aheyabaraya/miyeonsi` 저장소 사용을 확인했다. 새 저장소를 만들지 않고 기존 이력을 보존한 개발 브랜치에 Phase8 / 앱 0.6.1을 반영한다. 아래 새 전용 저장소 또는 loomhq-miyeonsi-game 대상 설명은 과거 준비 기록이며 현재 업로드 대상으로 해석하지 않는다. main 병합·공개 배포·Steam 출시는 이번 작업에 포함하지 않는다.

# Phase7 최신 상태

현재 별도 작업본은 새얀 51사건 모듈화, 루아 3날짜/4사건 재사용, 승인 규칙 3개와 QA를 진행한 개발 검토본입니다. 상세 정본은 renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md입니다. 아래 Phase6 상태는 가져오기 이력으로 보존합니다.

2026-10-20 규칙 상태의 정본은 [docs/DECISIONS.md](docs/DECISIONS.md)다. 결정된 것은 D01(80 이상), 궁합표 축과 복원 256칸, D02·D03 `approved-narrow-B`다. 기록일 2026-10-18, 승인 참조 `Sentinel_31b10954fb1481918b01c46dc8650972`. ADAPT-D07·ADAPT-TIME·ADAPT-BOND와 새얀을 먼저 플레이하는 현재 경로는 작업용 각색이다. min 승인 대기열은 [docs/plans/2026-10-20-min-decision-queue.md](docs/plans/2026-10-20-min-decision-queue.md)다.

# 현재 프로젝트 맥락

2026-10-18 Phase6 소스를 새 전용 private 저장소에 정리하는 가져오기 준비본입니다. 예정 대상은 aheyabaraya/loomhq-miyeonsi-game이며 생성·업로드 완료를 뜻하지 않습니다. 기존 aheyabaraya/miyeonsi는 기획/과거 문서 출처로만 남고 이번 작업으로 refs를 변경하지 않습니다.

현재 범위·검증은 [README](README.md), 최신 모듈 설계와 검수는 [문서 인덱스](docs/INDEX.md)를 따릅니다. 이전 문서는 docs/history에서 역사 자료로 보존합니다. Drive·사용자 Mac·다른 프로젝트는 접근하지 않습니다. 인물 자산의 기존 출처와 rights flags를 유지합니다.

공식 엔딩 0, productionActivated=false. 궁합표 축은 2026-10-18에 승인됐고, 그 승인은 정식 배역 확정이나 출시 승인이 아니다. QA 초기값 0/30/40과 `gt`는 개발 비교 입력으로 남아 있다. 개발/콘텐츠/저장/규칙 버전과 실제 검사 대상을 구분합니다.
