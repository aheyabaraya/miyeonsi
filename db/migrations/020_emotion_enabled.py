"""Emotion on/off switch (seed format 20 -> 21). Founder 2026-12-01: only 서운함 (hurt) and 설렘 (flutter) for now.

Adds `emotion.enabled` (1 = the game lights it, 0 = kept but off). The Founder: 「감정의 경우 서운함과 설렘으로 일단은 두되
나중에 다른 감정들로도 확장이 가능한 구조인지 검토」. This step sets hurt and flutter to 1 and the five others (sulk,
jealousy, disappointment, wariness, moved) to 0. Their definitions, shifts, allowed scores, type-table tags and every
line written for them stay; eventsys.rules turns a tag of an emotion that is off into none (docs/design/generation-frame/
emotion-switch.md says what turning one back on needs).

A seed that already has the column keeps its values (a down/up test); a value other than 0 or 1 is refused. The column
is production-only (not exported), so this step changes no export byte (no OUTPUT_CHANGE); the rule results change, and
seed-scenes rewrites the emotionShift rows the game reads from them (a separate, checked step).
"""
import copy

FROM_VERSION = 20
TO_VERSION = 21
ON_FROM_START = ('hurt', 'flutter')


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    for row in out.get('emotion', ()):
        if 'enabled' in row:
            if row['enabled'] not in (0, 1):
                raise ValueError(f"emotion {row['emotion_id']}: enabled must be 0 or 1, not {row['enabled']!r}")
            continue
        row['enabled'] = 1 if row['emotion_id'] in ON_FROM_START else 0
    return out
