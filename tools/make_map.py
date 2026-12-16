"""Generate st-beckys-night-ward.tmj (Tiled JSON) for WorkAdventure, PS1 art pass.
Layout, collisions, areas and objects are identical to the first version; only the
art (tilesets) and the atmosphere overlay layers changed."""
import json, os, math, random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 31, 57
T = 32

START_TILE, BLOCK_TILE = 2, 3
PS = 13                       # firstgid of ward_ps1 (after WA_Special_Zones, 12 tiles)
P = json.load(open(os.path.join(ROOT, 'tilesets/ps1/ward_ps1.index.json')))
PC = P['cols']
def pg(i): return PS + i
def baked(x, y): return PS + y * PC + x

def grid(fill=0): return [fill] * (W * H)
def put(g, x, y, v):
    assert 0 <= x < W and 0 <= y < H, (x, y)
    g[y * W + x] = v

floor1, floor2 = grid(), grid()
walls1, walls2 = grid(), grid()
furn1, furn2, above1, above2 = grid(), grid(), grid(), grid()
start, coll = grid(), grid()
dark, fog, grain = grid(), grid(), grid()

def block(x, y): put(coll, x, y, BLOCK_TILE)
def block_rect(x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            block(x, y)

OPEN = (14, 15, 16)
kinds = P['kinds']

# ---- baked floor + walls: one unique tile per map cell (position-specific grime) ----
for y in range(H):
    for x in range(W):
        k = kinds[f'{x},{y}']
        if k == 'floor' or k == 'void':
            put(floor1, x, y, baked(x, y))
        else:
            put(walls1, x, y, baked(x, y))

# ---- collisions (unchanged) ----
block_rect(0, 0, W - 1, 2)
for y in range(3, 13):
    block(0, y); block(W - 1, y)
for y in (13, 14, 15):
    for x in range(0, W):
        if x not in OPEN: block(x, y)
HY0, HY1 = 16, 48
for y in range(HY0, HY1 + 1):
    block(10, y); block(20, y)
door_rows = [HY0 + 3 * i for i in range(11)]
for i, y in enumerate(door_rows):
    put(walls2, 10, y, pg(P['left_door'][i]))
    put(walls2, 10, y + 1, pg(P['left_door'][i] + PC))
    put(walls2, 20, y, pg(P['right_door'][i]))
    put(walls2, 20, y + 1, pg(P['right_door'][i] + PC))
light_rows = [17, 23, 29, 35, 41, 47]
def place_light(layer, x, y):
    f = P['light'][0]
    put(layer, x, y, pg(f[0])); put(layer, x + 1, y, pg(f[1]))
    put(layer, x, y + 1, pg(f[2])); put(layer, x + 1, y + 1, pg(f[3]))
for y in light_rows:
    place_light(above1, 14, y)
for y in (49, 50, 51):
    for x in range(0, W):
        if x not in OPEN: block(x, y)
for y in range(52, 55):
    block(0, y); block(W - 1, y)
block_rect(0, 55, W - 1, 56)

# ---- furnishings (same positions as before) ----
for r in range(2):
    for c in range(5):
        put(furn1, 12 + c, 5 + r, pg(P['counter'][r][c]))
block_rect(12, 5, 16, 6)
for r in range(2):
    for c in range(4):
        put(furn1, 2 + c, 9 + r, pg(P['sofa'][r][c]))
block_rect(2, 9, 5, 10)
put(furn2, 14, 5, pg(P['clipboard']))
place_light(above1, 22, 4)

bed = P['bed']
for r in range(3):
    for c in range(2):
        put(furn1, 20 + c, 52 + r, pg(bed[r][c]))
block_rect(20, 52, 21, 54)
put(furn1, 23, 52, pg(P['iv'][0])); put(furn1, 23, 53, pg(P['iv'][1]))
block(23, 52); block(23, 53)
for k in range(3):
    put(above2, 19 + k, 52, pg(P['curtain'][k]))
place_light(above1, 5, 52)

put(start, 15, 10, START_TILE)

# ---- atmosphere: darkness + fog by distance from the lights, plus grain ----
lights = [(14.5, y + 0.5, 7.0) for y in light_rows] + [(22.5, 4.5, 7.5), (5.5, 52.5, 6.5),
          (15.0, 9.5, 6.0)]   # last: faint ambient pool around the spawn
for y in range(H):
    for x in range(W):
        k = kinds[f'{x},{y}']
        cx, cy = x + 0.5, y + 0.5
        lit = 0.0
        for lx, ly, rad in lights:
            d = math.hypot((cx - lx), (cy - ly) * 1.0)
            lit = max(lit, max(0.0, 1.0 - d / rad) ** 1.3)
        if k == 'void':
            dk = 0.92
        else:
            dk = 0.06 + 0.60 * (1.0 - lit)
            # vignette toward the outer walls
            edge = min(x, W - 1 - x) / 6.0
            dk += 0.10 * max(0.0, 1.0 - edge)
        dk = min(dk, 0.95)
        lvl = int(round((dk - 0.06) / (0.95 - 0.06) * 11))
        lvl = max(0, min(11, lvl))
        put(dark, x, y, pg(P['dark'][lvl]))
        if k != 'void':
            fgl = (1.0 - lit) * 0.8
            fl = int(round(fgl * 7))
            fl = max(0, min(7, fl))
            put(fog, x, y, pg(P['fog'][fl]))
        put(grain, x, y, pg(P['grain'][(x * 3 + y * 5) % 4]))

# ---------------- objects (unchanged) ----------------
objs = []
oid = 1
def area(name, x, y, w, h, props=None, typ='area'):
    global oid
    o = {"height": h * T, "id": oid, "name": name, "rotation": 0, "type": typ, "visible": True,
         "width": w * T, "x": x * T, "y": y * T}
    if props: o["properties"] = props
    oid += 1
    objs.append(o)

area("start", 14, 9, 3, 2, [{"name": "start", "type": "bool", "value": True}])
area("lobby", 1, 3, 29, 11, [{"name": "zone", "type": "string", "value": "lobby"}])
area("holdersChat", 2, 7, 7, 5, [
    {"name": "jitsiRoom", "type": "string", "value": "StBeckysLobbyHolders"},
    {"name": "jitsiTrigger", "type": "string", "value": "onaction"},
    {"name": "jitsiTriggerMessage", "type": "string", "value": "Press SPACE to join the holders' circle"}])
area("hallway", 11, 13, 9, 38, [{"name": "zone", "type": "string", "value": "hallway"}])
area("infirmary", 1, 50, 29, 5, [
    {"name": "zone", "type": "string", "value": "infirmary"},
    {"name": "openWebsite", "type": "string", "value": "https://fierce-ravine-k343.here.now/"},
    {"name": "openWebsiteTrigger", "type": "string", "value": "onaction"},
    {"name": "openWebsiteTriggerMessage", "type": "string", "value": "Press SPACE to let Becky read your chart"},
    {"name": "openTab", "type": "string", "value": "true"}])

# ---------------- layers ----------------
lid = 1
def tl(name, data, **kw):
    global lid
    l = {"data": data, "height": H, "id": lid, "name": name, "opacity": 1, "type": "tilelayer",
         "visible": True, "width": W, "x": 0, "y": 0}
    l.update(kw); lid += 1
    return l
def grp(name, layers):
    global lid
    g = {"id": lid, "layers": layers, "name": name, "opacity": 1, "type": "group", "visible": True, "x": 0, "y": 0}
    lid += 1
    return g

layers = [
    tl("start", start),
    tl("collisions", coll),
    grp("floor", [tl("floor1", floor1), tl("floor2", floor2)]),
    grp("walls", [tl("walls1", walls1), tl("walls2", walls2)]),
    grp("furniture", [tl("furniture1", furn1), tl("furniture2", furn2), tl("furniture3", grid())]),
]
obj_layer = {"draworder": "topdown", "id": lid, "name": "floorLayer", "objects": objs, "opacity": 1,
             "type": "objectgroup", "visible": True, "x": 0, "y": 0}
lid += 1
layers.append(obj_layer)
layers.append(grp("above", [tl("above1", above1), tl("above2", above2),
                           tl("darkness", dark), tl("fog", fog), tl("grain", grain)]))

# ---------------- tilesets ----------------
office = json.load(open(os.path.join(ROOT, 'office.tmj')))
special = dict([t for t in office['tilesets'] if t['name'] == 'WA_Special_Zones'][0])
special['firstgid'] = 1
img = Image_size = None
from PIL import Image
im = Image.open(os.path.join(ROOT, 'tilesets/ps1/ward_ps1.png'))
ps_ts = {"columns": PC, "firstgid": PS, "image": "tilesets/ps1/ward_ps1.png",
         "imageheight": im.height, "imagewidth": im.width, "margin": 0, "name": "ward_ps1",
         "spacing": 0, "tilecount": PC * P['rows'], "tileheight": T, "tilewidth": T, "tiles": []}
for k in range(4):
    base = P['light'][0][k]
    order = [(k + s) % 4 for s in range(4)]
    durs = [900, 70, 500, 90]
    ps_ts["tiles"].append({"id": base, "animation": [
        {"duration": durs[(k + s) % 4], "tileid": P['light'][order[s]][k]} for s in range(4)]})

m = {
    "compressionlevel": -1, "height": H, "infinite": False, "layers": layers,
    "nextlayerid": lid, "nextobjectid": oid, "orientation": "orthogonal",
    "properties": [
        {"name": "mapCopyright", "type": "string", "value": "ward_ps1: original art, CC0. WA_Special_Zones: WorkAdventure map-starter-kit (invisible logic tiles). See CREDITS.md."},
        {"name": "mapDescription", "type": "string", "value": "St. Becky's Night Ward: Lobby, Hallway with 22 doors (0 to XXI), and the Infirmary."},
        {"name": "mapImage", "type": "string", "value": "st-beckys-night-ward.png"},
        {"name": "mapName", "type": "string", "value": "St. Becky's Night Ward"},
        {"name": "script", "type": "string", "value": "src/main.ts"}],
    "renderorder": "right-down", "tiledversion": "1.11.2", "tileheight": T, "tilewidth": T,
    "tilesets": [special, ps_ts], "type": "map", "version": "1.10", "width": W,
}
json.dump(m, open(os.path.join(ROOT, 'st-beckys-night-ward.tmj'), 'w'), indent=1)
print('wrote map', W, H)
