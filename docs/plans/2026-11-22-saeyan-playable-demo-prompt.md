# 목표 프롬프트 원문

터미널에서 새 세션을 열고, 아래 울타리 안을 첫 메시지로 그대로 붙인다. 한 글자도 고치지 않는다. 설명은 [2026-11-22-saeyan-playable-demo.md](2026-11-22-saeyan-playable-demo.md)에 있다.

```
새얀 1년을, 받은 사람이 처음부터 끝까지 플레이하는 데모로 만들어라. 화면은 이 게임 기획의 2D 대화 위에, 2026년에 아직 큰 연애 게임의 요소만 섞어라.

완료는 이 네 가지가 한 빌드에서 확인된 때다. 타이틀에서 새얀 1년이 열리고, 이미 있는 연도 사건 51개를 끝까지 걸을 수 있다. 답을 고르면 호감이 한 번만 바뀌고, 저장 뒤 다시 열면 같은 자리와 같은 호감이다. 10월 후보와 해피, 히든, 배드가 이미 있는 규칙으로 닿는다. 이 Mac에서 그 빌드를 직접 켜 시작, 답, 저장, 종료, 이어하기를 본다. 그 명령, 환경, 본 화면, 못 한 것을 docs/plans/2026-11-22-saeyan-playable-demo.md 맨 아래에 적는다. 검증 전에 통과라고 쓰지 마라. SDK 클릭만으로 설치 앱 실행이라고 쓰지 마라.

저장소는 /Users/yuminseog/loom_hq/miyeonsi 다. 원격은 https://github.com/aheyabaraya/miyeonsi 다. 앱 버전 문자열 0.6.1-private-development 와 config.save_directory 는 그대로 둬라. 공개 업로드, Steam, main 병합, 커밋, 원격 반영은 사용자가 그 세션에서 시키기 전에 하지 마라.

먼저 읽어라.
1. README.md
2. docs/internal/10-design-proposal-index.md 의 컨셉, 호감, 방 UI. 원본은 docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf 다. 인덱스와 원본이 다르면 PDF를 연다. PDF는 고치지 마라.
3. docs/DECISIONS.md 의 2026-10-20 표
4. docs/plans/2026-11-22-saeyan-playable-demo.md 전체
5. docs/plans/2026-11-20-shell-frame.md 의 2026-11-21 episode list
6. renpy/phase3-year-runtime/docs/SHELL_FRAME.md
7. renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md
8. renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md
9. renpy/phase3-year-runtime/docs/phase8/UX_CHANGE_MAP.md
10. renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md
11. renpy/phase3-year-runtime/docs/LICENSES.md 의 공개 전 문단
12. renpy/phase3-year-runtime/game/data/year.json
13. renpy/phase3-year-runtime/game/data/shell/saeyan-shell-table.json
14. renpy/phase3-year-runtime/game/shell_frame.py
15. renpy/phase3-year-runtime/game/shell_screens.rpy
16. renpy/phase3-year-runtime/game/screens.rpy 의 say, route_choice, history
17. renpy/phase3-year-runtime/game/p2_core.py 의 apply_effect
18. 화면 기준 그림 renpy/phase3-year-runtime/docs/phase8/gui/06-manual-choice-restored.png

기획에서 이번 데모가 가져오는 것. 이 게임은 2D 미연시다. 배경 일러스트 위에 사람이 있고, 글창과 선택이 그 앞에 있다. 대사는 클릭으로 넘긴다. 선택 결과는 +5, 0, -5이고 호감은 0에서 100이다. 걷는 이야기는 이미 만든 새얀 1년이다.

기획 16–17쪽의 히로인 16명 방, 퀘스트, 인벤토리는 이번 데모에 만들지 마라. 두 번째 히로인으로 루아를 올리지 마라. 나인기 유대 점수를 질문 칸에 새로 넣지 마라. 새 엔딩 문장을 짓지 마라.

이번 세션에서 이미 정해진 것.
year.json 의 events 51개가 새얀 1년이다. 첫 ID는 p3.common.prologue 이고 끝쪽에는 엔딩이 있다. saeyan-shell-table.json 의 51문항은 나중에 따로 만든 자리표시다. 첫 ID는 shell.ep.01 이고 문장은 자리표시 질문 1 이다. 숫자만 같고 내용은 다르다. 합치는 일이 급하다. 자리표시를 year.json 위에 덮어쓰지 마라. 원고 폴더 renpy/phase3-saeyan-year 를 지워 쓰지 마라. 소개로 보여 주는 질문은 몇 개여도 된다. 빌드 안에는 1년 전체가 있어야 한다. 앞만 자르는 일은 사용자가 끝을 집어서 말한 뒤에만 한다.
제목은 고르지 마라. 지금 창 이름을 유지한다.
그림과 글은 사용자가 친구에게 확인하고 의뢰해서 받은 것이다. 다시 묻지 마라. 그 말로 docs/DECISIONS.md 의 assetRights 를 고치지 마라.
달력, 저장 칸 수, 정체, 첫 히로인, 나인기 유대, 우클릭은 초안이다. 합치기 전에 사용자에게 잠그라고 묻지 마라.
잠긴 규칙은 그대로다. 10월 후보는 호감 80 이상이다. 해피는 호감 100이고 정체가 밝혀진 때다. 히든은 호감 100이고 나인기 유대 100이며 정체가 밝혀지지 않은 때다. 그 밖은 배드다. 순서는 해피, 히든, 배드다.

화면.
바닥은 이미 있는 연도 화면이다. screen say, screen route_choice, screen history. 기준 그림은 06-manual-choice-restored.png 다. 그 그림의 날짜, 오른쪽 번호 선택, 아래 메뉴를 유지한다. 왼쪽 아래 DEVELOPMENT QA, PRIVATE DEVELOPMENT, 서사 모듈 검토, QA 책장, 자리표시 껍데기 입구는 받은 사람 화면에서 빼라.
그 위에 2026-08-21 HostedGG 연애 게임 순위의 요소만 섞어라. 주소는 https://hostedgg.com/blog/best-romance-otome-gacha-games-2026 다. 한 게임의 화면 전체를 가져오지 마라. 그림, 대사, 음악 파일을 복사하지 마라.
러브앤딥스페이스는 1위다. 가져올 것은 말하는 사람이 화면의 주인공으로 크게 보이는 것이다. 3D, 전투, 뽑기 배너는 넣지 마라.
미해결의 사건부는 2위다. 가져올 것은 호감과 단서를 대화창에 붙이지 않고 수첩에서 보는 것이다. 카드 전투는 넣지 마라.
이케멘 빌런즈는 이케멘 시리즈의 현재 대표작이다. 가져올 것은 2D에서 이름과 대사가 읽히고, 선택이 큰 줄로 있는 것이다. 그 게임의 그림과 장식은 넣지 마라.
섞은 화면은 이렇게 읽힌다. 배경이 보인다. 말하는 사람은 글창 위에서 크다. 이름과 대사는 아래 글창이다. 선택은 오른쪽에 번호 있는 큰 줄이다. 호감과 단서는 수첩에 있다. 아래 메뉴는 수첩, 대화 기록, 저장, 불러오기, 자동, 건너뛰기, 메뉴다. 대화 기록은 최근 문장이 아래이고, 고른 답만 박스가 다르며, 닫아도 이야기가 나가지 않는다.
2026-11-21 셸 메인 룸은 넣지 마라. 호감 막대, 이야기 0/51, 다음은 N번째, 보라색 버튼, 별도의 고른 답 카드는 사용자가 거절했다. 그 화면은 로컬 브랜치 shell/saeyan-room-ui 에만 있고 커밋되지 않았다. 녹화 videos/shell-play.mp4 를 승인으로 쓰지 마라. 그 브랜치의 화면을 PR #5 에 넣지 마라. PR #5 https://github.com/aheyabaraya/miyeonsi/pull/5 는 에피소드 목록만 열려 있다. 병합하지 마라.
글꼴 조사를 다시 열지 마라. 대사는 고운바탕, 조작은 고운돋움이다.
토키메키 메모리얼, Love Plus, 아마가미, CLANNAD, Doki Doki Literature Club, 미스티 메신저 휴대폰 화면, Steam Dating Sim 태그 순위는 배치 근거로 쓰지 마라. docs/internal/70-research-dating-sim-play-flow.md 를 화면 지시로 따르지 마라. Our Life 캡처 파일은 저장소에 없다. docs/history 를 현재 구현인 것처럼 고치지 마라.

구현.
플레이어가 걷는 목록은 year.json 의 51사건이다. 자리표시 51문항은 두 번째 이야기가 되면 안 된다. 일을 시작하기 전에 두 ID 목록을 나란히 적고, 연도 문장인지 자리표시인지 표시해라. 숫자를 맞추려고 사건을 지우거나 질문을 복사하지 마라.
타이틀의 새얀 1년이 그 51사건을 읽게 해라. 자리표시 메인 룸은 받은 사람 입구에서 빼라.
질문과 답은 연도 사건이 가진 문장이다. 호감은 p2_core.apply_effect 만 바꾼다. 화면은 선택 ID만 돌려준다. 화면 파일에 점수 덧셈을 넣지 마라. 같은 선택의 재시도는 점수를 다시 주지 마라.
연도 저장과 shell-saeyan-1 을 한 칸으로 섞어 옛 저장을 깨지 마라. game/saves/shell-saeyan-1-LT1.save 는 105728바이트다. 지우지 마라. 테스트가 옮겼으면 끝나면 그 크기로 되돌려라.
이 작업과 관계없이 살아 있는 Ren'Py 는 종료하지 마라. 2026-11-22의 예는 PID 69783 이다. 그 번호가 이미 없으면 다른 프로세스를 찾아 죽이지 마라.
자리표시용 테스트가 실패한다는 이유로 거절된 메인 룸을 되살리지 마라. 테스트는 연도 화면과 1년 플레이에 맞춰라.
docs/handoff/ 의 기존 변경은 스테이지하지 마라.
docs/DECISIONS.md 는 고치지 마라.
미결 세 줄.md 의 세 문장, 80 이상 세 명 미만, 호감 100이면 히든, 80을 넘는 순간 엔딩은 구현하지 마라.
```
