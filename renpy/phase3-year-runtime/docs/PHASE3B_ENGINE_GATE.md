# Phase3B 새얀 연간 엔진 검증 결과

검증일: 2026-10-11 UTC. 결과: **내부 개발용 연간 후보 PASS**. 정식 제작 규칙 승인·공개 출시 승인은 별개이며 활성화하지 않았습니다.

## 구현된 범위

새얀 한 개 연간 이야기, 14 개 날짜, 51 사건, 전체 분기 대사 988 줄, 선택지 97 개를 별도 runtime catalog 로 연결했습니다. 공통활동·날짜창·선행사건·world prerequisite·명시 route milestone map·날짜별 공유예산·선택배역 stage binding·읽기전용 마감안내를 범용 catalog/reducer 에 확장했습니다. 루트별 함수를 따로 하드코딩하지 않았습니다. Lua 는 기존 독립 MVP 에 남아 있으며 두 연간 루트를 완료했다고 세지 않습니다.

원고 SHA256 `45a66a1c814b087c5f1601c58da076714fe6c7dd76d64677633c21264de9c0ad`의 원래 1379 개 사건 필드를 그대로 보존했습니다. line/choice ID, 텍스트, 조건, 효과, 순서를 조용히 바꾸지 않았습니다. 변환은 `TRANSFORMATION_MANIFEST.json`에 명시하며, 동일 입력의 컴파일 재실행 결과도 같았습니다.

## 승인 분리

- 시작값 QA0/30/40, 후보 비교 >80 / >=80 은 명명된 검수 프로필입니다. MBTI 는 자기소개 표시용이며 승인된 16 유형 초기값 계산이 아닙니다.
- 좁은 B 비교만 실행합니다: 호감 100+정체 규명 happy; 호감 100+유대 100+미규명 hidden; 그 외 bad. 원본 A/B 충돌은 해결한 것으로 표시하지 않습니다.
- MBTI 물리축,80 비교,정식 새얀 엔딩 정책은 사용자 결정 대기입니다.
- productionActivated=false, officialEndingsComplete=0 을 검사합니다. 인물의 정식 게임 배역 배정도 기존 범위를 확대하지 않았습니다.

## 실제 검증과 정확한 범위

| 구분 | 결과와 증거 |
|---|---|
| 독립 core/compiler |25 unittest methods,51,982 oracle/parity assertion evaluations,3,924 legal commands,7 representative fresh-start runs PASS. `INDEPENDENT_CORE_AUDIT.md` 및 `evidence/independent/` |
| 개발자 법적 경로 |70 fresh-start terminal paths,39,007 commands,262,347 counted assertions PASS. 초기 3 값×비교 2 개×결말 4 종의 24 cells,작성된 20 개 수치일정 포함. `evidence/PHASE3_LEGAL_PATHS.*` |
| 선택·조건·거절 |97 개 선택지 전부 합법 checkpoint 에서 사건완료까지의 suffix 로 검증.97 회 독립 연간완주라는 뜻이 아닙니다.113 conditional line IDs 를 관찰하고 82 개는 true/false 양쪽 검증.19 malformed catalogs,27 atomic rejection probes PASS |
| Python UI adapter |22 tests PASS. `evidence/presentation/checks.json` |
| 실제 source native |Ren'Py8.5.3.26051504,Linux,SDL dummy/software.15 test invocations/1,391 rpytest assertions PASS. fresh QA0/>80 의 716 개 실제 UI 입력으로 연간해피,10 개 save→process restart→load→첫입력 경계,route rollback,old Phase2 archive/손상/미래버전 거절,hidden/자발적조기종료 |
| 실제 native UI |5 test invocations/47 rpytest assertions PASS. 화자 ID/배역 소유,나인기·침입발화 text-only,reduced motion,keyboard/mouse,저장·불러오기·종료취소,error return,read-only guidance,터치 에뮬레이터,최초해금 snapshot 회상 |
| 한글 배치 |988 dialogue nodes×28/31/36pt=2,964 native render measurements.12 글자 이름 입력을 포함해 최대 183px,확장한 188px 본문공간 이내.두 폰트 누락 glyph0.실제 스크린샷 시각확인 |
| 최종 패키지 |PC/Linux+Windows 및 macOS archive 생성,CRC 와최종 32runtime source 파일 hash 일치,save/key/test/legacy source 제외 PASS. 실제 추출 PC Linux 실행파일에서 4 test invocations/3,232 rpytest assertions PASS: freshhappy,fresh 호감 100bad,fresh 후보 0early,합법 prefinale 저장에서 hidden |

위 수치는 중복 경로가 포함된 검증 묶음별 횟수입니다. 모든 연간 선택 조합을 전수 검증했다고 주장하지 않습니다. 정적 검사 횟수나 자동실행 벽시계 시간을 사람이 읽는 플레이시간으로 바꾸지 않습니다.

## 중요한 경계

