# 2026-11-22 목표: 새얀 1년을 플레이할 수 있는 데모로 잇기

Domain: flow
Type: plan
Status: supporting
Audience: internal
Owner: design
Last reviewed: 2026-11-22
Depends on: `docs/DECISIONS.md`, `docs/plans/2026-11-20-shell-frame.md`, `renpy/phase3-year-runtime/game/data/year.json`, `renpy/phase3-year-runtime/game/data/shell/saeyan-shell-table.json`
Supersedes: none

이 파일은 결정 정본이 아니다. `docs/DECISIONS.md`를 고치지 않는다. 2026-11-22 사용자가 이 세션에서 말한 다음 작업이다. 붙이는 프롬프트 원문은 [2026-11-22-saeyan-playable-demo-prompt.md](2026-11-22-saeyan-playable-demo-prompt.md)다. 프롬프트를 옮길 때는 그 원문을 그대로 복사한다.

## 사용자가 2026-11-22에 정한 것

새얀의 1년은 이미 만들어져 있다. 날짜 14개, 카탈로그 사건 51개다. 실행 파일은 `renpy/phase3-year-runtime/game/data/year.json`이다. 사건 ID는 `p3.common.*`, `p3.saeyan.*`, `p3.naingi.*`, `p3.investigate.*`, 엔딩 넷을 포함한다. 테스트 `tests/shell/test_shell_frame.py`가 카탈로그 사건 51개와 원본 `events` 51개를 확인한다.

그 뒤에 만든 51개 질문은 그 1년이 아니다. `game/data/shell/saeyan-shell-table.json`의 `shell.saeyan.episodes`는 질문마다 `자리표시 질문 N. 어떻게 답할까?`이고, 답은 `따뜻하게 답한다` / `고개만 끄덕인다` / `대답 없이 지나간다`다. 점수는 +5, 0, -5뿐이다. 같은 숫자 51을 맞추려고 따로 쌓은 목록이다. 연간 원고를 베낀 것이 아니다.

사용자는 이 둘을 합치는 일이 급하다고 말했다. 데모는 받은 사람에게 이 게임이 무엇인지, 어떻게 플레이하는지, 어떤 내용이 있는지를 보여 주면 된다. 공개 화면에 질문 51개를 다 넣을 필요는 없다. 다만 목표는 앞부분 몇 개만이 아니라 플레이할 수 있는 전체 데모이고, 이미 있는 1년으로 바로 해도 된다고 말했다.

제목은 이번 목표에서 고르지 않는다. 창 이름은 지금 문자열을 유지한다.

그림과 글의 권리는 사용자가 2026-11-22에 이렇게 말했다. 친구에게 확인하고 의뢰해서 받은 것이므로 데모를 그 이유로 멈추지 않는다. 이 문장이 `docs/DECISIONS.md`의 `assetRights` 행을 고치지는 않는다. 공개 업로드와 Steam 제출은 이 목표에 포함하지 않는다. 사용자가 따로 말하기 전에는 하지 않는다.

2026-11-22에 이 파일의 사건 배열과 셸 표를 다시 세었다. `year.json`의 `events`는 51개다. 첫 ID는 `p3.common.prologue`, 끝쪽에는 `p3.saeyan.ending.bad`와 `p3.common.ending.early_close`가 있다. 셸 표의 `episodes`도 51개다. 첫 ID는 `shell.ep.01`이고 문장은 `자리표시 질문 1. 어떻게 답할까?`다.

## 이 세션에서 이미 말한 것

아래는 2026-11-22 이전 대화에서 사용자가 이미 듣고, 고치고, 방향을 바꾼 내용이다. 다음 작업은 이것을 다시 묻거나 다시 조사하는 데서 시작하지 않는다.

플레이 가능한 새얀 1년은 `year.json`에 있다. 그 뒤에 PR #5로 연 것은 질문 칸 51개의 껍데기다. 질문마다 답은 세 개이고, 고르면 호감이 +5, 0, -5로 한 번 들어가며, 메인 룸으로 돌아온다. 그 51칸의 문장은 연간 원고가 아니다. 사용자는 이 껍데기를 1년과 따로 만든 것이냐고 물었고, 맞다. 합치는 일이 먼저다.

그 전에 나온 공개 데모 설명에는 사용자 결정이 세 칸 있었다. 2026-11-22에 사용자가 이렇게 닫았다.

