# 상황별 UI · 모듈 그래프 네이티브 검수

2026-10-18. 실제 Ren'Py 8.5.3.26051504 / Linux / SDL dummy / software renderer에서 실행했다. 이 문서는 현재 개발 후보의 실행 증거이며 정식 출시 승인이 아니다.

## 엔진 출처

- 공식 릴리스: https://www.renpy.org/release/8.5.3
- SDK: https://www.renpy.org/dl/8.5.3/renpy-8.5.3-sdk.tar.bz2
- 공식 체크섬: https://www.renpy.org/dl/8.5.3/checksums.txt
- 다운로드 SHA256: `eb0a9be7f0fb13632fe25ceade9a8bed5a1b4d6b6e83bd19eeeb29e1a1bb4a45`, 대조 일치.
- 사용자 설치 승인 후 클라우드에 설치했다. 사용자 컴퓨터/드라이브는 사용하지 않았다.

## 실제 확인한 범위

- 시작 화면, 가까운 대화 구도, 화자 구분, 우측 선택지, 활동 목록, 한글 28/31/36px 및 최대 이름 길이의 스크롤.
- 키보드 선택, 마우스 선택, 선택 중복 명령 거절, 저장/불러오기 정확한 상태 일치, 선택과 루트 경계의 되돌리기.
- 입력을 누른 상태에서 선택지를 활성화하지 않는 게이트: 네이티브 함수에 SDL 키/마우스 상태를 모사한 검사. 실제 물리 키보드 장치의 장기 누름 검사는 아니다.
- 새얀 연간 원고의 `p3.saeyan.a01` 사진 활동을 새 회차부터 정상 입력으로 도달·실행했다. 기존 일자, 대사/선택 ID, 비용, 효과와 활동 복귀가 유지된다.
- 개발용 모듈 검토 메뉴에서 같은 `try_now` 선택이 ENFP 기준 `active`, INFP 가설 `reflect`로 분기한다. 두 경로는 `join`에 재합류하고 앞선 선택을 반영한 `callback_now`를 지나 종료한다.
- INFP는 **새얀의 가설 설정 비교**이며 정식 MBTI 변경이나 루아 연간 루트 완성이 아니다. 이 검토는 저장과 해금을 만들지 않는다. 종료/취소 후 기존 연간 저장 파일 SHA, 해금, 읽음 기록과 연간 카탈로그가 유지됨을 검사했다.
- 이전 카탈로그로 생성한 실제 네이티브 저장의 불러오기를 거절하며 원본 파일과 현재 회차를 보존한다. 자동 마이그레이션은 제공하지 않는다.
- 기존 두 인물 배치 스크린샷은 별도의 QA fixture다. Lua 자산은 런타임 배포에서 제외되며 정식 두 인물 연간 장면을 입증하지 않는다.

## 모션 영상

`native-motion-verified.mp4`는 실제 엔진 렌더링을 시간 순서대로 캡처한 약 6초 무음 영상이다. 82프레임을 약5.85초에 기록했으며 실제 렌더 계측144개에서 눈깜박임3개, 말하는 입모양의 켜짐/꺼짐과 미세한 호흡을 확인했다. 인코딩30fps는 프레임 반복이며 생성형 프레임 보간을 사용하지 않았다.

처음 캡처 타이머는 화면을 갱신해 애니메이션 시계를 반복 초기화했다. QA recorder에 `_update_screens=False`를 지정하고 눈깜박임·입모양 검증을 추가해 다시 기록했다. 이 문제는 녹화 계측에만 해당하며 정적 화면 캡처와 제품 모션 구현은 바꾸지 않았다. 초기 영상 대신 `verified` 영상을 사용한다.

## 분명한 검증 한계

