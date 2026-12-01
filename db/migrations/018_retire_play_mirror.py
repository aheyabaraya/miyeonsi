"""Retire the hand-kept play-mirror tables (seed format 18 -> 19). DB-09 closes (F145, F153).

db/schema.sql used to carry Part B: 16 tables (profile, run, relationship, run_* flags, clues and hub rows,
event_occurrence, decision_receipt, run_transcript, run_boundary_done, profile_unlock, profile_unlock_archive,
save_slot) and the view v_casanova_eye, a hand-kept mirror of the save-4 RunState. Nothing wrote or read them: the
game never opens SQLite, no tool loaded a save into them, and they had drifted from save 6 and 7
(docs/design/generation-frame/README.md 12). The save is defined in one place: the runtime save contract
(renpy/phase3-year-runtime/game/save_contract.py and p2_core.validate_state). A read-only tool that unpacks a save
along that validator can be written when someone needs SQL over saves.

The tables never had seed files, so this step changes no seed row: it refuses a seed that has a file for one of them
(the mirror is gone, nothing may be stored there) and moves the format. No export byte changes (no OUTPUT_CHANGE).
"""
import copy

FROM_VERSION = 18
TO_VERSION = 19
RETIRED = ('profile', 'run', 'relationship', 'run_relationship_flag', 'run_world_flag', 'run_clue',
           'event_occurrence', 'decision_receipt', 'run_transcript', 'run_boundary_done', 'run_item', 'run_quest',
           'run_memory_fragment', 'profile_unlock', 'profile_unlock_archive', 'save_slot')


def migrate(tables, ctx):
    found = sorted(t for t in RETIRED if t in tables)
    if found:
        raise ValueError(f'seed holds retired play-mirror tables {found}: the save contract is the save definition')
    return copy.deepcopy(tables)
