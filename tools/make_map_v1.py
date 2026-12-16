"""Generate st-beckys-night-ward.tmj (Tiled JSON) for WorkAdventure."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 31, 57
T = 32

# ---- tileset gids (same ordering/firstgids as the kit's office.tmj) ----
SPECIAL = 1          # WA_Special_Zones (not darkened)
RB = 375             # WA_Room_Builder_night
MISC = 109           # WA_Miscellaneous_night
START_TILE, BLOCK_TILE = 2, 3
FLOOR = RB + 15 * 25 + 8      # 758  pale grey tile
FLOOR_ALT = RB + 15 * 25 + 8  # same pale tile
VOID = RB + 4 * 25 + 0        # 475  black
TOP_L, TOP, TOP_R = 403, 479, 404
SIDE = 477
FACE_UP, FACE_LOW = 578, 603
SOUTH_TOP_L, SOUTH_TOP, SOUTH_TOP_R = 433, 479, 429
SOUTH_FACE = 685

props_first = 2683 + 273   # after WA_User_Interface
P = json.load(open(os.path.join(ROOT, 'tilesets/night/ward_props.index.json')))
PC = P['cols']
def pg(i): return props_first + i

def grid(fill=0): return [fill] * (W * H)
def put(g, x, y, v):
    assert 0 <= x < W and 0 <= y < H, (x, y)
    g[y * W + x] = v

floor1, floor2 = grid(), grid()
walls1, walls2 = grid(), grid()
furn1, furn2, above1, above2 = grid(), grid(), grid(), grid()
start, coll = grid(), grid()
fog = grid()

# everything black first
for y in range(H):
    for x in range(W):
        put(floor1, x, y, VOID)

def floor_rect(x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(floor1, x, y, FLOOR if (x * 7 + y * 3) % 11 else FLOOR_ALT)

def block(x, y): put(coll, x, y, BLOCK_TILE)
def block_rect(x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            block(x, y)

OPEN = (14, 15, 16)   # doorway columns

# ---- Lobby: north wall rows 0-2, sides, floor rows 3-12 ----
put(walls1, 0, 0, TOP_L); put(walls1, W - 1, 0, TOP_R)
for x in range(1, W - 1): put(walls1, x, 0, TOP)
for y in (1, 2):
    put(walls1, 0, y, SIDE); put(walls1, W - 1, y, SIDE)
    for x in range(1, W - 1):
        put(walls1, x, y, FACE_UP if y == 1 else FACE_LOW)
for y in range(3, 13):
    put(walls1, 0, y, SIDE); put(walls1, W - 1, y, SIDE)
floor_rect(1, 3, W - 2, 12)
block_rect(0, 0, W - 1, 2)
for y in range(3, 13):
    block(0, y); block(W - 1, y)

# ---- Lobby -> Hallway divider, rows 13-15, opening in the middle ----
for x in range(0, W):
    if x == 0: put(walls1, x, 13, SOUTH_TOP_L)
    elif x == W - 1: put(walls1, x, 13, SOUTH_TOP_R)
    elif x in OPEN: put(walls1, x, 13, 0); put(floor1, x, 13, FLOOR)
    else: put(walls1, x, 13, SOUTH_TOP)
for y in (14, 15):
    for x in range(0, W):
        if x in OPEN:
            put(walls1, x, y, 0); put(floor1, x, y, FLOOR)
        else:
            put(walls1, x, y, SOUTH_FACE)
for y in (13, 14, 15):
    for x in range(0, W):
        if x not in OPEN: block(x, y)

# ---- Hallway rows 16-48, corridor cols 11-19, walls cols 10 and 20 ----
HY0, HY1 = 16, 48
for y in range(HY0, HY1 + 1):
    floor_rect(11, y, 19, y)
    # corridor walls
    put(walls1, 10, y, SIDE); put(walls1, 20, y, SIDE)
    block(10, y); block(20, y)
# 11 doors per side, 3 rows apart
door_rows = [HY0 + 3 * i for i in range(11)]
for i, y in enumerate(door_rows):
    put(walls2, 10, y, pg(P['left_door'][i]))
    put(walls2, 10, y + 1, pg(P['left_door'][i] + PC))
    put(walls2, 20, y, pg(P['right_door'][i]))
    put(walls2, 20, y + 1, pg(P['right_door'][i] + PC))
# flickering lights down the corridor, phase shifted so they flicker in order
light_rows = [17, 23, 29, 35, 41, 47]
light_anim_ids = []
for k, y in enumerate(light_rows):
    f = P['light'][0]
    put(above1, 14, y, pg(f[0])); put(above1, 15, y, pg(f[1]))
    put(above1, 14, y + 1, pg(f[2])); put(above1, 15, y + 1, pg(f[3]))

# ---- Hallway -> Infirmary divider rows 49-51 ----
for x in range(0, W):
    if x == 0: put(walls1, x, 49, SOUTH_TOP_L)
    elif x == W - 1: put(walls1, x, 49, SOUTH_TOP_R)
    elif x in OPEN: put(floor1, x, 49, FLOOR)
    else: put(walls1, x, 49, SOUTH_TOP)
for y in (50, 51):
    for x in range(0, W):
        if x in OPEN: put(floor1, x, 49 if False else y, FLOOR)
        else: put(walls1, x, y, SOUTH_FACE)
for y in (49, 50, 51):
    for x in range(0, W):
        if x not in OPEN: block(x, y)

# ---- Infirmary: floor rows 52-54, south wall rows 55-56 ----
for y in range(52, 55):
    put(walls1, 0, y, SIDE); put(walls1, W - 1, y, SIDE)
    block(0, y); block(W - 1, y)
floor_rect(1, 52, W - 2, 54)
for x in range(0, W):
    put(walls1, x, 55, SOUTH_FACE); put(walls1, x, 56, SOUTH_FACE)
    block(x, 55); block(x, 56)

# ---- furnishings ----
# Lobby: reception counter (darkened WA_Tables 1567..), chairs
for i, g in enumerate([1567, 1570, 1570, 1570, 1568]): put(furn1, 12 + i, 5, g)
for i, g in enumerate([1577, 1580, 1580, 1580, 1578]): put(furn1, 12 + i, 6, g)
block_rect(12, 5, 16, 6)
# holders' chat corner: sofa + table (darkened kit furniture)
for i, g in enumerate([1375, 1376, 1376, 1377]): put(furn1, 2 + i, 9, g)
for i, g in enumerate([1388, 1389, 1389, 1390]): put(furn1, 2 + i, 10, g)
block_rect(2, 9, 5, 10)
# clipboard / monitor on the counter
put(furn2, 14, 5, 111)  # laptop from WA_Miscellaneous
# lobby light
f = P['light'][0]
put(above1, 22, 4, pg(f[0])); put(above1, 23, 4, pg(f[1]))
put(above1, 22, 5, pg(f[2])); put(above1, 23, 5, pg(f[3]))

# Infirmary: the Fool's bed, unnumbered, IV stand, curtain
bed = P['bed']
for r in range(3):
    for c in range(2):
        put(furn1, 20 + c, 52 + r, pg(bed[r][c]))
block_rect(20, 52, 21, 54)
put(furn1, 23, 52, pg(P['iv'][0])); put(furn1, 23, 53, pg(P['iv'][1]))
block(23, 52); block(23, 53)
for k in range(3):
    put(above2, 19 + k, 52, pg(P['curtain'][k]))
f = P['light'][0]
put(above1, 5, 52, pg(f[0])); put(above1, 6, 52, pg(f[1]))
put(above1, 5, 53, pg(f[2])); put(above1, 6, 53, pg(f[3]))

# fog layer, sparse
import random
rnd = random.Random(7)
for (x0, y0, x1, y1) in [(1, 3, 29, 12), (11, 13, 19, 51), (1, 52, 29, 54)]:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if rnd.random() < 0.28:
                put(fog, x, y, pg(P['fog'][rnd.randrange(4)]))

# start tile in the lobby
put(start, 15, 10, START_TILE)

# ---------------- objects ----------------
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
layers.append(grp("above", [tl("above1", above1), tl("above2", above2)]))
layers.append(tl("fog", fog, opacity=0.8))

# ---------------- tilesets ----------------
office = json.load(open(os.path.join(ROOT, 'office.tmj')))
tilesets = []
for t in office['tilesets']:
    t = dict(t)
    if t['name'] != 'WA_Special_Zones':
        t['image'] = 'tilesets/night/' + t['name'] + '_night.png'
    tilesets.append(t)
props_ts = {"columns": PC, "firstgid": props_first, "image": "tilesets/night/ward_props.png",
            "imageheight": P['rows'] * T, "imagewidth": PC * T, "margin": 0, "name": "ward_props",
            "spacing": 0, "tilecount": PC * P['rows'], "tileheight": T, "tilewidth": T,
            "tiles": []}
# animate the light: each of the 4 tiles of frame 0 cycles through the 4 frames, staggered per tile
for k in range(4):
    base = P['light'][0][k]
    order = [(k + s) % 4 for s in range(4)]  # stagger
    durs = [900, 70, 500, 90]
    props_ts["tiles"].append({"id": base, "animation": [
        {"duration": durs[(k + s) % 4], "tileid": P['light'][order[s]][k]} for s in range(4)]})
# copy tile collision flags? none needed
tilesets.append(props_ts)

m = {
    "compressionlevel": -1, "height": H, "infinite": False, "layers": layers,
    "nextlayerid": lid, "nextobjectid": oid, "orientation": "orthogonal",
    "properties": [
        {"name": "mapCopyright", "type": "string", "value": "Tilesets: WorkAdventure map-starter-kit (WorkAdventure assets license); ward_props: original, CC0. See CREDITS.md."},
        {"name": "mapDescription", "type": "string", "value": "St. Becky's Night Ward: Lobby, Hallway with 22 doors (0 to XXI), and the Infirmary."},
        {"name": "mapImage", "type": "string", "value": "st-beckys-night-ward.png"},
        {"name": "mapName", "type": "string", "value": "St. Becky's Night Ward"},
        {"name": "script", "type": "string", "value": "src/main.ts"}],
    "renderorder": "right-down", "tiledversion": "1.11.2", "tileheight": T, "tilewidth": T,
    "tilesets": tilesets, "type": "map", "version": "1.10", "width": W,
}
json.dump(m, open(os.path.join(ROOT, 'st-beckys-night-ward.tmj'), 'w'), indent=1)
print('wrote map', W, H, 'props_first', props_first)
