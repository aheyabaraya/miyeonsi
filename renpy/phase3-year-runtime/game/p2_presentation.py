"""Read-only presentation adapter for the private annual Saeyan QA candidate.

Progression belongs exclusively to p2_core. Actor identity always comes from the
cast registry; translated display names never select an actor or animation.
"""
import copy
import math

from p2_core import casanova_eye

# Transient native-load controller. This module is not part of the Ren'Py store,
# so loading a save cannot roll back the recovery arm. It is neither RunState nor
# ProfileState and never awards progress. Save I/O remains in the native adapter.
LOAD_RECOVERY = {"armed": False, "recovering": False, "message": ""}
RECOVERY_SLOT = "_year-development-load-recovery"


def clear_load_recovery():
    LOAD_RECOVERY.update(armed=False, recovering=False, message="")


# The JSON RunState copy of the slot being loaded. Ren'Py resumes a save at the
# last script statement it can still find; after a patch renames statements it
# may roll the pickled store back to an older checkpoint without any error. The
# JSON copy is exactly what the player saved, so it is the load authority.
# Module state (not the Ren'Py store), so the native load cannot replace it.
PENDING_LOAD = {}


def set_pending_load(slot, data):
    PENDING_LOAD.clear()
    if isinstance(data, dict) and isinstance(data.get("year_state_preflight"), dict):
        PENDING_LOAD.update(slot=slot, state=copy.deepcopy(data["year_state_preflight"]),
                            route=data.get("narrative_route_key", "saeyan"))


# RC27 failure path state (module, not store): slots already tried in this
# load attempt, the notice to show after the fallback opens, the last load.
LOAD_FALLBACK = {"tried": set(), "notice": "", "last": {}}


def clear_load_fallback():
    LOAD_FALLBACK["tried"] = set()
    LOAD_FALLBACK["notice"] = ""


def take_pending_load():
    result = dict(PENDING_LOAD)
    PENDING_LOAD.clear()
    return result

PRESENTATION_VERSION = "saeyan-year.presentation.0.5.0"
QA_INITIAL_PROFILES = (("qa.initial.0", 0), ("qa.initial.30", 30), ("qa.initial.40", 40))
QA_COMPARISONS = (("gt", "80 초과 (> 80)"), ("gte", "80 이상 (>= 80)"))
SCENE_PATHS = {
    "library_day": "images/scenes/library_day.png",
    "campus_day": "images/scenes/campus_day_mvp_v1.png",
    "lake_evening": "images/scenes/lake_evening_mvp_v1.png",
    "dorm_evening": "images/scenes/dorm_evening_mvp_v1.png",
}
MBTI_TYPES = tuple(a + b + c + d for a in "EI" for b in "NS" for c in "TF" for d in "JP")

def actor_manifest(registry):
    """Validate a registry of independently authored per-actor manifests."""
    result = copy.deepcopy(registry)
    frame_owners = {}
    cast_owners = set()
    for actor_id, actor in result.items():
        if actor.get("actorID") != actor_id:
            raise ValueError("Actor manifest identity does not match registry key")
        if actor.get("gameCastID") in cast_owners:
            raise ValueError("Each manifest requires an independent game cast")
        cast_owners.add(actor.get("gameCastID"))
        if "neutral" not in actor.get("frames", {}):
            raise ValueError("Every actor requires its own neutral art")
        for path in actor["frames"].values():
            if path in frame_owners and frame_owners[path] != actor_id:
                raise ValueError("An actor cannot fall back to another actor's art")
            frame_owners[path] = actor_id
        if not actor.get("canonicalMemberID") or not actor.get("gameCastID"):
            raise ValueError("Each actor requires explicit source and cast identities")
    return result


def actor_for_speaker(speaker_id, catalog):
    # Supporting voices are never routed through a romance actor.
    if speaker_id in ("narrator", "player", "naingi", "intruder"):
        return None
    for cast in catalog["casts"].values():
        if cast.get("speakerID") == speaker_id:
            return cast.get("actorID")
    return None


def actors_for_casts(cast_ids, catalog):
    result = []
    for cast_id in cast_ids:
        cast = catalog["casts"].get(cast_id)
        if not cast:
            raise ValueError("Unknown active cast: " + str(cast_id))
        actor_id = cast.get("actorID")
        if actor_id and actor_id not in result:
            result.append(actor_id)
    return result


def speaker_name(speaker_id, state, catalog):
    if speaker_id == "player":
        return (state or {}).get("player", {}).get("name", "나")
    if speaker_id == "narrator":
        return ""
    for cast in catalog["casts"].values():
        if cast.get("speakerID") == speaker_id:
            return cast["name"]
    # Supporting roles can be declared separately without owning an actor.
    speakers = catalog.get("raw", {}).get("speakers", {})
    if isinstance(speakers, dict):
        entry = speakers.get(speaker_id)
        if isinstance(entry, dict):
            return entry.get("name", speaker_id)
        if isinstance(entry, str):
            return entry
    return {"naingi": "나인기", "intruder": "낯선 목소리"}.get(speaker_id, speaker_id)


