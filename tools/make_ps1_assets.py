"""Original PS1-style (Silent Hill-ish) tileset for St. Becky's Night Ward.
Every texture is drawn at half resolution (16 px per tile), then nearest-neighbour
upscaled x2 to 32 px tiles, quantised to a 15-bit palette with Bayer dithering.
Output: tilesets/ps1/ward_ps1.png + ward_ps1.index.json. All art CC0."""
import os, json, random
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tilesets', 'ps1')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1999)
prnd = random.Random(1999)

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float)
BAYER4 = (BAYER4 + 0.5) / 16.0 - 0.5
BAYER8 = np.array([
 [0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],
 [3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]], dtype=float)
BAYER8 = (BAYER8 + 0.5) / 64.0 - 0.5

def q15(rgb, ox=0, oy=0, strength=9.0, bayer=BAYER4):
    """Quantise float RGB (0..255) to 5 bits/channel with ordered dithering."""
    h, w = rgb.shape[:2]
    bh, bw = bayer.shape
    ys = (np.arange(h) + oy) % bh
    xs = (np.arange(w) + ox) % bw
    by = bayer[np.ix_(ys, xs)]
    v = np.clip(rgb + by[..., None] * strength, 0, 255)
    q = np.round(v / 255.0 * 31.0) / 31.0 * 255.0
    return q

def noise(h, w, amp, blur=0):
    n = rng.normal(0, amp, (h, w))
    if blur:
        k = np.ones(3) / 3
        for _ in range(blur):
            n = (np.roll(n, 1, 0) + n + np.roll(n, -1, 0)) / 3
            n = (np.roll(n, 1, 1) + n + np.roll(n, -1, 1)) / 3
    return n

def blotches(h, w, count, radius, color, strength, seed_rng=None):
    """Return additive stain field list applied onto rgb later."""
    r = seed_rng or prnd
    field = np.zeros((h, w))
    for _ in range(count):
        cx, cy = r.uniform(0, w), r.uniform(0, h)
        rad = r.uniform(radius * 0.5, radius)
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rad
        field = np.maximum(field, np.clip(1 - d, 0, 1) * r.uniform(0.5, 1.0))
    return field, np.array(color, dtype=float), strength

def apply_stain(rgb, st):
    field, col, s = st
    a = (field * s)[..., None]
    return rgb * (1 - a) + col * a

def up2(img):
    return img.resize((img.width * 2, img.height * 2), Image.NEAREST)

def to_img(rgb, alpha=None):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(rgb, 'RGB').convert('RGBA')
    a = np.clip(alpha, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), 'RGBA')

# ---------------- big source textures (half-res) ----------------
MW, MH = 47 * 16, 57 * 16   # whole map at half resolution

def linoleum():
    rgb = np.zeros((MH, MW, 3))
    base = np.array([104, 108, 92], float)       # sickly grey-green linoleum
    rgb[:] = base
    rgb += noise(MH, MW, 7, blur=1)[..., None] * np.array([1, 1, 0.9])
    # faint speckle flecks typical of hospital vinyl
    fl = rng.random((MH, MW))
    rgb[fl < 0.05] -= 22
    rgb[fl > 0.965] += 18
    # tile seams every 16 half-res px = 1 tile, darker grout lines
    for y in range(0, MH, 8):
        rgb[y:y + 1, :] -= 13
    for x in range(0, MW, 8):
        rgb[:, x:x + 1] -= 13
    # yellowing / stains
    rgb = apply_stain(rgb, blotches(MH, MW, 90, 16, (88, 74, 46), 0.65))
    rgb = apply_stain(rgb, blotches(MH, MW, 60, 9, (50, 42, 34), 0.65))
    rgb = apply_stain(rgb, blotches(MH, MW, 25, 20, (80, 92, 84), 0.35))
    # scuff streaks
    for _ in range(60):
        x, y = prnd.randrange(MW), prnd.randrange(MH)
        L = prnd.randrange(4, 16)
        if prnd.random() < 0.5:
            rgb[y, x:x + L] -= prnd.uniform(8, 20)
        else:
            rgb[y:y + L, x] -= prnd.uniform(8, 20)
    return rgb

def wall_face():
    """Painted wall with peeling patches: used for north-facing wall faces."""
    rgb = np.zeros((MH, MW, 3))
    rgb[:] = np.array([112, 118, 100], float)      # institutional pale green paint
    rgb += noise(MH, MW, 6, blur=1)[..., None]
    # lower part darker (grime rising from the floor)
    return rgb

FLOOR_SRC = linoleum()

def tile_from_src(src, tx, ty, fn=None):
    sub = src[ty * 16:(ty + 1) * 16, tx * 16:(tx + 1) * 16].copy()
    if fn: sub = fn(sub, tx, ty)
    return sub

# Wall tiles are drawn per tile (16x16 half-res), with map-position noise for variation.
def wall_north_top(sub, tx, ty, kind='mid'):
    rgb = np.zeros((16, 16, 3)); rgb[:] = (34, 36, 34)
    rgb += noise(16, 16, 4)[..., None]
    rgb[13:16] = (58, 60, 54)      # top lip highlight
    rgb[15] = (22, 24, 22)
    if kind == 'left': rgb[:, 0:2] = (24, 26, 24)
    if kind == 'right': rgb[:, 14:16] = (24, 26, 24)
    return rgb

def wall_face_tile(sub, tx, ty, part):
    """part: 'upper' or 'lower' of a 2-tile-high wall face."""
    rgb = np.zeros((16, 16, 3)); rgb[:] = (104, 112, 94)
    rgb += noise(16, 16, 5, blur=1)[..., None]
    # tile grid on the wall: 4x4 half-res tiles
    for k in range(0, 16, 4):
        rgb[k:k + 1, :] -= 14
        rgb[:, k:k + 1] -= 14
    # peeling paint: patches showing grey plaster / rust
    peel = blotches(16, 16, 2 if prnd.random() < 0.55 else 0, 4.5, (70, 66, 56), 0.85)[0]
    rgb = rgb * (1 - (peel > 0.3)[..., None] * 0.8) + np.array([74, 70, 60]) * ((peel > 0.3)[..., None] * 0.8)
    rust = blotches(16, 16, 1 if prnd.random() < 0.3 else 0, 3, (92, 56, 34), 0.7)
    rgb = apply_stain(rgb, rust)
    if part == 'upper':
        rgb[0:2] = rgb[0:2] * 0.55   # shadow under the top edge
    else:
        # grime gradient toward the floor + dark baseboard
        g = np.linspace(0, 0.35, 16)[:, None, None]
        rgb = rgb * (1 - g)
        rgb[12:15] = np.array([46, 44, 38]) + noise(3, 16, 4)[..., None]
        rgb[15] = (18, 18, 16)
        rgb = apply_stain(rgb, blotches(16, 16, 2, 4, (40, 36, 26), 0.5))
    return rgb

def wall_side(sub, tx, ty):
    """Side wall seen from above: narrow dark band with a lit inner edge."""
    rgb = np.zeros((16, 16, 3)); rgb[:] = (40, 44, 40)
    rgb += noise(16, 16, 4)[..., None]
    rgb[:, 0:3] = (26, 28, 26)
    rgb[:, 13:16] = (26, 28, 26)
    rgb[:, 6:8] = (70, 74, 64)
    return rgb

def south_face(sub, tx, ty, part):
    """South walls / dividers: the back of a wall, darker, stained."""
    rgb = np.zeros((16, 16, 3)); rgb[:] = (58, 62, 56) if part == 0 else (44, 48, 44)
    rgb += noise(16, 16, 5, blur=1)[..., None]
    rgb = apply_stain(rgb, blotches(16, 16, 2, 5, (70, 48, 32), 0.45))
    if part == 0:
        rgb[0:2] = (24, 26, 24)
    else:
        rgb[14:16] = (20, 20, 18)
    return rgb

def void_tile():
    rgb = np.zeros((16, 16, 3)); rgb[:] = (10, 11, 12)
    rgb += noise(16, 16, 2)[..., None]
    return rgb

# ---------------- sheet assembly ----------------
COLS = 47
ROWS = 57 + 22
sheet = Image.new('RGBA', (COLS * 32, ROWS * 32), (0, 0, 0, 0))
idx = {'cols': COLS}

