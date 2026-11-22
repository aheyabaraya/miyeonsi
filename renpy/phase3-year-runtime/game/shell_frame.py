"""One-heroine shell beside the Saeyan year.

Episode rows live in the shell table. Each row is one question and three
answers. Question wording and choice score are different fields. The number
of episodes is the length of the loaded list, not a constant in this module.
Screens send a choice id. One chosen answer ends that episode and returns
to the main room.

Affection changes only when this module calls p2_core.apply_effect, which owns
the 0–100 clamp and the +5/0/-5 check. The year event effects are not read or
rewritten here. A shell save uses SHELL_SLOT and does not write year slots.

October, the ending, and a Ninegi bond score are not fields on this list.
"""
import copy
import json
from pathlib import Path

import p2_core as core
import p2_presentation

TABLE_PATH = Path(__file__).resolve().parent / "data" / "shell" / "saeyan-shell-table.json"
TABLE_ID = "shell.saeyan.episodes"
HEROINE_ID = "cast.01"
ALLOWED_SCORES = (-5, 0, 5)
# Answers on one question. The episode list length is not this number.
CHOICE_COUNT = 3
SHELL_SLOT = "shell-saeyan-1"
YEAR_RECOVERY_SLOT = p2_presentation.RECOVERY_SLOT
YEAR_SAVE_SLOTS = (
    "manual-1", "manual-2", "manual-3", "manual-4", "manual-5", "manual-6",
    "auto-night", "auto-ending", "auto-lua-complete",
    "quick-1", "quick-2", "quick-3", "quick-4",
)
YEAR_CANDIDATE = "private-development-050"
SHELL_CANDIDATE = "shell-frame-1"
_BOND_KEYS = ("bond", "bondScore", "ninegiBond")


class ShellError(core.RuleError):
    pass


def load_score_table(path=None):
    """Load the episode list from disk. A restarted game calls this again."""
    source = Path(path) if path is not None else TABLE_PATH
    raw = json.loads(source.read_text(encoding="utf-8"))
    _validate_table(raw)
    return raw


def episode_count(table):
    """How many episodes the loaded list contains. This is not a fixed total."""
    _validate_table(table)
    return len(table["episodes"])


def _validate_table(raw):
    core.require(isinstance(raw, dict), "Score table must be an object")
    core.require(raw.get("heroineID") == HEROINE_ID, "Shell table is Saeyan only")
    core.require(isinstance(raw.get("heroineName"), str) and raw["heroineName"].strip(), "Missing heroine name")
    core.require(raw.get("tableID") == TABLE_ID, "Unknown shell table")
    core.require("questions" not in raw, "The shell list is episodes, not a fixed question block")
    _reject_bond_fields(raw)
    episodes = raw.get("episodes")
    core.require(isinstance(episodes, list) and episodes, "Episode list is empty")
    seen = set()
    for episode in episodes:
        core.require(isinstance(episode, dict), "Episode must be an object")
        core.require(isinstance(episode.get("id"), str) and episode["id"].startswith("shell."), "Unknown shell episode")
        core.require(episode["id"] not in seen, "Duplicate episode id")
        seen.add(episode["id"])
        core.require("questions" not in episode, "An episode has one question")
        core.require("score" not in episode, "Question wording and score are different fields")
        _reject_bond_fields(episode)
        question = episode.get("question")
        core.require(isinstance(question, dict), "Episode needs one question")
        core.require(isinstance(question.get("id"), str) and question["id"].startswith("shell."), "Unknown shell question")
        core.require(question["id"] not in seen, "Duplicate question id")
        seen.add(question["id"])
        core.require(isinstance(question.get("wording"), str) and question["wording"].strip(), "Question wording missing")
        core.require("score" not in question, "Question wording and score are different fields")
        _reject_bond_fields(question)
        choices = question.get("choices")
        core.require(isinstance(choices, list) and len(choices) == CHOICE_COUNT, "Question needs three choices")
        for choice in choices:
            core.require(isinstance(choice, dict), "Choice must be an object")
            core.require({"id", "wording", "score", "affectionTarget"} <= set(choice), "Choice fields missing")
            core.require("effects" not in choice, "Shell scores are not year effect fields")
            _reject_bond_fields(choice)
            core.require(isinstance(choice["wording"], str) and choice["wording"].strip(), "Choice wording missing")
            core.require(isinstance(choice["id"], str) and choice["id"].startswith("shell."), "Unknown shell choice")
            core.require(choice["id"] not in seen, "Duplicate choice id")
            core.require(choice["affectionTarget"] == HEROINE_ID, "Choice target must be Saeyan")
            seen.add(choice["id"])
            _reject_illegal_score(choice["score"])


