"""The swimming pool behind the cabin (src/52b-pool.js sets it into the back deck): a gunite pool the way they are
built, seen from inside and from the deck.

  - travertine coping pavers with a bullnose lip over the water, mitred at the corners, mortar joints between them;
  - a band of glazed 15 cm waterline tiles (two rows) right under the coping: the water line sits in its upper row;
  - white pebble plaster below, with a cove where the walls meet the floor;
  - a shallow end (1.0 m of water) with three steps across one corner, edged with dark blue nosing tiles, a
    stainless handrail down the steps; a slope with a line of dark tiles where it starts; a deep end (1.8 m);
  - a stainless ladder with two bent handrails, treads and rubber bumpers, set in the deck with escutcheons;
  - two skimmer mouths in the back wall (with their round lids on the deck behind the coping), three return
    jets, twin main drain grates on the deep floor, two lights in wall niches, depth markers in the coping.

In the game (src/52b-pool.js): the model is placed at the middle of the pool at deck height and turned half round
(rotation.y = PI), so that Blender +X is the cabin's +x (towards the hot tub; the shallow end) and Blender -Y the
cabin's +z (away from the cabin). The origin is the middle of the pool at the top of the deck boards (y = 0).
Water surface at full: z = -0.15 (in the upper tile row).
Measures the game reads from meta: inner size (sx, sy), floor profile (shallow, deep, slope_x0, slope_x1), steps.
Materials the game changes: 'pool_lamp' (lens of the underwater lights: emissive switched by the lights).
Anchors: 'lamp_1', 'lamp_2' (the lenses, facing into the pool).

    /opt/bl/venv/bin/python models/pool.py       -> models/out/pool.bpk, build/preview/pool_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from PIL import Image, ImageDraw, ImageFont

kit.reset()
rng = np.random.default_rng(11)
QUICK = '--quick' in sys.argv
TAU = 2 * math.pi

# ── measures (metres; Blender axes: +X towards the shallow end, -Y away from the cabin, Z up from the deck) ──
HX, HY = 3.5, 2.5                 # half the inside length and width of the pool
TOP_T = 0.012                     # top of the coping above the deck boards
COP_W, COP_OVER, COP_TH, COP_R = 0.30, 0.035, 0.05, 0.025
TILE_TOP, TILE_BOT = -0.036, -0.345   # the waterline tile band (two rows of 15 cm tiles under the coping)
WATER = -0.15
COVE = 0.15
SHALLOW, DEEP = -1.15, -1.95
SLOPE_X0, SLOPE_X1 = -1.4, 1.0    # the floor slopes between these x (deep side, shallow side)
STEP_X = (2.6, 3.5)               # the steps across the shallow corner on the cabin side
STEP_Y = (0.5, HY)
STEP_TOPS = (-0.29, -0.58, -0.87)


def floor_y(x):
    x = np.asarray(x, np.float64)
    t = np.clip((SLOPE_X1 - x) / (SLOPE_X1 - SLOPE_X0), 0, 1)
    s = 0.55 * t + 0.45 * t * t * (3 - 2 * t)          # a straight slope with its ends eased into the flats
    return SHALLOW + (DEEP - SHALLOW) * s


# ── materials ──
def tile_picture():
    """8 x 2 glazed 15 cm tiles (1.2 m x 0.3 m), deep blue-teal with a lighter crackle, pale grout"""
    PX = 64; W_, H_ = 8 * PX, 2 * PX
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float64)
    img = np.zeros((H_, W_, 3))
    grout = np.array([0.78, 0.80, 0.78])
    base = [np.array(c) / 255 for c in ((26, 88, 128), (30, 98, 136), (22, 80, 120), (34, 104, 140), (28, 92, 124))]
    lx, ly = xx % PX, yy % PX
    tid = (xx // PX).astype(int) + 8 * (yy // PX).astype(int)
    cols = np.array([base[rng.integers(len(base))] * rng.uniform(0.9, 1.08) for _ in range(16)])
    img[:] = cols[tid]
    # the glaze: brighter towards the middle of each tile, a soft pillow at the edges, fine mottling
    e = np.minimum(np.minimum(lx, PX - 1 - lx), np.minimum(ly, PX - 1 - ly)).astype(np.float64)
    pillow = np.clip(e / 5.0, 0, 1) ** 0.5
    img *= (0.82 + 0.18 * pillow)[..., None]
    mott = np.sin(xx * 0.74 + np.sin(yy * 0.42) * 2.0) * np.sin(yy * 0.58 + np.sin(xx * 0.26) * 2.5)
    img *= (1 + 0.05 * mott)[..., None]
    # grout lines 4 px, a hair darker where dirt has settled into the bottom joint
    g = (lx < 1) | (lx > PX - 2) | (ly < 1) | (ly > PX - 2)
    img[g] = grout * 0.95
    img[(ly > PX - 2)] *= 0.9
    return np.clip(img * 255, 0, 255).astype(np.uint8)


kit.image('pool_tile', tile_picture(), srgb=True, fmt='WEBP', quality=86, wrap='repeat')
tile = kit.material('pool_tile', '#ffffff', rough=0.12, map='pool_tile', env=0.9)
plaster = kit.material('pool_plaster', '#d9e4e2', rough=0.78, detail='grunge', detail_strength=0.7, detail_scale=0.35)
dark_tile = kit.material('pool_tile_dark', '#17345a', rough=0.14)
trav = kit.material('travertine', '#dccfb6', rough=0.72, detail='grunge', detail_strength=0.8, detail_scale=0.6)
steel = kit.lib('stainless', 'pool_steel', rough=0.22)
rubber = kit.lib('rubber', 'pool_rubber')
white = kit.lib('plastic_white', 'pool_white', rough=0.5)
darkp = kit.material('pool_throat', '#1b2224', rough=0.6)
lamp = kit.material('pool_lamp', '#dfe8ea', rough=0.08, emissive='#000000', emissive_strength=0.0, own=True)


# ── the shell: rings round the walls and the cove, then the floor ──
XS = [round(x, 3) for x in np.arange(-3.2, 3.201, 0.2)]
YS = [round(y, 3) for y in np.arange(-2.25, 2.251, 0.25)]


def ring(d):
    """points of the rectangle d metres in from the wall face, counter-clockwise from above, with the perimeter
    distance of each (at the wall face) for the tile UVs"""
    a, b = HX - d, HY - d
    pts = [(-a, -b)] + [(x, -b) for x in XS] + [(a, -b)] + [(a, y) for y in YS] + [(a, b)] + \
          [(x, b) for x in reversed(XS)] + [(-a, b)] + [(-a, y) for y in reversed(YS)]
    return pts


def perim(pts):
    s = [0.0]
    for i in range(1, len(pts) + 1):
        p, q = pts[i - 1], pts[i % len(pts)]
        s.append(s[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return s


def ring_mesh(name, rings, mat, uv=None):
    """join rings (lists of 3D points of equal count, top first) into a closed band facing into the pool"""
    n = len(rings[0]); V, F, UV = [], [], []
    for r in rings:
        V += r
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            c, d = b + n, a + n
            F.append((a, b, c, d))          # facing into the pool
            if uv:
                UV += [uv[k][i], uv[k][i + 1], uv[k + 1][i + 1], uv[k + 1][i]]
    o = kit.mesh_object(name, V, F, mat, uvs=UV if uv else None)
    return o


R0 = ring(0.0)
S0 = perim(R0)
# the tile band (picture in tile units: 1.2 m x 0.3 m per repeat)
tile_rings = [[(x, y, TILE_TOP) for x, y in R0], [(x, y, TILE_BOT) for x, y in R0]]
tile_uv = [[(s / 1.2, 1.0) for s in S0], [(s / 1.2, (TILE_BOT - TILE_BOT) / 0.309) for s in S0]]
tile_uv[0] = [(s / 1.2, (TILE_TOP - TILE_BOT) / 0.309) for s in S0]
band = ring_mesh('tile_band', tile_rings, tile, uv=tile_uv)
kit.shade_smooth(band, 40)

# plaster walls: from the tile band down to the top of the cove; then the cove
wall_rings = []
for f in (0.0, 0.3, 0.65, 1.0):
    wall_rings.append([(x, y, TILE_BOT + (float(floor_y(x)) + COVE - TILE_BOT) * f) for x, y in R0])
for k in range(1, 5):
    phi = k / 4 * math.pi / 2
    d = COVE - COVE * math.cos(phi)
    wall_rings.append([(x, y, float(floor_y(x)) + COVE - COVE * math.sin(phi)) for x, y in ring(d)])
walls = ring_mesh('plaster_walls', wall_rings, plaster)
kit.shade_smooth(walls, 40)

# the floor: a grid whose edge is the bottom ring of the cove
FX = [-(HX - COVE)] + XS + [HX - COVE]
FY = [-(HY - COVE)] + YS + [HY - COVE]
FV = [(x, y, float(floor_y(x))) for y in FY for x in FX]
FF = []
for j in range(len(FY) - 1):
    for i in range(len(FX) - 1):
        a = j * len(FX) + i
        FF.append((a, a + 1, a + 1 + len(FX), a + len(FX)))
floor = kit.mesh_object('plaster_floor', FV, FF, plaster)
kit.shade_smooth(floor, 30)
shell = [walls, floor]

# ── steps across the shallow corner, dark nosing tiles on every edge ──
steps, nosing = [], []
for k, top in enumerate(STEP_TOPS):
    x0 = STEP_X[1] - 0.3 * (k + 1)
    st = kit.box('step_%d' % k, (STEP_X[1] + 0.06 - x0, STEP_Y[1] + 0.06 - STEP_Y[0], top - SHALLOW + 0.06),
                 ((x0 + STEP_X[1] + 0.06) / 2, (STEP_Y[0] + STEP_Y[1] + 0.06) / 2, (top + SHALLOW - 0.06) / 2), mat=plaster, bevel=0.02)
    steps.append(st)
    nosing.append(kit.box('nosing_%d' % k, (0.056, STEP_Y[1] - STEP_Y[0] - 0.004, 0.056), (x0 + 0.024, (STEP_Y[0] + STEP_Y[1]) / 2 + 0.002, top - 0.024), mat=dark_tile, bevel=0.006))
    # the open end of each step gets a dark edge too
    nosing.append(kit.box('nosing_end_%d' % k, (STEP_X[1] - x0 - 0.04, 0.056, 0.056), ((x0 + 0.04 + STEP_X[1]) / 2 + 0.003, STEP_Y[0] + 0.024, top - 0.024), mat=dark_tile, bevel=0.006))
# the line of dark tiles where the floor starts to slope
nosing.append(kit.box('slope_line', (0.15, 2 * (HY - COVE) - 0.06, 0.012), (SLOPE_X1 + 0.08, 0, SHALLOW + 0.002), mat=dark_tile, bevel=0.003))


# ── coping: travertine pavers with a bullnose over the water, mitred corners ──
def profile():
    """(e, z): e outward from the wall face (negative over the water), anticlockwise seen from the paver's start"""
    pts = [(COP_W, TOP_T - COP_TH), (COP_W, TOP_T - 0.005), (COP_W - 0.005, TOP_T)]
    cx, cz = -COP_OVER + COP_R, TOP_T - COP_R
    for k in range(9):
        a = math.pi / 2 + k / 8 * math.pi
        pts.append((cx + COP_R * math.cos(a), cz + COP_R * math.sin(a)))
    return pts


