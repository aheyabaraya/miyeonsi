"""Normalize authored annual events into explicit graph modules."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'game') not in sys.path:
    sys.path.insert(0, str(ROOT / 'game'))
import p2_core
from narrative_normalize import normalize_event


def build_bundle(year_raw, config, approved_rules):
    raw = json.loads(year_raw) if isinstance(year_raw, str) else year_raw
    legacy = p2_core.compile_catalog(raw)
    templates, bindings = {}, {}
    for eid, event in legacy['events'].items():
        config_id = config['eventCharacters'].get(eid)
        if event['gameCastID'] is not None and config_id is None:
            raise ValueError('Missing explicit event character config: ' + eid)
        template, binding = normalize_event(legacy, eid, config_id)
        if eid == 'p3.saeyan.a01':
            old_start = template['start']
            template['text']['reflectivePrelude'] = '[개발용 성향 설정 비교] 사진을 보기 전에, 각자 떠올린 장면을 잠깐 메모하기로 했다.'
            template['nodes'] += [dict(id='reflectivePrelude', kind='dialogue', speaker='narrator', textKey='reflectivePrelude', next=old_start),
                                  dict(id='entryStyle', kind='branch', cases=[dict(priority=10, when=dict(kind='personality', parameter='approach', value='shared_action'), next=old_start)], otherwise='reflectivePrelude')]
            template['start'] = 'entryStyle'
        templates[binding['templateID']] = template
        bindings[eid] = binding
    bundle = {'sourceEventIDs': list(bindings),
              'sourceSHA256': hashlib.sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest(),
              'bindings': bindings,
              'module': {'moduleVersion': 1, 'developmentOnly': True, 'profiles': config['profiles'],
                         'characters': config['characters'], 'templates': templates}}
    bundle['approvedRules'] = approved_rules
    return bundle


def render_bundle(bundle):
    return json.dumps(bundle, ensure_ascii=False, indent=2) + '\n'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    raw = (ROOT / 'game/data/year.json').read_text(encoding='utf-8')
    config = json.loads((ROOT / 'game/data/narrative/annual-config.json').read_text(encoding='utf-8'))
    rules = json.loads((ROOT / 'game/data/narrative/approved-rules.json').read_text(encoding='utf-8'))
    bundle = build_bundle(raw, config, rules)
    text = render_bundle(bundle)
    dest = ROOT / 'game/data/narrative/annual-bundle.json'
    if '--check' in argv:
        assert dest.read_text(encoding='utf-8') == text, 'Stale annual-bundle.json: regenerate with build_annual_module.py'
    else:
        dest.write_text(text, encoding='utf-8')
    print('Generated %d explicit annual event templates; no new prose variants claimed' % len(bundle['bindings']))


if __name__ == '__main__':
    main()
