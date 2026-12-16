"""Build the darkened night tilesets and the custom ward props tileset."""
from PIL import Image, ImageDraw, ImageEnhance
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tilesets')
OUT = os.path.join(SRC, 'night')
os.makedirs(OUT, exist_ok=True)

for name in ['WA_Room_Builder', 'WA_Other_Furniture', 'WA_Miscellaneous', 'WA_Decoration',
             'WA_Seats', 'WA_Tables', 'WA_Logo_Long', 'WA_Exterior', 'WA_User_Interface']:
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGBA')
    r, g, b, a = im.split()
    rgb = ImageEnhance.Color(Image.merge('RGB', (r, g, b))).enhance(0.45)
    r, g, b = rgb.split()
    r = r.point(lambda v: int(v * 0.40))
    g = g.point(lambda v: int(v * 0.46 + 4))
    b = b.point(lambda v: int(v * 0.44 + 6))
    Image.merge('RGBA', (r, g, b, a)).save(os.path.join(OUT, name + '_night.png'))

# ---------- custom props (original pixel art) ----------
T = 32
COLS, ROWS = 11, 10
sheet = Image.new('RGBA', (COLS * T, ROWS * T), (0, 0, 0, 0))
d = ImageDraw.Draw(sheet)
labels = ['0','I','II','III','IV','V','VI','VII','VIII','IX','X',
          'XI','XII','XIII','XIV','XV','XVI','XVII','XVIII','XIX','XX','XXI']
GLYPH = {'I': ['111','010','010','010','111'],
         'V': ['101','101','101','101','010'],
         'X': ['101','101','010','101','101'],
         '0': ['111','101','101','101','111']}
def tw(s, sc=2): return len(s) * 4 * sc - sc
def draw_label(s, cx, y, color, sc=2):
    x = cx - tw(s, sc) // 2
    for ch in s:
        for j, row in enumerate(GLYPH[ch]):
            for i, v in enumerate(row):
                if v == '1':
                    d.rectangle([x + i*sc, y + j*sc, x + i*sc + sc - 1, y + j*sc + sc - 1], fill=color)
        x += 4 * sc

def door(col, row_top, label, side):
    ox, oy = col * T, row_top * T
    H = 2 * T
    frame = (58, 56, 52, 255); frame_hi = (86, 82, 74, 255)
    panel = (62, 70, 62, 255); panel_ln = (48, 55, 48, 255)
    d.rectangle([ox+4, oy+2, ox+27, oy+H-1], fill=frame)
    d.line([ox+4, oy+2, ox+27, oy+2], fill=frame_hi)
    d.rectangle([ox+7, oy+5, ox+24, oy+H-1], fill=panel)
    d.rectangle([ox+9, oy+33, ox+22, oy+H-4], outline=panel_ln)
    d.rectangle([ox+10, oy+7, ox+21, oy+15], fill=(16, 22, 20, 255), outline=(36, 42, 38, 255))
    d.line([ox+15, oy+7, ox+15, oy+15], fill=(30, 38, 34, 255))
    d.line([ox+10, oy+11, ox+21, oy+11], fill=(30, 38, 34, 255))
    hx = ox+22 if side == 'left' else ox+8
    d.rectangle([hx, oy+40, hx+1, oy+44], fill=(120, 112, 90, 255))
    pw = max(tw(label) + 5, 12)
    px0 = ox + 16 - pw // 2
    d.rectangle([px0, oy+18, px0 + pw - 1, oy+31], fill=(150, 146, 128, 255), outline=(70, 66, 56, 255))
    draw_label(label, ox + 16, oy + 20, (28, 26, 22, 255))
    d.line([ox+7, oy+H-2, ox+24, oy+H-2], fill=(30, 28, 24, 255))

# rows 0-1: left-wall doors 0..X ; rows 2-3: right-wall doors XI..XXI
for i in range(11):
    door(i, 0, labels[i], 'left')
    door(i, 2, labels[i + 11], 'right')

# rows 4-5: fluorescent ceiling light, 2 wide x 2 tall, 4 frames in columns 0-1, 2-3, 4-5, 6-7
frames = [1.0, 0.35, 0.85, 0.12]
for f, k in enumerate(frames):
    ox, oy = f * 2 * T, 4 * T
    def c(base): return tuple(int(v * k) for v in base) + (255,)
    d.rectangle([ox+6, oy+22, ox+57, oy+41], fill=c((70, 74, 70)), outline=c((40, 42, 40)))
    d.rectangle([ox+9, oy+25, ox+54, oy+38], fill=c((196, 214, 190)))
    d.line([ox+9, oy+31, ox+54, oy+31], fill=c((150, 170, 150)))
    if k < 0.5:
        d.point([ox+20, oy+28], fill=(120, 130, 120, 255))