def _reject_bond_fields(row):
    """This list does not store a Ninegi bond score."""
    for key in _BOND_KEYS:
        core.require(key not in row, "Ninegi bond is not a field on this list")


def _reject_illegal_score(score):
    """Membership only. The numeric clamp stays inside p2_core.apply_effect."""
    catalog, event = _affection_binding(HEROINE_ID)
    probe = {"relationships": {HEROINE_ID: {"affection": 0}}, "lastChanges": []}
    core.apply_effect(probe, {"kind": "affection", "gameCastID": HEROINE_ID, "amount": score}, catalog, event)


def _affection_binding(target):
    catalog = {"casts": {target: {}}, "rules": {"affectionDeltas": [-5, 0, 5]}}
    event = {"effectTargets": [target], "gameCastID": target}
    return catalog, event


def new_shell_state(affection=0, run_id="shell-saeyan"):
    core.require(type(affection) is int and 0 <= affection <= 100, "Shell affection must already be inside 0..100")
    core.require(isinstance(run_id, str) and run_id and "|" not in run_id, "Invalid shell run id")
    return {
        "kind": "shell-frame",
        "mode": "main_room",
        "heroineID": HEROINE_ID,
        "date": None,
        "ending": None,
        "choices": [],
        "episodeIndex": None,
        "revision": 0,
        "runID": run_id,
        "relationships": {HEROINE_ID: {"affection": affection}},
        "lastChanges": [],
    }


def _require_shell(state):
    core.require(isinstance(state, dict) and state.get("kind") == "shell-frame", "Not a shell RunState")
    core.require(state.get("heroineID") == HEROINE_ID, "Shell RunState is Saeyan only")
    core.require(set(state.get("relationships", {})) == {HEROINE_ID}, "Shell RunState has one heroine")
    affection = state["relationships"][HEROINE_ID].get("affection")
    core.require(type(affection) is int and 0 <= affection <= 100, "Shell affection left the 0..100 range")
    core.require(state.get("mode") in ("main_room", "episode"), "Unknown shell mode")
    core.require(state.get("ending") is None, "The shell does not resolve an ending")
    core.require("episodeIndex" in state, "Shell RunState has no episode index")
    core.require(isinstance(state.get("choices"), list), "Shell choices must be a list")
    if state["mode"] == "episode":
        core.require(type(state.get("episodeIndex")) is int, "Episode index missing")
        core.require(state["episodeIndex"] == len(state["choices"]), "Open episode does not match recorded choices")
    else:
        core.require(state.get("episodeIndex") is None, "Main room has no open episode")


def _next_episode_index(state):
    return len(state["choices"])


def main_room_view(state, table):
    _require_shell(state)
    _validate_table(table)
    core.require(state["mode"] == "main_room", "Main room is not open")
    name = table["heroineName"]
    played = _next_episode_index(state)
    total = episode_count(table)
    actions = ["save"]
    if played < total:
        actions.append("episode")
    return {
        "mode": "main_room",
        "heroineID": HEROINE_ID,
        "name": name,
        "heroines": [name],
        "affection": state["relationships"][HEROINE_ID]["affection"],
        "actions": actions,
        "episodeCount": total,
        "playedCount": played,
        "nextEpisodeNumber": played + 1,
    }


