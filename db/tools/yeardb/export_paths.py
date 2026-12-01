"""DB-10 (F153; docs/design/generation-frame/README.md 12): content column -> exported path -> save field class.

EXPORT_PATHS names, for every column of every content table, where the export (db_to_year in core.py, then the
format-5 conversion) puts it. A path is a year.json value path in save_contract notation ('[]' = any list item,
'*' = any map key); its class is save_contract.FIELD_CLASSES' longest match: S (structure: changes the save
structure fingerprint), T (text) or D (document). Special values:

- PRODUCTION_ONLY: the export never reads the column (calculator, generation, checks, provenance, cards).
- ACTOR: the column reaches the actor JSON files only (presentation; the save contract never reads them).
- ORDER: the column only orders a list or map whose order the save fingerprint ignores (T).
- merge('prefix.'): a JSON object column whose keys the export merges into the object at `prefix`; every key in the
  seed is classified as prefix + key (RENAMED maps the keys the export drops or renames).

`check(seed_dir)` fails (CliError D001) on a content column without an entry, an entry for a column that does not
exist, or a path or merged key FIELD_CLASSES cannot classify: an unclassified path fails the build, the same rule as
the save contract. `yeardb impact` reads the classes for ID and FK matches.
"""
import importlib.util, json, pathlib, sys
from .errors import CliError
from .paths import RUNTIME

PRODUCTION_ONLY = ()
ACTOR = ('@actor',)
ORDER = ('@order',)
TEXT_TABLE = ('textTable',)


def merge(prefix):
    return ('@merge:' + prefix,)


# The keys a JSON column's export drops (None) or renames.
RENAMED = {
    'events[].': {'pacing': None},
    'events[].beatChain[].': {'scoreFocus': None, 'showWhenConditionID': 'showWhen', 'presentRoles': 'activeCastByChoice'},
}

LINE_PATHS = ('events[].lines[]', 'events[].after[]', 'events[].choice.options[].response[]',
              'events[].reasonVariantLines.*[]')
CONDITION_PATHS = ('events[].lines[].condition', 'events[].after[].condition',
                   'events[].choice.options[].response[].condition', 'events[].reasonVariantLines.*[].condition',
                   'events[].choice.options[].requires', 'events[].choice.options[].effects',
                   'events[].choice.options[].visibleWhen', 'events[].choice.options[].enabledWhen',
                   'events[].choice.options[].emotionShift', 'events[].onComplete', 'events[].availability',
                   'events[].beatChain[].showWhen', 'events[].presence', 'events[].callbacks')
EFFECT_PATHS = ('events[].choice.options[].effects', 'events[].onComplete')


def _lines(field):
    return tuple(p + '.' + field for p in LINE_PATHS)


