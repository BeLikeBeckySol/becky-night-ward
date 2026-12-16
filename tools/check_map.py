"""Tile-reference + walkability checks for st-beckys-night-ward.tmj (source and dist/)."""
import json, os, sys
from collections import deque
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLIP = 0x80000000 | 0x40000000 | 0x20000000 | 0x10000000
def walk(ls):
    for l in ls:
        if l['type'] == 'group': yield from walk(l['layers'])
        else: yield l
def check(path):
    m = json.load(open(path)); base = os.path.dirname(path)
    W, H = m['width'], m['height']
    ts = sorted(m['tilesets'], key=lambda t: t['firstgid'])
    errs = []
    for t in ts:
        if 'source' in t: errs.append(f"external tileset {t['source']}"); continue
        ip = os.path.join(base, t['image'])
        if not os.path.exists(ip): errs.append(f"missing image {t['image']}"); continue
        im = Image.open(ip)
        if (im.width, im.height) != (t['imagewidth'], t['imageheight']): errs.append(f"size mismatch {t['image']}")
        for tt in t.get('tiles', []):
            for f in tt.get('animation', []):
                if f['tileid'] >= t['tilecount']: errs.append('animation frame out of range')
    def owner(gid):
        o = None
        for t in ts:
            if t['firstgid'] <= gid: o = t
        return o
    used = 0
    for l in walk(m['layers']):
        if l['type'] != 'tilelayer': continue
        if len(l['data']) != W * H: errs.append(f"{l['name']} bad length")
        for gid in l['data']:
            gid &= ~FLIP & 0xFFFFFFFF
            if gid == 0: continue
            used += 1
            o = owner(gid)
            if o is None or gid - o['firstgid'] >= o['tilecount']:
                errs.append(f"gid {gid} in {l['name']} not in any tileset")
    layers = {l['name']: l for l in walk(m['layers'])}
    coll = list(layers['collisions']['data'])
    # the black rooms behind the hallway doors are decorative void with no collision;
    # treat void as non-walkable (kinds only exist in the source art index)
    kp = os.path.join(ROOT, 'tilesets/ps1/ward_ps1.index.json')
    if os.path.exists(kp):
        kinds = json.load(open(kp))['kinds']
        for y in range(H):
            for x in range(W):
                if kinds.get(f'{x},{y}') == 'void': coll[y * W + x] = coll[y * W + x] or 1
    objs = [o for l in walk(m['layers']) if l['type'] == 'objectgroup' for o in l['objects']]
    st = [o for o in objs if o['name'] == 'start'][0]
    T = m['tilewidth']
    sx, sy = int(st['x'] // T), int(st['y'] // T)
    free = lambda x, y: 0 <= x < W and 0 <= y < H and coll[y * W + x] == 0
    if not free(sx, sy): errs.append('start tile blocked')
    seen = {(sx, sy)}; q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for nx, ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if free(nx, ny) and (nx, ny) not in seen:
                seen.add((nx, ny)); q.append((nx, ny))
    total_free = sum(1 for y in range(H) for x in range(W) if free(x, y))
    unreach = [(x, y) for y in range(H) for x in range(W) if free(x, y) and (x, y) not in seen]
    # known, intentional pocket: floor sealed behind the Infirmary bed (x 20-21) and IV stand (x 23)
    pocket = [c for c in unreach if 22 <= c[0] <= 29 and 52 <= c[1] <= 54]
    other = [c for c in unreach if c not in pocket]
    # card rooms and door plaques (card rooms pass)
    for o in objs:
        if o['name'] in ('waitingRoom', 'pharmacy', 'nightWindow', 'morgue', 'stairwell', 'recordsRoom',
                         'morgueCorridor', 'stairwellCorridor') or o['name'].startswith('plaque_'):
            cells = [(x, y) for y in range(int(o['y']//T), int((o['y']+o['height'])//T))
                     for x in range(int(o['x']//T), int((o['x']+o['width'])//T))]
            reach = [c for c in cells if c in seen]
            if not reach: errs.append(f"area {o['name']} unreachable")
            elif not o['name'].startswith('plaque_') and len(reach) < 4: errs.append(f"area {o['name']} barely reachable")
    plaques = sorted(o['name'] for o in objs if o['name'].startswith('plaque_'))
    if len(plaques) != 22: errs.append(f'expected 22 plaque areas, found {len(plaques)}')
    if pocket: print(f'  note: {len(pocket)} floor tiles sealed behind the Infirmary bed/IV stand (unchanged layout)')
    if other: errs.append(f'{len(other)} walkable tiles unreachable from start: {other[:10]}')
    names = {o['name'] for o in objs}
    for n in ('start', 'lobby', 'hallway', 'infirmary', 'holdersChat'):
        if n not in names: errs.append(f'missing area {n}')
    for o in objs:
        if o['name'] in ('lobby', 'hallway', 'infirmary'):
            cells = [(x, y) for y in range(int(o['y']//T), int((o['y']+o['height'])//T))
                     for x in range(int(o['x']//T), int((o['x']+o['width'])//T))]
            if not any(c in seen for c in cells): errs.append(f"area {o['name']} unreachable")
    inf = [o for o in objs if o['name'] == 'infirmary'][0]
    props = {p['name']: p['value'] for p in inf.get('properties', [])}
    if props.get('openWebsite') != 'https://fierce-ravine-k343.here.now/': errs.append('infirmary link changed')
    props = {p['name']: p['value'] for p in inf.get('properties', [])}
    if 'openTab' in props: errs.append('infirmary still opens a new tab (openTab present)')
    script = [p['value'] for p in m['properties'] if p['name'] == 'script']
    print(f"{path}: tilesets={[t['name'] for t in ts]} tile refs checked={used} walkable={total_free} reachable={len(seen)} areas={sorted(names)} script={script}")
    for e in errs: print('  ERROR', e)
    return not errs
ok = all([check(p) for p in sys.argv[1:]])
print('ALL CHECKS PASSED' if ok else 'CHECKS FAILED')
sys.exit(0 if ok else 1)
