# Presentation-only reading helpers. No narrative commands or read-line tracking.
init python:
    def reading_lua_scope():
        scope = ROUTE_CATALOGS['lua']['raw']['developmentSlice']
        return '루아는 %d개 날짜, %d개 만남의 개발 슬라이스입니다. 정식 연간 루트는 아닙니다.' % (len(scope['calendarEntryIDs']), len(scope['eventIDs']))

    def reading_save_slots(group):
        if group == 'auto':
            return ['auto-night', 'auto-ending', 'auto-lua-complete']
        if group == 'quick':
            return ['quick-1', 'quick-2', 'quick-3', 'quick-4']
        return ['manual-1', 'manual-2', 'manual-3', 'manual-4', 'manual-5', 'manual-6']

    def reading_save_timestamp(slot):
        try:
            stamp = renpy.slot_mtime(slot)
            return ('저장 ' + datetime.datetime.fromtimestamp(stamp).strftime('%Y-%m-%d %H:%M') + ' · 기기 시각') if stamp is not None else ''
        except (ValueError, TypeError, OSError, OverflowError):
            return ''

    def history_jump_latest(adjustment):
        adjustment.change(adjustment.range)

    def reading_speed_caption():
        cps = preferences.text_cps
        return "한 번에 표시" if cps == 0 else ("초당 %d자" % round(cps))

    def reading_wait_caption():
        delay = (config.afm_bonus + 50.0) / config.afm_characters * preferences.afm_time
        return "50자 기준 약 %.1f초 대기" % delay

screen reading_help():
    modal True
    zorder 250
    add Solid("#171a29bb")
    frame:
        xalign .5 yalign .5 xsize 1070 padding (48, 36)
        vbox:
            spacing 20
            text "편하게 읽는 방법" style "serif" size 40
            text "클릭 · Space: 글자를 끝까지 표시하고, 한 번 더 누르면 다음 문장으로 넘어가요." size 27 xsize 970
            text "선택지가 나오면 자동 진행과 건너뛰기가 멈춰요. 건너뛰기는 이미 읽은 문장에만 적용돼요." size 27 xsize 970
            text "Esc · 우클릭으로 잠시 멈춰 저장하거나 대화 기록을 볼 수 있어요. 설정에서 글자 속도와 움직임도 조절할 수 있어요." size 27 xsize 970
            text "이 도움말은 시작 화면과 진행 중 메뉴에서 다시 열 수 있어요." size 22 color "#c2c4d1" xsize 970
            textbutton "알겠어요" id "reading_help_close" action Hide("reading_help") style "primary_button" xsize 300
    key "game_menu" action Hide("reading_help")

screen reading_preview():
    modal True
    zorder 250
    add Solid("#171a29bb")
    frame:
        xalign .5 yalign .5 xsize 1050 padding (45, 35)
        vbox:
            spacing 24
            text "읽기 속도 미리보기" style "serif" size 38
            text (reading_speed_caption() + " · " + reading_wait_caption()) size 24 color "#c2c4d1"
            text "바람이 책장을 살짝 넘겼다. 오늘은 어떤 이야기를 함께 써 내려가게 될까?" id "reading_preview_text" slow_cps preferences.text_cps size persistent.text_size xmaximum 900 xsize 900 layout "greedy" language "unicode" yminimum 130
            text "미리보기는 진행 상황에 기록되지 않아요. 자동 대기 시간은 글자 표시가 끝난 뒤 더해져요." size 22 color "#c2c4d1" xsize 950
            textbutton "설정으로 돌아가기" id "reading_preview_close" action Hide("reading_preview") style "primary_button" xsize 400
    key "game_menu" action Hide("reading_preview")