EXPORT_PATHS = {
    'seed_meta': {'id': PRODUCTION_ONLY, 'seed_format_version': PRODUCTION_ONLY},
    'mbti_type': {'code': ('mbtiTypes',), 'sort_order': ORDER},
    'personality_pole': {'pole': PRODUCTION_ONLY, 'axis': PRODUCTION_ONLY, 'opposite_pole': PRODUCTION_ONLY},
    # Rule inputs of the calculator and of seed-scenes (the game reads their results: effects, emotionShift).
    'emotion': {c: PRODUCTION_ONLY for c in ('emotion_id', 'read_shift', 'lifetime', 'note', 'source', 'allowed_deltas',
                                             'enabled')},
    'registry_import': {c: PRODUCTION_ONLY for c in ('registry', 'source_repo_path', 'source_commit', 'file_sha256',
                                                     'registry_version', 'imported_on')},
    'situation_tag': {c: PRODUCTION_ONLY for c in ('situation_tag_id', 'label_ko', 'description_ko', 'sort_order')},
    'option_intent': {c: PRODUCTION_ONLY for c in ('intent_id', 'situation_tag_id', 'label_ko', 'sort_order')},
    'type_trap': {c: PRODUCTION_ONLY for c in ('trap_id', 'mbti', 'situation_tag_id', 'intent_id', 'delta', 'emotion_tag',
                                               'type_doc_ref', 'evidence', 'hint_text_key', 'journal_text_key',
                                               'hint_text_draft', 'journal_text_draft')},
    # F175: the batch review's emotion corrections (rule input: reach the game through emotionShift and reaction tags).
    'emotion_override': {c: PRODUCTION_ONLY for c in ('option_id', 'cast_id', 'emotion_id', 'run_id', 'reason',
                                                      'applied_at')},
    'scene': {'scene_id': ('scenes.*',), 'asset_id': ('scenes.*',), 'sort_order': ORDER},
    'speaker': {'speaker_id': ('speakers.*.name',) + _lines('speaker'), 'name': ('speakers.*.name',),
                'actor_id': ('speakers.*.actorID',), 'sort_order': ORDER, 'name_color': ('speakers.*.nameColor',)},
    'world_flag': {'flag_id': ('worldFlags',), 'sort_order': ORDER},
    'relationship_flag': {'flag_id': ('relationshipFlags',), 'sort_order': ORDER, 'runtime_ready': ('relationshipFlags',)},
    'clue': {'clue_id': ('clues',), 'sort_order': ORDER},
    'catalog_meta': {'id': PRODUCTION_ONLY, 'scope': ('scope',), 'schema_version': ('versions',),
                     'content_version': ('versions',), 'ruleset_version': ('versions',),
                     'cast_mapping_version': ('versions',), 'build_id': ('versions',),
                     'initial_state_profile_id': ('manifest.initialStateProfile',),
                     'content_status': ('manifest.contentStatus',),
                     'official_endings_complete': ('manifest.officialEndingsComplete',),
                     'production_activated': ('manifest.productionActivated',),
                     'development_runtime_enabled': ('manifest.developmentRuntimeEnabled',),
                     'source_sha256': ('manifest.sourceSHA256',), 'extra_json': merge('manifest.')},
    'ruleset': {'id': PRODUCTION_ONLY, 'candidate_threshold': ('rules.candidateThreshold',),
                'candidate_comparison': ('rules.candidateComparison',), 'activity_budget': ('rules.activityBudget',),
                'approval_status': ('rules.approvalStatus',), 'ending_policy': ('rules.endingPolicy',),
                'common_close_ending_id': ('rules.commonCloseEndingID',), 'extra_json': merge('rules.')},
    'ruleset_identity_clue': {'clue_id': ('rules.identityRequiredClues',), 'seq': ('rules.identityRequiredClues',)},
    'ruleset_identity_flag': {'flag_id': ('rules.identityPrerequisiteFlags',), 'seq': ('rules.identityPrerequisiteFlags',)},
    'rule_pole_affection': {c: PRODUCTION_ONLY for c in ('id', 'match_amount', 'mismatch_amount', 'neutral_amount')},
    'rule_event_outcome': {'id': PRODUCTION_ONLY, 'good_min_sum': ('rules.eventOutcome',), 'bad_max_sum': ('rules.eventOutcome',)},
    'rule_dropout': {'id': PRODUCTION_ONLY, 'consecutive_bad': ('rules.dropout',), 'floor_after_reached': ('rules.dropout',),
                     'reversible': PRODUCTION_ONLY},
    'rule_quick_ending': {'id': PRODUCTION_ONLY, 'min_affection': ('rules.quickEnding',), 'note': PRODUCTION_ONLY,
                          'source': PRODUCTION_ONLY},
    'rule_reaction_speaker': {'id': PRODUCTION_ONLY, 'max_speakers': ('rules.reactionSpeakers',),
                              'note': PRODUCTION_ONLY, 'source': PRODUCTION_ONLY},
    'mbti_affinity': {c: PRODUCTION_ONLY for c in ('player_mbti', 'heroine_mbti', 'initial_affection')},
    'initial_profile': {'profile_id': ('initialProfiles.*.affection',), 'bond': ('initialProfiles.*.bond',),
                        'development_only': ('initialProfiles.*.developmentOnly',),
                        'source_meaning': ('initialProfiles.*.sourceMeaning',), 'sort_order': ORDER},
    'initial_profile_affection': {c: ('initialProfiles.*.affection',) for c in ('profile_id', 'cast_id', 'affection')},
    'member': {'member_id': ('members[].canonicalMemberID',), 'source_version': ('members[].sourceVersion',),
               'canonical_mbti': ('members[].canonicalMBTI',), 'sort_order': ORDER,
               'identity_ref': PRODUCTION_ONLY, 'idol_member_ref': PRODUCTION_ONLY,
               'name_color': ('speakers.*.nameColor',)},
    'member_name': {c: ('casts[].name', 'speakers.*.name') for c in ('member_id', 'kind', 'locale', 'text')},
    'cast': {'cast_id': ('casts[].gameCastID',), 'role_mbti': ('casts[].roleMBTI', 'casts[].speechTiers'),
             'relation': ('casts[].relation', 'casts[].speechTiers'), 'speaker_id': ('casts[].speakerID',),
             'actor_id': ('casts[].actorID',), 'assignment_kind': ('casts[].assignmentKind',),
             'assignment_status': ('casts[].assignmentStatus',), 'display_order': ('casts[].displayOrder',)},
    'cast_member_assignment': {'cast_id': ('casts[].canonicalMemberID',), 'seq': ('casts[].canonicalMemberID',),
                               'member_id': ('casts[].canonicalMemberID',), 'status': ('casts[].canonicalMemberID',),
                               'reason': PRODUCTION_ONLY, 'decided_on': PRODUCTION_ONLY},
    'cast_name_override': {c: ('casts[].name', 'speakers.*.name') for c in ('cast_id', 'kind', 'locale', 'text')},
    'expression_stage': {c: ACTOR for c in ('cast_id', 'min_affection', 'label', 'asset_id', 'voice_on_click')},
    'asset': {c: ACTOR for c in ('asset_id', 'kind', 'member_id', 'current_revision', 'contains_text')},
    'asset_revision': dict({c: ACTOR for c in ('asset_id', 'revision', 'sha256', 'bytes', 'width', 'height',
                                               'source_kind', 'source_ref', 'creator', 'generator_json', 'license_terms',
                                               'rights_status', 'derived_from', 'replaced_reason', 'created_at')},
                           path=('scenes.*',) + ACTOR, path_root=('scenes.*',) + ACTOR),
    'cast_asset': {c: ACTOR for c in ('cast_id', 'use', 'affection_stage', 'emotion_id', 'asset_id')},
    'actor_layout': {c: ACTOR for c in ('actor_id', 'cast_id', 'legacy_cast_id', 'member_id', 'speaker_id',
                                        'base_asset_id', 'base_revision', 'canvas_json', 'display_size_json',
                                        'anchor_json', 'patches_json', 'animation_json', 'geometry_notes',
                                        'frame_order_json', 'frame_assets_json', 'key_order_json', 'optional_json')},
    'retired_id': {c: PRODUCTION_ONLY for c in ('id', 'id_kind', 'retired_on', 'reason', 'replaced_by')},
    'cast_info_reveal': {c: PRODUCTION_ONLY for c in ('cast_id', 'min_affection', 'info_key', 'text')},
    'route': {'route_id': ('routes',), 'cast_id': ('routes',), 'entry_event_id': ('routes',),
              'finale_event_id': ('routes',), 'runtime_enabled': ('routes',),
              'content_status': ('routes[].contentStatus',), 'display_order': ('routes[].displayOrder',)},
    'route_milestone': {c: ('routes',) for c in ('route_id', 'milestone_key', 'seq', 'event_id')},
    'calendar_entry': {'entry_id': ('calendarEntries[].id',), 'date': ('calendarEntries[].date',),
                       'title': ('calendarEntries[].title',), 'scene_id': ('calendarEntries[].scene',),
                       'allow_activities': ('calendarEntries[].allowActivities',),
                       'activity_budget': ('calendarEntries[].activityBudget',),
                       'time_meaning': ('calendarEntries[].timeMeaning',),
                       'gap_text_draft': ('calendarEntries[].gapFromPrevious.textDraft',),
                       'gap_must_not_imply': ('calendarEntries[].gapFromPrevious.mustNotImply',)},
    'calendar_slot': {c: ('calendarEntries[].mandatoryEvents',) for c in ('entry_id', 'seq', 'event_id', 'milestone_key')},
    'event': {'event_id': ('events[].id',), 'title': ('events[].title',), 'type': ('events[].type',),
              'cast_id': ('events[].gameCastID',), 'repeat_policy': ('events[].repeatPolicy',),
              'scene_id': ('events[].scene',), 'purpose': ('events[].purpose',), 'display_order': ('events[].displayOrder',),
              'not_before': ('events[].availability',), 'not_after': ('events[].availability',),
              'requires_introduction': ('events[].availability',), 'requires_world_flag_id': ('events[].availability',),
              'requires_selected_route_id': ('events[].availability',), 'open_condition_id': ('events[].availability',),
              'resolved_ending_id': ('events[].availability',), 'activity_cost': ('events[].activity',),
              'extra_json': merge('events[].')},
    'template_beat': {'beat_id': ('events[].beatChain[].id',), 'event_id': ('events[].beatChain',),
                      'order_key': ('events[].beatChain[].order',), 'title': ('events[].beatChain[].title',),
                      'scene_id': ('events[].beatChain[].scene',), 'extra_json': merge('events[].beatChain[].'),
                      'focus_from_beat_id': ('events[].beatChain[].activeCastByChoice',),
                      # generation and calculator inputs (stage beat, scene facts, provenance)
                      'stage_split': PRODUCTION_ONLY, 'location_id': PRODUCTION_ONLY, 'season': PRODUCTION_ONLY,
                      'weather': PRODUCTION_ONLY, 'time_of_day': PRODUCTION_ONLY, 'situation_tag_id': PRODUCTION_ONLY,
                      'note': PRODUCTION_ONLY, 'source': PRODUCTION_ONLY},
    'event_prerequisite': {c: ('events[].availability',) for c in ('event_id', 'required_event_id', 'seq')},
    'event_cast_binding': {c: ('events[].effectTargets', 'events[].activeCastIDs') for c in ('event_id', 'cast_id', 'role', 'seq')},
    'choice': {'event_id': ('events[].choice.options[].id',), 'beat_id': ('events[].choice.options[].id',),
               'choice_id': ('events[].choice.id',), 'prompt': ('events[].choice.prompt',),
               'choice_family': PRODUCTION_ONLY},
    'choice_option': {'option_id': ('events[].choice.options[].id',), 'event_id': ('events[].choice.options[].id',),
                      'beat_id': ('events[].choice.options[].id',), 'display_order': ('events[].choice.options[].displayOrder',),
                      'text': ('events[].choice.options[].text',), 'text_key': ('events[].choice.options[].textKey',),
                      'requires_condition_id': ('events[].choice.options[].requires',),
                      'visible_when_condition_id': ('events[].choice.options[].visibleWhen',),
                      'enabled_when_condition_id': ('events[].choice.options[].enabledWhen',),
                      'response_contract': ('events[].choice.options[].responseContract',),
                      'extra_json': merge('events[].choice.options[].'),
                      # score-rule inputs: the scores reach the game as effects and emotionShift
                      'appeal': PRODUCTION_ONLY, 'intent_id': PRODUCTION_ONLY, 'favors_slot': PRODUCTION_ONLY,
                      'soothe_for_emotion': PRODUCTION_ONLY, 'flow': PRODUCTION_ONLY},
    'beat_option_authored': {c: PRODUCTION_ONLY for c in ('option_id', 'slot', 'amount')},
    'beat_option_memory': {c: PRODUCTION_ONLY for c in ('option_id', 'relationship_flag_id', 'mode')},
    'condition': {c: CONDITION_PATHS for c in ('condition_id', 'parent_id', 'seq', 'kind', 'scope', 'cast_id',
                                               'world_flag_id', 'relationship_flag_id', 'clue_id', 'event_id',
                                               'option_id', 'int_value', 'bool_value', 'text_value', 'config_id',
                                               'parameter')},
    'event_line': {'line_id': _lines('id'), 'event_id': _lines('id'), 'beat_id': ('events[].beatChain[].lines',),
                   'section': _lines('id'), 'option_id': ('events[].choice.options[].response',),
                   'reason_variant': ('events[].reasonVariantLines.*[].id',), 'seq': _lines('id'),
                   'speaker_id': _lines('speaker'), 'text': _lines('text'), 'base_tier': TEXT_TABLE,
                   'emotion_tag': PRODUCTION_ONLY, 'stage': ('events[].choice.options[].response[].variants',),
                   'text_key': _lines('textKey'), 'condition_id': _lines('condition'),
                   'variant_key': ('events[].choice.options[].response[].variants',),
                   'reaction_cast_id': ('events[].choice.options[].response[].reactionOf',)},
    'line_variant': {c: TEXT_TABLE for c in ('line_id', 'speech_tier', 'text', 'text_key')},
    'event_callback': {c: ('events[].callbacks',) for c in ('callback_id', 'event_id', 'seq', 'condition_id',
                                                            'when_true', 'when_false', 'runtime_form')},
    'effect': dict({c: EFFECT_PATHS for c in ('seq', 'kind', 'scope', 'cast_id', 'amount', 'world_flag_id',
                                              'relationship_flag_id', 'clue_id', 'value', 'when_condition_id')},
                   effect_id=EFFECT_PATHS, option_id=('events[].choice.options[].effects',),
                   on_complete_event_id=('events[].onComplete',)),
    'event_open_alt': {c: PRODUCTION_ONLY for c in ('event_id', 'seq', 'condition_id')},
    'event_presence_rule': {'event_id': ('events[].presence',), 'max_present': ('events[].presence',),
                            'rank_by': ('events[].presence',), 'min_affection': PRODUCTION_ONLY,
                            'note': PRODUCTION_ONLY, 'source': PRODUCTION_ONLY},
    'event_slot_candidate': {'event_id': ('events[].presence',), 'priority': ('events[].presence',),
                             'cast_id': ('events[].presence',), 'condition_id': ('events[].presence',),
                             'slot': PRODUCTION_ONLY},
    'relationship_checkpoint': {'event_id': ('events[].checkpoint',), 'keep_min': ('events[].checkpoint',),
                                'contender_min': ('events[].checkpoint',), 'note': PRODUCTION_ONLY, 'source': PRODUCTION_ONLY},
    # Line tables of later systems (event outcome, memory, emotion, stage tail, ladder): not exported yet.
    'event_outcome_line': {c: PRODUCTION_ONLY for c in ('event_id', 'cast_id', 'outcome', 'line_id')},
    'event_memory_flag': {c: PRODUCTION_ONLY for c in ('event_id', 'relationship_flag_id')},
    'ladder_template': {c: PRODUCTION_ONLY for c in ('ladder_template_id', 'rung', 'order_key', 'min_affection',
                                                     'beat_count', 'kind')},
    'ladder_rung': {c: PRODUCTION_ONLY for c in ('cast_id', 'rung', 'event_id', 'ladder_template_id')},
    'emotion_line': {c: PRODUCTION_ONLY for c in ('cast_id', 'emotion_id', 'stage', 'line_id')},
    'memory_line': {c: PRODUCTION_ONLY for c in ('cast_id', 'relationship_flag_id', 'line_id')},
    'emotion_shift_line': {c: PRODUCTION_ONLY for c in ('line_id', 'cast_id', 'emotion_id', 'shift_kind', 'text',
                                                        'base_tier', 'text_key')},
    'stage_tail_line': {c: PRODUCTION_ONLY for c in ('line_id', 'cast_id', 'stage', 'result', 'text', 'base_tier', 'text_key')},
    'stage_meaning': {c: PRODUCTION_ONLY for c in ('stage', 'face_note', 'dialogue_note', 'source', 'note', 'relation_ko')},
    'boundary': {'boundary_id': ('boundaries[].id',), 'kind': ('boundaries[].kind',),
                 'after_event_id': ('boundaries[].afterEventID',), 'route_id': ('boundaries[].routeID',),
                 'zero_candidate_ending_id': ('boundaries[].zeroCandidateEndingID',),
                 'decline_reason': ('boundaries[].declineReason',), 'one_candidate': ('boundaries[].oneCandidate',),
                 'priority': ('boundaries[].priority',), 'resolution': ('boundaries[].resolution',), 'sort_order': ORDER},
    'boundary_route': {c: ('boundaries[].eligibleRouteIDs',) for c in ('boundary_id', 'route_id', 'seq')},
    'ending': {'ending_id': ('endings[].endingID', 'routes'), 'route_id': ('endings[].routeID', 'routes'),
               'cast_id': ('endings[].gameCastID',), 'kind': ('endings[].kind', 'routes'),
               'event_id': ('endings[].eventID',), 'content_scope': ('endings[].contentScope',),
               'official': ('endings[].official',), 'sort_order': ORDER},
    'content_provenance': {c: PRODUCTION_ONLY for c in ('seed_table', 'seed_row_key', 'candidate_id', 'run_id',
                                                        'input_hash', 'approved_at')},
    'event_card': {c: PRODUCTION_ONLY for c in ('event_id', 'contract', 'body_json', 'skeleton_hash', 'scenes_hash',
                                                'manuscript_hash', 'provenance_json')},
    'option_card': {c: PRODUCTION_ONLY for c in ('event_id', 'beat_id', 'contract', 'body_json', 'event_card_hash',
                                                 'provenance_json')},
    'location': {c: PRODUCTION_ONLY for c in ('location_id', 'name', 'scene_id')},
    'quest': {c: PRODUCTION_ONLY for c in ('quest_id', 'kind', 'title')},
    'item': {c: PRODUCTION_ONLY for c in ('item_id', 'kind', 'name')},
    'memory_fragment': {c: PRODUCTION_ONLY for c in ('fragment_id', 'sort_order', 'title')},
}