- 어디까지 자를지. 소개로 보여 주는 질문은 몇 개여도 된다. 만드는 데모는 이미 있는 1년 전체를 플레이할 수 있는 쪽이다. 바로 해도 된다고 말했다. 끝을 사용자가 집어서 말하기 전에는 앞부분만 남기지 않는다.
- 창 제목. 상관없다. `두근두근 새내기`와 `캠퍼스로망` 중 하나를 이번 작업에서 고르지 않는다.
- 그림과 글의 권리. 친구에게 확인하고 의뢰해서 받은 것이다. 다시 확인을 요구하지 않는다.

기반이 끝났다고 말한 적은 없다. 질문 칸 기계는 열린 PR 안에 있고 문장은 자리표시다. 10월 후보, 엔딩 판정, 나인기 유대, 실제 대사, 두 번째 사람, 거절된 화면은 그 껍데기에 들어 있지 않다. 10월과 엔딩 규칙은 연도 쪽에 이미 있다. 껍데기 뒤에 빈 화면을 새로 만드는 일이 급하지 않다. 합친 뒤 그 규칙에 플레이가 닿는지만 본다.

결정 문서의 남은 칸은 초안이다. 코드를 멈추는 자물쇠가 아니다. 각 칸의 1번을 고르면 코드는 그대로다. 이번 합치기 전에 사용자에게 다시 잠그라고 묻지 않는다.

- 달력. 코드는 2024-02-23부터 2025-02-14까지, 날짜 14개, 방과 후 칸 둘이다. 승인 기록은 없다.
- 저장 칸. 수동 6, 자동 3, 퀵 4라는 초안이다. 자동 칸은 저장 버튼의 대상이 아니다.
- 정체. 단서와 관찰이 모일 때만 `identity_revealed`가 선다. 조사 완료만으로 열리지 않는다. 이 뜻풀이는 아직 승인 문장이 아니다.
- 첫 히로인. 지금 기본으로 걷는 길은 새얀 `cast.01`이다. 새얀을 첫 히로인으로 승인했다는 기록은 없다.
- 나인기 유대. 시작 0, 변화는 -10, -5, 0, 5, 10만 허용한다는 초안이다. 셸 질문에 유대 칸을 새로 넣지 않는다.
- 우클릭으로 선택 셋을 연다는 기획은 아직 승인되지 않았다. 0.6.1은 선택을 화면에 바로 보여 준다.
- `미결 세 줄.md`의 세 문장(80 이상 세 명 미만, 호감 100이면 히든, 80을 넘는 순간 엔딩)은 `docs/DECISIONS.md`가 바뀌기 전에는 구현하지 않는다.

잠긴 규칙은 그대로다. 10월 후보는 호감 80 이상이다. 79는 밖, 80과 81은 안이다. 해피는 호감 100이고 정체가 밝혀진 때다. 히든은 호감 100이고 나인기 유대 100이며 정체가 밝혀지지 않은 때다. 그 밖은 배드다. 순서는 해피, 히든, 배드다. `productionActivated`는 false이고 `officialEndingsComplete`는 0이다. 이 세 규칙의 승인은 공개, Steam, 전체 배역, 자산 권리의 승인이 아니다.

화면 이야기는 사용자가 이미 거절했다. 2026-11-21에 만든 셸 메인 룸은 이름, `이야기 n / 51`, 호감 막대, `다음은 N번째 이야기예요`, 보라색 버튼, 별도의 고른 답 카드다. 사용자는 그 디자인이 나쁘고, 레퍼런스 말을 듣지 않았다고 했다. 그 화면의 녹화는 세션 영상 `videos/shell-play.mp4`다. 녹화는 그 화면이 approved라는 뜻이 아니다. 글꼴은 그 작업에서 고운바탕(대사)과 고운돋움(조작)으로 넣었다. 파일은 `game/fonts/GowunBatang-Regular.ttf`, `GowunDodum-Regular.ttf`이고 SIL OFL 1.1이다. 이 합치기에서 글꼴 조사를 다시 열지 않는다. 연도 화면의 기본 서체가 이미 그 둘이면 그 상태를 유지한다.

인기 작품을 다시 찾으라는 말도 2026-11-22에 나왔다. 확인 결과는 아래 화면 절에 있다. `docs/internal/70-research-dating-sim-play-flow.md`로 다시 돌아가지 않는다.