- 물리 창 크기 변경: **BLOCKED**. SDL dummy에서960×540/1280×720 요청 후에도 실제 표면이1600×900이다. Xorg dummy 드라이버는 존재하지만 클라우드 샌드박스에서 Unix display socket 생성이 제한되었고 정식 확장 실행도 환경 오류로 실패했다. 스크린샷 크기 조절로 실제 resize PASS를 대체하지 않는다.
- Windows/macOS: 패키지 생성만 수행. 해당 OS 실행, 서명·공증, 설치 보안 경고, 실제 오디오/하드웨어 GPU/컨트롤러/터치는 **NOT_RUN**.
- 본편의 모든 배경을 새로 디자인한 것은 아니다. 캠퍼스 배경만 새 원본으로 교체했고 방/도서관 등 기존 배경은 남는다.
- MBTI 축,80 임계 비교,엔딩 A/B 결정 및 상업 권리·Steam 출시는 별도 미확정이다.

## 재현

테스트는 제품 game 폴더를 임시 스냅샷으로 복사하고 QA 파일을 그 사본에만 넣는다. HOME/저장 폴더도 격리한다. `run_native.py`의 `--legacy-save PATH`에는 실제 이전 빌드 네이티브 저장을 입력한다. 테스트용 저장은 배포하지 않는다.

```sh
python tests/phase3/native/run_native.py . --runner /approved/renpy.sh \
 --out /tmp/final-ui-new --legacy-save /verified/old-native.save \
 --cases tests/phase3/native_common.rpy tests/phase3/native_ui.rpy \
 tests/phase4/native_situational.rpy tests/phase4/native_review.rpy \
 tests/phase4/native_capture.rpy tests/phase4/native_annual_capture.rpy \
 --tests p4_native_title p4_native_compositions p4_native_text_scroll \
 p4_native_choice_agenda_save p4_native_input_gate p3_native_ui_motion \
 p5_native_review_enfp p5_native_review_infp p5_native_review_cancel \
 p4_native_motion_capture p4_native_resize p5_native_annual_photo_capture \
 p5_native_legacy_save_rejection
```

원시 로그·파일 해시·결과는 `evidence/phase5-native/`를 참조한다. 원시 runner의 종료코드0과 실제 물리 resize 성공은 다르므로 `ui-consolidated.json`의 BLOCKED 및 상세 보고서를 함께 읽는다. 최초 실패는 원인과 수정 후 재검증을 남겼으며 숨기지 않는다.

연간 회귀 묶음은 아래처럼 **같은 출력 디렉터리 안에서 각 testcase를 별도 엔진 프로세스로** 실행한다. 첫 정상 경로가 실제 저장을 쓰고 다음10개가 종료 후 다시 불러온다.

```sh
python tests/phase3/native/run_native.py . --runner /approved/renpy.sh \
 --out /tmp/final-annual-new --timeout 600 --legacy-save /verified/old-native.save \
 --cases tests/phase3/native_common.rpy tests/phase3/native_paths.rpy \
 tests/phase3/native_ui.rpy tests/phase3/native_integrity.rpy \
 --tests p3_native_full_happy p3_load_choice_before p3_load_choice_after \
 p3_load_prelock p3_load_postlock p3_load_intruder p3_load_repair_before \
 p3_load_repair_after p3_load_last_activity p3_load_prefinale p3_load_result \
 p3_native_ui_first_unlock_replay p3_native_route_rollback \
 p3_native_save_isolation p3_native_hidden p3_native_decline \
 p3_native_romance100_bad p3_native_early_close
```

트레이스 생성기는 현재 연간 모듈 로더를 사용하고 선택 입력 게이트가 열린 뒤 클릭하도록 생성한다. 생성 결과의 명령·노드 ID와 실제 엔진 상태를 매 단계 비교한다. 테스트 내 긴 이름을 실제 플레이의 고정 이름으로 쓰지 않으며 전달용 사진 활동 캡처는 `새내기`/기본31px로 별도 실행했다.

## 최종 결과

- 연간 네이티브 회귀: 18/18 PASS (정상·배드·조기 종료의 새 회차, 숨김·거절 대안,10개 프로세스 재시작 저장,회상·롤백·손상 저장 검수).
- UI/모듈/문자/모션/이전 저장: 12 PASS, 물리 resize1 BLOCKED.
- 전달용 타이틀·사진 활동: 2/2 PASS.
- 추출된 PC 패키지의 Linux 런타임: 5/5 PASS.
- 동적 카탈로그 대사로 구성되므로 Ren’Py lint의 정적 dialogue block 수는 실제 대사량이 아니다.