최악 QA 초기값 0과 >80 증인은 10월 공통 시험 완료 직후 85입니다. 그날의 새얀 entry 보상과 활동보다 먼저 후보를 확인했습니다. 관계 활동 9회, 조사 3회, 나인기 활동 5회로 총 17회이며, 나머지 9회는 휴식입니다. 총 26개의 공유 자리를 사용합니다. 날짜별 예산은 2회, 마지막 날은 0회입니다. 취소와 상세보기는 자리를 만들거나 쓰지 않습니다.

세 번째 조사는 11월 15일 이후, 실제 현재 개입 관찰과 이전 두 조사 완료가 필요합니다. 조사 완료가 정체 공개를 강제하지 않습니다. 12월 설명을 끝낸 onComplete 전에는 새얀의 naingi_explained를 세우지 않습니다. 호감 100, 유대 부족, 미규명 조합의 bad에서도 실제로 쌓은 연애와 미래 약속을 보존합니다.

안내의 상한은 현재 호감과 지금 해금된 미사용 활동만으로 계산한 읽기 전용 낙관적 상한입니다. 공유 자리가 필요하고 미래 필수 보상은 제외합니다. 100 상한에서 소멸한 이전 보상을 마지막 -5의 복구 재원으로 계산하지 않습니다. 1월 17일 마감과 종장 0회 활동을 표시합니다.

네이티브 저장 경계 10개는 첫 선택 전/후, 가을 gate 전/후, 침입 화자 장면, 12월 설명 선택 전/완료 후, 최종 활동일, 종장 최종 선택 전, 결말입니다. 각각 실제 파일 저장 후 프로세스를 종료하고 재실행하여 동일 상태와 첫 입력을 확인했습니다. 회상은 최초 해금 회차의 snapshot을 읽고 다른 새 회차의 플래그로 빈 곳을 채우지 않았습니다. 분기 재합류 토큰, idempotence, atomic rollback, caller와 occurrence 검사를 유지합니다.

## 실제 한 경로에서 노출된 분량

최종 native transcript 기준입니다. 공백과 문장부호, 12글자 테스트 이름 치환을 포함합니다. 선택지 텍스트는 대사 문자수와 별도입니다. 사람의 읽기 시간은 측정하지 않았습니다.

| 경로 | 노출 대사 | 표시 입력 문자 | 선택한 선택지 |
|---|---:|---:|---:|
| QA 0 / >80, 해피 |584줄|28,218자|35개|
| 같은 합법 종장 저장, 히든 |578줄|27,865자|35개|
| QA 0 / >80, 호감 100 / 유대 0 / 미규명 bad |571줄|27,854자|35개|
| QA 0 / >80, 중립·활동 없음, 후보 0 조기 종료 |221줄|9,520자|12개|
| 자격이 있어도 자발적으로 거절 |415줄|19,666자|28개|

근거: `evidence/EXPOSED_READING_COUNTS.json`.

## 수정하고 다시 확인한 항목

독립 검수에서 찾은 잘못된 mandatory introduction 형식, ending availability 연결, 누락되거나 잘못된 ending.reason을 컴파일 또는 로드 전에 거절하도록 수정했습니다. 네이티브에서 확인한 첫날 null gap 오류, 36pt 긴 본문 넘침, 터치 키보드가 setup을 가리는 문제를 수정하고 다시 확인했습니다. 테스트 하네스의 결말 gallery 종료 context도 정리하여 실제 프로세스가 정상 종료됨을 확인했습니다. 실패 기록과 최종 재시험 결과를 구분해 보관했습니다.

Source-native 검증 이후 setup 입력 focus만 변경되었습니다. 해당 UI는 최종 native UI 검수와 최종 패키지 4개 경로에서 다시 확인했습니다. 저장, reducer, adapter, catalog는 같은 hash입니다. `evidence/final-source-parity.json`에 차이를 기록했습니다.

최종 패키지에서 choice_after 저장을 한 번 더 재시작하여 새얀의 실제 응답 화면을 확인했습니다. 이 추가 1개 testcase와 1개 rpytest assertion도 PASS입니다. 따라서 기본 gate 24회에 이 확인 1회를 더하면 총 25회의 native testcase 실행입니다. 원래 4개 패키지 경로와 추가 확인을 구분해 기록합니다.

## 미실행·보류

- 사람의 처음부터 끝까지 플레이, 읽기 시간, 재미와 감정 전달에 대한 사용자 검증: NOT_RUN
- 실제 Windows/macOS 실행, 물리 터치 기기, GPU와 오디오 하드웨어: NOT_RUN
- 정식 MBTI 축, 후보 비교, 엔딩 A/B 정책, 새 캐스팅과 정식 canon 승인: PENDING
- 외부 공개, Steam, GitHub 쓰기, 사용자 Mac/Drive 변경, Library 업로드: 수행하지 않음

기존 Phase2의 48개 game 파일 hash는 모두 기존 검증 manifest와 일치합니다. 원고와 기존 저장 원본도 유지했습니다. 새 자산이나 CG와 음성을 만들지 않고 기존 검증된 새얀 프레임, 배경, 음악, 폰트를 재사용했습니다.