저장소 상태도 이 세션의 사실이다.

- 브랜치는 로컬 `shell/saeyan-room-ui`다. PR #5의 에피소드 목록 커밋 위에 있다. PR은 열려 있고 병합되지 않았다. 주소는 https://github.com/aheyabaraya/miyeonsi/pull/5 다.
- 거절된 화면, 셸 테스트, 고운 글꼴, 이 목표 문서는 그 브랜치의 커밋되지 않은 변화다. 거절된 화면을 PR #5에 넣지 않는다.
- `docs/handoff/`의 기존 변경은 스테이지하지 않는다.
- `game/saves/shell-saeyan-1-LT1.save`는 105,728바이트다. 지우지 않는다. 테스트가 치워 두었다면 같은 크기로 되돌린다.
- 2026-11-22에 이 작업과 따로 살아 있던 Ren'Py는 PID 69783, `test shell_play`였다. 그 프로세스가 아직 있으면 죽이지 않는다. 번호가 이미 없으면 다른 Ren'Py를 찾아 종료하지 않는다.
- 앱 버전 문자열은 `0.6.1-private-development`다. 이 목표만으로 올리지 않는다.
- 원격 push, PR 병합, 공개 업로드, Steam은 사용자가 그 문장으로 시키기 전에는 하지 않는다. 이 문서를 쓴 것만으로 그 작업을 시작하지 않는다.

## 기획과 이번 세션을 같이 보는 법

2026-11-22 추가 검토. 그 시점의 프롬프트는 이번 세션에서 말한 합치기, 전체 플레이, 제목, 권리, 거절한 화면은 읽게 되어 있었다. 기획서 인덱스는 읽을 목록에 없었다. 그래서 다음 세션이 데이터만 붙이고, 이 게임이 어떤 미연시인지는 기획에서 확인하지 않을 수 있었다. 읽을 목록에 인덱스를 넣었다.

기획 원본은 [docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf](../sources/공동기획자_창작게임_기획서_두근두근새내기.pdf)다. 쪽 안내는 [docs/internal/10-design-proposal-index.md](../internal/10-design-proposal-index.md)다. 인덱스와 원본이 다르면 PDF를 연다. PDF 바이트는 고치지 않는다.

이번 데모가 기획에서 가져오는 것.

- 2D 미연시다. 배경 일러스트 위에 사람이 있고, 대화창과 선택창이 그 앞에 있다. 실사와 3D를 기본 화면으로 두지 않는다.
- 플레이는 클릭으로 대사를 넘기고, 선택은 화면에 나온다. 선택 결과는 기획의 +5, 0, -5이고 호감은 0에서 100이다. 이미 잠긴 10월과 엔딩 규칙은 결정 문서를 따른다.
- 걷는 이야기는 이미 만든 새얀 1년이다. 자리표시 51문항이 그 이야기를 대신하지 않는다.

이번 데모가 기획 16–17쪽을 통째로 만들지 않는 것. 그 쪽은 히로인 16명의 방, 퀘스트, 인벤토리, 장소 이동 허브다. 이번 세션은 데모를 새얀 1년 플레이로 잡았다. 그 허브는 이 데모의 일이 아니다. 기획에 있다고 해서 이번 빌드에 넣지 않는다.

## 화면

2026-11-22에 사용자는 이렇게 말했다. 레퍼런스 화면을 요소별로 섞어 만들고, 기준은 되도록 최신 작품으로 한다. 한 작품의 화면 전체를 가져오면 그 작품이 된다. 요소를 나눠 우리 기획 위에 얹는 것이 이번 지시다. 그림, 대사, 음악, 장식 파일을 저장소에 복사하지 않는다.

바닥은 두 개다.

- 기획서의 2D 대화. 배경이 보이고, 사람이 그 위에 있고, 글창이 앞에 있다.
- 이미 있는 연도 화면. `game/screens.rpy`의 `screen say`, `screen route_choice`, `screen history`. 받아 둔 그림은 `renpy/phase3-year-runtime/docs/phase8/gui/06-manual-choice-restored.png`다. 그 그림에는 날짜, 나인기와 새내기 표시, 오른쪽의 번호 있는 선택, 아래의 수첩·대화 기록·저장·불러오기가 있다. 왼쪽 아래 `DEVELOPMENT QA`는 받은 사람 화면에서 뺀다.