CLASS_ORDER = ('S', 'T', 'D')
CATEGORY = {'S': 'structure', 'T': 'text', 'D': 'note', 'production-only': 'production-only', 'asset': 'asset'}


def save_contract(runtime_root=None):
    """The runtime's save_contract module (standard library only), loaded from the game folder."""
    path = pathlib.Path(runtime_root or RUNTIME) / 'game/save_contract.py'
    name = '_yeardb_save_contract'
    module = sys.modules.get(name)
    if module is None or getattr(module, '__file__', None) != str(path):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules[name] = module
    return module


def _merged_keys(seed_dir, table, column):
    path = pathlib.Path(seed_dir) / f'{table}.jsonl'
    keys = set()
    if path.exists():
        for raw in path.read_text(encoding='utf-8').splitlines():
            if raw.strip():
                value = json.loads(raw)[column]
                value = json.loads(value) if isinstance(value, str) else value
                keys |= set(value or {})
    return sorted(keys)


def paths_of(table, column, seed_dir):
    """The year.json paths a column reaches (merge columns: one per key in the seed, after RENAMED)."""
    out = []
    for path in EXPORT_PATHS[table][column]:
        if path.startswith('@merge:'):
            prefix = path[len('@merge:'):]
            for key in _merged_keys(seed_dir, table, column):
                renamed = RENAMED.get(prefix, {}).get(key, key)
                if renamed is not None:
                    out.append(prefix + renamed)
        else:
            out.append(path)
    return out