PROF = profile()
SIDES = [  # (start corner, along, outward normal, length)
    ((-HX, -HY), (1, 0), (0, -1), 2 * HX),
    ((HX, -HY), (0, 1), (1, 0), 2 * HY),
    ((HX, HY), (-1, 0), (0, 1), 2 * HX),
    ((-HX, HY), (0, -1), (-1, 0), 2 * HY),
]
coping = []
JOINT = 0.0018
for si, (c0, dv, nv, L) in enumerate(SIDES):
    n = max(1, round(L / 0.6))
    for k in range(n):
        s0, s1 = k * L / n, (k + 1) * L / n
        V = []
        for end in (0, 1):
            for e, z in PROF:
                if end == 0:
                    s = (-e + JOINT * 1.41) if k == 0 else s0 + JOINT
                else:
                    s = (L + e - JOINT * 1.41) if k == n - 1 else s1 - JOINT
                V.append((c0[0] + dv[0] * s + nv[0] * e, c0[1] + dv[1] * s + nv[1] * e, z))
        m = len(PROF)
        F = [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))]
        for i in range(m):
            F.append((i, (i + 1) % m, m + (i + 1) % m, m + i))
        o = kit.mesh_object('coping_%d_%d' % (si, k), V, F, trav)
        kit.fix_normals(o)
        kit.bevel(o, 0.003, segments=1, angle=40)
        coping.append(o)