2026년 8월 21일 HostedGG 순위(Jessy Roman, 그 날짜에 아직 서비스 중인 연애 게임)에서 요소만 가져온다. 순위 글 주소는 https://hostedgg.com/blog/best-romance-otome-gacha-games-2026 다.

- 러브앤딥스페이스. 그 글의 1위다. 2024년 1월 출시 이후 이용자 8천만 명 이상으로 적혀 있고, 2026년에도 규모가 가장 크다. 가져올 요소는 말하는 사람이 화면의 주인공으로 크게 보이는 것이다. 3D 카메라, 전투, 뽑기 배너, 기억 카드는 넣지 않는다.
- 미해결의 사건부. 그 글의 2위다. 2026년 8월에 5주년 이벤트를 돌린다. 가져올 요소는 연애와 단서를 한 화면에 붙이지 않고, 단서와 호감은 따로 연 수첩에서 보는 것이다. 카드 전투와 법정 퍼즐은 넣지 않는다.
- 이케멘 빌런즈. 그 글의 5위이고, 이케멘 시리즈 현재 대표작으로 적혀 있다. 시리즈 이용자는 3,500만 명대다. 가져올 요소는 2D에서 이름과 대사가 크게 읽히고, 선택이 얇은 링크가 아니라 큰 줄로 있는 것이다. 그 게임의 그림과 동화풍 장식은 넣지 않는다.

섞은 뒤의 우리 화면은 이렇게 읽힌다. 배경은 그대로 보인다. 말하는 사람은 글창 위, 화면에서 크게 보인다. 이름과 대사는 아래 글창에서 읽힌다. 선택은 오른쪽에 번호 있는 큰 줄로 바로 나온다. 호감 숫자와 단서는 수첩에 있다. 아래 메뉴는 수첩, 대화 기록, 저장, 불러오기, 자동, 건너뛰기, 메뉴다. 대화 기록은 최근 문장이 아래에 있고, 고른 답만 박스가 다르며, 닫아도 이야기가 나가지 않는다.

2026-11-21에 셸용으로 그린 메인 룸은 이 섞기에 넣지 않는다. 호감 막대, `이야기 0 / 51`, `다음은 N번째 이야기예요`, 보라색 버튼, 별도의 고른 답 카드는 사용자가 거절한 화면이다. 로컬 브랜치 `shell/saeyan-room-ui`에만 있고 커밋되지 않았다.

오래된 비교는 최신 기준으로 쓰지 않는다. `docs/internal/70-research-dating-sim-play-flow.md`의 토키메키 메모리얼, Love Plus, 아마가미, CLANNAD는 2026-11-21에 새로 쓴 글이고 사용자가 거절했다. Doki Doki Literature Club과 미스티 메신저는 2017년과 2016년 작품이다. 미스티 메신저는 위 2026년 글의 7위지만 화면이 휴대폰 대화라서 우리 글창에 섞지 않는다. Steam Dating Sim 태그 순위는 농장 게임이 섞이므로 쓰지 않는다. Our Life 플레이 기록이 가리키는 캡처 파일은 저장소에 없다.

## 합칠 때 지킬 것

1. 플레이어가 걷는 이야기는 `year.json`의 51사건이다. 자리표시 51문항은 두 번째 이야기가 되면 안 된다.
2. `year.json` 바이트를 자리표시 문장으로 덮어쓰지 않는다. 원고 쪽 `renpy/phase3-saeyan-year`를 지워 쓰지 않는다.
3. 호감은 `p2_core.apply_effect`만 바꾼다. 화면은 선택 ID만 돌려준다. 화면 파일에 점수 덧셈을 넣지 않는다.
4. 연도 저장과 셸 저장을 한 칸으로 섞어 옛 저장을 깨지 않는다. 셸 칸 이름은 `shell-saeyan-1`이다. 메인 룸이 아닌 중간 질문에서 저장한 칸은 이어하기가 거절된다. 기존 `game/saves/shell-saeyan-1-LT1.save`는 105,728바이트, 2026-11-21 01:19 파일이다. 지우지 않는다.
5. 10월 후보와 엔딩 판정은 연도 쪽에 이미 있다. 규칙 문장은 D01, D02, D03이다. 자리표시 목록 뒤에 빈 엔딩 화면을 새로 만들지 않는다. 데모가 그 규칙을 플레이로 통과하는지를 확인한다.
6. 앱 버전 문자열 `0.6.1-private-development`와 `config.save_directory`는 이 목표만으로 올리지 않는다.
7. 개발자 문은 받은 사람 화면에서 뺀다. 서사 모듈 검토, QA 책장, `PRIVATE DEVELOPMENT`, 자리표시 껍데기 입구.
8. 공개 업로드, Steam, `main` 병합, PR 병합은 사용자가 그 문장으로 시키기 전에는 하지 않는다. PR #5 https://github.com/aheyabaraya/miyeonsi/pull/5 는 에피소드 목록 커밋만 열려 있다. 자리표시 UI를 그 PR에 넣지 않는다.
9. `docs/handoff/`의 기존 변경은 스테이지하지 않는다.