# rows 6-8: hospital bed, 2 wide x 3 tall, cols 0-1
ox, oy = 0, 6 * T
d.rectangle([ox+8, oy+4, ox+55, oy+90], fill=(78, 82, 84, 255), outline=(40, 42, 44, 255))   # frame
d.rectangle([ox+11, oy+8, ox+52, oy+84], fill=(150, 154, 150, 255))                           # sheet
d.rectangle([ox+15, oy+11, ox+48, oy+24], fill=(186, 188, 182, 255), outline=(120, 122, 118, 255))  # pillow
d.rectangle([ox+11, oy+40, ox+52, oy+84], fill=(112, 122, 116, 255))                          # blanket
d.line([ox+11, oy+40, ox+52, oy+40], fill=(140, 148, 142, 255))
# rumpled blanket folds
for yy in (52, 64, 76):
    d.line([ox+14, oy+yy, ox+30, oy+yy+2], fill=(98, 108, 102, 255))
    d.line([ox+34, oy+yy+3, ox+49, oy+yy+1], fill=(98, 108, 102, 255))
# rails
d.line([ox+6, oy+34, ox+6, oy+70], fill=(120, 124, 126, 255), width=2)
d.line([ox+57, oy+34, ox+57, oy+70], fill=(120, 124, 126, 255), width=2)
# wheels
for wx, wy in ((9, 3), (54, 3), (9, 91), (54, 91)):
    d.rectangle([ox+wx-2, oy+wy-1, ox+wx+1, oy+wy+2], fill=(24, 24, 26, 255))

# IV stand, col 3, rows 6-7
ox, oy = 3 * T, 6 * T
d.line([ox+16, oy+8, ox+16, oy+52], fill=(130, 134, 136, 255), width=2)
d.line([ox+10, oy+9, ox+22, oy+9], fill=(130, 134, 136, 255), width=2)
d.rectangle([ox+9, oy+11, ox+13, oy+24], fill=(150, 160, 140, 200), outline=(90, 96, 88, 255))
d.line([ox+11, oy+55, ox+21, oy+60], fill=(90, 94, 96, 255), width=2)
d.line([ox+11, oy+55, ox+5, oy+60], fill=(90, 94, 96, 255), width=2)

# privacy curtain rail shadow / curtain, cols 5-7 rows 6-7 (top-down hanging curtain, pale)
for k in range(3):
    ox, oy = (5 + k) * T, 6 * T
    d.rectangle([ox, oy+6, ox+31, oy+22], fill=(120, 130, 124, 230))
    for x in range(2, 32, 6):
        d.line([ox+x, oy+6, ox+x, oy+22], fill=(96, 106, 100, 255))
    d.line([ox, oy+6, ox+31, oy+6], fill=(150, 156, 150, 255))

# row 9: fog wisps (semi-transparent), 4 variants
import random
rnd = random.Random(22)
for k in range(4):
    ox, oy = k * T, 9 * T
    for _ in range(26):
        x = rnd.randrange(0, 28); y = rnd.randrange(8, 24)
        w = rnd.randrange(4, 12)
        a = rnd.randrange(18, 46)
        d.ellipse([ox+x-w, oy+y-2, ox+x+w, oy+y+2], fill=(170, 180, 176, a))

sheet.save(os.path.join(OUT, 'ward_props.png'))

# index helper for map generator
idx = {'left_door': [i for i in range(11)],                 # top tile id; bottom = +COLS
       'right_door': [2 * COLS + i for i in range(11)],
       'light': [[4 * COLS + 2 * f, 4 * COLS + 2 * f + 1, 5 * COLS + 2 * f, 5 * COLS + 2 * f + 1] for f in range(4)],
       'bed': [[6 * COLS, 6 * COLS + 1], [7 * COLS, 7 * COLS + 1], [8 * COLS, 8 * COLS + 1]],
       'iv': [6 * COLS + 3, 7 * COLS + 3],
       'curtain': [6 * COLS + 5 + k for k in range(3)],
       'fog': [9 * COLS + k for k in range(4)],
       'cols': COLS, 'rows': ROWS}
json.dump(idx, open(os.path.join(OUT, 'ward_props.index.json'), 'w'), indent=1)
print('ok')