# ── the ladder at the deep end, in the back wall ──
ladder, ladder_small = [], []
LY = -HY
for k, x in enumerate((-2.85, -2.35)):
    pts = [(x, LY - 0.80, 0.0), (x, LY - 0.80, 0.52), (x, LY - 0.72, 0.74), (x, LY - 0.45, 0.82), (x, LY - 0.18, 0.72),
           (x, LY + 0.10, 0.40), (x, LY + 0.13, 0.0), (x, LY + 0.13, -0.6), (x, LY + 0.10, -1.0), (x, LY + 0.03, -1.12)]
    ladder.append(kit.tube('ladder_rail_%d' % k, pts, 0.0225, mat=steel, verts=14, smooth=5))
    ladder.append(kit.cylinder('ladder_bumper_%d' % k, 0.03, 0.05, (x, LY + 0.025, -1.12), mat=rubber, verts=12, axis='y', bevel=0.008))
    ladder.append(kit.cylinder('ladder_escutcheon_%d' % k, 0.055, 0.008, (x, LY - 0.80, 0.004), mat=steel, verts=20, bevel=0.003))
    ladder_small.append(kit.cylinder('ladder_anchor_bolt_%d' % k, 0.008, 0.006, (x + 0.035, LY - 0.80, 0.009), mat=steel, verts=8))