## 이 프롬프트가 열 문서

순서대로 연다.

1. [README.md](../../README.md)
2. [docs/internal/10-design-proposal-index.md](../internal/10-design-proposal-index.md) 의 컨셉, 호감, 방 UI. 원본은 [기획서 PDF](../sources/공동기획자_창작게임_기획서_두근두근새내기.pdf)다. 인덱스와 다르면 PDF를 연다. 이번 데모가 가져오는 것과 16–17쪽 허브를 미루는 것은 이 목표 문서의 「기획과 이번 세션을 같이 보는 법」을 따른다.
3. [docs/DECISIONS.md](../DECISIONS.md) 의 2026-10-20 표. 달력, 저장, 정체, 유대, 제목은 초안인 채로 둔다. 이번 목표의 승인 대상이 아니다.
4. [docs/plans/2026-11-20-shell-frame.md](2026-11-20-shell-frame.md) 의 2026-11-21 episode list. 질문 하나, 답 세 개, 점수와 문장 분리, 목록 길이는 데이터. 자리표시를 본문으로 유지하라는 문장보다 이 파일의 사용자 결정이 우선이다.
5. [renpy/phase3-year-runtime/docs/SHELL_FRAME.md](../../renpy/phase3-year-runtime/docs/SHELL_FRAME.md)
6. [renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md](../../renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md)
7. [renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md](../../renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md) 와 [UX_CHANGE_MAP.md](../../renpy/phase3-year-runtime/docs/phase8/UX_CHANGE_MAP.md)
8. [renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md](../../renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md)
9. [renpy/phase3-year-runtime/docs/LICENSES.md](../../renpy/phase3-year-runtime/docs/LICENSES.md) 의 공개 전 문단. 권리 확인을 다시 사용자에게 묻지 않는다.
10. 코드 `game/data/year.json`, `game/data/shell/saeyan-shell-table.json`, `game/shell_frame.py`, `game/shell_screens.rpy`, `game/screens.rpy`의 say / route_choice / history, `game/p2_core.py`의 `apply_effect`.

따르지 말 것.

- `docs/history/**`를 현재 구현인 것처럼 고치지 않는다.
- `docs/internal/70-research-dating-sim-play-flow.md`를 화면 지시로 따르지 않는다.
- 기획서 PDF의 16인 허브, 퀘스트, 가방을 데모에 넣지 않는다.
- 자리표시 목록을 잠그는 단위 테스트가 빨개진다는 이유로, 거절된 메인 룸을 되살리지 않는다. 테스트는 연도 화면과 1년 플레이에 맞춘다.

## 할 일