def render_text(text, state, catalog=None):
    """Resolve name tokens ({player}, {cast:id}, {cast:id:은}) to plain text."""
    import name_tokens
    name = (state or {}).get("player", {}).get("name", "나")
    casts = {cid: dict(cast.get("names") or {}, full=cast["name"]) for cid, cast in ((catalog or {}).get("casts") or {}).items()}
    return name_tokens.resolve(text, name, casts)


def safe_text(text, state, catalog=None):
    """render_text plus Ren'Py text-tag quoting. Authored and player text never
    becomes a text tag: every remaining brace is doubled. Screens that draw story
    text also set `substitute False`, so '[' is never interpolated."""
    return render_text(text, state, catalog).replace("{", "{{")


OUTCOME_LABELS = {"good": "좋음", "same": "보통", "bad": "나쁨"}  # F21 T-G; 「실망」 is an emotion name only


def outcome_label(outcome):
    return OUTCOME_LABELS.get(outcome, "")


def line_text(node, tier, catalog):
    """Authored text of a dialogue node in a speech tier (F20, design 17.4/18.2).
    Format 5 reads the text table; format 4 reads node textVariants. Falls back
    to the base text when the tier has no variant."""
    if not node:
        return ""
    if tier == "close":
        tier = "casual"  # F22: 애교 is decoration inside 반말 lines, not a wording level
    table = ((catalog or {}).get("raw") or {}).get("textTable") or {}
    entry = table.get(node.get("textKey")) if node.get("textKey") else None
    if isinstance(entry, dict) and tier and tier != entry.get("baseTier"):
        return entry.get("variants", {}).get(tier, entry.get("base", node.get("text", "")))
    if isinstance(entry, dict):
        return entry.get("base", node.get("text", ""))
    return (node.get("textVariants") or {}).get(tier, node.get("text", "")) if tier else node.get("text", "")


def current_text(entry, catalog):
    """Text of a history row as authored *now* (fixed typos and renamed heroines
    show in the history too); the saved copy is the fallback for retired IDs."""
    row_id = (entry or {}).get("id")
    node = (catalog or {}).get("nodes", {}).get(row_id)
    if node is not None and node.get("kind") == "dialogue":
        key = entry.get("variant")
        row = next((v for v in node.get("variants") or [] if v.get("key") == key), None) if key else None
        if row is not None:   # the keyed line the player saw (F157), in her tier then
            node = dict(node, text=row["text"], **({"textKey": row["textKey"]} if row.get("textKey") else {}))
        return line_text(node, entry.get("tier"), catalog)
    option = (catalog or {}).get("optionsByID", {}).get(row_id)
    if option is not None:
        return option.get("text", entry.get("text", ""))
    return (entry or {}).get("text", "")


def clean_name(value):
    return "".join(ch for ch in value.strip() if ch not in "{}[]\n\r")[:12] or "새내기"


def candidate_rule_text(catalog, state=None, comparison=None):
    """Read the selected QA comparator from the displayed snapshot, never setup UI."""
    rules = catalog['rules']
    comparison = comparison or (state or {}).get('candidateComparison') or rules['candidateComparison']
    comparison_text = {'gte': '이상', 'gt': '초과'}[comparison]
    return "호감 %d %s" % (rules['candidateThreshold'], comparison_text)


def initial_profile_text(catalog, profile_id=None, state=None, player_mbti=None):
    raw = catalog['raw']
    profile_id = profile_id or (state or {}).get('initialStateProfile') or raw['manifest']['initialStateProfile']
    if profile_id == 'approved.mbti':
        profile_id = 'approved.mbti.' + (player_mbti or (state or {}).get('player', {}).get('mbti', 'ENTJ'))
    profile = raw['initialProfiles'][profile_id]
    return " · ".join("%s 호감 %d" % (cast['name'], profile['affection'][cast_id])
                      for cast_id, cast in catalog['casts'].items())


def qa_run_text(catalog, state):
    return "%s · %s · DEVELOPMENT QA" % (
        (state or {}).get('initialStateProfile', catalog['raw']['manifest']['initialStateProfile']),
        candidate_rule_text(catalog, state))


def calendar_gap_text(entry):
    """Authored neutral time bridge; it does not grant unvisited scenes or effects."""
    return (entry.get('gapFromPrevious') or {}).get('textDraft', '')


