#!/usr/bin/env python3
"""Save compatibility data tool (design: docs/design/runtime-save-contract/README.md 4.2).

  python3 scripts/save_compat.py check              # release gate, run by local_verify.sh
  python3 scripts/save_compat.py snapshot [--release BUILD]
      Write the ID inventory of every current playable catalog structure to
      game/data/save_structures/<fp>.json. --release BUILD also records the structures
      as shipped, so every later build must keep a path to them.
  python3 scripts/save_compat.py legacy-v4
      Map the current content's schema-4 whole-input hash to its structure
      fingerprint (one-time recognition of pre-schema-5 saves).

Never edits content. Never rewrites an existing inventory with different bytes.
"""
import argparse, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
GAME = ROOT / 'game'
sys.path.insert(0, str(GAME))
import p2_core, save_contract, narrative_loader, lua_loader  # noqa: E402

COMPAT = GAME / 'data/save_migrations.json'
STRUCTURES = GAME / 'data/save_structures'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def catalogs():
    year = load(GAME / 'data/year.json')
    annual = narrative_loader.build_annual_catalog(year, load(GAME / 'data/narrative/annual-bundle.json'))
    lua = lua_loader.build_lua_catalog(year, load(GAME / 'data/narrative/lua-slice.json'),
                                       load(GAME / 'data/narrative/approved-rules.json'))
    return {'saeyan': annual, 'lua': lua}


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def read_compat():
    if COMPAT.exists():
        return load(COMPAT)
    return {'schema': 1, 'note': 'Save compatibility data. Edit through scripts/save_compat.py and reviewed migration entries.',
            'inventoryFiles': [], 'releasedStructures': [], 'legacySchema4': {}, 'migrations': []}


def inventories(compat):
    return {fp: load(STRUCTURES / (fp + '.json')) for fp in compat['inventoryFiles']}


def write_compat(compat):
    compat['inventoryFiles'] = sorted(set(compat['inventoryFiles']))
    compat['releasedStructures'] = sorted(compat['releasedStructures'], key=lambda r: (r['route'], r['structureFingerprint']))
    COMPAT.write_text(dump(compat), encoding='utf-8')


def snapshot(release):
    compat = read_compat()
    STRUCTURES.mkdir(parents=True, exist_ok=True)
    for name, catalog in catalogs().items():
        fp = catalog['structureFingerprint']
        path = STRUCTURES / (fp + '.json')
        text = dump(catalog['inventory'])
        if path.exists() and path.read_text(encoding='utf-8') != text:
            raise SystemExit('Inventory bytes differ for existing structure ' + fp)
        path.write_text(text, encoding='utf-8')
        compat['inventoryFiles'].append(fp)
        if release and not any(r['structureFingerprint'] == fp for r in compat['releasedStructures']):
            compat['releasedStructures'].append({'route': name, 'structureFingerprint': fp, 'build': release})
        print(name, fp)
    write_compat(compat)


def legacy_v4():
    compat = read_compat()
    for name, catalog in catalogs().items():
        compat['legacySchema4'][catalog['legacyContractFingerprint']] = catalog['structureFingerprint']
        print(name, catalog['legacyContractFingerprint'], '->', catalog['structureFingerprint'])
    write_compat(compat)


def check():
    compat, inv = save_contract.load_compat(read_compat(), inventories(read_compat()))
    problems = []
    for old, new in compat['legacySchema4'].items():
        if new not in inv:
            problems.append('legacySchema4 target without inventory: ' + new)
    for row in compat['releasedStructures']:
        if row['structureFingerprint'] not in inv:
            problems.append('released structure without inventory: ' + row['structureFingerprint'])
    for step in compat['migrations']:
        if step['from'] not in inv or step['to'] not in inv:
            problems.append('migration endpoint without inventory: %s -> %s' % (step['from'], step['to']))
    current = catalogs()
    for name, catalog in current.items():
        if catalog['structureFingerprint'] not in inv:
            problems.append(name + ': current structure has no inventory; run snapshot after review')
    # Release gate: every shipped structure of a route must reach that route's
    # current structure (same, auto-additive or a reviewed migration chain).
    for row in compat['releasedStructures']:
        catalog = current.get(row['route'])
        if catalog is None:
            problems.append('released route no longer built: ' + row['route'])
        elif save_contract.release_gaps(dict(compat, releasedStructures=[row]), inv, catalog):
            problems.append(row['route'] + ': released structure has no path to current: ' + row['structureFingerprint'])
    for p in problems:
        print('FAIL', p)
    if problems:
        raise SystemExit(1)
    print('save compatibility OK: %d inventories, %d released, %d legacy, %d migrations' % (
        len(inv), len(compat['releasedStructures']), len(compat['legacySchema4']), len(compat['migrations'])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('check', 'snapshot', 'legacy-v4'))
    parser.add_argument('--release', metavar='BUILD', help='record current structures as shipped in this build')
    args = parser.parse_args()
    {'check': check, 'snapshot': lambda: snapshot(args.release), 'legacy-v4': legacy_v4}[args.command]()
