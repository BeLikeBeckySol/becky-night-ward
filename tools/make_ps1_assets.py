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
    rgb[4:44, 6:26] = (206, 206, 188)        # sheet
    rgb[6:13, 8:24] = (228, 226, 206)        # pillow
    rgb[7:12, 9:23] = (214, 212, 192)
    rgb[20:44, 6:26] = (138, 146, 126)       # blanket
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
    alpha[3:27, 7:9] = 255; rgb[3:27, 7:9] = (120, 122, 118)
    alpha[3:5, 4:12] = 255; rgb[3:5, 4:12] = (120, 122, 118)
    alpha[5:12, 4:7] = 230; rgb[5:12, 4:7] = (140, 146, 120)
    alpha[27:30, 4:12] = 255; rgb[27:30, 4:12] = (70, 72, 70)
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
    """Waiting-room chair seen from above (1x1)."""
    rgb, a = canvas16(1, 1)
    rect(rgb, a, 2, 5, 3, 13, (70, 62, 50))       # back rest
    rect(rgb, a, 5, 13, 3, 13, (96, 84, 62))      # seat
    rgb[5, 3:13] = (120, 106, 80)
    rect(rgb, a, 5, 13, 2, 3, (60, 54, 44)); rect(rgb, a, 5, 13, 13, 14, (60, 54, 44))
    return finish_prop(rgb, a)

def clock_upsidedown():
    """Upside-down wall clock (1x1), transparent background."""
    rgb, a = canvas16(1, 1)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.sqrt((xx - 7.5) ** 2 + (yy - 7.5) ** 2)
    a[d <= 6.5] = 255; rgb[d <= 6.5] = (40, 38, 34)
    a[d <= 5.3] = 255; rgb[d <= 5.3] = (196, 190, 160)
    # hands pointing wrong way (down = upside down 12)
    rgb[8:12, 7:9] = (20, 18, 16)
    rgb[7:9, 4:8] = (20, 18, 16)
    # 12 mark at the bottom
    rgb[11:13, 7:9] = (90, 40, 30)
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


idx['rows'] = PROW[0]
sheet.save(os.path.join(OUT, 'ward_ps1.png'))
json.dump(idx, open(os.path.join(OUT, 'ward_ps1.index.json'), 'w'))
print('ok', sheet.size)