def paste_tile(col, row, img32):
    sheet.paste(img32, (col * 32, row * 32))
    return row * COLS + col

def finish(rgb16, ox, oy, alpha=None):
    q = q15(rgb16, ox * 16, oy * 16)
    return up2(to_img(q, alpha))

# rows 0..56: baked floor and walls by map position
layout = json.load(open(os.path.join(ROOT, 'st-beckys-night-ward.tmj')))
# (layout only used to know which map cells are floor / wall; geometry is unchanged)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ward_layout import build_kinds, W as LW, H as LH
W, H = LW, LH   # card rooms pass: 47 x 57
def walk(ls):
    for l in ls:
        if l['type'] == 'group': yield from walk(l['layers'])
        else: yield l
L = {l['name']: l for l in walk(layout['layers'])}

# classify cells from geometry (shared with make_map.py via tools/ward_layout.py)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ward_layout import build_kinds, W as LW, H as LH
LAYOUT_KINDS = build_kinds()
def cell_kind(x, y):
    return LAYOUT_KINDS[(x, y)]

# ---------------- colorways pass (Dec 15 2026): one palette per card room ----------------
# Ownership map and palettes live in ward_layout.py (shared with make_map.py for the tinted light/shadow overlays).
from ward_layout import room_owner, COLORWAYS
ROOM_CELLS = room_owner()

LUMW = np.array([0.30, 0.59, 0.11])

def recolor(rgb, target, strength, bright=1.0):
    lum = (rgb @ LUMW)[..., None]
    t = np.array(target, float)
    colored = lum * (t / (t @ LUMW))
    return (rgb * (1 - strength) + colored * strength) * bright

def _cross(sub, cx, cy, arm, thick, col, alpha):
    h, w = sub.shape[:2]
    m = np.zeros((h, w), bool)
    m[max(cy - arm, 0):cy + arm + 1, max(cx - thick, 0):cx + thick + 1] = True
    m[max(cy - thick, 0):cy + thick + 1, max(cx - arm, 0):cx + arm + 1] = True
    sub[m] = sub[m] * (1 - alpha) + np.array(col) * alpha

def floor_pattern(sub, room, x, y):
    """Per-room floor details, drawn at half-res in map coordinates (sub is 16x16)."""
    if room == 'infirmary':
        # checker of pale tiles, 1 tile = 2x2 half-res squares of 8 px
        for j in range(2):
            for i in range(2):
                if ((x * 2 + i) + (y * 2 + j)) % 2 == 0:
                    sub[j * 8:(j + 1) * 8, i * 8:(i + 1) * 8] *= 1.07
                else:
                    sub[j * 8:(j + 1) * 8, i * 8:(i + 1) * 8] *= 0.93
    elif room == 'pharmacy':
        # pale diamond inlay at the crossing of four tiles
        yy, xx = np.mgrid[0:16, 0:16]
        gx = (x * 16 + xx) % 32; gy = (y * 16 + yy) % 32
        d = np.abs(gx - 16) + np.abs(gy - 16)
        m = d <= 4
        sub[m] = sub[m] * 0.45 + np.array([190, 200, 190]) * 0.55
    elif room == 'recordsRoom':
        # parquet: alternating plank direction per tile
        if (x + y) % 2 == 0:
            for yy in range(0, 16, 4): sub[yy:yy + 1, :] *= 0.86
        else:
            for xx in range(0, 16, 4): sub[:, xx:xx + 1] *= 0.86
    elif room == 'nightWindow':
        # silver flecks in the dark blue floor
        fl = ((np.arange(16)[:, None] * 7 + np.arange(16)[None, :] * 3 + x * 5 + y * 11) % 23) == 0
        sub[fl] = sub[fl] * 0.4 + np.array([190, 196, 214]) * 0.6
    elif room == 'stairwell':
        pass
    return sub

def apply_colorway(rgb, x, y, k):
    room = ROOM_CELLS.get((x, y))
    if room is None or k == 'void':
        return rgb
    cw = COLORWAYS[room]
    if k == 'floor':
        rgb = floor_pattern(rgb.copy(), room, x, y)
        return recolor(rgb, cw['floor'], cw['fs'], cw['fb'])
    return recolor(rgb, cw['wall'], cw['ws'], cw['wb'])

kinds = {}
for y in range(H):
    for x in range(W):
        k = cell_kind(x, y)
        kinds[f'{x},{y}'] = k
        if k == 'floor':
            rgb = tile_from_src(FLOOR_SRC, x, y)
        elif k == 'void':
            rgb = void_tile()
        elif k in ('top', 'top_left', 'top_right', 'south_top', 'south_top_left', 'south_top_right', 'northwall_top'):
            rgb = wall_north_top(None, x, y, 'left' if k.endswith('left') else ('right' if k.endswith('right') else 'mid'))
            if k.startswith('south'):
                rgb = rgb * 0.9
        elif k == 'face_upper': rgb = wall_face_tile(None, x, y, 'upper')
        elif k == 'face_lower': rgb = wall_face_tile(None, x, y, 'lower')
        elif k == 'side': rgb = wall_side(None, x, y)
        elif k == 'south_face_0': rgb = south_face(None, x, y, 0)
        elif k == 'south_face_1': rgb = south_face(None, x, y, 1)
        rgb = apply_colorway(rgb, x, y, k)   # colorways pass
        paste_tile(x, y, finish(rgb, x, y))
idx['baked_rows'] = [0, 56]
idx['kinds'] = kinds

# ---------------- props, rows 57+ ----------------
R0 = 57
labels = ['0','I','II','III','IV','V','VI','VII','VIII','IX','X',
          'XI','XII','XIII','XIV','XV','XVI','XVII','XVIII','XIX','XX','XXI']
GLYPH = {'I': ['111', '010', '010', '010', '111'],
         'V': ['101', '101', '101', '101', '010'],
         'X': ['101', '101', '010', '101', '101'],
         '0': ['111', '101', '101', '101', '111']}
# bold variants: each stroke widened by one pixel to the right (brighten pass, Dec 15)
BOLD = {ch: [''.join('1' if (i < len(row) and row[i] == '1') or (i > 0 and row[i - 1] == '1') else '0'
                    for i in range(len(row) + 1)) for row in rows]
        for ch, rows in GLYPH.items()}

def rusted_door(label, side):
    """Door drawn at half-res 16x32 (1 tile wide, 2 tall), upscaled. Returns 16x32 RGBA half-res."""
    h, w = 32, 16
    rgb = np.zeros((h, w, 3)); rgb[:] = (30, 32, 30)   # wall around the frame
    rgb += noise(h, w, 3)[..., None]
    # frame
    rgb[1:32, 2:14] = (70, 62, 50)
    # door slab: faded green-grey paint over steel
    slab = np.zeros((h, w, 3)); slab[:] = (92, 100, 88)
    slab += noise(h, w, 6, blur=1)[..., None]
    # rust streaks running down
    for _ in range(7):
        x = prnd.randrange(3, 13); y0 = prnd.randrange(2, 20); L = prnd.randrange(4, 14)
        slab[y0:y0 + L, x] = slab[y0:y0 + L, x] * 0.5 + np.array([104, 58, 30]) * 0.5
    rustf = blotches(h, w, 4, 3.5, (110, 60, 32), 0.7)[0]
    slab = slab * (1 - rustf[..., None] * 0.7) + np.array([112, 62, 34]) * (rustf[..., None] * 0.7)
    # panels
    slab[17:29, 4:12] = slab[17:29, 4:12] * 0.85
    m = np.zeros((h, w), bool); m[1:32, 3:13] = True
    rgb[m] = slab[m]
    # wired glass window, dark
    rgb[3:8, 5:11] = (16, 20, 20)
    rgb[5, 5:11] = (34, 38, 36); rgb[3:8, 8] = (34, 38, 36)
    # handle
    hx = 11 if side == 'left' else 4
    rgb[20:23, hx] = (120, 110, 80)
    rgb[30:32, 3:13] = rgb[30:32, 3:13] * 0.6   # grime at bottom
    img = up2(to_img(q15(rgb)))
    d = ImageDraw.Draw(img)
    # number plate (drawn at final res; bright, bold, near-black numerals for readability)
    def tw(s, sc=2): return sum((len(BOLD[ch][0]) + 1) * sc for ch in s) - sc
    sc = 2
    pw = max(tw(label, sc) + 6, 14)
    px0 = 32 - pw // 2
    d.rectangle([px0 - 1, 18, px0 + pw, 34], fill=(18, 16, 12, 255))
    d.rectangle([px0, 19, px0 + pw - 1, 33], fill=(222, 214, 176, 255), outline=(30, 24, 16, 255))
    d.line([px0 + 1, 32, px0 + pw - 2, 33], fill=(150, 120, 70, 255))
    x = 32 - tw(label, sc) // 2
    for ch in label:
        g = BOLD[ch]
        for j, row in enumerate(g):
            for i, v in enumerate(row):
                if v == '1':
                    d.rectangle([x + i * sc, 21 + j * sc, x + i * sc + sc - 1, 21 + j * sc + sc - 1], fill=(8, 6, 4, 255))
        x += (len(g[0]) + 1) * sc
    return img

