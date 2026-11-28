"""Shared helpers for runtime/save contract tests (R5, M2, C2, C9, C10)."""
import copy, hashlib, io, json, pathlib, sys, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
GAME = ROOT / 'game'
for extra in (GAME, ROOT / 'tests/phase3'):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))
import p2_core as core  # noqa: E402
import save_contract  # noqa: E402
import narrative_loader, lua_loader, content_loader  # noqa: E402

FIXTURES = ROOT / 'tests/save-fixtures'


def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))


PROTOTYPE_CASTS = ('cast.01', 'cast.04', 'cast.08')   # the three heroines with events (Saeyan route, Lua, Natsu)


def prototype_year(year):
    """year.json reduced to the three prototype heroines. PR #59 added 13 generated casts (cast.02, 03, 05-07, 09-16)
    with seed rows and no events. The synthetic catalogs these tests build add their own cast.02/cast.03 and
    members M92/M93 on top of the year, so those tests build from PROTOTYPE_YEAR, which drops the generated casts,
    their members, speakers and initial-profile values. Tests of the shipped data (format-5 story.json, the exported
    save fixtures, the real catalogs) keep reading YEAR and expect all 16 casts."""
    year = copy.deepcopy(year)
    # A generated cast stays when an event of the year already uses her (a heroine_short first meeting, event table).
    used = {c for e in year['events'] for key in ('effectTargets', 'activeCastIDs') for c in e.get(key, [])}
    used |= {e['gameCastID'] for e in year['events'] if e.get('gameCastID')}
    wanted = set(PROTOTYPE_CASTS) | used
    keep = [c for c in year['casts'] if c['gameCastID'] in wanted]
    gone = [c for c in year['casts'] if c['gameCastID'] not in wanted]
    members = {c['canonicalMemberID'] for c in keep}
    year['casts'] = keep
    year['members'] = [m for m in year['members'] if m['canonicalMemberID'] in members]
    for c in gone:
        year['speakers'].pop(c['speakerID'], None)
    for profile in year['initialProfiles'].values():
        profile['affection'] = {k: v for k, v in profile['affection'].items() if k in wanted}
    return year


YEAR = load(GAME / 'data/year.json')
PROTOTYPE_YEAR = prototype_year(YEAR)   # for tests that add their own synthetic heroines on top of the year
BUNDLE = load(GAME / 'data/narrative/annual-bundle.json')
LUA = load(GAME / 'data/narrative/lua-slice.json')
APPROVED = load(GAME / 'data/narrative/approved-rules.json')
COMPAT = load(GAME / 'data/save_migrations.json')
INVENTORIES = {fp: load(GAME / 'data/save_structures' / (fp + '.json')) for fp in COMPAT['inventoryFiles']}


def with_compat(catalog, compat=None, inventories=None):
    return core.attach_save_compat(catalog, compat or COMPAT, inventories or INVENTORIES)


def annual(year=None, bundle=None):
    year = year or YEAR
    bundle = copy.deepcopy(bundle or BUNDLE)
    bundle['sourceSHA256'] = hashlib.sha256(json.dumps(year, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()
    return with_compat(narrative_loader.build_annual_catalog(year, bundle))


def format5(story=None, texts=None):
    return with_compat(content_loader.build_catalog(story or load(GAME / 'data/story.json'),
                                                    texts or load(GAME / 'data/text.ko.json')))


def lua(year=None, slice_bundle=None):
    return with_compat(lua_loader.build_lua_catalog(year or YEAR, slice_bundle or LUA, APPROVED))


# ------------------------------------------------------------ text mutation

RENAMED = '루미'  # replaces 새얀 everywhere display text names her


def _mutate_strings(value, keys):
    """Append a marker to every string under the given dict keys (display text)."""
    if isinstance(value, dict):
        for k, v in list(value.items()):
            if k in keys and isinstance(v, str):
                value[k] = v.replace('새얀', RENAMED) + ' ·'
            else:
                _mutate_strings(v, keys)
    elif isinstance(value, list):
        for item in value:
            _mutate_strings(item, keys)


def text_mutated_inputs():
    """A "text-only patch": every display field changes, nothing structural does.

    Dialogue, prompts, choices, titles and date bridges change; the heroine is
    renamed; her art source member is swapped (M01 -> M99, an ID no member uses; M09 became a real member with PR #59); display order flips.
    """
    year = copy.deepcopy(YEAR)
    bundle = copy.deepcopy(BUNDLE)
    slice_bundle = copy.deepcopy(LUA)
    _mutate_strings(year['events'], {'text', 'prompt', 'title'})
    _mutate_strings(year['calendarEntries'], {'title', 'textDraft'})
    for cast in year['casts']:
        cast['name'] = RENAMED if cast['name'] == '새얀' else cast['name'] + '라'
        cast['displayOrder'] = -cast['displayOrder']
        if cast['canonicalMemberID'] == 'M01':
            cast['canonicalMemberID'] = 'M99'
    for member in year['members']:
        if member['canonicalMemberID'] == 'M01':
            member['canonicalMemberID'] = 'M99'
    for sid, speaker in year['speakers'].items():
        speaker['name'] = (RENAMED if speaker['name'] == '새얀' else speaker['name'] + ' ·') if speaker['name'] else ''
    for key in list(year['scenes']):
        year['scenes'][key] = str(year['scenes'][key]) + '?v=2'
    for event in year['events']:
        event['displayOrder'] = -event.get('displayOrder', 0)
        for option in (event.get('choice') or {}).get('options', []):
            option['displayOrder'] = -option.get('displayOrder', 0)
    for template in bundle['module']['templates'].values():
        for key in template['text']:
            template['text'][key] = template['text'][key].replace('새얀', RENAMED) + ' ·'
    for character in bundle['module']['characters'].values():
        if character['canonicalMemberID'] == 'M01':
            character['canonicalMemberID'] = 'M99'
    for template in slice_bundle['module']['templates'].values():
        for key in template['text']:
            template['text'][key] = template['text'][key] + ' ·'
    _mutate_strings(slice_bundle['events'], {'title'})
    return year, bundle, slice_bundle


def text_mutated_catalogs():
    year, bundle, slice_bundle = text_mutated_inputs()
    return annual(year, bundle), lua(year, slice_bundle)


# ------------------------------------------------------------ fixtures

def fixture_sets():
    if not FIXTURES.exists():
        return []
    return sorted(p for p in FIXTURES.iterdir() if (p / 'manifest.json').exists())


def save_json(path):
    """The JSON metadata member of a native Ren'Py save (zip), no unpickling."""
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read('json').decode('utf-8'))


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
