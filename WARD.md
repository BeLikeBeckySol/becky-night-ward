# St. Becky's Night Ward (test map)

Map: `st-beckys-night-ward.tmj` (31 x 57 tiles). Script: `src/main.ts`. Built output: `dist/`. Art: original PS1-style tileset `tilesets/ps1/ward_ps1.png`. Pre-PS1 backup: `/workspace/becky-ward-backup-pre-ps1/`.

- Lobby (top): start spawn, reception counter, holders' chat Jitsi zone (press SPACE).
- Hallway (middle): 22 doors, 0 to X on the left wall, XI to XXI on the right, flickering ceiling lights.
- Infirmary (bottom): the Fool's bed. Walking in shows the room text; SPACE opens Becky's app in a new tab.

Walking into the lobby, hallway or infirmary area shows that room's text as a popup (script).

Regenerate: `python3 tools/make_ps1_assets.py && python3 tools/make_map.py && npm run buildmap && python3 tools/render_preview.py && python3 tools/render_preview.py st-beckys-night-ward.tmj preview-clean.png --clean`
Local dev server: `npm run dev` (http://localhost:5173). Preview built files: `npm run preview`.

## Brighten pass (Dec 15, 2026)
Darkness and fog overlay alpha reduced by ~30%; door number plates made brighter with bold near-black numerals; bed and sofa base colours lifted so they read through the darkness. Layout, collisions, areas, room texts, Infirmary link, flicker and jitsi zone unchanged. Pre-brighten backup: `/workspace/becky-ward-backup-pre-brighten/`.
Checks: `python3 tools/check_map.py st-beckys-night-ward.tmj dist/st-beckys-night-ward.tmj` (tile references, tileset images, walkability from start, areas, Infirmary link).
Hosting: GitHub Pages, https://github.com/BeLikeBeckySol/becky-night-ward (.env UPLOAD_MODE=GH_PAGES; the bundled workflow builds and pushes dist/ to gh-pages on push to master).