for k, z in enumerate((-0.30, -0.58, -0.86)):
    ladder.append(kit.box('ladder_tread_%d' % k, (0.47, 0.085, 0.022), (-2.6, LY + 0.135, z), mat=steel, bevel=0.005))
    ladder.append(kit.box('ladder_tread_pad_%d' % k, (0.42, 0.07, 0.006), (-2.6, LY + 0.135, z + 0.013), mat=rubber, bevel=0.002))
    for x in (-2.85, -2.35):
        ladder_small.append(kit.cylinder('ladder_bolt_%d_%d' % (k, int(x * 10)), 0.007, 0.012, (x + (0.024 if x < -2.6 else -0.024), LY + 0.135, z), mat=steel, verts=8, axis='x'))

# the handrail down the steps
hy = STEP_Y[0] + 0.15
rail_pts = [(4.15, hy, 0.0), (4.15, hy, 0.6), (4.08, hy, 0.82), (3.85, hy, 0.88), (3.5, hy, 0.62), (3.22, hy, 0.12), (3.08, hy, -0.35), (3.05, hy, -0.575)]
ladder.append(kit.tube('step_rail', rail_pts, 0.0225, mat=steel, verts=14, smooth=5))
ladder.append(kit.cylinder('step_rail_escutcheon_top', 0.055, 0.008, (4.15, hy, 0.004), mat=steel, verts=20, bevel=0.003))
ladder.append(kit.cylinder('step_rail_escutcheon_low', 0.05, 0.008, (3.05, hy, STEP_TOPS[1] + 0.004), mat=steel, verts=20, bevel=0.003))


# ── fittings: lights, return jets, main drains, skimmers ──
fit, fit_small = [], []


def turned(name, prof, loc, normal, mat, steps=24):
    """a lathe part whose axis (+Z) is turned to `normal`"""
    o = kit.lathe(name, prof, steps=steps, mat=mat)
    nx, ny, nz = normal
    if nx:
        o.rotation_euler = (0, math.pi / 2 * nx, 0)
    elif ny:
        o.rotation_euler = (-math.pi / 2 * ny, 0, 0)
    o.location = loc
    kit.apply_transform(o, location=True)
    return o


