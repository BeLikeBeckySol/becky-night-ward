"""Composite the tile layers of a .tmj map into a PNG preview."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
map_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'st-beckys-night-ward.tmj')
out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'preview.png')
m = json.load(open(map_path))
T = m['tilewidth']; W, H = m['width'], m['height']
FLIP = 0x80000000 | 0x40000000 | 0x20000000
tsets = sorted(m['tilesets'], key=lambda t: t['firstgid'])
cache = {}
def tile_img(gid):
    gid &= ~FLIP & 0xFFFFFFFF
    if gid == 0: return None
    ts = None
    for t in tsets:
        if t['firstgid'] <= gid: ts = t
    if ts is None: raise ValueError(gid)
    if ts['name'] not in cache:
        cache[ts['name']] = Image.open(os.path.join(os.path.dirname(map_path), ts['image'])).convert('RGBA')
    im = cache[ts['name']]
    lid = gid - ts['firstgid']
    if lid >= ts['tilecount']: raise ValueError(f'gid {gid} out of range for {ts["name"]}')
    c = ts['columns']
    x = ts.get('margin', 0) + (lid % c) * (T + ts.get('spacing', 0))
    y = ts.get('margin', 0) + (lid // c) * (T + ts.get('spacing', 0))
    return im.crop((x, y, x + T, y + T))
def walk(layers):
    for l in layers:
        if l['type'] == 'group': yield from walk(l['layers'])
        else: yield l
canvas = Image.new('RGBA', (W * T, H * T), (0, 0, 0, 255))
for l in walk(m['layers']):
    if not l.get('visible', True): continue
    if l['name'] in ('start', 'collisions'): continue   # invisible logic layers in WA
    if l['type'] != 'tilelayer': continue
    lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    for i, gid in enumerate(l['data']):
        t = tile_img(gid)
        if t is not None:
            lay.alpha_composite(t, ((i % W) * T, (i // W) * T))
    op = l.get('opacity', 1)
    if op < 1:
        a = lay.getchannel('A').point(lambda v: int(v * op)); lay.putalpha(a)
    canvas.alpha_composite(lay)
# area outlines + labels (skipped with --clean)
if '--clean' not in sys.argv:
    ov = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    except Exception:
        font = ImageFont.load_default()
    colors = {'lobby': (120, 200, 255), 'hallway': (200, 160, 255), 'infirmary': (255, 120, 120),
              'holdersChat': (120, 255, 160), 'start': (255, 230, 120)}
    for l in walk(m['layers']):
        if l['type'] != 'objectgroup': continue
        for o in l['objects']:
            col = colors.get(o['name'], (255, 255, 255))
            x, y, w, h = o['x'], o['y'], o['width'], o['height']
            d.rectangle([x, y, x + w - 1, y + h - 1], outline=col + (200,), width=2)
            label = {'holdersChat': "holders' chat (jitsi)", 'start': 'start spawn'}.get(o['name'], o['name'])
            d.text((x + 6, y + 4), label, fill=col + (255,), font=font, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    canvas.alpha_composite(ov)
canvas.convert('RGB').save(out_path)
print('wrote', out_path, canvas.size)
