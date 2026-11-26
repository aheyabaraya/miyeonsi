"""Korean voice checker for heroine and player lines (docs/design/voice/README.md).

Production-time only; the game never imports this package.

    python3 -m db.tools.voice check --profile db/voice/profiles/type.ENFP.voice.json --input lines.jsonl
    python3 -m db.tools.voice scene-report [--check]

agentq ingest calls `check_variants_ingest` (format → voice → score rule, INGEST_SPEC §2).
"""
import json
from .check import (CHECKER_VERSION, check_line, check_variants, check_batch, choice_skew, tier_for)
from .profile import (PROFILES_DIR, VoiceProfileError, from_dict, load_profile, profile_fingerprint)

__all__ = ['CHECKER_VERSION', 'check_line', 'check_variants', 'check_batch', 'choice_skew', 'tier_for',
           'load_profile', 'profile_fingerprint', 'VoiceProfileError', 'check_variants_ingest']


def check_variants_ingest(variants, profile, ctx):
    """agentq adapter: `profile` is the registry bundle {id, version, text}; returns {tier: result v1}.

    Variant-level issues (VARIANT_MISSING, VARIANT_CONTENT_DRIFT …) are copied into every tier result so
    the queue keeps them under `voice_findings_json` (F20 spec: {tier: issues}).
    """
    if isinstance(profile, dict) and 'text' in profile and '_sha256' not in profile:
        data = json.loads(profile['text'])
        prof = from_dict(data, profiles_dir=PROFILES_DIR, where=profile.get('id') or 'registry voice')
        if profile.get('id') and prof.get('profileID') != profile['id']:
            raise VoiceProfileError(f'registry voice id {profile["id"]} != profile {prof.get("profileID")}')
    else:
        prof = profile
    res = check_variants(variants, prof, ctx)
    out = {}
    for tier in variants:
        r = res['tiers'].get(tier)
        if r is None:   # tier name outside polite/casual: report as a failed result for that tier
            r = check_line(variants[tier], prof, ctx)
            r['verdict'] = 'warn' if r['verdict'] == 'pass' else r['verdict']
        r = dict(r)
        r['issues'] = list(r['issues']) + [dict(i, variantLevel=True) for i in res['issues']]
        rank = {'pass': 0, 'author_exception': 0, 'warn': 1, 'fail': 2}
        worst = max([r['verdict']] + [i['severity'] for i in res['issues']], key=lambda v: rank[v])
        r['verdict'] = worst
        out[tier] = r
    return out
