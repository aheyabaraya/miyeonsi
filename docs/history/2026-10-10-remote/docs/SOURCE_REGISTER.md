# 엔지니어링 조사 출처 등록부

조회 기준: **2026-10-10 UTC**. 모두 문서 제공자·플랫폼·표준 작성 기관의 1차 자료다. 아래 날짜는 조회일이며 게시일로 해석하지 않는다. 변경 가능한 `latest` 문서는 엔진 선정·출시 준비 때 다시 확인한다. 출처 요약과 프로젝트에 추가한 제안을 분리했으며, 플랫폼 심사 통과나 법적 적합성을 보증하지 않는다.

이 목록은 ENGINEERING_STANDARDS.md와 RELEASE_CHECKLIST.md를 위해 직접 조회한 출처만 담는다. 게임 원안·캐스팅의 정본은 ARCHITECTURE.md의 원본 링크와 기준 커밋이다.

| ID | 공식 문서 · 조회일 | 문서가 직접 뒷받침하는 내용 | 이 프로젝트에 추가한 제안/적용 범위 |
|---|---|---|---|
| S01 | [Steam Onboarding](https://partner.steamgames.com/doc/gettingstarted/onboarding) · 2026-10-10 | 가입·권리 관련 조건, 첫 몇 작품의 앱 비용 납부 후 21일 대기와 Coming Soon 2주 안내 | 자산별 권리 증빙 목록 및 출시 계정의 실제 가능일 재확인. 21일은 이번 열람값이며 영구 고정 규정으로 보관하지 않음 |
| S02 | [Steam Review Process](https://partner.steamgames.com/doc/store/review_process) · 2026-10-10 | 출시 전 스토어/빌드 심사, 표기 OS·기능과 빌드의 일치, 실제 플레이 스크린샷, 통상 3–5영업일·최소 7영업일 여유 권고 | 심사 빌드와 내부 검수 buildID 일치, 일정 버퍼. 내부 테스트 계획 전체가 Steam 요구라는 뜻은 아님 |
| S03 | [Steamworks SDK](https://partner.steamgames.com/doc/sdk) · 2026-10-10 | SDK는 콘텐츠 업로드에 필요, 그 외 SDK 기능 선택 | 업적·클라우드·런타임 연동을 교체 가능한 어댑터로 둠 |
| S04 | [Steam Content Survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) · 2026-10-10 | 심사 전 설문, 성숙 콘텐츠 공개, 플레이어가 소비하는 사전 생성/실시간 생성 AI 콘텐츠 범위, 실시간 생성의 추가 보호조치 설명 | 실제 생성 자산·서사·번역의 사용 내역 관리. 캐릭터의 “AI 아이돌” 설정과 제작 도구 사용은 별개 |
| S05 | [Steam Accessibility Features](https://partner.steamgames.com/doc/accessibility_features) · 2026-10-10 | 접근성 기능의 정의와 권고; 키보드 전용·자기 속도 플레이·저장·낭독 등 | 지원한 기능만 표시하고 타이틀부터 엔딩까지 검수. 이 목록 전체를 구현해야 한다는 일반 출시 의무로 해석하지 않음 |
| S06 | [Steam Uploading to Steam](https://partner.steamgames.com/doc/sdk/uploading) · 2026-10-10 | SteamPipe, 빌드·디포, 테스트 브랜치와 이전 빌드 복귀 기능 | 새 설치·업데이트·저장 회귀를 특정 빌드로 검증하고 출시 증거 묶음 유지 |
| S07 | [GitHub: About Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage) · 2026-10-10 | Git에는 포인터, 실제 대용량 파일은 별도 저장; 서비스별 한도 | 바이너리 종류·비용을 보고 채택, 새 복제본에서 실물 자산 존재 확인 |
| S08 | [GitHub: Configuring Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/configuring-git-large-file-storage) · 2026-10-10 | 추적 패턴과 .gitattributes, 해당 파일 커밋 권고 | 프로젝트 단위 추적 정책. 기존 Git 이력의 재작성은 별도 작업·승인 없이 수행하지 않음 |
| S09 | [Ren’Py Developer Tools](https://www.renpy.org/doc/html/developer_tools.html) · 2026-10-10 | Lint는 잠재 오류 점검이며 충분한 실제 테스트를 대체하지 않음 | 어떤 엔진에서도 정적 검사와 플레이 검수를 따로 기록 |
| S10 | [Ren’Py Saving, Loading, and Rollback](https://www.renpy.org/doc/html/save_load_rollback.html) · 2026-10-10 | 버전 간 저장 호환 비보장, 문장 시작 기준 저장·로드, 되돌릴 수 있는 객체의 범위 | 엔진 선정 후 과거 저장 표본·중복 처리 기록·커서의 일관된 복원 검증. Ren’Py 채택 결정 아님 |
| S11 | [Ren’Py Python Statements](https://www.renpy.org/doc/html/python.html) · 2026-10-10 | 변경 변수의 default 사용 권고, define의 상수 성격, 외부 Python 객체의 rollback 차이 | 콘텐츠와 회차 상태를 구분하되 특정 문법은 엔진 확정 뒤 선택 |
| S12 | [Ren’Py Translation](https://www.renpy.org/doc/html/translation.html) · 2026-10-10 | 대사·UI·이미지/파일·언어별 스타일의 번역 기능 | 텍스트/자산 키·문맥·자리표시자 목록과 한국어 UI 검수 |
| S13 | [Unicode UAX #29: Text Segmentation](https://www.unicode.org/reports/tr29/) · 2026-10-10 | 확장 자소군과 한글 결합 자모 경계 규칙 | 타자 효과·입력 삭제·길이 제한에서 결합 음절 중간 절단 방지 검토 |
| S14 | [W3C: Requirements for Hangul Text Layout and Typography](https://www.w3.org/TR/klreq/) · 2026-10-10 | 한글 조판과 줄바꿈 참고. 현재 Group Note Draft, 확정 권고안 아님 | 엔진 화면에서 줄바꿈·문장부호·한영 혼용을 직접 확인. 초안을 Steam 규정으로 사용하지 않음 |
| S15 | [Microsoft Xbox Accessibility Guidelines](https://learn.microsoft.com/en-us/gaming/accessibility/guidelines) · 2026-10-10 | 게임 접근성 모범 사례; 법적 준수 검증표로 의도되지 않았음을 설명 | 접근성 설계·테스트의 참고 틀로 사용 |
| S16 | [Microsoft XAG 101: Text display](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101) · 2026-10-10 | 글자 크기·확대·언어 글리프·UI 전반 가독성 권고 | 한글 VN의 본문·선택지·저장 오류까지 최대 확대에서 검수 |
| S17 | [Microsoft XAG 105: Audio accessibility](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/105) · 2026-10-10 | 음향 종류별 독립 음량 등 권고 | 존재하는 BGM·효과음·음성 채널에 적용; 없는 음성 기능을 새로 의무화하지 않음 |
| S18 | [Microsoft XAG 107: Input](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/107) · 2026-10-10 | 다양한 입력과 제어 설정의 접근성 지침 | 필수 흐름의 키보드 단독 조작·포커스·뒤로 가기 검수 |
| S19 | [Microsoft XAG 116: Time limits](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/116) · 2026-10-10 | 시간 제약을 조절할 수 있도록 하는 지침 | 선택 시간 제한을 기본 설계에 넣지 않는 안, 수동/자동 대사 속도 분리 |
| S20 | [Hypothesis: Stateful tests](https://hypothesis.readthedocs.io/en/latest/stateful.html) · 2026-10-10 | 행동 순서 생성·사전 조건·매 단계 불변 조건 검사; 단순 테스트로 충분할 수도 있음 | 게임 명령 순서와 상태 불변 조건 테스트에 방법론만 적용. Python·Hypothesis 도입 의무 아님 |
| S21 | [Steam Cloud](https://partner.steamgames.com/doc/features/cloud) · 2026-10-10 | 파일 동기화, Auto-Cloud/API 선택, 기기별 설정 제외 권고, 사용자의 Cloud 해제 가능 | 로컬 회차 무결성을 우선하고 충돌한 서사 상태를 수치 최대값으로 합치지 않는 정책 |
| S22 | [Open Source Initiative: MIT License](https://opensource.org/license/mit) · 2026-10-10 | MIT 허가문의 저작권·허가문 포함 조건 | 개별 구성요소의 실제 라이선스를 기록하는 예. 모든 자산이 MIT라는 뜻 아님 |
| S23 | [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) · 2026-10-10 | 비밀·민감 정보의 로그 제외/보호, 안전한 전송과 접근 통제, 로그 실패의 영향 제한 | 원격 분석 미채택 기본안, 최소 진단 필드·보관·동의 절차 설계. 특정 국가 법률에 대한 결론 아님 |
| S24 | [Steam Release Process](https://partner.steamgames.com/doc/store/releasing) · 2026-10-10 | 심사 승인과 실제 출시 절차, 출시 담당 계정의 권한 | 업로드·승인·출시를 다른 상태로 기록하고 실제 출시 전 담당자 확인 |

## 해석 및 검증 한계

- Steam 온보딩 문서의 간략 심사 기간 안내와 상세 Review Process의 영업일 안내는 표현이 다르다. 일정은 상세 심사 문서와 실제 앱 대시보드로 다시 확인한다.
- Steam 가입·세금·은행 정보, 실제 파트너 계정 상태, 앱의 출시 가능일은 조회하지 않았다. 결제·약관 수락·스토어 공개·빌드 업로드도 수행하지 않았다.
- 그래프 도달성, 16개 배역 독립성, 저장 버전 네 종류, 커버리지 분모, 자산 원장 필드는 해당 공식 문서가 이 게임에 강제하는 규칙이 아니라 ARCHITECTURE.md를 구체화한 제안이다.
- 한국 시장 등 판매 지역의 심의·등급·개인정보·저작권 절차를 이 목록만으로 충족했다고 판단하지 않는다. 지역을 확정하면 해당 기관의 최신 절차를 별도로 확인한다.