def current_question_view(state, table):
    """Wording for the screen. Scores stay on the table and are not copied here."""
    _require_shell(state)
    _validate_table(table)
    core.require(state["mode"] == "episode", "Episode question is not open")
    index = state["episodeIndex"]
    core.require(0 <= index < episode_count(table), "Episode index is outside the loaded list")
    episode = table["episodes"][index]
    question = episode["question"]
    return {
        "episodeID": episode["id"],
        "questionID": question["id"],
        "episodeNumber": index + 1,
        "episodeCount": episode_count(table),
        "wording": question["wording"],
        "choices": [{"id": choice["id"], "wording": choice["wording"]} for choice in question["choices"]],
    }


def history_view(state, table):
    """Wording of answers already chosen. Scores are not copied here."""
    _require_shell(state)
    _validate_table(table)
    rows = []
    for index, choice_id in enumerate(state["choices"]):
        core.require(index < episode_count(table), "History passed the loaded list")
        question = table["episodes"][index]["question"]
        choice = next((item for item in question["choices"] if item["id"] == choice_id), None)
        core.require(choice is not None, "History names an unknown choice")
        rows.append({
            "episodeNumber": index + 1,
            "question": question["wording"],
            "answer": choice["wording"],
        })
    return rows


def begin_episode(state, table):
    _require_shell(state)
    _validate_table(table)
    core.require(state["mode"] == "main_room", "Episode starts from the main room")
    index = _next_episode_index(state)
    core.require(index < episode_count(table), "No episode left in the loaded list")
    nxt = copy.deepcopy(state)
    nxt["mode"] = "episode"
    nxt["episodeIndex"] = index
    nxt["revision"] = state["revision"] + 1
    _require_shell(nxt)
    return nxt


def leave_episode(state):
    """Return to the main room without another score."""
    _require_shell(state)
    core.require(state["mode"] == "episode", "Not in an episode")
    nxt = copy.deepcopy(state)
    nxt["mode"] = "main_room"
    nxt["episodeIndex"] = None
    nxt["revision"] = state["revision"] + 1
    _require_shell(nxt)
    return nxt


def apply_choice(state, table, choice_id):
    """Commit one choice. The input state is left unchanged when the score is rejected."""
    _require_shell(state)
    _validate_table(table)
    core.require(state["mode"] == "episode", "Choice is only accepted during the episode")
    index = state["episodeIndex"]
    core.require(0 <= index < episode_count(table), "Episode index is outside the loaded list")
    question = table["episodes"][index]["question"]
    choice = next((item for item in question["choices"] if item["id"] == choice_id), None)
    core.require(choice is not None, "Unknown shell choice")
    core.require(choice["affectionTarget"] == state["heroineID"], "Choice target must be the shell heroine")
    nxt = copy.deepcopy(state)
    nxt["lastChanges"] = []
    catalog, event = _affection_binding(choice["affectionTarget"])
    core.apply_effect(
        nxt,
        {"kind": "affection", "gameCastID": choice["affectionTarget"], "amount": choice["score"]},
        catalog,
        event,
    )
    nxt["choices"] = list(state["choices"]) + [choice_id]
    nxt["mode"] = "main_room"
    nxt["episodeIndex"] = None
    nxt["revision"] = state["revision"] + 1
    _require_shell(nxt)
    return nxt


def play_episode(state, table, choice_id):
    """Apply one episode's single answer and land back in the main room."""
    core.require(isinstance(choice_id, str) and choice_id, "Episode needs one choice id")
    nxt = begin_episode(state, table)
    nxt = apply_choice(nxt, table, choice_id)
    core.require(nxt["mode"] == "main_room", "Episode must return to the main room")
    return nxt


def shipped_choice_ids(table, score):
    _validate_table(table)
    core.require(score in ALLOWED_SCORES, "Unknown shipped score")
    found = []
    for episode in table["episodes"]:
        matches = [choice["id"] for choice in episode["question"]["choices"] if choice["score"] == score]
        core.require(len(matches) == 1, "Each episode ships one choice for this score")
        found.append(matches[0])
    return found