def ending_title(ending, catalog, qa_mark=True):
    cast_id = ending.get('gameCastID')
    prefix = catalog['casts'].get(cast_id, {}).get('name', '공통')
    kind = {'happy': '행복 계열 초안', 'hidden': '히든 계열 초안',
            'bad': '배드 계열 초안', 'quick': '짧은 결말 초안'}.get(ending.get('kind'), '조기 종료 초안')
    suffix = " (QA)" if qa_mark else ""
    return prefix + " · " + kind + suffix


def sample_animation(seconds, pose="neutral", talking=False, reduced=False, motion_mode="patches"):
    pose = pose if pose in ("neutral", "smile") else "neutral"
    if reduced or motion_mode == "portrait":
        return {"frame": pose if motion_mode != "portrait" else "neutral", "breath": 0., "sway": 0., "blink": False, "talk": False}
    t = max(0., float(seconds))
    blink = 3.05 <= t % 4.6 < 3.19 or 8.1 <= t % 13.8 < 8.22
    # Authored deterministic reveal-time gestures, not phonemes or audio lipsync.
    # Short bursts with generous rests avoid the old 4.65 openings/second loop.
    phase = t % 12.11
    openings = ((.12, .23), (.48, .61), (.96, 1.07), (1.87, 2.00),
                (2.29, 2.39), (3.12, 3.24), (4.19, 4.31), (4.73, 4.84),
                (5.01, 5.14), (6.11, 6.23), (6.58, 6.68),
                (7.69, 7.81), (8.15, 8.28), (8.79, 8.90),
                (9.88, 10.01), (10.31, 10.42), (11.17, 11.29))
    mouth = bool(talking and any(start <= phase < end for start, end in openings))
    return {"frame": "blink_talk" if blink and mouth else "blink" if blink else "talk" if mouth else pose,
            "breath": math.sin(t * 2 * math.pi / 4.8),
            "sway": math.sin(t * 2 * math.pi / 7.2),
            "blink": blink, "talk": mouth}


def relationship_rows(state, catalog):
    return [{"gameCastID": cast_id, "name": cast["name"],
             "affection": state.get("relationships", {}).get(cast_id, {}).get("affection", 0),
             "actorID": cast.get("actorID"), "roleMBTI": cast.get("roleMBTI", "")}
            for cast_id, cast in catalog["casts"].items() if cast_id in state.get("relationships", {})]


def eye_stage_text(affection_stage):
    """Affection stage 0/20/40/60/80 (term dictionary). 100 shares the 80 stage."""
    labels = {0: "0–19점 · 눈과 고개를 돌림", 20: "20–39점 · 무표정",
              40: "40–59점 · 살짝 웃음", 60: "60–79점", 80: "80–100점 · 홍조"}
    return labels[affection_stage]


def eye_lock_text(lock_reason):
    if lock_reason == "eye_not_granted":
        return "카사노바의 눈: 아직 보이지 않음 · 나인기를 만나기 전"
    return "카사노바의 눈: 아직 보이지 않음 · 아직 인사하지 않음"


def eye_rows(state, catalog):
    rows = []
    for cast_id, cast in catalog["casts"].items():
        if cast_id not in state.get("relationships", {}):
            continue
        row = dict(casanova_eye(state, catalog, cast_id))
        row["name"] = cast["name"]
        rows.append(row)
    return rows


def effect_text(effect, catalog):
    kind = effect.get("kind")
    if kind == "affection":
        cast = catalog["casts"].get(effect.get("gameCastID"), {})
        return "%s 호감 %+d" % (cast.get("name", effect.get("gameCastID", "배역")), effect.get("amount", 0))
    if kind == "bond":
        return "나인기 유대 %+d" % effect.get("amount", 0)
    if kind == "clue":
        return "기억의 단서 발견"
    if kind == "flag":
        return "이 선택을 기억합니다"
    return ""


def candidate_reason(code):
    return {"BelowThreshold": "시험 호감 기준에 아직 닿지 않았어요.",
            "NotIntroduced": "아직 서로 인사를 나누지 않았어요.",
            "RouteUnavailable": "이 루트의 조건을 아직 채우지 못했어요.",
            "Departed": "이미 마음이 떠나 버렸어요.",
            "Cut": "이번 학기 점검에서 멀어졌어요.",
            "affection_below_min": "시험 호감 기준에 아직 닿지 않았어요.",
            "insufficient_affection": "시험 호감 기준에 아직 닿지 않았어요.",
            "already_locked": "이미 함께할 사람이 정해졌어요.",
            "boundary_not_pending": "지금은 선택 경계가 아니에요.",
            "conditions_unmet": "아직 필요한 조건을 채우지 못했어요."}.get(code, "현재 시험 조건을 채우지 못했어요.")
