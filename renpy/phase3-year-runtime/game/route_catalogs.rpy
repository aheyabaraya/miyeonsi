# Native catalog selection. Story progress remains in the shared reducer.
init 20 python:
    ROUTE_LABELS = {'saeyan': '새얀 · 연간 초안', 'lua': '루아 · 세 날짜의 만남 · 개발 슬라이스'}
    ROUTE_CATALOGS = {'saeyan': annual_catalog}
    with renpy.file('data/narrative/lua-slice.json') as stream:
        lua_bundle = json.load(stream)
    import lua_loader
    with renpy.file('data/narrative/approved-rules.json') as stream:
        approved_rules = json.load(stream)
    ROUTE_CATALOGS['lua'] = lua_loader.build_lua_catalog(year_raw, lua_bundle, approved_rules)

    def activate_route(key):
        if key not in ROUTE_CATALOGS:
            raise ValueError('Unknown narrative route')
        store.catalog = ROUTE_CATALOGS[key]
        store.active_route_key = key
        # Actor identities come from the selected catalog, not display names.
        for cast in catalog['casts'].values():
            actor_id = cast.get('actorID')
            if actor_id and actor_id not in ACTOR_MANIFESTS:
                with renpy.file(_actor_paths[actor_id]) as stream:
                    manifest = json.load(stream)
                ACTOR_MANIFESTS.update(visual_presentation.actor_manifest({actor_id: manifest}))
        store.speaking_actor_id = None

    def route_catalog_for_metadata(data):
        key = data.get('narrative_route_key', 'saeyan')
        if key not in ROUTE_CATALOGS:
            raise ValueError('Unknown saved route')
        return ROUTE_CATALOGS[key]

    def route_save_metadata(data):
        data['narrative_route_key'] = active_route_key
    config.save_json_callbacks.append(route_save_metadata)

    def slot_status(slot):
        try:
            data = renpy.slot_json(slot)
            if not data:
                return 'empty' if not renpy.can_load(slot) else 'damaged'
            saved_catalog = route_catalog_for_metadata(data)
            compatible = data.get('saeyan_year_candidate') == 'private-development-050' and all(data.get('year_versions', {}).get(key) == narrative_core.VERSIONS.get(key) for key in SAVE_VERSION_KEYS)
            compatible = compatible and data.get('year_contract_fingerprint') == saved_catalog['contractFingerprint'] and data.get('year_cast_identity') == {cid: cast['canonicalMemberID'] for cid, cast in saved_catalog['casts'].items()}
            if compatible:
                narrative_core.validate_state(data.get('year_state_preflight'), saved_catalog)
            return 'ready' if compatible else 'incompatible'
        except Exception:
            return 'damaged'

    def route_slice_finished():
        return active_route_key == 'lua' and run_state is not None and lua_loader.lua_finished(run_state)

    def restore_route_after_load():
        activate_route(active_route_key)

    original_module_restore = module_review_restore
    def module_review_restore():
        was_review = module_review_mode
        original_module_restore()
        if was_review:
            activate_route(active_route_key)

    def selected_route_label():
        return ROUTE_LABELS.get(active_route_key, ROUTE_LABELS['saeyan'])

default active_route_key = 'saeyan'

screen narrative_route_selector():
    modal True
    use menu_backdrop('이야기 선택', '이야기마다 진행 상황과 저장 기록이 구분됩니다.', show_back=False)
    vbox:
        xpos 110 ypos 220 spacing 30
        textbutton '새얀 · 한 해의 이야기' id 'route_select_saeyan' action Return('saeyan') xsize 1250 text_size 38
        text '기존 연간 초안 · 51개 사건 · 핵심 판정 승인 · 콘텐츠·출시 검증 중' size 25 color '#c2c4d1'
        textbutton '루아 · 세 날짜의 만남' id 'route_select_lua' action Return('lua') xsize 1250 text_size 38
        text '세 날짜를 잇는 개발 슬라이스 · 앞선 선택의 기억 · 정식 연간 루트 아님' size 25 color '#c2c4d1'
        textbutton '타이틀로' id 'route_select_cancel' action Return('cancel') style 'quiet_button'
    key 'game_menu' action Return('cancel')

screen lua_slice_complete():
    modal True
    use menu_backdrop('루아 · 세 날짜의 만남을 마쳤어요', '개발 슬라이스 완료 · 정식 연간 엔딩 또는 정식 엔딩 해금이 아닙니다.', show_back=False)
    vbox:
        xpos 110 ypos 250 spacing 30
        text '앞선 선택이 다음 만남의 대사에 반영되는 흐름을 확인했습니다.' size 29
        text '저장 기록은 남습니다. 새 이야기를 선택하면 새 회차를 시작합니다.' size 25 color '#c2c4d1'
        textbutton '이야기 다시 선택' id 'lua_complete_routes' action Return('select') xsize 650
        textbutton '타이틀로' id 'lua_complete_title' action Return('title') xsize 650

label route_selection:
    call screen narrative_route_selector
    if _return not in ROUTE_CATALOGS:
        return
    $ activate_route(_return)
    jump start

label lua_slice_end:
    $ speaking_actor_id = None
    $ save_native('auto-lua-complete', quiet=True)
    call screen lua_slice_complete
    if _return == 'select':
        jump route_selection
    return
