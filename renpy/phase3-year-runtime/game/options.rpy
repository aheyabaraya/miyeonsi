init -20 python:
    gui.init(1600, 900)

define config.name = "두근두근 새내기 · Phase8 개발 후보"
define config.version = "0.6.1-private-development"
define config.save_directory = "MiyeonsiSaeyanYear-050-private-development"
define config.screen_width = 1600
define config.screen_height = 900
define config.window_title = "두근두근 새내기 | 새얀 1년"
define config.main_menu_music = "audio/quiet-pages.ogg"
define config.default_music_volume = 0.35
define config.rollback_enabled = True
define config.rollback_length = 40  # = hard_rollback_limit; bounds the rewind record saved in each slot (RC29)
define config.hard_rollback_limit = 40
define config.has_sound = True
define config.has_music = True
define config.has_voice = False
define config.allow_skipping = True
define config.autosave_on_choice = False
define config.autosave_on_quit = False
define config.autosave_frequency = None
define config.history_length = 500
define config.default_text_cps = 34
define config.default_afm_time = 15
define config.thumbnail_width = 400
define config.thumbnail_height = 225

init python:
    build.name = "MiyeonsiPhase8Development"
    build.version = "0.6.1-private-development"
    build.directory_name = "MiyeonsiPhase8Development-0.6.1-private-development"
    build.executable_name = "MiyeonsiPhase8Development"
    build.include_old_themes = False
    build.classify("**~", None)
    build.classify("**.bak", None)
    build.classify("**.pyc", None)
    build.classify("**/__pycache__/**", None)
    build.classify("**/saves/**", None)
    build.classify("**/cache/**", None)
    build.classify("evidence/**", None)
    build.classify("tests/**", None)
    build.classify("scripts/**", None)
    build.classify("src/**", None)
    build.classify("dist/**", None)
    build.classify("game/testcases.rpy", None)
    build.classify("game/testcases.rpyc", None)
    # The scene preview ships only in the collaboration web build (collab site --game sets this).
    import os as collab_build_os
    if collab_build_os.environ.get("MIYEONSI_COLLAB_BUILD") != "1":
        build.classify("game/dev_scene_preview.rpy", None)
        build.classify("game/dev_scene_preview.rpyc", None)
    build.classify("log.txt", None)
    build.classify("traceback.txt", None)
    build.classify("errors.txt", None)
    build.documentation("README.md")
    build.documentation("docs/**")

init 10 python:
    layout.ARE_YOU_SURE = "계속할까요?"
    layout.QUIT = "게임을 종료할까요? 저장하지 않은 진행은 사라집니다."
    layout.MAIN_MENU = "타이틀로 돌아갈까요?\n저장하지 않은 진행은 사라집니다."
    layout.LOADING = "이 기록을 불러올까요?\n저장하지 않은 현재 진행은 바뀝니다."
    layout.CONTINUE = "마지막 기록에서 계속할까요?"
    layout.OVERWRITE_SAVE = "이전 기록을 새 기록으로 바꿀까요?"
    layout.END_REPLAY = "회상을 마칠까요?"

init python:
    build.classify(".agents/**", None)
    build.classify("AGENTS.md", None)
    build.classify("PROJECT_CONTEXT.md", None)
    build.classify("docs/design-reference/**", None)
    build.classify("docs/saeyan-asset-proof/**", None)
    build.classify("data/**", None)
    build.classify("game/core.py", None)
    build.classify("game/images/bg-*.jpg", None)
    build.classify("game/images/M*.jpg", None)
    # Keep regression/reference sources in the source tree, never in runtime.
    build.classify("game/mvp_core.py", None)
    build.classify("game/presentation.py", None)
    build.classify("game/guidance.py", None)
    build.classify("game/data/content.json", None)
    build.classify("game/data/route.json", None)
    build.classify("game/data/slice.json", None)
    build.classify("game/qa*.rpy", None)
    build.classify("game/qa*.rpyc", None)
    build.classify("**/testcases.rpy", None)
    build.classify("**/testcases.rpyc", None)
    config.check_conflicting_properties = True
