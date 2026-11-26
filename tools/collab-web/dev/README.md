# Collaboration page: local development

The page is plain HTML + ES modules with no build step. Without the site builder output
(`data/site.json`, `assets/`, `py/`) it falls back to this folder's fixture `site.sample.json`.

## Open locally

From the repository root:

```sh
python3 -m http.server 8000
```

Then open `http://localhost:8000/tools/collab-web/`.

- `data/site.json` is missing in a plain checkout, so the page loads `dev/site.sample.json` and shows
  the 「견본 자료 (dev)」 badge. Image and audio paths in the fixture point at the game copies under
  `renpy/phase3-year-runtime/game/` through `../../`, which only resolve when the server root is the
  repository root.
- The live voice check loads Pyodide `v0.28.3` from `cdn.jsdelivr.net` and, in dev mode, reads the checker
  sources straight from `db/tools/voice/*.py` and `db/voice/profiles/*.json`. Without network the page
  still edits; the banner says the checker could not load.
- `http.server` has no `/api/propose`. 「제안 보내기」 therefore reports that the save server is missing and
  offers 「변경 묶음 내려받기」 (a zip with `changeset.json` and `uploads/`), which a maintainer applies with
  `python3 -m db.tools.collab apply-changeset --dir <unzipped folder>`.
- Pending edits are kept in this browser (`localStorage`; uploaded files in IndexedDB). Use 「모두 취소」 in
  the change list to clear them.

## Fixture

`site.sample.json` follows `collab.site.v1`: two months (March, April 2024), three calendar days, six events,
and the scene-fill event `ev.2024-03.opening` expanded into its eight scenes with choices and options. Scene
rows, planning, stage ranges and voice context come from the real files (`docs/design/scene-fill/scenes.json`,
`lines/ev.2024-03.opening.json`, `art.json`, the seed and the stage-range calculator), so `m03.b6` shows the
`linesByFocus` / `textByFocus` focus variants. `gamePreview` is `null` in the fixture, so the real-game button
is replaced by a note. The fixture is development data, not a build output; regenerate the real file with the
site builder.