1. 두 목록을 코드에서 다시 센다. 연도 사건 51개의 ID와, 셸 문항 51개의 ID를 나란히 적는다. 문장이 같으면 같다고 적고, 자리표시면 자리표시라고 적는다. 숫자를 맞추려고 사건을 지우거나 질문을 복제하지 않는다.
2. 플레이 입구를 하나로 만든다. 타이틀의 새얀 1년이 그 51사건을 읽게 한다. 자리표시 메인 룸은 받은 사람 입구에서 뺀다. 개발 중 확인이 필요하면 개발 표식이 있는 문에만 남긴다.
3. 질문과 답은 연도 사건이 이미 가진 문장과 선택이다. 화면은 연도 글창을 바닥으로 두고, 이 문서 화면 절에 적힌 대로 요소를 섞는다. 말하는 사람은 크게, 이름과 대사는 아래 글창, 선택은 오른쪽의 큰 줄, 호감과 단서는 수첩이다. 거절된 호감 막대 화면을 그 위에 덮지 않는다.
4. 한 답을 고르면 그 사건의 효과가 `apply_effect`로 한 번만 들어가고, 다음 사건으로 간다. 같은 선택의 재시도는 점수를 다시 주지 않는다. 저장 뒤 끄고 다시 열면 같은 자리, 같은 호감이다.
5. 10월 경계와 해피, 히든, 배드가 기존 연도 규칙으로 도달하는지를 기존 테스트로 확인한다. 새 엔딩 문장을 지어 넣지 않는다.
6. 받은 사람 빌드에서 개발 문을 가린 뒤, 이 Mac에서 설치 파일이 아니라 그 빌드를 직접 켠다. SDK 테스트 클릭만으로 데모 완료라고 적지 않는다. 시작, 답, 저장, 종료, 이어하기, 데모에서 보여 주기로 한 끝까지 한다.
7. 전체 51사건이 플레이되면 그 빌드가 데모다. 공개 페이지에 전부 보여 주지 않을 수는 있다. 그때도 게임 안에는 전체가 있어야 한다. 앞부분만 남기는 절단은 사용자가 끝을 집어서 말한 뒤에만 한다.
8. 결과를 이 파일 아래에 날짜와 함께 적는다. 명령, 환경, 본 화면, 못 한 것을 나눈다. 검증 전에 통과라고 쓰지 않는다.

## 하지 말 것

- 두 번째 히로인, 루아를 이 데모의 본편으로 승격.
- 16인 목록, 퀘스트, 가방, 나인기 유대 점수를 셸 문항에 새로 추가.
- `docs/DECISIONS.md` 수정.
- 자리표시 51문항을 연간 원고인 것처럼 포장.
- 토키메키, Love Plus, 아마가미, CLANNAD 비교문을 화면 설계의 근거로 재사용.
- 참고 게임의 그림, 대사, 음악을 저장소에 복사.

## 2026-11-22 검증 기록

이 절은 검증이 끝난 뒤에 적는다. 아래는 이 Mac에서 본 것과 못 한 것이다. 이 문장만으로 완료라고 쓰지 않는다.

### 명령

1. `python3 tests/shell/test_shell_frame.py -v`  
   작업 디렉터리: `/Users/yuminseog/loom_hq/miyeonsi/renpy/phase3-year-runtime`  
   로그: 세션 scratch `year-play-tests.log`
2. `python3 tests/phase3/test_year_paths.py`  
   로그: scratch `year-rules-paths.log` (51사건, 80 경계, 해피/히든/배드 경로)
3. `python3 tests/phase7/test_all_event_modules.py`  
   로그: scratch `year-rules.log` (79/80/81, 해피/히든/배드 진리표)
4. Ren'Py 8.5.3 SDK 러너로 프로젝트를 두 번 켰다. 설치 앱을 런처에서 클릭한 것이 아니다.

```
/Users/yuminseog/tooling/renpy-8.5.3-sdkarm/renpy.sh \
  /Users/yuminseog/loom_hq/miyeonsi/renpy/phase3-year-runtime \
  --savedir <scratch>/play-saves-C \
  test year_play --overwrite-screenshots --hide-execution no
```

두 번째도 같은 러너, `--savedir <scratch>/play-saves-D`.  
테스트 파일: `game/year_playtest.rpy` (`testsuite year_play`).  
전체 로그: scratch `mac-launch.log`.  
화면 파일: scratch `mac-*.png`, `ui-*.png`.  
기존 `game/saves/shell-saeyan-1-LT1.save`는 `ls -l` 기준 105728바이트, 2026-11-21 01:19. 지우지 않았다.

### 환경

- Darwin arm64, macOS 15.5, `uname -a`는 `mac-launch.log`에 있다.
- Ren'Py 8.5.3.26051504, Python 3.12.8, 게임 버전 문자열 `0.6.1-private-development`.
- `HOME=/Users/yuminseog`. `SDL_VIDEODRIVER`는 비어 있다. 더미 드라이버로 돌리지 않았다.
- `config.save_directory`는 `MiyeonsiSaeyanYear-050-private-development` 그대로다. 이번 실행의 칸만 `--savedir`로 격리했다.
- 이 작업과 따로 살아 있던 Ren'Py PID 69783 (`test shell_play`)은 종료하지 않았다. 그 번호는 검증 끝까지 남아 있었다.

