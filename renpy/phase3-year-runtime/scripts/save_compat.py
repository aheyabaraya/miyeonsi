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
  python3 scripts/save_compat.py describe
      Print the current structure fingerprint of every route as JSON.
  python3 scripts/save_compat.py draft --from ROUTE=FINGERPRINT [--from ...] [--basis TEXT]
      After content or registry changes (db.tools.register): write the inventory of each route whose structure
      changed since FINGERPRINT and, when casts were added, a drafted `mapped` migration step whose approvedBy
      starts with NEEDS-APPROVAL-REFERENCE. `check` fails until a human replaces that marker with the real
      approval reference. A change that removes or renames an ID is refused: it needs a migration written by hand.

Never edits content. Never rewrites an existing inventory with different bytes.
"""
import argparse, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
GAME = ROOT / 'game'
sys.path.insert(0, str(GAME))
import p2_core, save_contract, content_loader, lua_loader  # noqa: E402

COMPAT = GAME / 'data/save_migrations.json'
STRUCTURES = GAME / 'data/save_structures'
APPROVAL_MARKER = 'NEEDS-APPROVAL-REFERENCE'   # a drafted step carries this until a human names the approval


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def catalogs():
    year = load(GAME / 'data/year.json')
    annual = content_loader.build_catalog(load(GAME / 'data/story.json'), load(GAME / 'data/text.ko.json'))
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


def describe():
    print(json.dumps({name: catalog['structureFingerprint'] for name, catalog in catalogs().items()}, sort_keys=True))


def additions(old, new):
    """(added IDs by kind, problems): what the new inventory adds to the old one, and every ID it removes or changes."""
    added, problems = {}, []
    for key in ('nodes', 'choices', 'events', 'casts'):
        problems += ['%s %s changed or removed' % (key, k) for k, v in sorted(old[key].items()) if new[key].get(k) != v]
        added[key] = sorted(set(new[key]) - set(old[key]))
    for key in ('routes', 'boundaries', 'calendar', 'initialProfiles', 'worldFlags', 'relationshipFlags', 'clues'):
        problems += ['%s %s removed' % (key, k) for k in sorted(set(old[key]) - set(new[key]))]
        added[key] = sorted(set(new[key]) - set(old[key]))
    if old['rulesFingerprint'] != new['rulesFingerprint'] and not added['casts']:
        problems.append('rules fingerprint changed without a new cast: needs a reviewed rules policy')
    return added, problems


def draft(froms, basis):
    """Inventory (and, for added casts, a drafted `mapped` step) for each route whose structure changed."""
    compat = read_compat()
    inv = inventories(compat)
    report, failed = {}, False
    STRUCTURES.mkdir(parents=True, exist_ok=True)
    for name, catalog in catalogs().items():
        fp, old = catalog['structureFingerprint'], froms.get(name)
        if old is None or old == fp:
            report[name] = {'structure': 'unchanged', 'fingerprint': fp}
            continue
        if old not in inv:
            report[name] = {'error': 'the previous structure %s has no inventory' % old}
            failed = True
            continue
        added, problems = additions(inv[old], catalog['inventory'])
        if problems:
            report[name] = {'error': 'not additive; write a reviewed migration by hand', 'problems': problems}
            failed = True
            continue
        path, text = STRUCTURES / (fp + '.json'), dump(catalog['inventory'])
        if path.exists() and path.read_text(encoding='utf-8') != text:
            raise SystemExit('Inventory bytes differ for existing structure ' + fp)
        path.write_text(text, encoding='utf-8')
        compat['inventoryFiles'].append(fp)
        step = None
        if added['casts'] and not any(s['from'] == old for s in compat['migrations']):
            counts = ', '.join('%d %s' % (len(v), k) for k, v in sorted(added.items()) if v)
            step = {'approvedBy': '%s: %s' % (APPROVAL_MARKER, basis),
                    'castChanges': {cid: {'policy': 'add'} for cid in added['casts']},
                    'from': old, 'idMap': {}, 'kind': 'mapped', 'rulesPolicy': 'none', 'to': fp,
                    'note': 'Drafted by db.tools.register. Added casts: %s. Checked additive by comparing the two ID '
                            'inventories (%s new); no event, node, choice, calendar day, flag, route or boundary was '
                            'removed or renamed. Old saves gain a relationship for each added cast at the save\'s '
                            'initial-profile value.' % (', '.join(added['casts']), counts)}
            compat['migrations'].append(step)
        report[name] = {'structure': 'changed', 'from': old, 'to': fp, 'inventory': 'written',
                        'added': {k: len(v) for k, v in added.items() if v}, 'draftedStep': bool(step)}
    if not failed:
        write_compat(compat)
    print(json.dumps(report, sort_keys=True, ensure_ascii=False))
    return 1 if failed else 0


def check():
    compat, inv = save_contract.load_compat(read_compat(), inventories(read_compat()))
    problems = []
    for step in compat['migrations']:
        approval = step.get('approvedBy')
        if not isinstance(approval, str) or not approval.strip() or approval.startswith(APPROVAL_MARKER):
            problems.append('migration %s -> %s has no approval reference (replace %s with the real reference)' % (
                step['from'][:12], step['to'][:12], APPROVAL_MARKER))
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
    parser.add_argument('command', choices=('check', 'snapshot', 'legacy-v4', 'describe', 'draft'))
    parser.add_argument('--release', metavar='BUILD', help='record current structures as shipped in this build')
    parser.add_argument('--from', dest='froms', action='append', default=[], metavar='ROUTE=FINGERPRINT',
                        help='draft: the structure of a route before the change (repeatable)')
    parser.add_argument('--basis', default='drafted by db.tools.register', help='draft: the reason written into the step')
    args = parser.parse_args()
    if args.command == 'draft':
        raise SystemExit(draft(dict(item.split('=', 1) for item in args.froms), args.basis))
    {'check': check, 'snapshot': lambda: snapshot(args.release), 'legacy-v4': legacy_v4, 'describe': describe}[args.command]()
