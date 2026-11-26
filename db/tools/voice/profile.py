"""Voice profile loading, inheritance and fingerprints (voice README §3, §9.2)."""
import copy, hashlib, json, pathlib, unicodedata

SCHEMA = 'miyeonsi.voice_profile.v1'
PROFILES_DIR = pathlib.Path(__file__).resolve().parents[2] / 'voice' / 'profiles'
# Keys the checker reads (README §9.2 checkSHA256). habits/sources/status/basis/version are excluded.
CHECK_KEYS = ('speechLevel', 'endings', 'punctuation', 'emoticon', 'length', 'reference', 'interjections',
              'stages', 'speechTiers', 'cute', 'intimacy', 'emotions', 'forbidden', 'style', 'kind', 'choice')
CONCAT_KEYS = ('forbidden',)   # global forbidden entries cannot be lifted (README §3.2)


class VoiceProfileError(Exception):
    pass


def canonical(obj):
    text = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return unicodedata.normalize('NFC', text)


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k in CONCAT_KEYS and isinstance(v, list) and isinstance(out.get(k), list):
            out[k] = out[k] + copy.deepcopy(v)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def apply_overlay(profile, overlay):
    """Apply {"a.b.c": value} dotted overrides (stages / emotions, README §3.4 order)."""
    out = copy.deepcopy(profile)
    for dotted, value in (overlay or {}).items():
        node = out
        parts = dotted.split('.')
        for p in parts[:-1]:
            if not isinstance(node.get(p), dict):
                node[p] = {}
            node = node[p]
        node[parts[-1]] = copy.deepcopy(value)
    return out


def _read(path):
    try:
        raw = pathlib.Path(path).read_text(encoding='utf-8')
        return json.loads(raw)
    except (OSError, json.JSONDecodeError) as e:
        raise VoiceProfileError(f'cannot read voice profile {path}: {e}') from e


def _validate(data, where):
    if not isinstance(data, dict) or data.get('schema') != SCHEMA:
        raise VoiceProfileError(f'{where}: schema must be {SCHEMA}')
    for key in ('profileID', 'version', 'status'):
        if not isinstance(data.get(key), str) or not data[key]:
            raise VoiceProfileError(f'{where}: missing {key}')
    if data['status'] not in ('draft', 'approved'):
        raise VoiceProfileError(f'{where}: status must be draft or approved')


def profile_file(profile_id):
    """File name of a profile ID: voice.global, voice.player, voice.type.<MBTI>, voice.cast.<castID>."""
    for prefix, fmt in (('voice.type.', 'type.{}.voice.json'), ('voice.cast.', 'cast.{}.voice.json')):
        if profile_id.startswith(prefix):
            return fmt.format(profile_id[len(prefix):])
    if profile_id == 'voice.player':
        return 'player.voice.json'
    return f'{profile_id}.json'


def resolve(data, *, profiles_dir=None, where='profile', _seen=()):
    """Merge `extends` chains. Returns the merged dict (without `extends`)."""
    _validate(data, where)
    if data['profileID'] in _seen:
        raise VoiceProfileError(f'{where}: extends cycle at {data["profileID"]}')
    parent_id = data.get('extends')
    if not parent_id:
        return copy.deepcopy(data)
    pdir = pathlib.Path(profiles_dir or PROFILES_DIR)
    parent = _read(pdir / profile_file(parent_id))
    base = resolve(parent, profiles_dir=pdir, where=parent_id, _seen=_seen + (data['profileID'],))
    own = {k: v for k, v in data.items() if k != 'extends'}
    merged = deep_merge(base, own)
    merged['extendsChain'] = [parent_id] + base.get('extendsChain', [])
    return merged


class VoiceProfile(dict):
    """Merged profile dict with sha256 attributes."""

    @property
    def sha256(self):
        return self['_sha256']


def from_dict(data, *, profiles_dir=None, where='profile'):
    merged = resolve(data, profiles_dir=profiles_dir, where=where)
    body = {k: v for k, v in merged.items() if not k.startswith('_')}
    prof = VoiceProfile(merged)
    prof['_sha256'] = sha256_text(canonical(body))
    prof['_checkSha256'] = sha256_text(canonical({k: body[k] for k in CHECK_KEYS if k in body}))
    return prof


def load_profile(path, *, profiles_dir=None):
    path = pathlib.Path(path)
    data = _read(path)
    prof = from_dict(data, profiles_dir=profiles_dir or path.parent, where=str(path))
    prof['_path'] = str(path)
    return prof


def profile_fingerprint(profile, *, checker_version, repo_root=None):
    """R1 staleness bundle (README §9.2)."""
    doc_path = profile.get('voiceDoc')
    doc_sha = None
    if doc_path and repo_root is not None:
        p = pathlib.Path(repo_root) / doc_path
        if p.is_file():
            doc_sha = hashlib.sha256(p.read_bytes()).hexdigest()
    return {
        'schema': 'miyeonsi.voice_fingerprint.v1',
        'profileID': profile.get('profileID'),
        'mbti': profile.get('mbti'),
        'version': profile.get('version'),
        'profileSHA256': profile['_sha256'],
        'checkSHA256': profile['_checkSha256'],
        'voiceDocPath': doc_path,
        'voiceDocSHA256': doc_sha,
        'checkerVersion': checker_version,
    }
