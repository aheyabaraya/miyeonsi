# 미연시 다음 계획: 껍데기, 점수표, 실행 파일, 연결 지도

## 2026-11-21 episode list

This section is the episode-list pull request. It does not change `docs/DECISIONS.md`. The Korean sections below are the 2026-11-20 plan. Where they say one episode is three questions, this section replaces that shape.

Play length stays inside the existing 51 Saeyan year events. One episode is one question with three answers. The list length lives in data. The initial list has 51 rows. A later edit can remove or insert rows without an engine change.

October stays the locked candidate gate, and the ending stays approved-narrow-B. Those two are the next two pull requests, in this order: October, then the ending judgment. They are not this pull request.

For the later ending pull request, a Ninegi bond change will be a score on the chosen answer, limited to the bond amounts `p2_core` already allows: -10, -5, 0, 5, and 10. That field is not implemented in this pull request.

The shell door stays `새얀 메인 룸`. The title's Saeyan one-year door stays. Shell saves stay on `shell-saeyan-1`. The 51 rows may be short Korean placeholders. They do not paste the year-event prose, and `year.json` stays 51 events.

기획자 대화의 큰 틀을 다음 작업으로 잡는다. 시스템을 먼저 닫고, 점수는 나중에 내용과 따로 조절하고, PC에서 더블클릭으로 켜지게 묶고, 그 연결을 로컬 노트 지도로 본다. 새얀 51개 사건 원고는 지우지 않는다. 잠긴 엔딩 규칙 세 줄은 이 계획에서 코드로 바꾸지 않는다.

## 지금 위치

앱은 `0.6.1-private-development`, `main` `5198d112`이다. 호감은 0에서 100, 선택은 +5, 0, -5, 10월 후보는 80 이상이다. 엔딩은 `approved-narrow-B`이다. 돌아가는 1년은 새얀 한 명이고, 루아는 만남 네 번이다. 사건은 끝나면 달력으로 돌아온다. 그 달력은 메인 룸이 아니다.

없는 것은 호감이 보이는 메인 룸, 빈 질문 컴포넌트, 점수를 대사와 따로 고치는 표, 사람이 보는 연결 지도이다. 실행 파일 묶음은 Ren'Py 패키지로 이미 만든 적이 있다. Linux 검수 기록은 있고, Mac 묶음은 검사만 했고 그 세션에서 Mac 실행은 하지 않았다. Windows 실행 기록은 없다.

## 게임이라서 웹과 다르게 지킬 것

웹은 요청마다 페이지를 다시 만들어도 된다. 이 게임은 한 판의 기록이 남고, 같은 선택이면 같은 결과가 나와야 이어하기와 버그 재현이 된다. Riot 기록은 화면 픽셀까지 같게 만드는 일이 아니라, 플레이에 쓰는 상태만 결정적으로 두는 쪽을 골랐다. 여기서도 그 범위다. 호감, 날짜, 선택, 엔딩은 `RunState`만 바꾸고, 눈 깜박임 같은 장식은 저장과 분리한다.

콘텐츠는 코드 분기가 아니라 데이터다. 질문 문구와 +5, 0, -5는 다른 칸이다. 나중에 16명으로 복사할 때 점수를 대사 파일 안에서 찾지 않게 한다. Glenn Fiedler가 정리한 고정 시간 간격은 물리 게임용이다. 이 작품은 클릭으로 진행하므로 프레임 시뮬레이션을 새로 만들지 않는다. Ren'Py 화면 루프를 유지한다.

저장 ID를 바꾸면 옛 세이브가 깨진다. 웹 새로고침으로 덮지 않는다. 껍데기를 추가할 때 세이브 이름과 이야기 지문은 그대로 두고, 새 경로는 새 저장 칸으로 연다. 배포는 서버 배포가 아니다. Ren'Py 8.5.3 SDK의 distribute가 Windows 실행 파일, Mac 앱, Linux 묶음을 만든다. SDK는 저장소 밖에 둔다. 묶음을 만들었다고 그 OS에서 켠 것은 아니다.