def save_shell(slot_map, state):
    """Write only SHELL_SLOT. Year manual, auto, quick, and recovery slots stay as they are."""
    core.require(isinstance(slot_map, dict), "Slot map required")
    _require_shell(state)
    core.require(state["mode"] == "main_room", "Shell save is only valid in the main room")
    core.require(SHELL_SLOT not in YEAR_SAVE_SLOTS and SHELL_SLOT != YEAR_RECOVERY_SLOT, "Shell slot collides with a year slot")
    record = {
        "kind": "shell-frame-save",
        "shell_frame_candidate": SHELL_CANDIDATE,
        "slot": SHELL_SLOT,
        "state": copy.deepcopy(state),
    }
    slot_map[SHELL_SLOT] = record
    return copy.deepcopy(record)


def shell_slot_sidecar(state):
    """JSON fields the shell save callback writes onto SHELL_SLOT.

    Year save callbacks may add their own keys to the same object. Those keys
    do not make this slot a year resume. The load gate reads shell_state_preflight.
    """
    _require_shell(state)
    core.require(state["mode"] == "main_room", "Shell save is only valid in the main room")
    return {
        "shell_frame_candidate": SHELL_CANDIDATE,
        "kind": "shell-frame-save",
        "shell_slot": SHELL_SLOT,
        "active_flow": "shell",
        "shell_state_preflight": copy.deepcopy(state),
    }


def shell_slot_resumes_shell(data):
    """True when the shell slot sidecar can reopen the main room.

    A year save returns False. load_native stays on year_save_resumes_year and
    does not accept this slot.
    """
    if not isinstance(data, dict) or not data:
        return False
    if data.get("shell_slot") != SHELL_SLOT:
        return False
    if data.get("kind") != "shell-frame-save" or data.get("active_flow") != "shell":
        return False
    if data.get("shell_frame_candidate") != SHELL_CANDIDATE:
        return False
    state = data.get("shell_state_preflight")
    if not isinstance(state, dict):
        return False
    if state.get("kind") != "shell-frame" or state.get("mode") != "main_room":
        return False
    if state.get("heroineID") != HEROINE_ID:
        return False
    if "episodeIndex" not in state or state.get("episodeIndex") is not None:
        return False
    return set(state.get("relationships", {})) == {HEROINE_ID}


def resume_shell_from_slot(data):
    """Main-room RunState from the shell slot sidecar, including mixed year stamps."""
    core.require(shell_slot_resumes_shell(data), "Shell slot cannot be resumed")
    return _resume_main_room(data.get("shell_state_preflight"))


def restore_shell(record):
    core.require(isinstance(record, dict), "Shell save must be an object")
    core.require(record.get("kind") == "shell-frame-save", "Not a shell save")
    core.require(record.get("slot") == SHELL_SLOT, "Shell save is in the wrong slot")
    core.require(record.get("shell_frame_candidate") == SHELL_CANDIDATE, "Unknown shell save")
    return _resume_main_room(record.get("state"))


def _resume_main_room(state):
    nxt = copy.deepcopy(state)
    _require_shell(nxt)
    core.require(nxt["mode"] == "main_room", "Shell save must resume in the main room")
    return nxt


def year_save_resumes_year(data, catalog, versions, version_keys):
    """True when a previously compatible year save opens the year, not the shell.

    validate_state is the shipped year check. A shell record fails closed even
    if year metadata was also stamped onto it.
    """
    if not isinstance(data, dict) or not data:
        return False
    if data.get("shell_frame_candidate") or data.get("kind") == "shell-frame-save" or data.get("active_flow") == "shell":
        return False
    versions_ok = all(data.get("year_versions", {}).get(key) == versions.get(key) for key in version_keys)
    identity = {cid: cast["canonicalMemberID"] for cid, cast in catalog["casts"].items()}
    compatible = (
        data.get("saeyan_year_candidate") == YEAR_CANDIDATE
        and versions_ok
        and data.get("year_contract_fingerprint") == catalog["contractFingerprint"]
        and data.get("year_cast_identity") == identity
    )
    if not compatible:
        return False
    core.validate_state(data.get("year_state_preflight"), catalog)
    route_key = data.get("narrative_route_key", "saeyan")
    return route_key in ("saeyan", "lua")
