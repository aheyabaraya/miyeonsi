# Shared annual prose · DRAFT

This is authored Korean scene prose for review, not an activated runtime catalog or user-approved canon. Contract effects, activity releases, budgets, production decisions, and runtimeEnabled:false remain in the existing contract. No engine, asset, Phase1, or Phase2 file was changed.

## Deliverable

- `shared-prose.json`: schema `phase3.prose-draft.v1`; exactly 22 contracted events.
- Common mandatory: 12 events, 171 catalog lines, 9,373 text characters.
- Naingi activities: 7 events, 98 catalog lines, 4,638 text characters.
- Investigations: 3 events, 65 catalog lines, 4,667 text characters.
- Total: 334 catalog lines and 18,678 characters, including Korean spaces and punctuation, excluding IDs and contract choice labels. This includes alternate responses and conditional lines, not one playthrough's exposure.
- 15 existing decisions, 30 response branches. Five common bond decisions appear once each; there are no prose effects or extra reward decisions.

## Continuity anchors

- Old event record names Kim as the past perpetrator. That alone does not identify the present intruder.
- The sourced old recording preserves the sequence: “문이 열려 있었잖아” → Naingi's correction that the door was not left open for the other person, but that Naingi was trying to leave → “대답은 바꾸지 마.” The contemporaneous recorder's correction distinguishes refusal from a changed answer. The public article summary omits this detail, but exclusive knowledge is never claimed.
- On November 15, the intruder says the opening assertion, then “나가려던 거라고? 대답은 바꾸지 마.” No one prompts reenactment. Player observation is written first and folded away. Naingi separately dictates observation/memory, transcribed by the player before either account is compared. No unestablished ability for Naingi to manipulate a pen is asserted. Shared observation, prior knowledge and the common scribe remain explicit limitations.
- Current investigation requires both past investigations and the actual November event under the unchanged contract. It compares the three sources, states that Kim's current involvement is sufficiently supported, and continues immediate safety measures. Remaining contamination, shared information, external access, and supernatural imitation possibilities are expressly retained. The investigation adds no identity flag; the existing finale choice owns that decision.
- Naingi b07.join authors the first introduction now: “나인기. 오늘도 쓸데없는 의견이 있다.” b07.practical does not author an introduction. The b02 advertisement callback is conditioned on naingi_b02_shared true/false.
- All Naingi presentation is text only. Possessed statements use speaker intruder, separately from Saeyan's current requests. No new portrait, voice file, or image requirement is embedded.

## Checks actually performed

- Exact event coverage against year-contract.json, including exclusion of common early ending: PASS.
- Exact decision IDs and ordered option IDs; unique dialogue IDs; permitted speakers; nonempty text: PASS.
- All condition structures and references use supported Phase2 kinds and existing contract identifiers: PASS. The draft currently uses clue, flag, all, any, and not.
- January no-clue / archive-only / recording-only / both-past / all-three states expose the proper remaining-work account: PASS. With no clues, three required investigations cannot fit the remaining two slots. With one past clue, two investigations consume both slots. With both past clues, one current-comparison investigation remains.
- b07 prior-advertisement true/false callback visibility: PASS.
- All ten source-register files still match their registered SHA-256: PASS.
- Contract global status and every contracted event remain runtimeEnabled:false: PASS.
- No runtime compiler, GUI, native build, save/load, or actual reader-time test was run. These prose checks are not those tests.

## Authoring basis

Read Phase2 AGENTS.md, PROJECT_CONTEXT.md, narrative-content-authoring skill, DESIGN.md source-fact boundaries, actual p2_core.py condition validation/evaluation, and Phase3 story arc/content budget/engine handoff/review gate plus the shared event contracts. All new campus incidents, source-artifact phrasing, jokes, and dialogue are proposed game adaptation. No new age, major, family, birthday, romance history, or magical detector rule is asserted.

## P1 early-knowledge repair

The first investigation and old recording are available before the June echo. Their present-intruder references now require current_echo_observed OR current_interference_observed. Complementary early variants discuss only the old case, source provenance, and gaps in Naingi's memory; they do not predict an intruder. No effects, decision IDs, availability rules, or contract fields changed. Existing line IDs remain stable.

Conditioned existing lines:
- p3.investigate.archive.line.007, .line.008
- p3.investigate.archive.choice.context.line.001, .line.003
- p3.investigate.archive.choice.question.line.001
- p3.investigate.archive.after.line.001
- p3.investigate.recording.line.009
- p3.investigate.recording.choice.context.line.001
- p3.investigate.recording.after.line.001

Added early-variant IDs:
- p3.investigate.archive.line.010, .line.011
- p3.investigate.archive.choice.context.line.004, .line.005
- p3.investigate.archive.choice.question.line.004
- p3.investigate.archive.after.line.003
- p3.investigate.recording.line.011
- p3.investigate.recording.choice.context.line.004
- p3.investigate.recording.after.line.003

All four combinations of the two observation flags were checked: each of the nine existing/early line pairs has exactly one visible member. Rendering every archive/recording response with both observation flags false leaves no assertion of an already observed present intruder. Other early-available shared activity prose was reread for the same defect. Exact decision/option identity and dialogue-ID uniqueness checks passed again. Revised catalog counts include nine alternate lines, not nine extra lines of exposure per playthrough.

## Final narrow consistency and ordering update

Naingi does not physically write: the player closes their own observation and transcribes his separate statement before comparison. Current-comparison prose retains the common-scribe limitation. Twelve shared/buddy +10 panels now place the positive option first in six and second in six; stable IDs/effects/dialogue are unchanged.

Final shared counts: {"common": [171, 9422], "naingi": [98, 4638], "investigate": [65, 4723]}. The later counts supersede earlier draft counts above.
