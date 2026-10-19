# Development-only adapter. Reuses the normal reducer without publishing sample
# config as canonical character identity or modifying the authored annual route.
init 15 python:
    import narrative_loader
    annual_catalog = catalog
    module_review_save_original = save_native
    module_review_load_original = load_native

    def module_review_restore():
        if module_review_mode:
            store.catalog = annual_catalog
            store.run_state = None
            store.module_review_mode = False
            store.speaking_actor_id = None
            store.active_cast_ids = []

    def module_review_start(config_id):
        with renpy.file('data/narrative/review-bundle.json') as stream:
            bundle = json.load(stream)
        store.catalog = narrative_loader.build_review_catalog(year_raw, bundle, config_id)
        store.module_review_mode = True
        store.module_review_config_id = config_id
        store.run_state = copy.deepcopy(narrative_core.new_run(catalog, '검토자', str(uuid.uuid4()), 'ENFP', profile_id='qa.initial.0', comparison='gt'))
        commit_captured(captured_command('begin'))

    def save_native(slot, quiet=False, capture=True):
        if module_review_mode:
            if not quiet:
                renpy.notify('모듈 검토는 저장·해금을 만들지 않습니다.')
            return False
        return module_review_save_original(slot, quiet, capture)

    def load_native(slot):
        if module_review_mode:
            renpy.notify('검토를 마친 뒤 타이틀에서 기록을 불러와 주세요.')
            return
        return module_review_load_original(slot)

default module_review_mode = False
default module_review_config_id = None

screen module_review_select():
    modal True
    add 'images/scenes/bright-campus-courtyard-v1.png' xysize (1600, 900)
    add Solid('#242635e8')
    vbox:
        xpos 150 ypos 150 xsize 1280 spacing 28
        text '서사 모듈 검토 · 개발용' style 'serif' size 52
        text '하나의 사건 그래프에 다른 설정값을 적용해 분기와 재합류를 비교합니다.' size 29
        text 'MBTI는 이 작품의 가상 서사 설정입니다. 성격을 단정하거나 실제 사람의 행동을 예측하지 않습니다. 기존 새얀 연간 본편과 별도인 짧은 샘플이며 저장·엔딩 해금을 만들지 않습니다.' size 25 xsize 1220 line_spacing 10 color '#c2c4d1'
        textbutton '새얀 · ENFP 기준 검토' id 'module_enfp' action Return('saeyan.enfp.review') xsize 900
        textbutton '새얀 · INFP 가설 비교 (실제 설정 변경 아님)' id 'module_infp' action Return('saeyan.infp.hypothesis') xsize 1100
        textbutton '타이틀로' id 'module_cancel' action Return('cancel') style 'quiet_button'
    key 'game_menu' action Return('cancel')

screen module_review_controls():
    zorder 200
    text ('개발 모듈 검토 · ' + ('ENFP 기준' if module_review_config_id == 'saeyan.enfp.review' else 'INFP 가설 · 실제 설정 아님')) xpos 88 ypos 142 size 20 color '#ffffff' outlines [(1, '#242635', 0, 1)]
    textbutton '검토 마치기' id 'module_exit' action Jump('module_review_exit') xpos 1320 ypos 841 style 'quiet_button'
    key 'game_menu' action Jump('module_review_exit')

screen module_review_complete():
    modal True
    add Solid('#242635ee')
    vbox:
        xalign .5 yalign .5 xsize 1200 spacing 28
        text '분기 → 선택 이력 반영 → 재합류 확인' style 'serif' size 43
        text '이 샘플은 공통 노드, 성격 프로필 조건, 앞선 선택의 연결을 같은 진행 엔진에서 실행했습니다. 본편의 저장 기록과 엔딩 해금은 변경하지 않았습니다.' size 27 line_spacing 10
        textbutton '타이틀로 돌아가기' id 'module_done' action Return() style 'primary_button'
    key 'game_menu' action Return()

label module_review:
    $ gallery_replay = False
    call screen module_review_select
    if _return not in narrative_loader.REVIEW_CONFIG_IDS:
        return
    $ module_review_start(_return)
    play music 'audio/quiet-pages.ogg' fadein 1.0
    show screen story_stage
    show screen module_review_controls
    while not narrative_loader.review_finished(run_state):
        $ scene_node = current_node()
        $ set_node_visuals(scene_node)
        if scene_node['kind'] == 'dialogue':
            $ active_speaker = speaker_name(active_speaker_id)
            $ active_line = display_text(scene_node['text'])
            $ pending_command = captured_command('advance')
            story_character '[active_line]'
            $ commit_captured(pending_command)
        elif scene_node['kind'] == 'choice':
            $ speaking_actor_id = None
            $ pending_choices = prepare_choices(scene_node)
            call screen route_choice(scene_node, pending_choices)
            $ commit_captured(_return)
        else:
            $ commit_captured(captured_command('advance'))
    $ speaking_actor_id = None
    call screen module_review_complete
    jump module_review_exit

label module_review_exit:
    hide screen module_review_controls
    hide screen story_stage
    $ module_review_restore()
    $ renpy.block_rollback()
    return