idx['left_door'] = []
idx['right_door'] = []
for i in range(11):
    img = rusted_door(labels[i], 'left')
    sheet.paste(img.crop((0, 0, 32, 32)), (i * 32, R0 * 32))
    sheet.paste(img.crop((0, 32, 32, 64)), (i * 32, (R0 + 1) * 32))
    idx['left_door'].append(R0 * COLS + i)
for i in range(11):
    img = rusted_door(labels[i + 11], 'right')
    sheet.paste(img.crop((0, 0, 32, 32)), (i * 32, (R0 + 2) * 32))
    sheet.paste(img.crop((0, 32, 32, 64)), (i * 32, (R0 + 3) * 32))
    idx['right_door'].append((R0 + 2) * COLS + i)

# lights: 4 frames, each 2x2 tiles, drawn at half-res 32x32
frames = [1.0, 0.35, 0.8, 0.1]
idx['light'] = []
for f, k in enumerate(frames):
    h = w = 32
    rgb = np.zeros((h, w, 3))
    # housing
    rgb[:] = (0, 0, 0)
    alpha = np.zeros((h, w))
    alpha[9:23, 3:29] = 255
    rgb[9:23, 3:29] = np.array([60, 62, 58]) * max(k, 0.4)
    tube = np.array([200, 214, 184]) * k + np.array([40, 44, 40]) * (1 - k) * 0.6
    rgb[11:21, 5:27] = tube
    rgb[15:17, 5:27] = tube * 0.8
    rgb += noise(h, w, 4)[..., None] * (alpha > 0)[..., None]
    if k < 0.5:
        rgb[13, 12] = (120, 120, 100)
    img = up2(to_img(q15(rgb), alpha))
    ids = []
    for r in range(2):
        for c in range(2):
            col = f * 2 + c; row = R0 + 4 + r
            sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), (col * 32, row * 32))
            ids.append(row * COLS + col)
    idx['light'].append(ids)

# bed 2x3 tiles: half-res 32x48
def bed():
    h, w = 48, 32
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[2:46, 4:28] = 255
    rgb[2:46, 4:28] = (104, 106, 102)        # metal frame
    rgb[4:44, 6:26] = (226, 228, 216)        # sheet
    rgb[6:13, 8:24] = (228, 226, 206)        # pillow
    rgb[7:12, 9:23] = (214, 212, 192)
    rgb[20:44, 6:26] = (150, 162, 150)       # blanket (colorways pass: lighter so it reads)
    rgb[4:44, 6] = (236, 236, 222); rgb[4:44, 25] = (236, 236, 222)   # bright sheet edges
    # red cross on the blanket
    rgb[28:40, 14:18] = (176, 40, 36)
    rgb[32:36, 10:22] = (176, 40, 36)
    rgb[2:46, 4] = (40, 42, 42); rgb[2:46, 27] = (40, 42, 42)       # dark outline
    rgb[2, 4:28] = (40, 42, 42); rgb[45, 4:28] = (40, 42, 42)
    rgb += noise(h, w, 5, blur=1)[..., None] * (alpha > 0)[..., None]
    # stains on sheet and blanket
    st = blotches(h, w, 5, 4, (110, 84, 44), 0.6)
    rgb = apply_stain(rgb, st)
    st = blotches(h, w, 3, 3, (84, 40, 32), 0.55)   # old rust-red stains
    rgb = apply_stain(rgb, st)
    # blanket folds
    for yy in (26, 32, 38):
        rgb[yy, 8:24] *= 0.85
    # rails
    alpha[16:36, 2:4] = 255; rgb[16:36, 2:4] = (140, 142, 140)
    alpha[16:36, 28:30] = 255; rgb[16:36, 28:30] = (140, 142, 140)
    # wheels
    for (yy, xx) in ((1, 5), (1, 25), (46, 5), (46, 25)):
        alpha[yy:yy + 2, xx:xx + 2] = 255; rgb[yy:yy + 2, xx:xx + 2] = (20, 20, 20)
    rgb *= (alpha > 0)[..., None]
    return up2(to_img(q15(rgb), alpha))
img = bed()
idx['bed'] = []
for r in range(3):
    row_ids = []
    for c in range(2):
        sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), ((12 + c) * 32, (R0 + 4 + r) * 32))
        row_ids.append((R0 + 4 + r) * COLS + 12 + c)
    idx['bed'].append(row_ids)

# IV stand 1x2
def iv():
    h, w = 32, 16
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[3:27, 7:9] = 255; rgb[3:27, 7:9] = (196, 200, 198)
    rgb[3:27, 9] = (120, 124, 122)
    alpha[3:5, 3:13] = 255; rgb[3:5, 3:13] = (190, 194, 192)
    alpha[5:14, 3:7] = 255; rgb[5:14, 3:7] = (214, 222, 206)      # IV bag
    rgb[5, 3:7] = (240, 244, 232); rgb[10:13, 3:7] = (170, 60, 50)  # fluid level, faint red
    rgb[6:10, 3] = (150, 156, 146)
    alpha[14:24, 4] = 255; rgb[14:24, 4] = (170, 176, 170)        # tube
    alpha[27:30, 3:13] = 255; rgb[27:30, 3:13] = (90, 94, 92)
    alpha[29:31, 2:4] = 255; alpha[29:31, 12:14] = 255
    rgb[29:31, 2:4] = (30, 30, 30); rgb[29:31, 12:14] = (30, 30, 30)
    rgb += noise(h, w, 4)[..., None] * (alpha > 0)[..., None]
    return up2(to_img(q15(rgb), alpha))
img = iv()
idx['iv'] = []
for r in range(2):
    sheet.paste(img.crop((0, r * 32, 32, r * 32 + 32)), (15 * 32, (R0 + 4 + r) * 32))
    idx['iv'].append((R0 + 4 + r) * COLS + 15)

# curtain: 3 tiles, hanging stained privacy curtain
idx['curtain'] = []
for k in range(3):
    h = w = 16
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[3:11, :] = 235
    rgb[:] = (112, 118, 106)
    for x in range(0, 16, 3):
        rgb[:, x] = (84, 90, 80)
    rgb += noise(h, w, 5)[..., None]
    rgb = apply_stain(rgb, blotches(h, w, 2, 4, (96, 76, 46), 0.5))
    rgb[3] = (140, 142, 130)
    sheet.paste(finish(rgb, 0, 0, alpha), ((16 + k) * 32, (R0 + 4) * 32))
    idx['curtain'].append((R0 + 4) * COLS + 16 + k)

# reception counter 5x2 (half-res 80x32)
def counter():
    h, w = 32, 80
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[3:30, 1:79] = 255
    rgb[:] = (84, 70, 52)            # worn wood / laminate
    for y in range(4, 18):
        rgb[y] = (96, 82, 60) if y % 3 else (80, 66, 48)
    rgb[18:29, 1:79] = (62, 54, 42)  # front face
    rgb[17] = (40, 36, 30)
    rgb += noise(h, w, 5, blur=1)[..., None]
    rgb = apply_stain(rgb, blotches(h, w, 6, 6, (50, 44, 30), 0.5))
    rgb = apply_stain(rgb, blotches(h, w, 3, 4, (90, 56, 34), 0.4))
    rgb *= (alpha > 0)[..., None]
    return up2(to_img(q15(rgb), alpha))
