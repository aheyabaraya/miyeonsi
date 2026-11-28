# Actor presentation only. No progression, relation changes, or save effects here.
init -9 python:
    import p2_presentation as visual_presentation
    with renpy.file('data/actors.json') as f:
        _actor_paths = json.load(f)
    _actor_registry = {}
    _enabled_actor_ids = {cast['actorID'] for cast in catalog['casts'].values() if cast.get('actorID')}
    for _actor_id, _manifest_path in _actor_paths.items():
        if _actor_id not in _enabled_actor_ids:
            continue
        with renpy.file(_manifest_path) as f:
            _actor_registry[_actor_id] = json.load(f)
    ACTOR_MANIFESTS = visual_presentation.actor_manifest(_actor_registry)

    def actor_speech_callback(event, interact=True, **kwargs):
        if event in ('begin', 'show'):
            actor_id = visual_presentation.actor_for_speaker(store.active_speaker_id, catalog) if interact else None
            # Bind speech to the captured line's stage. An offstage/supporting
            # voice cannot animate a portrait from an earlier line.
            visible_actor_ids = visual_presentation.actors_for_casts(store.active_cast_ids, catalog)
            store.speaking_actor_id = actor_id if actor_id in visible_actor_ids else None
        elif event in ('slow_done', 'end', 'interact_done'):
            store.speaking_actor_id = None

    class AnimatedActor(renpy.Displayable):
        """Own-actor frames and masks, timed blink/mouth and subtle idle motion."""
        def __init__(self, actor_id, pose='neutral', idle_only=False, **kwargs):
            super(AnimatedActor, self).__init__(**kwargs)
            if actor_id not in ACTOR_MANIFESTS:
                raise ValueError('No visual manifest for actor: ' + str(actor_id))
            self.actor_id = actor_id
            self.manifest = ACTOR_MANIFESTS[actor_id]
            self.pose = pose if pose in ('neutral', 'smile') else 'neutral'
            self.idle_only = idle_only
            frames = self.manifest['frames']
            patches = self.manifest.get('patches', {})
            canvas = tuple(self.manifest['canvas'])
            base = frames['neutral']

            def compose(frame, under):
                if frame not in frames:
                    # Only the same actor's neutral portrait may substitute for
                    # a declared portrait-only test asset. No cross-actor fallback.
                    if self.manifest.get('motionMode') == 'portrait':
                        return base
                    raise ValueError('Missing actor frame: ' + actor_id + '/' + frame)
                patch = patches.get(frame)
                if patch is None:
                    return frames[frame]
                crop = tuple(patch['crop'])
                position = tuple(patch.get('position', crop[:2]))
                image_patch = im.Crop(frames[frame], crop)
                if patch.get('mask'):
                    image_patch = im.AlphaMask(image_patch, patch['mask'])
                return im.Composite(canvas, (0, 0), under, position, image_patch)

            smile = compose('smile', base)
            pose_base = smile if self.pose == 'smile' else base
            self.frames = {'neutral': base, 'smile': smile,
                           'blink': compose('blink', pose_base),
                           'talk': compose('talk', pose_base),
                           'blink_talk': compose('blink', compose('talk', pose_base))}
            self.frames = {key: renpy.displayable(value) for key, value in self.frames.items()}
            self.target_width, self.target_height = self.manifest.get('displaySize', self.manifest.get('target', [666, 998]))

        def render(self, width, height, st, at):
            sample = visual_presentation.sample_animation(st, self.pose,
                bool(store.speaking_actor_id == self.actor_id and not self.idle_only),
                bool(persistent.reduced_motion), self.manifest.get('motionMode', 'patches'))
            breath = sample['breath']
            child = Transform(self.frames[sample['frame']],
                xysize=(self.target_width, self.target_height),
                yzoom=1.0 + .0025 * breath,
                xoffset=1.1 * sample['sway'], yoffset=-1.4 * breath, subpixel=True)
            rendered = renpy.render(child, self.target_width, self.target_height, st, at)
            result = renpy.Render(self.target_width, self.target_height)
            result.blit(rendered, (0, 0))
            if not persistent.reduced_motion and self.manifest.get('motionMode') != 'portrait':
                renpy.redraw(self, 1. / 30.)
            return result

        def per_interact(self):
            renpy.redraw(self, 0)

        def visit(self):
            return list(self.frames.values())

    def event_video(event_id=None):
        # Scene video set in the collaboration tool (events[].video: path, background|cutin).
        if not run_state or gallery_replay:
            return None
        if event_id is None:
            if run_state.get('mode') != 'story':
                return None
            event_id = (run_state.get('cursor') or {}).get('eventID')
        node = current_node()
        video = narrative_core.beat_meta(catalog, node, 'video') if node and node.get('eventID') == event_id else (catalog['events'].get(event_id) or {}).get('video')
        if not video or not renpy.loadable(video.get('path', '')):
            return None
        return video

    def stage_background():
        # A background-mode scene video replaces the still image (looping, no sound channel change).
        video = event_video()
        if video and video['mode'] == 'background':
            return Movie(play=video['path'], loop=True)
        # Legacy ids keep their hand-picked paths; scene-fill ids (bg.*) come
        # from the exported catalog (seed scene -> asset revision), not a path table.
        path = SCENE_PATHS.get(active_scene)
        if path is None:
            path = catalog['raw'].get('scenes', {}).get(active_scene)
        if path is None:
            raise Exception('No background for scene: ' + str(active_scene))
        return path

    def portrait_stage(actor_ids):
        return bool(actor_ids) and all(ACTOR_MANIFESTS[a].get('motionMode') == 'portrait' for a in actor_ids)

    def speaker_color(speaker_id):
        # Nameplate colour token from data (seed speaker/member name_color -> speakers.*.nameColor).
        return (catalog['raw'].get('speakers', {}).get(speaker_id) or {}).get('nameColor', '#7896d7')

    def choice_box_layout(node, choices, size):
        """Compact choice box (Founder 2026-11-26: grow only "조금 더", faces stay visible).
        The prompt sits in the label above the box; rows are tight; the key hints share the
        bottom line with the menu. The box top never rises above y=580; extra rows scroll."""
        import math
        def lines(text, width):
            per_line = max(8, int(width / (size * 0.96)))
            return max(1, int(math.ceil(len(text) / float(per_line))))
        line_h = int(size * 1.42) + 2          # measured in Ren'Py screenshots (28/34/38)
        rows = 0
        for i, row in enumerate(choices):
            h = lines(display_text(row['option']['text']), 1250) * line_h + 2 * 3 + 6   # row padding + border
            if not row['enabled']:
                h += 24
            if persistent.show_numeric_outcomes:
                h += 24 * len([e for e in row['option'].get('effects', []) if visual_presentation.effect_text(e, catalog)])
            rows += h + (4 if i else 0)
        top, gap, hint_line, bottom = 12, 6, 24, 10
        fixed = top + gap + hint_line + bottom
        limit = (870 - 580) - fixed
        return {'height': fixed + min(rows, limit), 'rows': min(rows, limit), 'scroll': rows > limit, 'top': top}

    def scene_badge_text():
        # Top-right badge: date · weather · clock · place. Weather/clock/place come
        # from the event's exported sceneInfo (scene-fill); events without it show the date.
        node = current_node()
        info = narrative_core.beat_meta(catalog, node, 'sceneInfo') or {}
        # A scene may sit on another day than its calendar entry (October: the night before).
        day = datetime.date.fromisoformat(info.get('date') or narrative_core.date_for(run_state, catalog))
        parts = ["%d년 %d월 %d일 %s" % (day.year, day.month, day.day, "월화수목금토일"[day.weekday()])]
        for key in ('weather', 'clock', 'place'):
            if info.get(key):
                parts.append(info[key])
        return " · ".join(parts)

    def active_actor_ids():
        return visual_presentation.actors_for_casts(active_cast_ids, catalog)

    def actor_status(actor_id):
        manifest = ACTOR_MANIFESTS[actor_id]
        return manifest.get('status', '') if manifest.get('motionMode') == 'portrait' else ''

init -8 python:
    for _actor_id, _manifest in ACTOR_MANIFESTS.items():
        for _path in list(_manifest['frames'].values()) + [p['mask'] for p in _manifest.get('patches', {}).values() if p.get('mask')]:
            if not renpy.loadable(_path):
                raise Exception('Required own-actor asset missing: ' + _actor_id + ': ' + _path)
    for _cast in catalog['casts'].values():
        if _cast.get('actorID') and _cast['actorID'] not in ACTOR_MANIFESTS:
            raise Exception('Cast registry has no actor manifest: ' + _cast['gameCastID'])
        if _cast.get('actorID'):
            _manifest = ACTOR_MANIFESTS[_cast['actorID']]
            if _manifest['gameCastID'] != _cast['gameCastID'] or _manifest['canonicalMemberID'] != _cast['canonicalMemberID'] or _manifest['speakerID'] != _cast['speakerID']:
                raise Exception('Cast/actor source identity mismatch')

default speaking_actor_id = None
default persistent.reduced_motion = False

transform gentle_prompt:
    alpha .45
    linear 1.1 alpha 1.0
    linear 1.1 alpha .45
    repeat