### 본 화면

타이틀(`mac-title.png`, `ui-title.png`): `새얀 1년`, `이어하기`, `기록 불러오기`, `이야기 선택`, `설정`, `범위 · 제작`, `종료`, `개발 검수`. `새얀 메인 룸`, `서사 모듈 검토`, `QA 책장`, `PRIVATE DEVELOPMENT`, `DEVELOPMENT QA`는 타이틀에 없었다.

대사(`ui-say.png`): 2024년 2월 23일, 기숙사 배경, 아래 글창에 이름과 연도 문장, 아래 메뉴 수첩·대화 기록·저장·불러오기·자동·건너뛰기·메뉴.

선택(`ui-choice.png`): 2024년 3월 8일, 말하는 사람이 글창 위에서 크다, 오른쪽 `당신의 선택`에 01·02·03 큰 줄. 질문은 연도 사건 `p3.saeyan.meet`의 `어떻게 함께할까?`. 자리표시 질문 문장은 없었다.

호감 선택 뒤(`mac-after-choice.png`): 호수 권유 대사가 글창에 있고, 수첩 밖 알림으로 `새얀 호감 +5`가 잠깐 보였다. 실행 로그는 호감 30→35, 커서 `p3.saeyan.meet.choice.lake.line.001`.

수첩(`ui-journal.png`): 새얀 호감 35 / 100, 나인기 유대 0, 기억의 단서 0개. 대화창에 호감 숫자를 붙이지 않았다.

대화 기록(`ui-history.png`): 최근 문장이 아래, 고른 답만 `나의 선택` 박스가 다르다. 닫은 뒤 이야기가 나가지 않았다.

저장(`mac-save.png`): `기록 저장`, 앱 `0.6.1-private-development`, 직접 남긴 기록 6칸.

이어하기 두 번(`mac-continue.png`와 로그):  
launch C와 launch D 모두 `YEAR_PLAY_CONTINUE aff=35 cursor=p3.saeyan.meet.choice.lake.line.001 rev=46`. 저장 직후와 같은 자리, 같은 호감. 호감이 40으로 올라가지 않았다.

단위 검사: `test_shell_frame.py` 8건, `test_year_paths.py` 11건, `test_all_event_modules.py` 16건이 이 작업본에서 끝났다. 51사건, 79 밖·80·81 안, 해피/히든/배드 순서는 그 로그에 있다. `year.json`에 자리표시 문장과 새 엔딩 문장은 없었다.

### 못 한 것

- 이 Mac에서 51사건을 사람이 클릭으로 끝까지 걷지는 않았다. 끝까지 걸을 수 있는지는 실린 `execute` 경로의 `test_year_paths.py` / `test_all_event_modules.py`가 보았다. SDK 러너는 타이틀 → 첫 선택 → 새얀 만남 +5 → 저장 → 종료 → 이어하기를 두 번 보았다.
- 이어하기 직후 화면에도 `새얀 호감 +5` 알림이 다시 보였다. 호감 숫자는 35로 남았고 40이 되지 않았다. 같은 선택 재시도가 점수를 다시 주지는 않았다.
- 처음 SDK 실행 두 번은 이 기록의 C/D가 아니다. 90초 제한으로 저장 화면에서 멈춘 실행, 이전 `--savedir`의 `auto-night`를 이어하기로 본 실행이 있었다. 그 뒤 빈 저장 칸 C와 D에서 같은 결과가 나왔다.
- 공개 업로드, Steam, 커밋, 원격 반영, `main` 병합, PR #5 병합은 하지 않았다.
- PID 69783은 끄지 않았다. 그 프로세스가 아직 자리표시 `shell_play`를 들고 있으면, 그 창의 입구는 이번 타이틀과 다를 수 있다.

## 2026-11-22 세 질문 조각

자세한 검증은 [세 질문 계획](2026-11-22-year-three-question-playable.md) 부록이다. 연간 Q2는 Q1에 따라 갈린다. 알림은 새로 `Committed`된 선택에만 뜬다. `test_shell_frame.py`는 10건. 선택 ID는 101개. 위 C/D SDK 기록은 그때의 기록으로 둔다.

