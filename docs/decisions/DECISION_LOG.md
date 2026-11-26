# Decision Log

이 저장소의 제품·구현·문서 권위 결정만 적는다. HQ 회사 운영 로그가 아니다.

형식: 날짜, 결정, 이유, 근거, 아직 열린 것.

## 2026-09-15 — 저장소를 `miyeonsi`로 두고 문서 허브를 연다

- **결정:** GitHub `aheyabaraya/miyeonsi` (private)가 이 게임의 문서·이후 구현 소유 저장소다.
- **이유:** 폴더 이름 그대로 올리라는 요청. 기획 원본을 모아 가며 만든다.
- **근거:** 로컬 경로 `/Users/yuminseog/aheyabaraya_hq_root/miyeonsi`, 원격 `https://github.com/aheyabaraya/miyeonsi`
- **열림:** 엔진, 공개 여부, 스토어 페이지 이름

## 2026-09-15 — 문서 체계는 AHEYA 방법을 따르고 내용은 가져오지 않는다

- **결정:** 허브(`docs/README`, `CORE`, `INDEX`) + 원본 보존 + 권위 순서 + 내부 번호 파일 + 결정 로그 + 핸드오프를 쓴다. AHEYA 제품·Trust·역할·하니스 파일은 복사하지 않는다.
- **이유:** 문서 모아 가며 개발하던 큰 맥락은 같고, 이 레포는 게임이다.
- **근거:** 아카이브된 AHEYA `docs` 허브, `DOC_GOVERNANCE`, working method 5단계. 이 저장소 `AGENTS.md`.
- **열림:** 구현 폴더 레이아웃은 엔진이 정해진 뒤

## 2026-09-15 — 첫 기획 원본을 정본으로 받는다

- **결정:** `docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf`를 현재 기획 정본으로 둔다. 작업 인덱스는 `docs/internal/10-design-proposal-index.md`다. 인덱스는 원본을 대체하지 않는다.
- **이유:** 제작자 공동기획자 기획서 20쪽이 들어온 유일한 게임 문서다.
- **근거:** 해시 `1345726471fd2dfc49a78f34400eedc95307e993958ec60ad6259e79327aa548`, [sources/MANIFEST.md](../sources/MANIFEST.md)
- **열림:** `캠퍼스로망` vs `두근두근 새내기` 스토어 제목. 나인기 눈 색. 16명 히로인 시트. 14쪽 색표 전 칸 이관

## 2026-10-10 — 설계·스킬 통합과 Ren’Py PC 데모

- **결정:** 사용자 확인에 따라 `aheyabaraya/miyeonsi` 새 개발 브랜치에서 개발 설계·스킬을 통합하고 Ren’Py PC 데모를 만든다.
- **이유:** 전체 구조에 맞춘 실제 플레이 초안 요청과 Steam 목표에 맞춘 PC 데모 승인.
- **근거:** [현재 결정 U08–U10](../DECISIONS.md), [ADR-0001](../adr/0001-renpy-pc-demo.md).
- **좁은 예외:** 기존 창작 멤버 이미지·프로필을 출처와 함께 이 게임에 참조·사용한다. IDOL 원본 수정이나 관계없는 코드·스키마 반입은 제외한다.
- **보존:** 2026-09-15 원본·결정·내부 인덱스와 `docs/sources/**`를 변경하지 않는다.
- **열림:** 최종 배역 배치, 미정 수치, 전체 루트 대본, 목표 OS 지원과 Steam 검증. 병합·공개 배포는 이번 범위가 아니다.

## 2026-10-20 — 0.6.1에 이미 있는 규칙과 루트 결정 문서를 맞춘다

- **결정:** D01(호감 80 이상), 궁합표 축(플레이어 행·상대 열)과 복원된 256칸, D02·D03(`approved-narrow-B`)을 결정됨으로 옮긴다. 기록일은 2026-10-18, 승인 참조는 `Sentinel_31b10954fb1481918b01c46dc8650972`다. ADAPT-D07·ADAPT-TIME·ADAPT-BOND와 D08의 새얀 우선 플레이는 작업용 각색으로 두고 min 승인을 기다린다. D06·D10·cast.14–16·cast.01–13 확인·제목·나인기 눈 색·연령 등급·자산 상업 권리는 열린 상태로 둔다. `productionActivated=false`와 공식 엔딩 0은 유지한다.
- **이유:** 루트 `docs/DECISIONS.md`와 `docs/DESIGN.md` 15절이 2026-10-10의 미결 표를 그대로 두고, 런타임은 세 규칙을 이미 적용하고 있었다. 문서가 승인된 규칙을 다시 제안처럼 보이게 했다.
- **근거:** `renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md`, `game/data/narrative/approved-rules.json`, `game/narrative_rules.py`, `game/narrative_loader.py`. 각색의 이름은 `renpy/phase3-saeyan-year/docs/04_REVIEW_GATE.md`에 이미 있었다. 대기열은 `docs/plans/2026-10-20-min-decision-queue.md`.
- **정본 위치:** 현재 결정은 루트 `docs/DECISIONS.md`다. `docs/history/2026-10-10-remote/docs/DECISIONS.md`는 같은 날짜의 스냅샷이라 수정하지 않는다. 루트 `AGENTS.md`는 스냅샷만 가리키고 있었고, 이번 기록에서 정본과 스냅샷을 문장으로 나눈다. 활성 내부 인덱스는 루트 `docs/internal/PROJECT_INDEX.md`다. `AGENTS.md`가 가리키는 `docs/history/.../docs/internal/PROJECT_INDEX.md`는 스냅샷이다.
- **같이 하지 않은 일:** 게임 코드·JSON·이미지·폰트·`docs/sources/**`는 바꾸지 않았다. 핸드북 DOCX는 재생성하지 않았다. `content.json`의 `playable` 불일치는 고치지 않고 결정 문서에만 적었다. 그 파일은 런타임 로더가 읽지 않고 빌드 분류에서 제외된다.
- **열림:** 대기열의 각색·배역·제목·눈 색·등급·권리·D06·D08·D10. 저장 호환은 이 문서 작업으로 바뀌지 않는다.

