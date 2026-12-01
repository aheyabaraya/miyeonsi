# 두근두근 새내기 · 현재 상태 (2026-11-24)

기획서 「두근두근 새내기」를 Ren'Py PC 게임으로 만드는 저장소다. 목표는 Steam 출시이고, 지금은 비공개 개발 후보다.

- **최신 (2026-12-01):** 새 대사 생성 틀(PR #69~#81: 카드 → 히로인 × 사건 대사 → 검토 한 번이 편집·감정 판정까지)과 협업 사이트 노드 그래프(#78)가 `main`에 들어갔다. 7월·모아 대사 103줄이 Founder 승인을 기다린다. 다음 일은 [2026-12-01 핸드오프](docs/handoff/2026-12-01-generation-frame.md).
- **플레이 가능한 것:** 타이틀 → 이름·MBTI 입력 → 새얀 한 명의 연간 본편(14개 날짜, 51개 사건) → 10월 후보 판정 → 엔딩 → 회상. 시작 버튼 이름이 「새얀 1년」이다.
- **`main`에 있는 것:** PR #10(Q1~Q3 선택 기억), #11(51사건 연속 검사), #12(캠퍼스 VN 화면 개편)가 2026-11-23에 병합됐다(`ddde144`). PR12 화면은 실제 Ren'Py로 띄워 확인한 기록이 아직 없다.
- **아직 없는 것:** 기획서의 기숙사 방 허브, 히로인 16명, 퀘스트, 인벤토리, 미니게임, 성우 음성.
- **게임 코드:** `renpy/phase3-year-runtime/`. 원고와 재생성 입력: `renpy/phase3-saeyan-year/`.

처음 읽는 순서는 [AGENTS.md](AGENTS.md) 「읽을 순서」다. 낯선 이름은 [용어집](docs/GLOSSARY.md)을 본다. 이 아래는 단계별 기록이며 위 요약이 최신이다.

## (기록) 2026-10-20 저장소 반영 대상 정정

사용자가 기존 비공개 `aheyabaraya/miyeonsi` 저장소 사용을 확인했다. 새 저장소를 만들지 않고 기존 이력을 보존한 개발 브랜치에 Phase8 / 앱 0.6.1을 반영한다. 아래 새 전용 저장소 또는 loomhq-miyeonsi-game 대상 설명은 과거 준비 기록이며 현재 업로드 대상으로 해석하지 않는다. main 병합·공개 배포·Steam 출시는 이번 작업에 포함하지 않는다.

# Phase8 / 앱0.6.1 읽기·저장 UX 검토

공식 게임의 실제 플레이 관찰을 바탕으로 시작 설정, 도움말, 속도 미리보기, 최근 대화와 자동 저장 접근을 개선했습니다. [관찰과 변경 연결](renpy/phase3-year-runtime/docs/phase8/UX_CHANGE_MAP.md), [실제 참고 플레이 기록](renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md)을 봅니다. 최신 검증 상태는 evidence/phase8 및 phase8-independent 보고서로 구분합니다. 아래 Phase7/6 기록은 이력입니다.

# Phase7 / 앱 0.6.0 현재 개발 검토

최신 개발 작업은 `renpy/phase3-year-runtime`입니다. [전체51사건 그래프·승인 규칙·저장 정책](renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md), [루아3날짜/4사건](renpy/phase3-year-runtime/docs/phase7/LUA_SLICE.md)을 기준으로 봅니다. 기존Phase6가져오기 설명은 아래 역사 기록입니다. 이 작업본 생성은 원격 업로드/공개/Steam 출시를 의미하지 않습니다.

현재 네이티브 검증 범위와 제한은 [Phase7 QA](renpy/phase3-year-runtime/docs/phase7/NATIVE_QA.md)를 봅니다. 새얀51사건 전체의 그래프 이행과 루아3날짜/4사건을 포함합니다.

# 아래는 Phase6 가져오기 당시의 역사 기록

새얀 한 개 연간 루트와 MBTI/config 기반 서사 모듈을 개발하는 Ren’Py PC 게임 소스입니다. **새 저장소 가져오기 준비본**이며 GitHub 업로드 성공 여부는 실제 원격 커밋으로 확인합니다. 공개 배포·Steam 출시가 아닙니다.

## Phase6 당시 구현 · 2026-10-18

- 새얀 연간 개발 원고:14개 날짜,51사건,97선택지. 13명/16유형 전체 루트 완성 아님.
- 상황별 시작·대화·선택·활동 UI와 밝은 캠퍼스 배경. 눈깜박임·호흡·절제한 입 움직임.
- 실제 사진 활동1개가 명시적 template/config 노드 연결로 이행했으며 나머지50사건은 기존 구조. 별도 ENFP/가상 INFP 검토에서 분기→재합류→선택 기억을 확인. 인물 고유 서사 전체를 MBTI 하나로 자동 생성하지 않음.
- 최신 입 모션 수정은 Phase6. 이전 Phase5 영상/패키지는 입 모션 기준 최신 아님.

## 폴더

| 위치 | 역할 |
|---|---|
| `renpy/phase3-year-runtime/game/` | 실제 게임, 중앙 상태 처리, 화면·모션, 역할별 서사 모듈 |
| `renpy/phase3-year-runtime/game/data/narrative/` | MBTI/캐릭터 설정, 템플릿, 그래프 실행 데이터 |
| `renpy/phase3-year-runtime/tests/` | Python 및 엔진 회귀 테스트 |
| `renpy/phase3-year-runtime/docs/` | 현재 설계·출처·권리·검수 |
| `renpy/phase3-year-runtime/evidence/` | 버전별 실제 검증 로그와 결과 |
| `renpy/phase3-saeyan-year/` | 고정된 원고·계약 및 재생성 입력 |
| `.agents/skills/` | 서사 설계·집필·저장·QA·유지관리 공통 스킬 |
| `docs/history/` | 과거 저장소 문서 스냅샷; 현재 구현 상태로 해석 금지 |

## 실행 및 검사

Ren’Py8.5.3.26051504를 공식 배포처에서 별도로 준비합니다. SDK는 포함하지 않습니다.

```sh
cd renpy/phase3-year-runtime
/path/to/renpy-8.5.3-sdk/renpy.sh "$PWD"
python tests/phase5/test_modular_graph.py
python tests/phase5/test_annual_module.py
python tests/phase3/test_year_paths.py
```

게임 실행 데이터는 runtime 폴더 안에 있습니다. 연간 원고 재생성에는 형제 phase3-saeyan-year 폴더가 필요합니다. 설정 변경과 빌드는 [현재 모듈 설계](renpy/phase3-year-runtime/docs/phase5/MODULAR_NARRATIVE_ARCHITECTURE.ko.md)를 따릅니다. [그래프 데이터](renpy/phase3-year-runtime/docs/phase5/runtime-graph.json)는1081노드/1088연결을 기록합니다.

## 검증과 한계

- [Phase5 실제 엔진 검수](renpy/phase3-year-runtime/docs/PHASE5_NATIVE_QA.md):Linux 연간18건/3270assertions, UI·모듈12건, 추출 PC 패키지 Linux5건 PASS.
- [최신 Phase6 모션 검수](renpy/phase3-year-runtime/evidence/phase6/native/README.md):네이티브5건과 회귀2건 PASS, [최신 패키지 Linux4건 PASS](renpy/phase3-year-runtime/evidence/phase6/native/package-proof.json).
- 물리 창 크기 변경 BLOCKED. Windows/macOS 실제 실행·서명·공증, 물리 컨트롤러·오디오·GPU 검증 NOT_RUN.
- 이전 private 저장은 자동 이전하지 않으며 원본 슬롯을 보존하고 불일치를 거절합니다.
- MBTI 궁합표 축·80점 경계·엔딩A/B 및 상업 권리는 미확정. 개발 가설과 최종 게임 규칙을 구별합니다.
- SDK, 설치 패키지, 사용자 저장, 캐시, 외부 참고 게임 스크린샷은 가져오지 않습니다. 사용 자산의 [라이선스·권리 범위](renpy/phase3-year-runtime/docs/LICENSES.md)를 확인하세요.

개발 진입은 [문서 인덱스](docs/INDEX.md), 작업 규칙은 [AGENTS.md](AGENTS.md)입니다. 2026-11-22 코드 기준 기능 상태는 [docs/specs/FUNCTIONAL_SPEC.md](docs/specs/FUNCTIONAL_SPEC.md)입니다. 그 파일의 게임 코드 기준 커밋은 `000d25f`입니다. 아래 Phase6 절의 미확정 문장은 당시 기록입니다.

## 2026-11-23 · PR12 로컬 개발 진입

PC 우선 / Ren'Py 유지 / 향후 Steam 목표. 가장 최신 리디자인 작업은 PR12 `ui/pr12-campus-vn-redesign`이다. 이 절을 쓸 때는 미병합이었고, 같은 날 PR10·11과 함께 `main`에 병합됐다(`ddde144`). 의존성: [PR10](https://github.com/aheyabaraya/miyeonsi/pull/10) → [PR11](https://github.com/aheyabaraya/miyeonsi/pull/11) → [PR12](https://github.com/aheyabaraya/miyeonsi/pull/12). **전체 로컬 개발 절차와 실제 테스트·스크린샷 체크리스트**는 [2026-11-23 핸드오프](docs/handoff/2026-11-23-pr12-local-handoff.md), [다음 PR 계획](docs/plans/2026-11-23-pc-vn-roadmap.md), [UI 참조 스펙](docs/design/PR12_UI_SPEC.md)에서 확인한다. 예제 레이아웃 캡처는 실제 엔진 실행 증거가 아니다. 새로 설치한 SDK는 커밋하지 않는다.