img = counter()
idx['counter'] = []
for r in range(2):
    ids = []
    for c in range(5):
        sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), (c * 32, (R0 + 6 + r) * 32))
        ids.append((R0 + 6 + r) * COLS + c)
    idx['counter'].append(ids)

# clipboard on the counter (1 tile)
def clipboard():
    h = w = 16
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[2:15, 4:12] = 255
    rgb[:] = (92, 70, 44)
    alpha[4:14, 5:11] = 255; rgb[4:14, 5:11] = (176, 172, 150)
    for y in (6, 8, 10, 12):
        rgb[y, 6:10] = (90, 90, 84)
    rgb[2:4, 6:10] = (120, 120, 116)
    rgb += noise(h, w, 4)[..., None]
    rgb *= (alpha > 0)[..., None]
    return finish(rgb, 0, 0, alpha)
sheet.paste(clipboard(), (6 * 32, (R0 + 6) * 32))
idx['clipboard'] = (R0 + 6) * COLS + 6

# worn vinyl sofa 4x2
def sofa():
    h, w = 32, 64
    rgb = np.zeros((h, w, 3)); alpha = np.zeros((h, w))
    alpha[4:30, 1:63] = 255
    rgb[:] = (124, 138, 128)         # grey-green vinyl
    rgb[4:11, 1:63] = (100, 114, 106)  # backrest
    rgb[11:27, 5:59] = (142, 156, 144) # seat
    rgb[11:29, 1:5] = (70, 82, 76); rgb[11:29, 59:63] = (70, 82, 76)
    rgb[11, 5:59] = (176, 188, 176)   # seat front edge highlight
    rgb[4, 1:63] = (150, 162, 152)    # backrest top edge highlight
    rgb[:, 32] *= 0.8
    rgb += noise(h, w, 5, blur=1)[..., None]
    # cracked vinyl
    for _ in range(14):
        x, y = prnd.randrange(3, 60), prnd.randrange(6, 28)
        rgb[y, x:x + prnd.randrange(2, 5)] *= 0.6
    rgb = apply_stain(rgb, blotches(h, w, 5, 5, (60, 50, 34), 0.5))
    rgb[28:30, 3:6] = (30, 28, 24); rgb[28:30, 58:61] = (30, 28, 24)
    alpha[28:30, 3:6] = 255; alpha[28:30, 58:61] = 255
    rgb *= (alpha > 0)[..., None]
    return up2(to_img(q15(rgb), alpha))
img = sofa()
idx['sofa'] = []
for r in range(2):
    ids = []
    for c in range(4):
        sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), ((8 + c) * 32, (R0 + 6 + r) * 32))
        ids.append((R0 + 6 + r) * COLS + 8 + c)
    idx['sofa'].append(ids)

# ---------------- atmosphere overlays, rows R0+8 .. ----------------
# darkness overlays: black with alpha levels, dithered alpha (screen-door transparency like PS1)
RA = R0 + 8
idx['dark'] = []
for k in range(12):
    a_level = (18 + k * 19) * 0.70   # 18..227 originally, lightened ~30% (brighten pass)
    alpha = np.full((32, 32), float(a_level))
    by = np.tile(BAYER8, (4, 4))
    alpha = alpha + by * 18
    rgb = np.zeros((32, 32, 3)); rgb[:] = (6, 8, 9)
    sheet.paste(to_img(rgb, alpha), (k * 32, RA * 32))
    idx['dark'].append(RA * COLS + k)

# fog overlays: grey-green fog with alpha levels and soft blotchy density
RF = R0 + 9
idx['fog'] = []
for k in range(8):
    a_level = 5 + k * 8
    # 16x16 blotches upscaled for chunky fog
    small = noise(16, 16, 1.0, blur=2)
    small = (small - small.min()) / (np.ptp(small) + 1e-6)
    dens = np.kron(small, np.ones((2, 2)))
    alpha = a_level * (0.65 + 0.7 * dens)
    alpha = alpha + np.tile(BAYER8, (4, 4)) * 14
    alpha = alpha * 0.70   # lighten fog ~30% (brighten pass)
    rgb = np.zeros((32, 32, 3)); rgb[:] = (118, 124, 116)
    rgb += np.kron(noise(16, 16, 6), np.ones((2, 2)))[..., None]
    sheet.paste(to_img(q15(rgb, strength=6), alpha), (k * 32, RF * 32))
    idx['fog'].append(RF * COLS + k)

# grain overlays: subtle film grain
RG = R0 + 10
idx['grain'] = []
for k in range(4):
    g = rng.random((16, 16))
    g = np.kron(g, np.ones((2, 2)))
    rgb = np.zeros((32, 32, 3))
    rgb[g > 0.5] = 200; rgb[g <= 0.5] = 0
    alpha = np.where(np.abs(g - 0.5) > 0.3, 26, 10)
    sheet.paste(to_img(rgb, alpha), (k * 32, RG * 32))
    idx['grain'].append(RG * COLS + k)

# ---------------- card-room props (card rooms pass, Dec 15 2026), rows RP .. ----------------
# All original, drawn at half resolution and upscaled like the rest. Each prop: name -> 2D list of tile ids.
RP = ROWS
PROW = [RP]
sheet_extra = [8]
def _grow(rows_needed):
    global sheet
    need = (PROW[0] + rows_needed) * 32
    if need > sheet.height:
        bigger = Image.new('RGBA', (sheet.width, need + 8 * 32), (0, 0, 0, 0))
        bigger.paste(sheet, (0, 0))
        sheet = bigger

def stamp(name, img):
    """Place an RGBA image whose size is a multiple of 32 at the next free slot row."""
    cols = img.width // 32; rows = img.height // 32
    _grow(rows + 1)
    r0 = PROW[0]
    ids = []
    for r in range(rows):
        row_ids = []
        for c in range(cols):
            sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), (c * 32, (r0 + r) * 32))
            row_ids.append((r0 + r) * COLS + c)
        ids.append(row_ids)
    PROW[0] = r0 + rows + 1
    idx[name] = ids
    return ids

def canvas16(wt, ht):
    return np.zeros((ht * 16, wt * 16, 3)), np.zeros((ht * 16, wt * 16))

def rect(rgb, a, y0, y1, x0, x1, col, alpha=255):
    rgb[y0:y1, x0:x1] = col
    a[y0:y1, x0:x1] = alpha

def finish_prop(rgb, a):
    rgb = rgb + noise(rgb.shape[0], rgb.shape[1], 4)[..., None] * (a > 0)[..., None]
    rgb *= (a > 0)[..., None]
    return up2(to_img(q15(rgb), a))

STEEL = (118, 124, 124); STEEL_D = (70, 76, 76); STEEL_L = (160, 166, 164)
RUST = (104, 60, 34)

