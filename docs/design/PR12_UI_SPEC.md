# PR12 visual implementation reference · PC-first Ren'Py

Status: **design-to-code specification; native rendering NOT verified**  
Applies to: [PR12](https://github.com/aheyabaraya/miyeonsi/pull/12) `game/screens.rpy`  
UI references: [Cupid](https://cupid.archerlab.dev/), [The Freak Circus](https://garula.itch.io/the-freak-circus), [Dating Killmulator](https://coolom-games.itch.io/datingkillmulator), with secondary reading/choice references Adventures With Anxiety! and Butterfly Soup. These references supply *layout principles only*; no third-party artwork or code is redistributed.

## Intent

Warm college-life romance with restrained mystery. Clear visual hierarchy, prominent Saeyan sprite and campus scene, unobtrusive dialogue chrome, intuitive keyboard and mouse. **PC/Steam first; Ren'Py remains the runtime**.

## Current PR12 design tokens, from code

| Token | Value | Intended usage |
|---|---|---|
| Main title panel | `#faf5e9ef` | Light ivory title/navigation contrast |
| Primary ink | `#293b51` / `#26384b` | Menus and heading |
| Story backdrop overlay | `#1424378c` | Top date/speaker visibility |
| Dialogue panel | `#0c192ac9` | Lower semi-transparent window |
| Dialogue accent | `#e1b8a7` | Upper dialogue rule and advance indicator |
| Choice panel | `#1a2a3df1` | Right-side framed choice layer |
| Choice cards | `#f7f3eaf4` | Readable light cards with dark text |
| Display baseline | **1600×900** | Existing `game/options.rpy`/screens baseline |

## Specific implemented screens

- **Title:** campus background and Saeyan animated actor; ivory left panel `730×900`, serif title, simplified start/continue/load/route/setting/quit. Developer entry gated by `config.developer`.
- **Setup:** name field and 16 MBTI types; QA profile/comparison options folded. Values and actions retained, only layout changed.
- **Story stage:** portrait, speaking actor, date and top overlay; no new game-state mutations.
- **Say:** bottom panel at `(43,597)` size `1514×288`; `window/who/what` remain native Ren'Py IDs; scrollable dialogue and high-contrast option preserved.
- **Choice:** right panel at `(854,116)` size `670×662`, away from normal left actor area; conditional disabled rows preserved with text explanation and keyboard debounce.
- **Pause / Ending:** same navy/ivory treatment; ending screen no longer leaks exact score formula, while central ending result remains identical.
- **Save/Load/Preferences/History/Gallery:** existing implementation retained, primarily uses shared menu style/backdrop; do not claim an entirely new gallery or localization system has been built.

## Explicitly *not* in this PR

New art generation, sprite replacement, interactive AI chat, a web port, a new gallery unlock system, 16 completed character routes, final approved ending prose, new app version, Steam publishing, or verified live screenshots.

The separate 4-screen mock HTML/PNGs previously shown in chat were illustrative with a generic placeholder character/background and are **not part of the committed game or native screenshot evidence**. Verify final acceptance only using the actual game.

## QA watch-outs

- Title menu should stay on screen after subtitle spacing was adjusted.
- Choice panel should not overlap the actor reserved region or clip long Korean option text.
- Loading, keyboard focus, typewriter speed, high contrast, text scaling, and ending result must be verified on actual Ren'Py rendering.
- Candidate details, calendar cards, journal, save slots and setup should be checked for visual consistency; not all were separately redesigned.
- The product is still labeled a private development build; do not confuse UI polish with Steam readiness.

Source: [PR12 local verification handoff](../handoff/2026-11-23-pr12-local-handoff.md).