LAMPS = [(-1.6, HY, -0.68), (1.9, HY, -0.68)]
for k, (x, y, z) in enumerate(LAMPS):
    fit.append(turned('lamp_ring_%d' % k, [(0.0, 0.0), (0.150, 0.0), (0.155, 0.006), (0.152, 0.014), (0.128, 0.018), (0.122, 0.012)], (x, y, z), (0, -1, 0), steel, 32))
    lens = turned('lamp_lens_%d' % k, [(0.0, 0.0175), (0.06, 0.016), (0.122, 0.012)], (x, y, z), (0, -1, 0), lamp, 24)
    fit.append(lens)
    for j in range(6):
        a = j / 6 * TAU
        fit_small.append(kit.cylinder('lamp_screw_%d_%d' % (k, j), 0.005, 0.006, (x + 0.138 * math.cos(a), y - 0.016, z + 0.138 * math.sin(a)), mat=steel, verts=6, axis='y'))
JETS = [((-HX, -1.2, -0.45), (1, 0, 0)), ((-HX, 1.2, -0.45), (1, 0, 0)), ((HX, -1.4, -0.45), (-1, 0, 0))]
for k, (p, nrm) in enumerate(JETS):
    fit.append(turned('jet_flange_%d' % k, [(0.0, 0.0), (0.052, 0.0), (0.054, 0.006), (0.042, 0.014), (0.026, 0.016)], p, nrm, white, 16))
    fit.append(turned('jet_eye_%d' % k, [(0.0, 0.026), (0.022, 0.024), (0.026, 0.012), (0.012, 0.03), (0.0, 0.031)], p, nrm, white, 12))
    fit_small.append(turned('jet_nozzle_%d' % k, [(0.0, 0.031), (0.009, 0.031), (0.009, 0.034), (0.0, 0.034)], p, nrm, darkp, 8))
for k, y in enumerate((-0.75, 0.75)):
    x, z = -2.7, DEEP
    fit.append(kit.box('drain_well_%d' % k, (0.25, 0.25, 0.006), (x, y, z + 0.002), mat=darkp, bevel=0.002))
    fit.append(kit.box('drain_frame_%d' % k, (0.27, 0.27, 0.01), (x, y, z + 0.001), mat=white, bevel=0.004))
    for j in range(7):
        fit.append(kit.box('drain_bar_%d_%d' % (k, j), (0.022, 0.24, 0.01), (x - 0.105 + j * 0.035, y, z + 0.008), mat=white, bevel=0.003))
SKIMS = [-2.3, 1.7]
for k, x in enumerate(SKIMS):
    y = -HY
    fit.append(kit.box('skimmer_throat_%d' % k, (0.30, 0.012, 0.15), (x, y + 0.004, -0.125), mat=darkp, bevel=0.003))
    fit.append(kit.box('skimmer_weir_%d' % k, (0.27, 0.01, 0.07), (x, y + 0.006, -0.155), mat=white, bevel=0.003))
    for nm, sz, loc in (('t', (0.36, 0.014, 0.025), (x, y + 0.007, -0.038 - 0.0125)), ('b', (0.36, 0.014, 0.03), (x, y + 0.007, -0.20 - 0.015)),
                        ('l', (0.03, 0.014, 0.18), (x - 0.165, y + 0.007, -0.125)), ('r', (0.03, 0.014, 0.18), (x + 0.165, y + 0.007, -0.125))):
        fit.append(kit.box('skimmer_face_%s_%d' % (nm, k), sz, loc, mat=white, bevel=0.004))
    # the lid on the deck behind the coping, ribbed, with a finger slot
    ly = -HY - COP_W - 0.26
    fit.append(kit.cylinder('skimmer_collar_%d' % k, 0.19, 0.012, (x, ly, 0.006), mat=white, verts=28, bevel=0.004))
    fit.append(kit.cylinder('skimmer_lid_%d' % k, 0.16, 0.01, (x, ly, 0.014), mat=white, verts=28, bevel=0.003))
    for j in range(4):
        fit_small.append(kit.box('skimmer_rib_%d_%d' % (k, j), (0.2 - abs(j - 1.5) * 0.06, 0.012, 0.004), (x, ly - 0.06 + j * 0.04, 0.0205), mat=white, bevel=0.0015))
    fit_small.append(kit.box('skimmer_slot_%d' % k, (0.05, 0.016, 0.004), (x + 0.11, ly, 0.0195), mat=darkp, bevel=0.0015))


