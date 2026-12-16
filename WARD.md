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

## Colorways pass (Dec 15, 2026)
Each card room now has its own palette (floor, walls, tinted darkness/fog overlays, coloured flickering ceiling lights): Morgue cold teal, Waiting Room jaundiced amber, Pharmacy violet, Night Window moon blue with silver flecks, Stairwell rusty red with a red emergency beacon, Records Room lamp-lit sepia, Infirmary sterile pale grey-white with red crosses. Lobby, hallway and hallway walls stay neutral. Room ownership and palettes: `tools/ward_layout.py` (`room_owner`, `COLORWAYS`).
Prop fixes: Waiting Room chairs redrawn as front-view chairs with legs (1x2), big 2x2 upside-down clock (red 12 at the bottom), ticket dispenser and side table; Infirmary bed and IV brightened with a red cross on the blanket, plus wheelchair, medicine cart, privacy screen, wall cross sign, spare IV and a second ceiling light; Pharmacy dispensing counter and wall notice; Records Room desk with ledgers and archive boxes; Night Window bench; Stairwell debris, fallen crown, beacon; Morgue sheet-covered shape.
Room close-ups: `python3 tools/render_preview.py ...` then crop with the same tile rectangles as before (2x nearest). All area objects, room texts, plaques, Infirmary panel properties and src/main.ts unchanged. Pre-colorways backup: `/workspace/becky-ward-backup-pre-colorways/`. Not published.

## Greyed pass (Dec 15, 2026)
User feedback: "Redo the purple, red, and green. Make them greyer." Morgue (teal, incl. corridor from door XIII), Pharmacy (violet) and Stairwell (rust red, incl. corridor from door XVI) desaturated toward grey in `COLORWAYS` (floor, wall, darkness, fog, tube, housing), keeping a faint hue: rendered floor saturation dropped from 0.42 to 0.18 (Morgue), 0.37 to 0.15 (Pharmacy), 0.65 to 0.23 (Stairwell); hallway is 0.12. Stairwell beacon and emergency light stay red. Other rooms unchanged (pixel diff confined to the three rooms and their corridors). Checks pass. Pre-grey backup: `/workspace/becky-ward-backup-pre-grey/`. Not published.

## Greyed pass 2 (Dec 15, 2026)
User feedback: "Blue as well. Make greyer." Night Window (moon blue) desaturated toward grey in `COLORWAYS` (floor, wall, darkness, fog, tube, housing): rendered floor saturation 0.57 -> 0.17, now a cool blue-grey, distinct from the hallway (0.12) and the green-grey Morgue (0.18). Window panes (moon, dogs, stars) unchanged. Pixel diff confined to the Night Window (x 21-31, y 34-42); records/stairwell close-ups changed only where their crops overlap it. Checks pass. Pre-change backup: `/workspace/becky-ward-backup-pre-grey-blue/`. Not published.