def column_class(table, column, seed_dir, contract=None):
    """'S', 'T', 'D' (strongest of its paths), 'asset' (actor files only) or 'production-only'."""
    contract = contract or save_contract()
    spec = EXPORT_PATHS[table][column]
    if not spec:
        return 'production-only'
    if spec == ORDER:
        return 'T'
    classes = set()
    for path in paths_of(table, column, seed_dir):
        if path == '@actor':
            classes.add('asset')
        elif path != '@order':
            try:
                classes.add(contract.classify(path))
            except contract.ContractError:
                raise CliError('D001', f'unclassified export path for {table}.{column}: {path}') from None
    for kind in CLASS_ORDER:
        if kind in classes:
            return kind
    return 'asset' if 'asset' in classes else 'production-only'


def check(seed_dir, content_tables, columns_of):
    """Rows (table, column, class, paths) for every content column; CliError D001 on a gap or an unclassified path."""
    contract = save_contract()
    rows = []
    for table in content_tables:
        cols = columns_of(table)
        mapped = EXPORT_PATHS.get(table)
        if mapped is None:
            raise CliError('D001', f'content table without an export-path entry: {table}')
        missing, stale = sorted(set(cols) - set(mapped)), sorted(set(mapped) - set(cols))
        if missing or stale:
            raise CliError('D001', f'{table}: columns without an export-path entry {missing}, entries without a column {stale}')
        for column in cols:
            rows.append((table, column, column_class(table, column, seed_dir, contract), paths_of(table, column, seed_dir)))
    extra = sorted(set(EXPORT_PATHS) - set(content_tables))
    if extra:
        raise CliError('D001', f'export-path entries for tables that are not content tables: {extra}')
    return rows
