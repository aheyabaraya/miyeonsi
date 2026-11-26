# 미연시 협업 편집기

Unity 6.3 LTS `6000.3.29f1`에서 이 폴더를 프로젝트로 엽니다. Python 3와 Ren'Py SDK가 필요합니다. `RENPY_SDK` 환경 변수로 SDK 경로를 지정할 수 있습니다. Python 실행 명령은 Unity EditorPrefs의 `Miyeonsi.Python`에 저장하며 기본값은 `/usr/bin/env python3`입니다.

`Window > Miyeonsi`에서 **대사**, **장면 그림**, **소리**, **게임 미리보기** 창을 엽니다. 저장 버튼은 저장소의 `db.tools.collab apply`를 호출합니다. 검사에 실패하면 창에 사유가 표시되고 게임용 `year.json`은 유지됩니다. 프로젝트가 저장소 루트 바로 아래 `tools/unity-editor`에 있어야 합니다.
