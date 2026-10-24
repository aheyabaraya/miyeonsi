# Phase8 interaction improvements / 0.6.1 private development

## Reference and attribution
The official free PC/Linux edition of Our Life: Beginnings & Always1.7.1 was actually played on the assistant's cloud desktop on2026-10-18,11:23–11:40UTC. Source: https://gbpatch.itch.io/our-life . See REFERENCE_PLAYLOG.md for checkpoint times, observed actions and limitations. No reference binary, image, dialogue, code or music is included in this game. Screenshot names are research evidence references, not distributed assets.

## Observation → decision → implementation
- CP1: separate text/automatic speed, safe skip defaults, animation toggle; front-loaded tutorial took several minutes. Our decision: retain existing safe skip/reduced motion, simplify normal setup to name/MBTI, place diagnostic overrides behind an explicit advanced button, provide short optional/reopenable help. Normal rules remain approved MBTI/gte; closing advanced options does not silently reset a selected override, and a visible reset action remains.
- CP2: reference history opened near latest completed entries and distinguished choices. Our history now opens at bottom, has a latest button, keyboard/page navigation, and marks choices by existing catalog choice IDs. Unknown IDs and ordinary player dialogue stay ordinary entries. Transcript storage is unchanged.
- CP2: changing speed visibly changed text reveal; reference Config did NOT have a live preview. Our additional improvement is a bounded Korean text preview, current characters-per-second and an estimated50-character post-reveal waiting time using the installed engine's AFM formula. Preview/help never use the story Character or issue narrative commands.
- CP3: manual choice save restored exact unresolved options after confirmation; separate AUTO records showed time/context. Our existing save behavior is preserved, with separate manual/automatic/quick views. Existing Lua completion autosave is now visible. Timestamps come only from slot_mtime; missing timestamps are omitted. Load and overwrite confirmation remain.

## Defects found in our source, not claims about the reference
- Save subtitle incorrectly said0.5.0. It now uses actual config.version.
- Journal incorrectly said MBTI only affected introduction. It now describes initial affinity and later choices/history.
- About panel omitted the implemented Lua slice. Current scope is derived from its catalog developmentSlice metadata.
- Used file_slots screen category actions targeted the parent screen instead of its local state. Native testing reproduced apparent tab selection while manual slots stayed displayed; local variable actions correct this.
- Older phase3 presentation test expected QA0/gt normal defaults despite Phase7 approval. Only those stale test assertions were updated.

## Boundaries
No new autosave events, narrative rules, core state schema, save namespace, graph data, actor assets or accepted mouth timing are introduced. App/build version differs from domain/save versions. Phase7 source is retained separately. Phase7 save compatibility follows unchanged catalog fingerprints; external save provenance still matters.

## Verification
Final result files are under evidence/phase8 and evidence/phase8-independent. Distinguish automated native engine tests, actual desktop interaction, and untested Windows/macOS/hardware/audio/Steam release. Reference play covered opening menus and a short story segment, not full routes or endings.
