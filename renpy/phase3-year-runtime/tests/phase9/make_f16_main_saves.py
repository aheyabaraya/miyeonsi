#!/usr/bin/env python3
"""Make the main-build save states used by test_event_merge.py (F16 runtime).

The states must come from the game as it was BEFORE the merge (main df2e682: 30 scene events,
groupOutcome), and the current runtime can no longer compile that content. So this script runs
against a checkout of that build and only writes JSON:

    python3 tests/phase9/make_f16_main_saves.py <main checkout>/renpy/phase3-year-runtime \
        tests/phase9/f16-main-saves

Each file is the reducer state (what script.rpy keeps as the JSON preflight of a save) at one position,
reached with real commands: begin / advance / the first available option / rest / next_day.
These are save-compatibility fixtures, not balance witnesses (manifest `purpose`).
"""
import json, pathlib, sys

PURPOSE = 'Save-compatibility fixtures only: reducer states written by the main build df2e682 to test loading them into the merged F16 game. Not balance witnesses; the QA witness schedules are renpy/phase3-saeyan-year/qa/MBTI_BUDGET.json.'

STOPS = {
    # name -> (description, stop predicate)
    'march-night': ('night after 2024-03-29 (all March scene events done)',
                    lambda s, c: s['mode'] == 'night' and s['calendar']['entryID'] == 'p3.cal.2024-03-29'),
    'march-entry': ('inside p3.common.m03.entry (no choice in March yet)',
                    lambda s, c: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.entry'),
    'march-b1-choice': ('at the p3.common.m03.b1 choice, before choosing',
                        lambda s, c: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.b1'
                        and c['core'].current_node(s, c['cat'])['kind'] == 'choice'),
    'march-b2': ('inside p3.common.m03.b2 (b1 already chosen)',
                 lambda s, c: s['mode'] == 'story' and s['cursor']['eventID'] == 'p3.common.m03.b2'),
    'october-night': ('night after 2024-10-24 (all October scene events done)',
                      lambda s, c: s['mode'] == 'night' and s['calendar']['entryID'] == 'p3.cal.2024-10-24'),
}


def main(runtime_root, out_dir):
    runtime_root = pathlib.Path(runtime_root).resolve()
    game = runtime_root / 'game'
    sys.path.insert(0, str(game))
    import p2_core as core
    import content_loader
    load = lambda p: json.loads((game / 'data' / p).read_text(encoding='utf-8'))
    cat = content_loader.build_catalog(load('story.json'), load('text.ko.json'))
    ctx = {'core': core, 'cat': cat}
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {'source': 'main df2e682 (pre-F16 scene events)', 'structureFingerprint': cat['structureFingerprint'],
                'purpose': PURPOSE, 'saves': {}}
    for name, (meaning, stop) in STOPS.items():
        state = core.new_run(cat, '검수', 'f16-' + name, profile_id='qa.initial.0', comparison='gt')
        for _ in range(6000):
            if stop(state, ctx):
                break
            mode = state['mode']
            item = None
            if mode == 'calendar':
                kind = 'begin'
            elif mode == 'night':
                kind = 'next_day'
            elif mode == 'agenda':
                kind = 'rest'
            elif mode == 'story':
                node = core.current_node(state, cat)
                if node['kind'] == 'choice':
                    kind = 'choose'
                    item = next(o['id'] for o in node['options'] if core.evaluate(o.get('requires'), state, cat))
                else:
                    kind = 'advance'
            else:
                raise SystemExit('stuck in ' + mode + ' for ' + name)
            state, status = core.execute(state, cat, core.command_for(state, kind, item))
            assert status == 'Committed', status
        else:
            raise SystemExit('position not reached: ' + name)
        (out_dir / (name + '.json')).write_text(json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + '\n',
                                                encoding='utf-8')
        manifest['saves'][name] = meaning
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + '\n',
                                           encoding='utf-8')
    print('wrote', len(STOPS), 'states to', out_dir)


if __name__ == '__main__':
    main(*sys.argv[1:3])