# ── depth markers: ceramic tiles set into the coping ──
def marker_picture():
    W_, H_ = 512, 128
    im = Image.new('RGB', (W_, H_), (236, 234, 226))
    dr = ImageDraw.Draw(im)
    try:
        fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 50)
        fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except OSError:
        fb = fs = ImageFont.load_default()
    for k, txt in enumerate(('1.0 m', '1.8 m', '1.4 m')):
        dr.text((k * 128 + 64, 64), txt.split()[0], font=fb, fill=(20, 22, 26), anchor='mm')
        dr.text((k * 128 + 64, 106), 'm', font=fs, fill=(20, 22, 26), anchor='mm')
    # no diving: a diver in a red ring with a bar
    ox, oy = 3 * 128 + 64, 58
    dr.ellipse((ox - 46, oy - 46, ox + 46, oy + 46), outline=(200, 30, 30), width=8)
    dr.line([(ox - 28, oy + 18), (ox + 4, oy - 8), (ox + 26, oy - 28)], fill=(20, 22, 26), width=7)
    dr.ellipse((ox + 16, oy - 6, ox + 30, oy + 8), fill=(20, 22, 26))
    dr.line([(ox - 32, oy + 32), (ox + 32, oy - 32)], fill=(200, 30, 30), width=8)
    dr.text((ox, 116), 'NO DIVING', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14) if fb is not fs else fs, fill=(200, 30, 30), anchor='mm')
    for k in range(4):
        dr.rectangle((k * 128, 0, k * 128 + 127, 127), outline=(196, 194, 186), width=3)
    return np.asarray(im)


kit.image('pool_markers', marker_picture(), srgb=True, fmt='WEBP', quality=88, wrap='clamp')
markm = kit.material('pool_marker', '#ffffff', rough=0.25, map='pool_markers')
markers = []
CY = HY + COP_W / 2 - 0.02


def marker(name, cell, x, y, up):
    """a 0.14 m tile lying on the coping, its picture's top towards `up` (a unit vector in the XY plane)"""
    s = 0.07
    ux, uy = up; rx, ry = uy, -ux                        # right of the picture, seen from above
    c = [(x - rx * s - ux * s, y - ry * s - uy * s), (x + rx * s - ux * s, y + ry * s - uy * s), (x + rx * s + ux * s, y + ry * s + uy * s), (x - rx * s + ux * s, y - ry * s + uy * s)]
    z = TOP_T + 0.0015
    u0, u1 = cell * 0.25 + 0.004, cell * 0.25 + 0.246
    V = [(px, py, z) for px, py in c] + [(px, py, z - 0.004) for px, py in c]
    F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    uv = [(u0, 0.02), (u1, 0.02), (u1, 0.98), (u0, 0.98)] + [(u0, 0.0)] * 4 + [(u0, 0.0)] * 16
    o = kit.mesh_object(name, V, F, markm, uvs=uv)
    markers.append(o)


marker('mark_shallow_front', 0, 2.4, CY, (0, -1)); marker('mark_shallow_back', 0, 2.4, -CY, (0, 1))
marker('mark_deep_front', 1, -2.6, CY, (0, -1)); marker('mark_deep_back', 1, -2.6, -CY, (0, 1))
marker('mark_mid_front', 2, -0.2, CY, (0, -1)); marker('mark_mid_back', 2, -0.2, -CY, (0, 1))
marker('mark_nodive', 3, HX + COP_W / 2 - 0.02, -1.2, (-1, 0))
marker('mark_shallow_end', 0, HX + COP_W / 2 - 0.02, -0.6, (-1, 0))
marker('mark_deep_end', 1, -HX - COP_W / 2 + 0.02, 0.0, (1, 0))

