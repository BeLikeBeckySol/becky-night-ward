"""Shared geometry for St. Becky's Night Ward (card rooms pass, Dec 15 2026).
Used by make_ps1_assets.py (baked floor/wall art) and make_map.py (tiles, collisions, areas).

The original 31x57 ward keeps its coordinates; the map grows to the right (x 31..46)
to fit a second column of rooms behind the right-hand hallway wall.
"""
W, H = 47, 57
OLD_W = 31
OPEN = (14, 15, 16)
HY0, HY1 = 16, 48
DOOR_ROWS = [HY0 + 3 * i for i in range(11)]   # top row of each door (doors are 2 tall)
LABELS = ['0','I','II','III','IV','V','VI','VII','VIII','IX','X',
          'XI','XII','XIII','XIV','XV','XVI','XVII','XVIII','XIX','XX','XXI']

def door_rows_for(label):
    i = LABELS.index(label)
    y = DOOR_ROWS[i % 11]
    side = 'left' if i < 11 else 'right'
    return y, side

# Rooms: interior rectangle (inclusive), the doorway, and the card(s).
# near column (right of hallway): x 21..30, divider wall x 31, far column x 32..45, outer wall x 46
ROOMS = {
    'waitingRoom':  dict(title='Waiting Room', cards=['XII'], x0=21, y0=17, x1=30, y1=20),
    'pharmacy':     dict(title='Pharmacy', cards=['XIV'], x0=21, y0=25, x1=30, y1=28),
    'nightWindow':  dict(title='Night Window', cards=['XVIII', 'XVII'], x0=21, y0=35, x1=30, y1=41),
    'morgue':       dict(title='Morgue', cards=['XIII'], x0=32, y0=17, x1=45, y1=26),
    'stairwell':    dict(title='Stairwell', cards=['XVI'], x0=32, y0=29, x1=45, y1=35),
    'recordsRoom':  dict(title='Records Room', cards=['IX'], x0=1, y0=41, x1=9, y1=47),
}
# corridors from a hallway door to a far-column room (the doorway tiles included)
CORRIDORS = {
    'morgue':    dict(x0=21, y0=22, x1=31, y1=23, door='XIII'),
    'stairwell': dict(x0=21, y0=31, x1=31, y1=32, door='XVI'),
}
# doorways in the hallway walls that are open: label -> (wall x, rows)
OPEN_DOORS = {
    'XII': (20, (19, 20)), 'XIV': (20, (25, 26)), 'XVIII': (20, (37, 38)),
    'XIII': (20, (22, 23)), 'XVI': (20, (31, 32)), 'IX': (10, (43, 44)),
}

def _rect(d):
    return {(x, y) for y in range(d['y0'], d['y1'] + 1) for x in range(d['x0'], d['x1'] + 1)}

def room_floors():
    s = set()
    for d in ROOMS.values(): s |= _rect(d)
    for d in CORRIDORS.values(): s |= _rect(d)
    for label, (wx, rows) in OPEN_DOORS.items():
        for y in rows: s.add((wx, y))
    return s

# horizontal wall bands (south-facing wall look, 3 rows) : (x0, x1, y_top)
HBANDS = [
    (0, 10, 39),     # Records Room north wall (rows 39..41 -> 39,40 top/face; interior starts 41)
]

def base_kind(x, y):
    """Original layout, unchanged, for the original 31 columns."""
    Wr = OLD_W
    if y == 0:
        return 'top_left' if x == 0 else ('top_right' if x == Wr - 1 else 'top')
    if y in (1, 2):
        if x in (0, Wr - 1): return 'side'
        return 'face_upper' if y == 1 else 'face_lower'
    if 3 <= y <= 12:
        return 'side' if x in (0, Wr - 1) else 'floor'
    if y in (13, 49):
        if x in OPEN: return 'floor'
        return 'south_top_left' if x == 0 else ('south_top_right' if x == Wr - 1 else 'south_top')
    if y in (14, 15, 50, 51):
        return 'floor' if x in OPEN else ('south_face_0' if y in (14, 50) else 'south_face_1')
    if 16 <= y <= 48:
        if x in (10, 20): return 'side'
        if 11 <= x <= 19: return 'floor'
        return 'void'
    if 52 <= y <= 54:
        return 'side' if x in (0, Wr - 1) else 'floor'
    if y in (55, 56):
        return 'south_face_0' if y == 55 else 'south_face_1'
    return 'void'

