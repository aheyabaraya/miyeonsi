"""Authored fictional personality configuration. No psychological inference or IO.

Precedence: profile defaults < character parameter overrides. Voice is authored
per identity, never generated from the four-letter label. Identity != MBTI.
"""
import copy

PARAMETERS = {'approach': ('shared_action', 'private_reflection'),
              'disclosure': ('immediate', 'gradual')}
MBTI_TYPES = {a+b+c+d for a in 'EI' for b in 'SN' for c in 'TF' for d in 'JP'}


def resolve_profiles(bundle, cast_registry, require):
    require(isinstance(bundle, dict), 'Narrative module must be an object')
    require(set(bundle) == {'moduleVersion', 'developmentOnly', 'profiles', 'characters', 'templates'},
            'Unknown or missing narrative module field')
    require(bundle['moduleVersion'] == 1 and bundle['developmentOnly'] is True,
            'Unsupported narrative module version or production activation')
    require(isinstance(bundle['profiles'], dict) and bool(bundle['profiles']), 'Missing personality profiles')
    for pid, profile in bundle['profiles'].items():
        require(isinstance(pid, str) and bool(pid) and isinstance(profile, dict), 'Invalid profile registry')
        require(set(profile) == {'mbti', 'parameters'}, 'Invalid personality profile fields')
        require(profile['mbti'] in MBTI_TYPES, 'Unknown authored MBTI label')
        require(isinstance(profile['parameters'], dict) and set(profile['parameters']) == set(PARAMETERS), 'Incomplete personality parameters')
        for key, value in profile['parameters'].items():
            require(value in PARAMETERS[key], 'Unsupported personality parameter value')
    require(isinstance(bundle['characters'], dict) and bool(bundle['characters']), 'Missing character configs')
    result = {}
    for cid, character in bundle['characters'].items():
        require(isinstance(cid, str) and bool(cid) and isinstance(character, dict), 'Invalid character config')
        require(set(character) == {'canonicalMemberID', 'profileID', 'parameterOverrides', 'voiceOverrides'}, 'Invalid character fields')
        require(isinstance(character['canonicalMemberID'], str) and bool(character['canonicalMemberID']), 'Missing canonical identity')
        require(character['profileID'] in bundle['profiles'], 'Unknown profile binding')
        require(isinstance(character['parameterOverrides'], dict) and set(character['parameterOverrides']) <= set(PARAMETERS), 'Unknown parameter override')
        profile = copy.deepcopy(bundle['profiles'][character['profileID']])
        for key, value in character['parameterOverrides'].items():
            require(value in PARAMETERS[key], 'Invalid parameter override')
            profile['parameters'][key] = value
        require(isinstance(character['voiceOverrides'], dict), 'Voice overrides must be text mapping')
        require(all(isinstance(k, str) and isinstance(v, str) and bool(v.strip()) for k, v in character['voiceOverrides'].items()), 'Invalid voice override')
        result[cid] = dict(profile, canonicalMemberID=character['canonicalMemberID'],
                           voiceOverrides=copy.deepcopy(character['voiceOverrides']), profileID=character['profileID'])
    return result