## 2026-11-22 — 개발 변경은 명세·요구·아키텍처를 같은 PR에서 갱신한다

- **결정:** 개발·엔지니어링 변경이 있으면 기능명세/요구사항/아키텍처 문서도 항상 같은 PR에서 함께 갱신한다. 저장소 경로는 `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`이고, `docs/ARCHITECTURE_FLOW.md`가 있으면 아키텍처 문서에 포함한다.
- **이유:** min이 2026-11-22에 저장소 규칙으로 정했다. 기존 문장은 관련 문서를 같은 작업 묶음에서 갱신하라고만 했고, 기능명세·요구사항·아키텍처와 같은 PR을 지목하지 않았다.
- **근거:** 루트 `AGENTS.md`, `docs/INDEX.md`, `docs/PROJECT_GOVERNANCE.md` 3절, `.github/pull_request_template.md`, `.agents/skills/game-project-maintenance/SKILL.md`.
- **같이 하지 않은 일:** 위 경로의 명세·요구사항·흐름 문서는 이 결정이 만들지 않는다. 게임 코드·데이터는 바꾸지 않았다.
- **열림:** 기능명세·요구사항 파일은 별도 PR이 둔다. `docs/ARCHITECTURE_FLOW.md`는 이 시점의 `main`에 없다.

## 2026-11-22 — PR #5·#6·#7·#8만 main에 반영한다

- **결정:** 소유자 min이 2026-11-22 15:08 KST에 열린 PR #5, #6, #7, #8만 main에 병합하라고 지시했다. 공개 배포와 Steam은 그 지시에 없다. 다른 브랜치(`dev/phase8-0.6.1-20261020`, `dev/playable-member-draft-20261010`, `utaha/decisions-sync-0.6.1`)는 지우지 않는다.
- **이유:** 그 전까지 데모 PR 본문과 프로젝트 맥락은 main 병합을 하지 않는다고 적혀 있었다. 이번 지시는 그 네 PR에 한정해 그 금지를 걷는다.
- **근거:** 같은 날 지시. PR #7은 `140ce52`로 먼저 main에 들어갔다. PR #8의 명세는 `424f592`로 `shell/saeyan-playable-demo`에 들어갔다. main을 그 브랜치에 병합할 때 충돌은 `docs/INDEX.md`와 `docs/plans/2026-11-22-saeyan-playable-demo.md`뿐이었다.
- **같이 하지 않은 일:** 게임 코드, `year.json`, 세이브, 글꼴 바이트는 충돌 해결에서 고르지 않았다. 데모 계획의 검증 기록은 데모 브랜치 쪽을 남겼다. 위 2026-11-22 규칙 절의 「명세 파일은 이 결정이 만들지 않는다」는 그 결정 시점의 사실로 둔다. 파일은 PR #8이 만들었고, 이 병합이 규칙 문장과 같은 트리에 둔다.
- **열림:** 공개 배포, Steam, `docs/ARCHITECTURE_FLOW.md`. 위 세 개발 브랜치를 main에 넣을지는 이 결정이 닫지 않는다.

## 2026-11-26 — 협업 사이트는 장별 표시 자료와 Supabase 변경함을 쓴다

- **결정:** Founder는 로그인 없는 Vercel 협업 사이트, Supabase DB, 공개 번들에서 원본 Python 코드·규칙 제거, 개발자에게 변경만 전달, 장별 설계도 갱신을 요청했다. v1의 GitHub 저장 함수·Pyodide·웹 게임 미리보기 배포 경로는 [ADR-0004](../adr/0004-supabase-collab-change-store.md)로 대체한다.
- **이유:** 비개발자가 단순한 장별 시제품에서 제안하면서도 게임 정본과 규칙은 로컬 개발 경계에 남겨야 한다.
- **근거:** 2026-11-26 커맨더를 통한 Founder 요청, [협업 사이트 v2 설계](../design/collab-tool/README.md).
- **실행 경계:** 이번 브랜치는 로컬 구현·문서·커밋만 한다. Supabase 적용, Vercel 배포, 실제 송수신, PR 공개·병합은 수행하지 않았다.