def drawers(cols=4, rows=3):
    """Morgue drawer wall: steel drawer fronts with handles and small paper tags."""
    rgb, a = canvas16(cols, rows)
    h, w = rgb.shape[:2]
    rect(rgb, a, 0, h, 0, w, STEEL_D)
    dw, dh = w // cols, h // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * dw + 1, r * dh + 1
            x1, y1 = (c + 1) * dw - 1, (r + 1) * dh - 1
            rect(rgb, a, y0, y1, x0, x1, STEEL)
            rgb[y0, x0:x1] = STEEL_L
            rgb[y1 - 1, x0:x1] = STEEL_D
            # handle
            hy = (y0 + y1) // 2 + 1
            rgb[hy:hy + 1, (x0 + x1) // 2 - 2:(x0 + x1) // 2 + 2] = (40, 40, 38)
            # tag card
            rect(rgb, a, y0 + 1, y0 + 4, x0 + 1, x0 + 5, (214, 206, 176))
            rgb[y0 + 2, x0 + 2:x0 + 4] = (60, 50, 40)
    # rust streaks
    rf = blotches(h, w, 5, 4, RUST, 0.55)[0]
    rgb = rgb * (1 - rf[..., None] * 0.5) + np.array(RUST) * (rf[..., None] * 0.5)
    return finish_prop(rgb, a)

def slab_tag():
    """Morgue trolley with a sheet-covered body and a toe tag (1x2 tiles)."""
    rgb, a = canvas16(1, 2)
    rect(rgb, a, 3, 29, 2, 14, (150, 150, 142))       # sheet
    rgb[3:5, 2:14] = (180, 180, 170)
    # body shape shading
    rgb[8:12, 5:11] = (166, 164, 154)
    rgb[14:24, 4:12] = (140, 140, 132)
    a[29:31, 3:13] = 255; rgb[29:31, 3:13] = (60, 62, 62)   # trolley
    # toe tag hanging at the foot
    rect(rgb, a, 25, 29, 10, 13, (222, 200, 150))
    rgb[27, 11:12] = (40, 30, 20)
    return finish_prop(rgb, a)

def shelf_cups():
    """Pharmacy shelf with bottles (3x2)."""
    rgb, a = canvas16(3, 2)
    h, w = rgb.shape[:2]
    rect(rgb, a, 0, h, 0, w, (62, 50, 38))
    cols = [(120, 150, 130), (150, 120, 90), (170, 170, 150), (90, 110, 130), (140, 90, 80)]
    for si, sy in enumerate((2, 16)):
        rgb[sy + 11:sy + 13, 1:w - 1] = (96, 76, 54)   # shelf board
        for k in range(9):
            bx = 2 + k * 5
            bh = 6 + (k * 3 + si) % 4
            col = cols[(k + si) % len(cols)]
            rect(rgb, a, sy + 11 - bh, sy + 11, bx, bx + 3, col)
            rgb[sy + 10 - bh, bx:bx + 3] = (50, 44, 36)  # cap
    return finish_prop(rgb, a)

def cups_pair():
    """Two cups with a stream of water between them, on a small counter (2x1)."""
    rgb, a = canvas16(2, 1)
    rect(rgb, a, 10, 15, 0, 32, (84, 74, 60))   # counter top
    rgb[10, :] = (116, 104, 84)
    for cx in (5, 22):
        rect(rgb, a, 3, 10, cx, cx + 5, (176, 170, 140))
        rgb[3, cx:cx + 5] = (210, 206, 180)
    # stream
    for k in range(12):
        yy = 3 + int(3 * np.sin(k / 11 * np.pi))
        a[yy, 10 + k] = 255; rgb[yy, 10 + k] = (150, 190, 210)
    return finish_prop(rgb, a)

def chair():
    """Waiting-room chair, front view (1x2 tiles): tall slatted back, oxblood vinyl seat, metal legs."""
    rgb, a = canvas16(1, 2)
    # shadow on the floor
    a[28:31, 2:14] = 90; rgb[28:31, 2:14] = (10, 8, 6)
    # back rest
    rect(rgb, a, 1, 15, 3, 13, (58, 26, 24))
    rect(rgb, a, 2, 14, 4, 12, (118, 44, 38))
    for x in (6, 9):
        rgb[3:13, x] = (70, 28, 26)          # slats
    rgb[2, 4:12] = (160, 70, 56)             # top rail highlight
    rgb[1, 3:13] = (30, 14, 12)
    # seat cushion
    rect(rgb, a, 15, 23, 2, 14, (140, 52, 44))
    rgb[15, 2:14] = (186, 84, 66)
    rgb[16, 3:13] = (160, 66, 54)
    rgb[22, 2:14] = (80, 30, 26)
    rect(rgb, a, 15, 23, 1, 2, (40, 18, 16)); rect(rgb, a, 15, 23, 14, 15, (40, 18, 16))
    # armrests
    rect(rgb, a, 13, 16, 1, 3, (70, 72, 70)); rect(rgb, a, 13, 16, 13, 15, (70, 72, 70))
    # legs
    rect(rgb, a, 23, 29, 3, 5, (150, 152, 146)); rect(rgb, a, 23, 29, 11, 13, (150, 152, 146))
    rgb[23:29, 4] = (80, 82, 80); rgb[23:29, 12] = (80, 82, 80)
    return finish_prop(rgb, a)

def clock_upsidedown():
    """Upside-down wall clock (2x2 tiles): big pale face, dark rim, red 12 at the BOTTOM, hands."""
    rgb, a = canvas16(2, 2)
    yy, xx = np.mgrid[0:32, 0:32]
    d = np.sqrt((xx - 15.5) ** 2 + (yy - 16.5) ** 2)
    # nail and wire above
    a[0:4, 15:17] = 255; rgb[0:4, 15:17] = (90, 86, 70)
    a[1, 14:18] = 255; rgb[1, 14:18] = (120, 116, 96)
    a[d <= 14.5] = 255; rgb[d <= 14.5] = (34, 30, 26)
    a[d <= 12.8] = 255; rgb[d <= 12.8] = (214, 206, 170)
    rgb[(d > 11.5) & (d <= 12.8)] = (170, 162, 130)
    # hour ticks
    for k in range(12):
        ang = k / 12 * 2 * np.pi
        tx = 15.5 + 10.6 * np.sin(ang); ty = 16.5 - 10.6 * np.cos(ang)
        rgb[int(round(ty)), int(round(tx))] = (60, 50, 40)
    # 12 at the bottom, in red (upside down clock)
    for (px, py) in [(15, 24), (16, 24), (15, 25), (16, 25), (15, 26), (16, 26)]:
        rgb[py, px] = (170, 30, 26)
    rgb[24:27, 13] = (170, 30, 26)   # the '1' of 12
    # hands: long hand pointing straight DOWN to the 12, short hand to the side
    rgb[17:25, 15:17] = (16, 14, 12)
    rgb[16:18, 9:16] = (16, 14, 12)
    rgb[16:18, 15:17] = (40, 20, 16)
    # crack across the glass
    for k in range(7):
        rgb[8 + k, 20 + k // 2] = (120, 116, 100)
    return finish_prop(rgb, a)

def night_window():
    """Two-pane window (4x2): left pane moonlit path between towers, right pane starry sky."""
    rgb, a = canvas16(4, 2)
    h, w = rgb.shape[:2]
    rect(rgb, a, 0, h, 0, w, (52, 46, 38))   # frame
    # panes
    rect(rgb, a, 2, 29, 2, 30, (16, 20, 38))
    rect(rgb, a, 2, 29, 34, 62, (12, 16, 34))
    # left: moon
    yy, xx = np.mgrid[0:h, 0:w]
    dm = np.sqrt((xx - 16) ** 2 + (yy - 8) ** 2)
    rgb[(dm <= 3.2) & (xx < 31)] = (206, 206, 170)
    # towers
    rect(rgb, a, 13, 28, 5, 9, (30, 32, 40)); rect(rgb, a, 11, 28, 23, 27, (30, 32, 40))
    rgb[12, 5:9] = (44, 46, 54); rgb[10, 23:27] = (44, 46, 54)
    # path
    for k in range(12):
        xwd = 1 + k // 4
        rgb[28 - k, 16 - xwd:16 + xwd] = (70, 74, 80)
    # dogs
    rect(rgb, a, 24, 27, 10, 13, (20, 20, 22)); rect(rgb, a, 24, 27, 19, 22, (26, 26, 28))
    # right: stars
    stars = [(38, 5), (46, 4), (54, 6), (58, 11), (40, 12), (50, 10), (44, 16), (56, 17)]
    for sx, sy in stars:
        rgb[sy, sx] = (240, 236, 190); rgb[sy + 1, sx] = (150, 150, 120); rgb[sy, sx + 1] = (150, 150, 120)
    # pouring figure silhouette
    rect(rgb, a, 19, 28, 45, 49, (60, 64, 80))
    rgb[17:19, 46:48] = (120, 110, 96)
    for k in range(6):
        rgb[21 + k, 50] = (120, 160, 190)
    # mullion and grime
    rect(rgb, a, 0, h, 30, 34, (52, 46, 38))
    rect(rgb, a, 15, 17, 0, w, (52, 46, 38))
    return finish_prop(rgb, a)

def file_cabinet():
    """Filing cabinet (1x2)."""
    rgb, a = canvas16(1, 2)
    rect(rgb, a, 1, 31, 2, 14, (78, 86, 76))
    rgb[1, 2:14] = (110, 118, 104)
    for k in range(4):
        y0 = 3 + k * 7
        rgb[y0 + 6, 3:13] = (44, 48, 42)
        rgb[y0 + 3, 7:9] = (30, 30, 28)
        rect(rgb, a, y0 + 1, y0 + 3, 4, 8, (190, 184, 156))
    rf = blotches(32, 16, 3, 3, RUST, 0.5)[0]
    rgb = rgb * (1 - rf[..., None] * 0.5) + np.array(RUST) * (rf[..., None] * 0.5)
    return finish_prop(rgb, a)

def lantern():
    """Lantern glowing on a small stand (1x1)."""
    rgb, a = canvas16(1, 1)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.sqrt((xx - 7.5) ** 2 + (yy - 8) ** 2)
    a[(d < 7.5)] = 70; rgb[d < 7.5] = (220, 180, 90)     # glow
    rect(rgb, a, 4, 13, 5, 11, (40, 36, 30))
    rect(rgb, a, 6, 11, 6, 10, (246, 206, 110))
    rgb[3, 6:10] = (60, 56, 46); a[3, 6:10] = 255
    rgb[2, 7:9] = (60, 56, 46); a[2, 7:9] = 255
    return finish_prop(rgb, a)

def stairs():
    """Flight of stairs going up (3x3), steps getting lighter toward the top."""
    rgb, a = canvas16(3, 3)
    h, w = rgb.shape[:2]
    rect(rgb, a, 0, h, 0, w, (40, 40, 38))
    for k in range(8):
        y0 = h - 3 - k * 5
        shade = 60 + k * 9
        rect(rgb, a, max(y0 - 4, 0), max(y0, 1), 4, w - 4, (shade, shade + 2, shade - 4))
        rgb[max(y0 - 1, 0), 4:w - 4] = (shade + 30, shade + 30, shade + 24)
    rect(rgb, a, 0, h, 1, 4, (56, 50, 42)); rect(rgb, a, 0, h, w - 4, w - 1, (56, 50, 42))
    return finish_prop(rgb, a)

def elevator_broken():
    """Broken elevator: dented doors forced half open, dark shaft, warning tag (2x3)."""
    rgb, a = canvas16(2, 3)
    h, w = rgb.shape[:2]
    rect(rgb, a, 0, h, 0, w, (60, 62, 60))
    rect(rgb, a, 4, h - 1, 3, w - 3, (8, 8, 10))    # shaft
    # cables
    rgb[4:h - 1, 14] = (50, 50, 48); rgb[4:h - 1, 18] = (50, 50, 48)
    # doors jammed apart
    rect(rgb, a, 4, h - 1, 3, 9, (104, 106, 100))
    rect(rgb, a, 4, h - 1, 24, w - 3, (98, 100, 94))
    rgb[4:h - 1, 9] = (40, 40, 38); rgb[4:h - 1, 23] = (40, 40, 38)
    # dent
    rgb[20:26, 25:28] = (70, 70, 66)
    # indicator above
    rect(rgb, a, 1, 3, 12, 20, (30, 26, 20))
    rgb[2, 15:17] = (160, 40, 30)
    rf = blotches(h, w, 4, 4, RUST, 0.6)[0]
    m = (a > 0) & (rf > 0.3)
    rgb[m] = rgb[m] * 0.5 + np.array(RUST) * 0.5
    return finish_prop(rgb, a)

def doorway(side):
    """Open doorway in a side wall (1x2): dark frame, floor visible through it."""
    h, w = 32, 16
    rgb = FLOOR_SRC  # placeholder, replaced below
    base = np.zeros((h, w, 3)); base[:] = (92, 96, 82)
    base += noise(h, w, 6, blur=1)[..., None]
    base[:, 0:3] = (26, 26, 24); base[:, 13:16] = (26, 26, 24)
    base[0:2, :] = (20, 20, 18)
    base[2:4, 3:13] = base[2:4, 3:13] * 0.6   # shadow under lintel
    return up2(to_img(q15(base)))

stamp('morgue_drawers', drawers(4, 3))
stamp('morgue_drawers_small', drawers(3, 2))
stamp('slab_tag', slab_tag())
stamp('shelf_cups', shelf_cups())
stamp('cups_pair', cups_pair())
stamp('chair', chair())
stamp('clock', clock_upsidedown())
stamp('night_window', night_window())
stamp('file_cabinet', file_cabinet())
stamp('lantern', lantern())
stamp('stairs', stairs())
stamp('elevator', elevator_broken())
for side in ('left', 'right'):
    img = doorway(side)
    _grow(3)
    r0 = PROW[0]
    col = 0 if side == 'left' else 1
    ids = []
    for rr in range(2):
        sheet.paste(img.crop((0, rr * 32, 32, rr * 32 + 32)), (col * 32, (r0 + rr) * 32))
        ids.append((r0 + rr) * COLS + col)
    idx['doorway_' + side] = ids
PROW[0] += 3


# ---------------- colorways pass: new props (Dec 15 2026) ----------------
def wheelchair():
    """Empty wheelchair, front view (1x2): big spoked wheels, pale seat, push handles."""
    rgb, a = canvas16(1, 2)
    a[28:31, 1:15] = 90; rgb[28:31, 1:15] = (8, 8, 8)
    # push handles
    rect(rgb, a, 1, 3, 3, 6, (40, 40, 38)); rect(rgb, a, 1, 3, 10, 13, (40, 40, 38))
    # backrest
    rect(rgb, a, 3, 14, 4, 12, (50, 60, 66))
    rect(rgb, a, 4, 13, 5, 11, (96, 116, 124))
    rgb[4, 5:11] = (140, 160, 166)
    # seat
    rect(rgb, a, 14, 19, 4, 12, (110, 130, 136))
    rgb[14, 4:12] = (150, 170, 176)
    # wheels
    yy, xx = np.mgrid[0:32, 0:16]
    for cx in (2.0, 13.0):
        d = np.sqrt((xx - cx) ** 2 + (yy - 21) ** 2)
        a[(d <= 6.2) & (d >= 4.2)] = 255; rgb[(d <= 6.2) & (d >= 4.2)] = (176, 180, 178)
        m = d < 4.2
        a[m] = 255; rgb[m] = (40, 42, 42)
        rgb[(d < 4.2) & ((np.abs(xx - cx) < 0.6) | (np.abs(yy - 21) < 0.6))] = (130, 134, 132)
        rgb[(d < 1.2)] = (200, 204, 200)
    # footrests
    rect(rgb, a, 26, 28, 5, 7, (170, 174, 170)); rect(rgb, a, 26, 28, 9, 11, (170, 174, 170))
    return finish_prop(rgb, a)

def med_cart():
    """Steel medicine trolley (2x2) with bottles and a red cross on the lower shelf."""
    rgb, a = canvas16(2, 2)
    a[28:31, 2:30] = 90; rgb[28:31, 2:30] = (8, 8, 8)
    rect(rgb, a, 8, 12, 2, 30, (190, 196, 194))      # top shelf
    rgb[8, 2:30] = (226, 230, 228); rgb[11, 2:30] = (110, 116, 114)
    rect(rgb, a, 19, 23, 2, 30, (176, 182, 180))     # lower shelf
    rgb[19, 2:30] = (210, 214, 212)
    # legs
    rect(rgb, a, 12, 28, 3, 5, (140, 146, 144)); rect(rgb, a, 12, 28, 27, 29, (140, 146, 144))
    # bottles on top
    for k, col in enumerate([(150, 90, 70), (90, 130, 150), (200, 200, 180), (120, 150, 100)]):
        bx = 6 + k * 5
        rect(rgb, a, 3, 8, bx, bx + 3, col)
        rgb[2, bx:bx + 3] = (40, 36, 30); a[2, bx:bx + 3] = 255
    # red cross on a white panel on the lower shelf
    rect(rgb, a, 13, 19, 12, 20, (226, 228, 222))
    rgb[14:18, 15:17] = (180, 36, 32); rgb[15:17, 13:19] = (180, 36, 32)
    # wheels
    for xx0 in (3, 27):
        a[28:30, xx0:xx0 + 2] = 255; rgb[28:30, xx0:xx0 + 2] = (24, 24, 24)
    return finish_prop(rgb, a)

def privacy_screen():
    """Folding ward screen (2x2): pale cloth panels in a steel frame."""
    rgb, a = canvas16(2, 2)
    a[29:31, 1:31] = 90; rgb[29:31, 1:31] = (8, 8, 8)
    rect(rgb, a, 2, 27, 1, 31, (120, 126, 124))
    for k in range(3):
        x0 = 3 + k * 9
        rect(rgb, a, 4, 25, x0, x0 + 8, (206, 210, 200))
        rgb[4, x0:x0 + 8] = (232, 234, 226)
        rgb[10:12, x0:x0 + 8] = (180, 186, 176)
        rgb[4:25, x0] = (170, 176, 168)
    rgb[2, 1:31] = (170, 176, 174)
    rect(rgb, a, 27, 30, 2, 4, (60, 62, 60)); rect(rgb, a, 27, 30, 28, 30, (60, 62, 60))
    return finish_prop(rgb, a)

def cross_sign():
    """Red cross sign / light box for a wall (1x1)."""
    rgb, a = canvas16(1, 1)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.sqrt((xx - 7.5) ** 2 + (yy - 7.5) ** 2)
    a[d < 8] = 60; rgb[d < 8] = (220, 60, 50)        # faint red glow
    rect(rgb, a, 2, 14, 2, 14, (226, 228, 222))
    rgb[2, 2:14] = (246, 246, 240)
    rgb[13, 2:14] = (150, 152, 146)
    rgb[4:12, 7:9] = (196, 36, 32)
    rgb[7:9, 4:12] = (196, 36, 32)
    return finish_prop(rgb, a)

def iv_pole():
    """Second IV stand (1x2), same drawing as the bed's IV."""
    h, w = 32, 16
    rgb = np.zeros((h, w, 3)); al = np.zeros((h, w))
    al[3:27, 7:9] = 255; rgb[3:27, 7:9] = (196, 200, 198)
    rgb[3:27, 9] = (120, 124, 122)
    al[3:5, 3:13] = 255; rgb[3:5, 3:13] = (190, 194, 192)
    al[5:14, 9:13] = 255; rgb[5:14, 9:13] = (214, 222, 206)
    rgb[5, 9:13] = (240, 244, 232); rgb[10:13, 9:13] = (170, 60, 50)
    al[14:24, 11] = 255; rgb[14:24, 11] = (170, 176, 170)
    al[27:30, 3:13] = 255; rgb[27:30, 3:13] = (90, 94, 92)
    al[29:31, 2:4] = 255; al[29:31, 12:14] = 255
    rgb[29:31, 2:4] = (30, 30, 30); rgb[29:31, 12:14] = (30, 30, 30)
    return finish_prop(rgb, al)

def ticket_dispenser():
    """Take-a-number ticket dispenser on a stand (1x2), Waiting Room."""
    rgb, a = canvas16(1, 2)
    a[28:31, 3:13] = 90; rgb[28:31, 3:13] = (10, 8, 6)
    rect(rgb, a, 2, 15, 3, 13, (70, 40, 30))
    rect(rgb, a, 3, 14, 4, 12, (150, 60, 44))
    rgb[3, 4:12] = (190, 90, 66)
    rect(rgb, a, 5, 9, 5, 11, (226, 214, 170))      # number window
    rgb[6:8, 6] = (40, 30, 20); rgb[6:8, 8:10] = (40, 30, 20)
    rect(rgb, a, 10, 12, 6, 10, (20, 16, 12))       # slot
    rect(rgb, a, 12, 15, 7, 9, (236, 230, 200))     # ticket poking out
    rect(rgb, a, 15, 28, 7, 9, (90, 92, 88))
    rect(rgb, a, 28, 30, 4, 12, (60, 62, 60))
    return finish_prop(rgb, a)

def side_table():
    """Small table with scattered magazines (2x1), Waiting Room."""
    rgb, a = canvas16(2, 1)
    a[12:15, 1:31] = 80; rgb[12:15, 1:31] = (10, 8, 6)
    rect(rgb, a, 3, 11, 1, 31, (96, 70, 40))
    rgb[3, 1:31] = (136, 100, 56); rgb[10, 1:31] = (56, 40, 24)
    rect(rgb, a, 11, 14, 3, 5, (50, 40, 28)); rect(rgb, a, 11, 14, 27, 29, (50, 40, 28))
    rect(rgb, a, 4, 9, 4, 12, (190, 170, 120))      # magazine
    rgb[6, 5:11] = (120, 60, 40)
    rect(rgb, a, 5, 10, 17, 27, (150, 160, 140))    # magazine
    rgb[7, 18:26] = (60, 70, 80)
    return finish_prop(rgb, a)

def wall_poster():
    """Faded poster / notice pinned to a wall (1x1), transparent background."""
    rgb, a = canvas16(1, 1)
    rect(rgb, a, 2, 14, 3, 13, (200, 190, 150))
    rgb[2, 3:13] = (224, 214, 176)
    rgb[4, 5:11] = (120, 50, 40)
    for y in (6, 8, 10, 12):
        rgb[y, 5:11] = (110, 100, 80)
    rgb[12, 5:8] = (110, 100, 80)
    return finish_prop(rgb, a)

def counter_mortar():
    """Pharmacy dispensing counter (3x1) with a mortar and pestle and a ledger."""
    rgb, a = canvas16(3, 1)
    rect(rgb, a, 2, 14, 0, 48, (70, 56, 70))
    rect(rgb, a, 2, 9, 0, 48, (120, 104, 120))      # counter top
    rgb[2, :] = (160, 146, 160)
    rgb[9, :] = (50, 40, 50)
    rgb[13, :] = (36, 28, 36)
    # mortar
    rect(rgb, a, 4, 8, 20, 27, (190, 190, 180))
    rgb[7, 20:27] = (130, 130, 124)
    rgb[3, 23:28] = (90, 80, 70); a[3, 23:28] = 255   # pestle
    # ledger
    rect(rgb, a, 4, 8, 5, 14, (200, 190, 150))
    rgb[6, 6:13] = (90, 80, 60)
    # small bottles
    rect(rgb, a, 3, 8, 35, 38, (90, 140, 150)); rect(rgb, a, 4, 8, 40, 43, (160, 110, 90))
    return finish_prop(rgb, a)

def desk_papers():
    """Records desk (3x2) with open ledgers, paper stacks and a green desk lamp."""
    rgb, a = canvas16(3, 2)
    a[28:31, 1:47] = 90; rgb[28:31, 1:47] = (8, 6, 4)
    rect(rgb, a, 4, 24, 1, 47, (92, 64, 38))
    rect(rgb, a, 4, 20, 1, 47, (124, 88, 50))       # top
    rgb[4, 1:47] = (160, 116, 66)
    rgb[20, 1:47] = (60, 40, 24)
    rgb[23, 1:47] = (40, 28, 16)
    rect(rgb, a, 24, 29, 3, 5, (50, 34, 20)); rect(rgb, a, 24, 29, 43, 45, (50, 34, 20))
    # drawers on the front
    rgb[21, 18:30] = (60, 40, 22); rgb[22, 23:25] = (180, 150, 80)
    # open ledger
    rect(rgb, a, 8, 17, 16, 31, (214, 204, 170))
    rgb[8:17, 23] = (140, 130, 100)
    for y in (10, 12, 14):
        rgb[y, 17:22] = (110, 100, 80); rgb[y, 25:30] = (110, 100, 80)
    # paper stacks
    rect(rgb, a, 7, 14, 4, 13, (200, 192, 160)); rgb[9, 4:13] = (160, 150, 120); rgb[11, 4:13] = (160, 150, 120)
    rect(rgb, a, 9, 16, 34, 44, (190, 180, 150)); rgb[12, 34:44] = (150, 140, 110)
    # desk lamp
    rect(rgb, a, 6, 8, 38, 43, (40, 80, 50))
    rgb[5, 40:42] = (60, 60, 56); a[5, 40:42] = 255
    return finish_prop(rgb, a)

def file_boxes():
    """Stack of cardboard archive boxes (1x2)."""
    rgb, a = canvas16(1, 2)
    a[29:31, 1:15] = 90; rgb[29:31, 1:15] = (8, 6, 4)
    for k, y0 in enumerate((17, 9, 2)):
        x0 = 2 + (k % 2)
        rect(rgb, a, y0, y0 + 8, x0, x0 + 12, (140, 108, 66))
        rgb[y0, x0:x0 + 12] = (170, 134, 84)
        rgb[y0 + 7, x0:x0 + 12] = (90, 66, 38)
        rect(rgb, a, y0 + 3, y0 + 5, x0 + 4, x0 + 8, (214, 204, 170))
    return finish_prop(rgb, a)

def bench():
    """Plain bench (3x1) seen from above, Night Window."""
    rgb, a = canvas16(3, 1)
    a[12:15, 2:46] = 90; rgb[12:15, 2:46] = (4, 6, 12)
    rect(rgb, a, 2, 6, 1, 47, (40, 44, 64))         # back
    rgb[2, 1:47] = (70, 76, 104)
    rect(rgb, a, 6, 11, 1, 47, (70, 74, 96))        # seat
    rgb[6, 1:47] = (110, 116, 146)
    for x in range(4, 46, 6):
        rgb[7:10, x] = (54, 58, 78)
    rect(rgb, a, 11, 14, 3, 5, (30, 30, 40)); rect(rgb, a, 11, 14, 43, 45, (30, 30, 40))
    return finish_prop(rgb, a)

def debris():
    """Fallen masonry and a broken rail (2x1), Stairwell."""
    rgb, a = canvas16(2, 1)
    chunks = [(2, 6, 5, 6), (8, 4, 6, 5), (15, 8, 5, 4), (20, 3, 4, 4), (25, 7, 5, 5), (11, 10, 4, 3)]
    for x0, y0, w, h in chunks:
        rect(rgb, a, y0, y0 + h, x0, x0 + w, (120, 100, 90))
        rgb[y0, x0:x0 + w] = (160, 136, 120)
        rgb[y0 + h - 1, x0:x0 + w] = (60, 46, 40)
    # bent rail
    for k in range(14):
        y = 12 - k // 5
        a[y, 17 + k] = 255; rgb[y, 17 + k] = (150, 120, 80)
    return finish_prop(rgb, a)

def fallen_crown():
    """A small golden crown lying on its side (1x1), Stairwell / Tower."""
    rgb, a = canvas16(1, 1)
    rect(rgb, a, 9, 13, 3, 13, (206, 164, 50))
    rgb[9, 3:13] = (240, 206, 90); rgb[12, 3:13] = (130, 96, 26)
    for x in (3, 7, 11):
        rect(rgb, a, 4, 9, x, x + 2, (214, 172, 56))
        rgb[3, x:x + 2] = (250, 230, 140); a[3, x:x + 2] = 255
    rgb[10:12, 5:7] = (170, 30, 30); rgb[10:12, 9:11] = (40, 60, 150)
    return finish_prop(rgb, a)

def body_sheet():
    """Sheet-covered shape on the floor with a toe tag (1x2), Morgue."""
    rgb, a = canvas16(1, 2)
    rect(rgb, a, 3, 28, 3, 13, (150, 160, 156))
    rgb[3:6, 4:12] = (176, 184, 180)
    rgb[9:13, 5:11] = (166, 174, 170)
    rgb[15:25, 4:12] = (136, 146, 142)
    rgb[6:9, 6:10] = (196, 202, 198)      # head under the sheet
    rgb[26, 4:12] = (110, 120, 116)
    rgb[3:28, 3] = (90, 100, 98); rgb[3:28, 12] = (90, 100, 98)
    rect(rgb, a, 26, 30, 9, 13, (222, 206, 156))
    return finish_prop(rgb, a)

def red_beacon():
    """Emergency light with a red glow (1x1), transparent, Stairwell."""
    rgb, a = canvas16(1, 1)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.sqrt((xx - 7.5) ** 2 + (yy - 8) ** 2)
    a[d < 8] = 110; rgb[d < 8] = (230, 40, 30)
    a[d < 5.5] = 190; rgb[d < 5.5] = (255, 70, 50)
    rect(rgb, a, 6, 11, 5, 11, (220, 40, 30))
    rect(rgb, a, 7, 10, 6, 10, (255, 120, 90))
    rgb[5, 5:11] = (60, 50, 46); a[5, 5:11] = 255
    return finish_prop(rgb, a)

stamp('wheelchair', wheelchair())
stamp('med_cart', med_cart())
stamp('privacy_screen', privacy_screen())
stamp('cross_sign', cross_sign())
stamp('iv_pole', iv_pole())
stamp('ticket_dispenser', ticket_dispenser())
stamp('side_table', side_table())
stamp('wall_poster', wall_poster())
stamp('counter_mortar', counter_mortar())
stamp('desk_papers', desk_papers())
stamp('file_boxes', file_boxes())
stamp('bench', bench())
stamp('debris', debris())
stamp('fallen_crown', fallen_crown())
stamp('body_sheet', body_sheet())
stamp('red_beacon', red_beacon())

# ---------------- colorways pass: tinted darkness + fog overlays and coloured ceiling lights ----------------
from ward_layout import COLORWAYS as _CW
_ORDER = [None] + list(_CW.keys())
idx['dark_cw'] = []
idx['fog_cw'] = []
for ci, room in enumerate(_ORDER):
    dcol = (6, 8, 9) if room is None else _CW[room]['dark']
    fcol = (118, 124, 116) if room is None else _CW[room]['fog']
    _grow(1)
    row = PROW[0]
    for k in range(12):
        a_level = (18 + k * 19) * 0.70
        alpha = np.full((32, 32), float(a_level)) + np.tile(BAYER8, (4, 4)) * 18
        rgb = np.zeros((32, 32, 3)); rgb[:] = dcol
        sheet.paste(to_img(rgb, alpha), (k * 32, row * 32))
        idx['dark_cw'].append(row * COLS + k)
    PROW[0] += 1
    _grow(1)
    row = PROW[0]
    for k in range(8):
        a_level = 5 + k * 8
        small = noise(16, 16, 1.0, blur=2)
        small = (small - small.min()) / (np.ptp(small) + 1e-6)
        dens = np.kron(small, np.ones((2, 2)))
        alpha = a_level * (0.65 + 0.7 * dens)
        alpha = alpha + np.tile(BAYER8, (4, 4)) * 14
        alpha = alpha * 0.70
        rgb = np.zeros((32, 32, 3)); rgb[:] = fcol
        rgb += np.kron(noise(16, 16, 6), np.ones((2, 2)))[..., None]
        sheet.paste(to_img(q15(rgb, strength=6), alpha), (k * 32, row * 32))
        idx['fog_cw'].append(row * COLS + k)
    PROW[0] += 1

def tinted_light(k, tube_col, house_col):
    h = w = 32
    rgb = np.zeros((h, w, 3))
    alpha = np.zeros((h, w))
    alpha[9:23, 3:29] = 255
    rgb[9:23, 3:29] = np.array(house_col, float) * max(k, 0.4)
    tube = np.array(tube_col, float) * k + np.array(house_col, float) * (1 - k) * 0.6
    rgb[11:21, 5:27] = tube
    rgb[15:17, 5:27] = tube * 0.8
    rgb += noise(h, w, 4)[..., None] * (alpha > 0)[..., None]
    if k < 0.5:
        rgb[13, 12] = np.array(tube_col, float) * 0.5
    return up2(to_img(q15(rgb), alpha))

for room in _CW:
    idx['light_' + room] = []
    for f, k in enumerate(frames):
        img = tinted_light(k, _CW[room]['tube'], _CW[room]['house'])
        _grow(2)
        ids = []
        for r in range(2):
            for c in range(2):
                col = f * 2 + c; rr = PROW[0] + r
                sheet.paste(img.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32)), (col * 32, rr * 32))
                ids.append(rr * COLS + col)
        idx['light_' + room].append(ids)
    PROW[0] += 2

idx['rows'] = PROW[0]
sheet.save(os.path.join(OUT, 'ward_ps1.png'))
json.dump(idx, open(os.path.join(OUT, 'ward_ps1.index.json'), 'w'))
print('ok', sheet.size)
