"""Map resolved voice profiles to the runtime speech-tier contract."""
from .profile import PROFILES_DIR, load_profile


def profile_for_cast(cast_id, mbti):
    own = PROFILES_DIR / ('cast.%s.voice.json' % cast_id)
    return load_profile(own if own.is_file() else PROFILES_DIR / ('type.%s.voice.json' % mbti))


def runtime_speech_tiers(profile, relation):
    speech = profile['speechTiers']
    rule = speech['rules'][relation]['casual']
    if rule.get('never'):
        raise ValueError('Runtime cannot express never casual: ' + profile['profileID'])
    introduced = speech.get('firstMeeting', {}).get('until') == 'introduced'
    return {
        'casual': {'minAffection': rule.get('minStage', 0),
                   'notBefore': rule['minMonth'] + '-01' if rule.get('minMonth') else None,
                   'afterIntroduced': introduced},
        'close': {'minAffection': profile.get('cute', {}).get('minStage', 80),
                  'notBefore': None, 'afterIntroduced': introduced},
        'politeInClass': bool(rule.get('outsideClass')),
    }