def build_kinds():
    floors = room_floors()
    kinds = {}
    for y in range(H):
        for x in range(W):
            if x < OLD_W:
                k = base_kind(x, y)
            else:
                k = 'void'
            if (x, y) in floors and k != 'floor':
                k = 'floor'
            kinds[(x, y)] = k
    # walls around room floors: any void cell touching a room floor (8-neighbourhood) becomes wall
    walls = set()
    for y in range(H):
        for x in range(W):
            if kinds[(x, y)] != 'void':
                continue
            touch = any((x + dx, y + dy) in floors for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if touch:
                walls.add((x, y))
    for (x, y) in walls:
        # south-facing band if the cell below is room floor or another band cell? decide by neighbours
        below_floor = (x, y + 1) in floors
        above_floor = (x, y - 1) in floors
        if below_floor and not above_floor:
            kinds[(x, y)] = 'northwall_top'
        else:
            kinds[(x, y)] = 'wallcell'
    # north walls are 3 rows tall: top, face_upper, face_lower. Mark the two rows above a northwall_top
    # that are outside the room as wall faces if they are void.
    for (x, y) in list(walls):
        if kinds[(x, y)] == 'northwall_top':
            for k, dy in (('face_lower', -1), ('face_upper', -2)):
                yy = y + dy
                if 0 <= yy < H and kinds[(x, yy)] == 'void':
                    kinds[(x, yy)] = k
    # classify remaining wall cells
    for (x, y) in walls:
        if kinds[(x, y)] != 'wallcell':
            continue
        if above_or := ((x, y - 1) in floors):
            # wall directly below a room floor: south wall, show its back face (2 rows if possible)
            kinds[(x, y)] = 'south_top'
            if y + 1 < H and kinds[(x, y + 1)] in ('wallcell',):
                kinds[(x, y + 1)] = 'south_face_0'
                if y + 2 < H and kinds[(x, y + 2)] == 'wallcell':
                    kinds[(x, y + 2)] = 'south_face_1'
        else:
            kinds[(x, y)] = 'side'
    # second pass for wallcells that were turned into south faces after being visited: nothing
    for (x, y) in walls:
        if kinds[(x, y)] == 'wallcell':
            kinds[(x, y)] = 'side'
    return kinds

# ---------------- colorways pass (Dec 15 2026): which colorway owns which map cell ----------------
def _rc(x0, y0, x1, y1):
    return [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]

# (room, rect) in priority order: the first claim on a cell wins. Hallway side walls (x 10 / x 20),
# the lobby and the hallway stay neutral (no owner).
_CLAIMS = [
    ('morgue', _rc(21, 22, 30, 23)),         # corridor floor from door XIII
    ('waitingRoom', _rc(21, 16, 31, 21)),
    ('pharmacy', _rc(21, 24, 31, 29)),
    ('stairwell', _rc(21, 30, 31, 33)),      # corridor from door XVI
    ('nightWindow', _rc(21, 34, 31, 42)),
    ('morgue', _rc(32, 14, 46, 28) + _rc(31, 16, 31, 28)),
    ('stairwell', _rc(31, 29, 46, 37)),
    ('recordsRoom', _rc(0, 38, 9, 48)),
    ('infirmary', _rc(0, 49, 13, 56) + _rc(17, 49, 30, 56) + _rc(14, 52, 16, 56)),
]

def room_owner():
    owner = {}
    for name, cells in _CLAIMS:
        for c in cells:
            owner.setdefault(c, name)
    return owner

# colour targets (floor / wall), lighting tints (darkness overlay, fog overlay) and ceiling-light tube colours
COLORWAYS = {
    # greyed pass (user: 'make them greyer'): morgue / pharmacy / stairwell desaturated toward grey, faint hue kept
    'morgue':      dict(floor=(86, 111, 105), wall=(72, 94, 91),  fs=0.82, ws=0.72, fb=0.95, wb=0.95,
                        dark=(9, 15, 14),  fog=(118, 140, 134), tube=(190, 226, 208), house=(54, 64, 60)),
    'waitingRoom': dict(floor=(176, 150, 40), wall=(150, 128, 38), fs=0.84, ws=0.74, fb=1.00, wb=1.00,
                        dark=(30, 22, 0),  fog=(190, 160, 50),  tube=(255, 224, 110), house=(80, 66, 30)),
    'pharmacy':    dict(floor=(123, 112, 140), wall=(103, 94, 120), fs=0.82, ws=0.72, fb=1.02, wb=1.00,
                        dark=(15, 12, 21), fog=(152, 140, 172), tube=(216, 204, 230), house=(64, 58, 74)),
    # greyed pass 2 (user: 'Blue as well. Make greyer')
    'nightWindow': dict(floor=(71, 75, 91),   wall=(60, 64, 77),   fs=0.84, ws=0.74, fb=0.98, wb=0.98,
                        dark=(7, 8, 14),   fog=(139, 147, 163), tube=(192, 198, 209), house=(45, 47, 55)),
    'stairwell':   dict(floor=(106, 85, 80),  wall=(91, 73, 69),   fs=0.84, ws=0.76, fb=1.00, wb=1.00,
                        dark=(18, 10, 9),  fog=(132, 103, 97),  tube=(220, 200, 195), house=(62, 54, 52)),
    'recordsRoom': dict(floor=(104, 76, 48),  wall=(86, 64, 42),   fs=0.80, ws=0.72, fb=0.94, wb=0.92,
                        dark=(22, 10, 2),  fog=(170, 120, 70),  tube=(255, 190, 100), house=(70, 48, 28)),
    'infirmary':   dict(floor=(176, 182, 180), wall=(150, 158, 158), fs=0.72, ws=0.66, fb=1.25, wb=1.10,
                        dark=(10, 14, 16), fog=(214, 220, 222), tube=(230, 245, 255), house=(100, 106, 106)),
}

if __name__ == '__main__':
    k = build_kinds()
    for y in range(H):
        row = ''
        for x in range(W):
            v = k[(x, y)]
            row += {'floor': '.', 'void': ' ', 'side': '|', 'northwall_top': 'T'}.get(v, v[0])
        print(f'{y:2d} {row}')