# ── surfaces ──
metal = ladder + ladder_small
kit.uv_box(shell + steps + coping, world=True)
kit.uv_box(nosing + [o for o in fit + fit_small])
kit.uv_tube([o for o in ladder if 'rail' in o.name])
kit.uv_box([o for o in metal if 'rail' not in o.name])
kit.vary(coping, value=0.07, hue=0.02, noise=0.08, scale=0.12, seed=3)
# travertine: pits and darker veins, damp and darker right at the water, the top worn smooth and pale where feet go
kit.tint(coping, fn=lambda P, N: 0.86 + 0.14 * np.clip(kit.noise3(P * np.array([1, 1, 3]), 0.05, 3, 5) * 1.6 - 0.2, 0, 1)[:, None] * np.ones((1, 3)))
kit.wear(coping, amount=0.6, lighten=0.18, breakup=0.5, scale=0.05)
kit.coat(coping, lambda P, N: np.clip(1 - (np.minimum(HX - np.abs(P[:, 0]), HY - np.abs(P[:, 1])) + 0.03) / 0.09, 0, 1) * np.clip(-N[:, 2] + 0.3, 0, 1) * 0.6, color='#a99c85', rough=0.45)
# plaster: blotchy mineral stains, a faint ring of scum just under the water line, darker in the deep end
kit.vary(shell + steps, value=0.03, hue=0.02, noise=0.06, scale=0.6, seed=8)
kit.tint(shell + steps, fn=lambda P, N: (0.93 + 0.07 * kit.noise3(P, 0.4, 3, 12))[:, None] * np.ones((1, 3)))
kit.gradient(shell, 'z', DEEP, TILE_BOT, color_lo='#c9d7d6', color_hi='#ffffff')
kit.coat([band], lambda P, N: np.clip(1 - np.abs(P[:, 2] - (WATER - 0.012)) / 0.018, 0, 1) * 0.5, color='#6f8a8a', rough=0.5)
kit.wear(nosing, amount=0.4, lighten=0.2, breakup=0.6)
kit.wear(steps, amount=0.4, lighten=0.08, breakup=0.7)
kit.vary(nosing, value=0.06, hue=0.02, seed=4)
kit.wear(metal, amount=0.6, lighten=0.15, breakup=0.5, scale=0.03)
kit.coat(metal, lambda P, N: np.clip((kit.noise3(P, 0.03, 3, 9) - 0.6) / 0.15, 0, 1) * (P[:, 2] > -0.05) * 0.5, color='#8a7a62', rough=0.6, metal=0.3)   # tea staining in patches
kit.detail_only(ladder_small + fit_small, upto=0)
kit.detail_only(markers, upto=1)

kit.bake_ao(distance=0.5, samples=16, refine=0.08, spacing=0.08)
kit.dirt(coping + steps + fit, amount=0.35, color='#6c6450')

for k, (x, y, z) in enumerate(LAMPS):
    kit.anchor('lamp_%d' % (k + 1), (x, y - 0.02, z), rot=(0, 0, math.pi))     # forward (-Y) turned to +Y: into the pool

meta = dict(kind='pool', sx=2 * HX, sy=2 * HY, water=WATER, shallow=SHALLOW, deep=DEEP, slope_x0=SLOPE_X0, slope_x1=SLOPE_X1,
            coping=COP_W, top=TOP_T, steps=dict(x0=STEP_X[0], x1=STEP_X[1], y0=STEP_Y[0], y1=STEP_Y[1], tops=list(STEP_TOPS)),
            skimmers=[[x, -HY - COP_W - 0.26] for x in SKIMS])
kit.export_bpk('pool', lods=[(0.45, 16), (0.15, 45)], meta=meta)

if '--no-preview' not in sys.argv:
    views = (('hero', 200, 38), ('deep', 110, 22)) if QUICK else (('hero', 200, 38), ('deep', 110, 22), ('top', 0, 89), ('low', 250, 8))
    kit.preview('pool', views=views, size=(640, 400), samples=12, ground=None,
                closeups=None if QUICK else {'ladder': ((-2.6, -HY, -0.2), 1.0, 160, 20), 'steps': ((3.0, 1.5, -0.5), 1.3, 250, 30), 'coping': ((HX, HY, 0), 0.4, 225, 35)})