## 하지 않는 일

MBTI 행동 사례를 먼저 조사하지 않는다. 80점 초과를 3명 미만으로 막는 일, 100점이면 히든이 열리는 일, 80점을 넘는 순간 엔딩이 시작하는 일은 `docs/DECISIONS.md`를 고치기 전에는 구현하지 않는다. 곡 파이프와 영상 공장은 이 계획에 넣지 않는다. 새얀 연간 원고를 질문 세 개로 다시 쓰지 않는다.

## 만드는 순서

### 1. 로컬 연결 지도

`miyeonsi/docs/frame-map/`에 마크다운 노트를 둔다. 옵시디언이 여는 폴더이고, 위키 링크로 서로를 가리킨다. 별도 서버나 데이터베이스는 만들지 않는다.

노트는 이 연결만 담는다.

- 메인 룸에서 호감을 보고 에피소드로 들어간다.
- 에피소드의 질문 하나가 +5, 0, -5 중 하나를 기록에 보낸다.
- 기록이 점수를 반영하고 메인 룸으로 돌아온다.
- 10월 경계와 엔딩은 지금 잠긴 규칙으로 적고, 대화의 세 줄은 미결 노트로 분리한다.
- 새얀 연간 51사건은 이미 있는 내용 노트로 두고, 껍데기 노트와 선을 긋되 같은 노드로 합치지 않는다.

각 노트 상단에 상태 한 줄을 둔다. 있음, 만들 차례, 미결. 그록봇은 `docs/FRAME_STATUS.md`와 이 폴더를 같이 읽는다.

### 2. 점수표

에피소드 데이터에 대사와 점수를 다른 칸으로 둔다. 질문에는 보기 세 개, 각 보기의 점수, 어느 호감에 더할지가 있다. 허용 점수는 +5, 0, -5만이다. 0 미만과 100 초과는 지금처럼 자른다. 조절 화면은 만들지 않는다. 표를 고치고 게임을 다시 켜면 반영되면 된다. 새얀 연간의 기존 효과 칸은 이 단계에서 이사하지 않는다.

### 3. 메인 룸과 에피소드 하나

한 명, 새얀만 보인다. 메인 룸에 이름, 호감, 저장, 에피소드 시작이 있다. 에피소드 모양은 위 2026-11-21 episode list를 따른다. 한 칸은 질문 하나이고, 답 하나를 고르면 점수표대로 반영하고 메인 룸으로 돌아온다. 기존 타이틀의 새얀 1년 입구는 남겨 둔다. 껍데기는 그 옆의 새 입구다. 16명 목록, 퀘스트, 가방은 넣지 않는다.

### 4. 실행 파일

Ren'Py 8.5.3 distribute로 Windows, Mac, Linux 묶음을 만든다. 저장소 안에 SDK를 복사하지 않는다. 만든 묶음은 기존처럼 `dist/`에 두고, 어느 OS에서 실제로 켰는지를 기록한다. 켜 보지 않은 OS는 완료로 적지 않는다.

### 5. 그 다음

한 명 껍데기가 메인 룸, 질문, 복귀, 저장, 실행 파일까지 되면, 같은 표를 두 번째 사람에게 복사한다. 첫 후보는 루아다. 빈 세 자리는 비운다. 새얀 14일 원고를 이 컴포넌트로 옮기는 일은 그 복사가 된 뒤에 별도 계획으로 연다.

## 검수

껍데기 테스트는 질문 하나의 점수가 0과 100에서 잘리는지, 더 짧은 목록과 더 긴 목록이 엔진 수정 없이 열리는지, 저장 뒤 메인 룸 호감이 같은지, 새얀 1년 기존 저장이 그대로 열리는지다. 패키지는 기존 Linux 패키지 절차를 따르고, Mac과 Windows는 실행 여부를 따로 적는다.
