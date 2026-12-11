"""The motorboat (src/51-boat.js): a 19-foot centre-console fibreglass boat with a modern four-stroke outboard.

A moulded deep-V hull with two lifting strakes a side, reverse chines and spray rails, a raked stem, a gelcoat
deck liner with non-skid panels, gunwales with a rub rail, a centre console with a wrap-round windscreen,
wheel, throttle, gauges and a chart display, a T-top (welded aluminium tube frame, canvas top with stitched
hems), a leaning post, a cooler seat, a bow seat, a stern bench, hatches, scuppers, cleats, a bow rail,
navigation lights, registration numbers and some honest wear. On the transom hangs a 150 hp four-stroke
outboard of an invented make (HALCYON): cowling with panel lines, mid-section, gearcase with
anti-ventilation plate and skeg, a three-blade stainless propeller, tilt brackets, a trim unit, a hydraulic
steering ram, rigging and a fuel line.

Hull coordinates are the game's (src/51-boat.js): the keel line at y = 0, the bow towards -z (stem at
z = -3.05), the transom at z = +2.75, half beam 1.14, the cockpit sole at y = 0.52, the sheer 1.02 high at
the transom rising to 1.36 at the bow. In Blender: X to the boat's port (left), -Y forward, Z up; the origin
is on the keel line at hull z = 0. The game puts the model inside the hull group as it is.

Moving parts:
  'engine'   the outboard, turning about its steering axis (Blender Z: assetPose(m, 'engine', 0, a, 0))
  'prop'     inside 'engine': the propeller on its shaft (Blender Y: assetPose(m, 'prop', 0, 0, a))
  'ram'      the steering ram's cylinder, sliding along the tilt tube (assetPose(..., [x, 0, 0]) in game x)
  'wheel'    the steering wheel on its helm (its own Z is the wheel's axle: assetPose(m, 'wheel', 0, a, 0))
  'throttle' the throttle lever on its binnacle (Blender X: positive = forward: assetPose(m, 'throttle', -a, 0, 0))
  'fenders'  three fenders on the starboard side, hidden when under way
Materials the game changes: 'nav_lens' (red / green / white navigation lenses, coloured per vertex),
'screen' (the chart display and the gauge faces, lit at night).
Anchors: 'helm' (driver's eyes), 'stand' (where you stand up behind the console), 'lantern' (hook under the
T-top), 'headlight_l' / 'headlight_r' (lens centres, looking forward), 'scupper_l' / 'scupper_r' (the drain
outlets in the transom), 'bow' (the stem head), 'exhaust' (prop hub).
meta: hull sizes and the walkable boxes on deck ('deck_boxes').

    /opt/bl/venv/bin/python models/motorboat.py [--quick | --no-preview]  -> models/out/motorboat.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector

QUICK = '--quick' in sys.argv
FASTAO = QUICK or '--fastao' in sys.argv
kit.reset()
rng = np.random.default_rng(19)
TAU = 2 * math.pi

# ───────────────────────── materials ─────────────────────────
gel = kit.gelcoat('hull_gel', '#f2f1eb')                              # white gelcoat
gel_liner = kit.gelcoat('liner_gel', '#f0efe9')
navy_gel = kit.gelcoat('stripe_navy', '#1c2b49')
antifoul = kit.material('antifoul', '#1e2b44', rough=0.82, detail='grunge', detail_strength=0.55)
nonskid = kit.material('nonskid', '#e6e4dc', rough=0.66, detail='nonskid', detail_strength=1.0)
vinyl = kit.material('vinyl', '#ece4d2', rough=0.42, detail='grunge', detail_strength=0.22)
vinyl_navy = kit.material('vinyl_navy', '#22304e', rough=0.45, detail='grunge', detail_strength=0.2)
alu = kit.lib('aluminium', 'ttop_alu', rough=0.3)
stainless = kit.lib('stainless')
chrome = kit.lib('chrome')
rubber = kit.lib('rubber')
black = kit.lib('plastic_black')
white_pl = kit.plastic('white_plastic', '#e8e8e3', rough=0.5)
grey_pl = kit.plastic('grey_plastic', '#6c6f72', rough=0.55)
rubrail = kit.plastic('rubrail', '#e2e1db', rough=0.45)
canvas = kit.fabric('ttop_canvas', '#1f2c47', double_sided=True, detail_strength=0.8)
thread = kit.fabric('thread', '#d9d6cc', detail_strength=0.3)
glass = kit.material('windscreen', '#a9c4c6', rough=0.04, alpha=0.32, blend='blend')
eng_paint = kit.material('engine_paint', '#26282c', rough=0.3, metal=0.25, coat=1.0, coat_rough=0.05, detail='grunge', detail_strength=0.15)
eng_low = kit.material('engine_lower', '#2b2d31', rough=0.4, metal=0.2, detail='grunge', detail_strength=0.35)
silver = kit.material('cowl_silver', kit.linear(0.52, 0.53, 0.55), rough=0.32, metal=0.85, coat=1.0, coat_rough=0.05)
zinc = kit.lib('galvanised', 'zinc', rough=0.75)
prop_steel = kit.lib('steel_polished', 'prop_steel', rough=0.16)
cooler_pl = kit.plastic('cooler', '#f0efe8', rough=0.55, detail='grunge', detail_strength=0.25)
hose_mat = kit.material('hose', '#151517', rough=0.6)
cable_mat = kit.material('cable', '#3a3d41', rough=0.55)
rope = kit.lib('rope', 'fender_line', color='#e8e4da')
fender_pl = kit.plastic('fender_vinyl', '#f2f2ef', rough=0.35)


# ───────────────────────── the hull's lines (same numbers as src/51-boat.js) ─────────────────────────
ZS, ZB = 2.75, -3.05
LEN = ZS - ZB
DECK = 0.52
RAKE = 0.34                   # how far aft the forefoot sits behind the stem head


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def tof(y):
    return (ZS - y) / LEN


def half_t(t):
    if t < 0 or t > 1:
        return -1
    b = 1.0 if t < 0.5 else max(math.cos((t - 0.5) / 0.5 * math.pi / 2), 0) ** 0.7
    return 1.12 * b * (0.93 + 0.07 * smooth(0, 0.15, t)) + 0.02


def half(y):
    return half_t(tof(y))


def sheer(t):
    return 1.02 + 0.34 * t * t


def keel(t):
    return 0.02 + 0.55 * t ** 2.2


def dead(t):
    return 0.36 + (1.05 - 0.36) * smooth(0.35, 1, t)


def waterline(y):
    """the top of the bottom paint: a little above where she floats at rest, rising towards the bow"""
    return 0.40 + 0.05 * tof(y)


COVE = (0.078, 0.056)          # the cove stripe, measured down from the sheer
TOPS = [0.16, 0.36, 0.56, 0.74]


_CT = np.linspace(0, 1, 401)
_CH = np.maximum.accumulate([keel(t) + dead(t) * 0.84 * max(0.022, half_t(t)) for t in _CT])


def chine_z(t):
    """height of the chine: the deep-V rises to it, and forward it keeps rising (never dips) so the bow is a fine knife"""
    return float(np.interp(t, _CT, _CH))


def section(t):
    """half a section from the keel out to the sheer (x >= 0), as (x, z) points; 23 of them at every station"""
    hb = max(0.022, half_t(t)); yk, ys = keel(t), sheer(t)
    xc = 0.84 * hb
    dr = (chine_z(t) - yk) / xc

    def vb(x):
        return yk + dr * x * (1 - 0.05 * math.sin(math.pi * min(x / xc, 1.0)))
    fade = 1 - 0.8 * smooth(0.74, 0.97, t)
    ws = 0.034 * fade
    pts = [(0.0, yk)]

    def panel(a, b, n=2):
        return [(a + (b - a) * k / (n + 1), vb(a + (b - a) * k / (n + 1))) for k in range(1, n + 1)]
    xs1, xs2 = 0.30 * xc, 0.60 * xc
    pts += panel(0, xs1)
    for xs, nxt in ((xs1, xs2), (xs2, xc)):
        h0 = vb(xs)
        pts += [(xs, h0), (xs + ws, h0 - 0.0025 * fade), (xs + ws + 0.0015, vb(xs + ws + 0.0015))]
        pts += panel(xs + ws + 0.0015, nxt)
    yc = vb(xc)
    cw = 0.058 * hb
    pts += [(xc, yc), (xc + cw, yc - 0.004 * fade), (xc + cw + 0.0025, yc + 0.02 + 0.01 * (1 - fade))]
    x3, y3 = pts[-1]
    flare = smooth(0.55, 1.0, t)
    span = ys - y3
    ss = TOPS + [1 - COVE[0] / span, 1 - COVE[1] / span, 1.0]
    for s in ss:
        f = (1 - flare) * s * (1.35 - 0.35 * s) + flare * s ** 1.45
        pts.append((x3 + (hb - x3) * f, y3 + span * s))
    return pts


def stations(n):
    """station parameters t (0 transom .. 1 stem), crowded towards the bow where the lines turn"""
    u = np.linspace(0, 1, n + 1)
    return 1 - (1 - u) ** 1.25


def rake_shift(t, z):
    ys, yk = sheer(t), keel(t)
    return RAKE * smooth(0.70, 1.0, t) * max(0.0, (ys - z) / max(ys - yk, 1e-3)) ** 1.25


# ── the hull shell ──
NST = 46 if QUICK else 64
TS = stations(NST)
rows = []
for t in TS:
    hs = section(t)
    y0 = ZS - t * LEN
    row = [(-x, y0 + rake_shift(t, z), z) for x, z in reversed(hs[1:])] + [(x, y0 + rake_shift(t, z), z) for x, z in hs]
    rows.append(row)
NC = len(rows[0])
verts = [p for r in rows for p in r]
faces = []
for i in range(len(rows) - 1):
    for j in range(NC - 1):
        a = i * NC + j
        faces.append((a, a + 1, a + NC + 1, a + NC))
faces.append(tuple(range((len(rows) - 1) * NC, len(rows) * NC)))          # the stem: a narrow strip closes the bow
hull = kit.mesh_object('hull', verts, faces, gel)
kit.fix_normals(hull)

# the waterline and the boot stripe: cut the shell so the paint lines are crisp edges
bm = bmesh.new(); bm.from_mesh(hull.data)
for off in (0.0, 0.012, 0.052):
    co = Vector((0, 0, waterline(0) + off)); no = Vector((0, 0.05 / LEN, 1)).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
bm.to_mesh(hull.data); bm.free(); hull.data.update()


def hull_paint(c, n):
    t = tof(c.y)
    wl = waterline(c.y)
    if c.z < wl:
        return 'af'
    if wl + 0.012 < c.z < wl + 0.052:
        return 'boot'
    ys = sheer(t)
    if ys - COVE[0] - 0.002 < c.z < ys - COVE[1] + 0.002 and t < 0.985:
        return 'cove'
    return 'white'


kit.set_material(hull, antifoul, where=lambda c, n: hull_paint(c, n) == 'af')
kit.set_material(hull, navy_gel, where=lambda c, n: hull_paint(c, n) in ('boot', 'cove'))
kit.shade_smooth(hull, 32)
kit.bevel(hull, 0.003, angle=40)

hull_parts = [hull]
# spray rails on the forward topsides: a small strake that throws the bow wave down and out
for sx in (1, -1):
    pts, wid = [], []
    for t in np.linspace(0.50, 0.93, 22):
        hs = section(t); x3, y3 = hs[15]
        ys = sheer(t)
        z = y3 + (ys - y3) * 0.30
        f = (z - y3) / (ys - y3)
        # x on the topsides at that height
        xs_ = [p[0] for p in hs[15:]]; zs_ = [p[1] for p in hs[15:]]
        x = float(np.interp(z, zs_, xs_))
        y = ZS - t * LEN + rake_shift(t, z)
        pts.append((sx * (x + 0.004), y, z)); wid.append(0.004 + 0.012 * max(0.0, math.sin(math.pi * (t - 0.5) / 0.43)) ** 0.6)
    rail = kit.strap('spray_rail_%d' % sx, pts, wid, 0.014, mat=gel, width_axis=(sx, 0, -0.35), smooth=2)
    hull_parts.append(rail)

# ── the transom: a slab across the stern with the motor well notched into its top ──
NOTCH_W, NOTCH_Z = 0.30, 0.74
st0 = section(0.0)
outline = [(-x, z) for x, z in reversed(st0[1:])] + [(x, z) for x, z in st0]
ys0 = sheer(0)
top = [(st0[-1][0], ys0), (NOTCH_W + 0.05, ys0), (NOTCH_W, ys0 - 0.05), (NOTCH_W, NOTCH_Z + 0.03), (NOTCH_W - 0.03, NOTCH_Z),
       (-NOTCH_W + 0.03, NOTCH_Z), (-NOTCH_W, NOTCH_Z + 0.03), (-NOTCH_W, ys0 - 0.05), (-NOTCH_W - 0.05, ys0)]
# outline runs from the starboard sheer down round the keel to the port sheer; close it across the top (port -> starboard)
ring = outline + top[1:]
ring = [(x, z) for x, z in ring]
tr = kit.extrude('transom', [(x, z) for x, z in ring], 0.05, mat=gel)
tr.matrix_world = Matrix(((1, 0, 0, 0), (0, 0, -1, ZS), (0, 1, 0, 0), (0, 0, 0, 1)))   # outline (x, z) in the XZ plane, thickness towards -Y
kit.apply_transform(tr, location=True)
kit.fix_normals(tr)
kit.set_material(tr, antifoul, where=lambda c, n: c.z < waterline(ZS))
kit.bevel(tr, 0.006, angle=40)
hull_parts.append(tr)


# ───────────────────────── gunwales, liner, foredeck, sole ─────────────────────────
FORE_Y = -2.62                 # where the foredeck ends and the cockpit begins
AFT_Y = ZS - 0.05              # the inside face of the transom


def cap_section(t):
    hb = half_t(t); ys = sheer(t)
    return [(hb, ys), (hb - 0.006, ys + 0.011), (hb - 0.022, ys + 0.016), (hb - 0.085, ys + 0.013), (hb - 0.104, ys + 0.005),
            (hb - 0.114, ys - 0.012), (hb - 0.12, ys - 0.055), (hb - 0.132, DECK + 0.11), (hb - 0.142, DECK + 0.035),
            (hb - 0.156, DECK + 0.006), (hb - 0.172, DECK)]


liner = []
tl = [t for t in np.linspace(0, tof(FORE_Y), 40 if QUICK else 56)]
for sx in (1, -1):
    rows_ = []
    for t in tl:
        y = ZS - t * LEN
        if t == 0:
            y = AFT_Y
        rows_.append([(sx * x, y, z) for x, z in cap_section(tof(y))])
    nc = len(rows_[0])
    vs = [p for r in rows_ for p in r]
    fs = []
    for i in range(len(rows_) - 1):
        for j in range(nc - 1):
            a = i * nc + j
            fs.append((a, a + nc, a + nc + 1, a + 1) if sx < 0 else (a, a + 1, a + nc + 1, a + nc))   # facing into the cockpit
    o = kit.mesh_object('liner_%d' % sx, vs, fs, gel_liner)
    kit.shade_smooth(o, 40)
    liner.append(o)

# the cap across the transom, behind the stern bench
for sx in (1, -1):
    x0, x1 = NOTCH_W + 0.06, half(AFT_Y) - 0.10
    liner.append(kit.box('transom_cap_%d' % sx, (x1 - x0, 0.13, 0.04), (sx * (x0 + x1) / 2, ZS - 0.06, sheer(0) - 0.004), mat=gel_liner, bevel=0.012))

# foredeck: crowned, from sheer to sheer, from the stem back to the bow seat
fd_rows = []
tf = np.linspace(tof(FORE_Y), 0.995, 14)
for t in tf:
    hb, ys = half_t(t), sheer(t)
    y = ZS - t * LEN
    row = []
    for k in range(13):
        u = -1 + 2 * k / 12
        row.append((u * hb, y, ys + 0.012 + 0.035 * (1 - u * u)))
    fd_rows.append(row)
nc = 13
fd = kit.mesh_object('foredeck', [p for r in fd_rows for p in r],
                     [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(len(fd_rows) - 1) for j in range(nc - 1)], gel)
kit.fix_normals(fd); kit.shade_smooth(fd, 50)
# its aft face down to the bow seat
hbF, ysF = half(FORE_Y), sheer(tof(FORE_Y))
BOWSEAT = DECK + 0.40
bulk = kit.box('fore_bulkhead', (2 * (hbF - 0.12), 0.04, ysF + 0.04 - BOWSEAT), (0, FORE_Y + 0.02, (ysF + 0.04 + BOWSEAT) / 2), mat=gel_liner, bevel=0.012)
liner += [fd, bulk]

# the cockpit sole: a moulded deck with a smooth margin, non-skid panels, a fish-box hatch and two drains
sole_out = []
ys_list = np.linspace(FORE_Y, AFT_Y, 30)
for y in ys_list:
    sole_out.append((half(y) - 0.171, y))
sole_poly = [(x, y) for x, y in sole_out] + [(-x, y) for x, y in reversed(sole_out)]
HATCH = (-2.08, -1.62, 0.30)        # fish box: y from, y to, half width
hatch_hole = [(-HATCH[2], HATCH[0]), (HATCH[2], HATCH[0]), (HATCH[2], HATCH[1]), (-HATCH[2], HATCH[1])]
sole = kit.extrude('sole', [(x, y) for x, y in reversed(sole_poly)], 0.03, mat=gel_liner, loc=(0, 0, DECK - 0.03), holes=[hatch_hole])
kit.fix_normals(sole)
liner.append(sole)


def inset_poly(y0, y1, inset, n=10):
    side = [(half(y) - 0.171 - inset, y) for y in np.linspace(y0, y1, n)]
    return [(-x, y) for x, y in side] + [(x, y) for x, y in reversed(side)]


panels = []
p1 = inset_poly(FORE_Y + 0.42 + 0.06, -1.05, 0.06)
panels.append(kit.extrude('nonskid_fwd', p1, 0.0016, mat=nonskid, loc=(0, 0, DECK), holes=[[(-HATCH[2] - 0.05, HATCH[0] - 0.05), (-HATCH[2] - 0.05, HATCH[1] + 0.05), (HATCH[2] + 0.05, HATCH[1] + 0.05), (HATCH[2] + 0.05, HATCH[0] - 0.05)]]))
panels.append(kit.extrude('nonskid_mid', inset_poly(-1.0, 1.92, 0.06, 14), 0.0016, mat=nonskid, loc=(0, 0, DECK)))
for o in panels:
    kit.fix_normals(o)
    kit.bevel(o, 0.0012, angle=50)

# fish-box hatch: a lid in a gasketed gutter, a flush lift ring
hy0, hy1, hw = HATCH
gutter = kit.box('hatch_gutter', (2 * hw, hy1 - hy0, 0.03), (0, (hy0 + hy1) / 2, DECK - 0.03), mat=rubber)
lid = kit.box('hatch_lid', (2 * hw - 0.012, hy1 - hy0 - 0.012, 0.02), (0, (hy0 + hy1) / 2, DECK - 0.0095), mat=gel_liner, bevel=0.006)
lid_ns = kit.extrude('hatch_nonskid', [(-hw + 0.05, hy0 + 0.05), (hw - 0.05, hy0 + 0.05), (hw - 0.05, hy1 - 0.05), (-hw + 0.05, hy1 - 0.05)], 0.0016, mat=nonskid, loc=(0, 0, DECK + 0.0005))
ringcup = kit.cylinder('hatch_ring_cup', 0.032, 0.006, (0, hy0 + 0.07, DECK + 0.0015), mat=stainless, verts=20, bevel=0.002)
ringpull = kit.tube('hatch_ring', [(0.02 * math.cos(a), hy0 + 0.07 + 0.02 * math.sin(a), DECK + 0.005) for a in np.linspace(0, TAU, 13)[:-1]], 0.003, mat=stainless, verts=6, closed=True)
deck_bits = [gutter, lid, lid_ns, ringcup, ringpull]
kit.bevel(lid_ns, 0.001, angle=50)
# deck drains at the aft corners: a stainless grate over the scupper
drains = []
for sx in (1, -1):
    dx = sx * (half(1.96) - 0.32)
    drains.append(kit.cylinder('drain_rim_%d' % sx, 0.045, 0.005, (dx, 1.96, DECK + 0.0015), mat=stainless, verts=20, bevel=0.0015))
    drains.append(kit.cylinder('drain_hole_%d' % sx, 0.036, 0.004, (dx, 1.96, DECK + 0.0035), mat=black, verts=16))
    for k in range(-2, 3):
        drains.append(kit.box('drain_bar_%d_%d' % (sx, k), (0.07 - abs(k) * 0.012, 0.005, 0.003), (dx, 1.96 + k * 0.013, DECK + 0.0055), mat=stainless))
deck_bits += drains

# ───────────────────────── the rub rail ─────────────────────────
rub = []
for sx in (1, -1):
    pts = []
    for t in np.linspace(0.0, 0.985, 50):
        hb, ys = half_t(t), sheer(t)
        pts.append((sx * (hb + 0.010), ZS - t * LEN, ys - 0.012))
    # round the stern corner onto the transom
    pts = [(sx * (half_t(0) - 0.06), ZS + 0.014, sheer(0) - 0.012)] + pts
    rub.append(kit.tube('rubrail_%d' % sx, pts, 0.019, mat=rubrail, verts=10, squash=(1.0, 0.55), smooth=2))
    rub.append(kit.tube('rubrail_insert_%d' % sx, [(p[0] + sx * 0.0105, p[1], p[2]) for p in pts], 0.0055, mat=stainless, verts=6, smooth=2))
last = rows[-1]
stem_pts = [(0.0, p[1] - 0.004, p[2]) for p in last[NC // 2 + 1:][::-1] if p[2] > keel(1) + 0.02][::2]
stem_pts = [(0.0, ZB - 0.004, sheer(1) + 0.03)] + stem_pts[::-1]
stem_pts = sorted(stem_pts, key=lambda p: -p[2])
stem_band = kit.tube('stem_band', stem_pts, 0.011, mat=stainless, verts=8, squash=(0.45, 1.0), smooth=2)
rub.append(stem_band)
for sx in (1, -1):
    rub.append(kit.tube('transom_rub_%d' % sx, [(sx * (half_t(0) - 0.06), ZS + 0.014, sheer(0) - 0.012), (sx * (NOTCH_W + 0.06), ZS + 0.014, sheer(0) - 0.012)], 0.016, mat=rubrail, verts=8, squash=(0.55, 1.0)))


# ───────────────────────── small helpers ─────────────────────────
def rrect(cx, cy, hx, hy, r, n=4):
    """rounded rectangle outline, counter-clockwise"""
    out = []
    for (qx, qy, a0) in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a)))
    return out


def loft_rings(name, rings, mat, cap_top=True, cap_bottom=False):
    """join outline rings (lists of 3D points, same count) into a closed-sided shell"""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs = []
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
    if cap_top:
        fs.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    if cap_bottom:
        fs.append(tuple(reversed(range(n))))
    o = kit.mesh_object(name, vs, fs, mat)
    kit.fix_normals(o)
    return o


def cushion(name, cx, cy, z0, hx, hy, h, r=0.04, mat=vinyl, piping=True):
    """an upholstered cushion: a soft rounded slab with a welt (piping) round its top edge"""
    rings = []
    for k, (zz, sc) in enumerate(((z0, 0.985), (z0 + h * 0.15, 1.0), (z0 + h * 0.85, 1.0), (z0 + h, 0.97))):
        rings.append([(x, y, zz) for x, y in rrect(cx, cy, hx * sc, hy * sc, r * sc, 3)])
    o = loft_rings(name, rings, mat)
    kit.deform(o, lambda P: P + np.array([0, 0, 1.0])[None, :] * (0.008 * np.clip(1 - ((P[:, 0] - cx) / hx) ** 2, 0, 1) * np.clip(1 - ((P[:, 1] - cy) / hy) ** 2, 0, 1) * (P[:, 2] > z0 + h * 0.9))[:, None])
    kit.bevel(o, 0.006, angle=35)
    out = [o]
    if piping:
        pts = [(x, y, z0 + h * 0.86) for x, y in rrect(cx, cy, hx + 0.002, hy + 0.002, r, 3)]
        out.append(kit.tube(name + '_welt', pts, 0.005, mat=vinyl_navy, verts=6, closed=True))
    return out


# ───────────────────────── the console ─────────────────────────
CON = dict(yf=-0.88, yb=-0.12, w=0.43)
console = []


def con_ring(h):
    """plan outline of the console at height h above the sole"""
    yf = -0.88 + 0.05 * smooth(0, 0.80, h) + 0.13 * smooth(0.80, 0.99, h) ** 1.6
    yb = -0.12 - 0.20 * smooth(0.60, 0.99, h) ** 0.9
    w = 0.43 - 0.012 * h - 0.02 * smooth(0.85, 0.99, h)
    r = 0.07
    return [(x, y, DECK + h) for x, y in rrect(0, (yf + yb) / 2, w, (yb - yf) / 2, r, 4)]


hs_ = [0.0, 0.03, 0.3, 0.55, 0.62, 0.70, 0.78, 0.86, 0.92, 0.96, 0.985, 1.0]
con_body = loft_rings('console', [con_ring(h) for h in hs_], gel_liner)
kit.shade_smooth(con_body, 40)
console.append(con_body)
CON_TOP = DECK + 1.0


def dash_point(u, h, out=0.0):
    """a point on the sloping dash: u across (Blender X), h height above the sole; out = distance off it"""
    yb0 = -0.12 - 0.20 * smooth(0.60, 0.99, h) ** 0.9
    hh = 0.004
    yb1 = -0.12 - 0.20 * smooth(0.60, 0.99, h + hh) ** 0.9
    ny, nz = -(hh), -(yb1 - yb0)                    # outward normal of the slope in (y, z): aft and up
    L_ = math.hypot(ny, nz); ny, nz = -ny / L_, -nz / L_
    ny, nz = abs(ny), abs(nz)
    return Vector((u, yb0 + ny * out, DECK + h + nz * out)), Vector((0, ny, nz))


# console door on the front face
door_h0, door_h1 = 0.12, 0.60
door_pts = []
for h in (door_h0, door_h1):
    yf = -0.88 + 0.05 * smooth(0, 0.80, h)
    door_pts.append(yf)
door = kit.box('console_door', (0.40, 0.022, door_h1 - door_h0), (0, (door_pts[0] + door_pts[1]) / 2 - 0.004, DECK + (door_h0 + door_h1) / 2), rot=(math.atan2(door_pts[1] - door_pts[0], door_h1 - door_h0), 0, 0), mat=gel_liner, bevel=0.008)
door_gap = kit.box('console_door_gap', (0.412, 0.014, door_h1 - door_h0 + 0.012), (0, (door_pts[0] + door_pts[1]) / 2 + 0.0, DECK + (door_h0 + door_h1) / 2), rot=(math.atan2(door_pts[1] - door_pts[0], door_h1 - door_h0), 0, 0), mat=black)
latch = kit.box('console_latch', (0.05, 0.012, 0.022), (0.14, door_pts[0] + (door_pts[1] - door_pts[0]) * 0.5 - 0.016, DECK + 0.36), mat=stainless, bevel=0.003)
console += [door, door_gap, latch]
for k, h in enumerate((0.18, 0.54)):
    console.append(kit.box('door_hinge_%d' % k, (0.012, 0.016, 0.05), (-0.205, -0.88 + 0.05 * smooth(0, 0.8, h) - 0.012, DECK + h), mat=stainless, bevel=0.003))

# grab handles on the console sides, a foot rest at the helm
for sx in (1, -1):
    console.append(kit.tube('con_grab_%d' % sx, [(sx * 0.405, -0.74, DECK + 0.78), (sx * 0.455, -0.70, DECK + 0.78), (sx * 0.46, -0.50, DECK + 0.80), (sx * 0.455, -0.30, DECK + 0.82), (sx * 0.405, -0.26, DECK + 0.82)], 0.012, mat=stainless, verts=8, smooth=2))
console.append(kit.tube('footrest', [(0.30, -0.12, DECK + 0.16), (0.30, -0.02, DECK + 0.16), (-0.30, -0.02, DECK + 0.16), (-0.30, -0.12, DECK + 0.16)], 0.012, mat=stainless, verts=8))

# windscreen: tinted acrylic wrapped round the console top, an aluminium frame and a grab rail on top
ws_base, ws_top = [], []
WS_H = 0.42
for k in range(17):
    a = -1 + 2 * k / 16
    # the base follows the console top's front and sides
    x = 0.40 * math.sin(a * 1.28) / math.sin(1.28)
    yb_ = -0.735 + 0.42 * (1 - math.cos(a * 1.28)) / (1 - math.cos(1.28))
    ws_base.append((x, yb_, CON_TOP - 0.006))
    ws_top.append((x * 0.97, yb_ + 0.26 - 0.08 * abs(a) ** 2, CON_TOP + WS_H - 0.05 * abs(a) ** 2.5))
wsv = ws_base + ws_top
wsf = [(i, i + 1, 17 + i + 1, 17 + i) for i in range(16)]
screen = kit.mesh_object('windscreen', wsv, wsf, glass)
kit.solidify(screen, 0.006)
kit.shade_smooth(screen, 50)
ws_frame = kit.tube('ws_frame_top', ws_top, 0.011, mat=alu, verts=8, smooth=2)
ws_grab = kit.tube('ws_grab', [(p[0] * 1.02, p[1] + 0.04, p[2] + 0.05) for p in ws_top[2:-2]], 0.0125, mat=stainless, verts=8, smooth=2)
ws_posts = [kit.tube('ws_post_%d' % s, [(p[0] * 1.02, p[1] + 0.04, p[2] + 0.05), (p[0], p[1], p[2])], 0.009, mat=stainless, verts=6) for s, p in ((0, ws_top[2]), (1, ws_top[8]), (2, ws_top[-3]))]
ws_side = [kit.tube('ws_frame_side_%d' % s, [ws_base[i], ws_top[i]], 0.010, mat=alu, verts=8) for s, i in ((0, 0), (1, 16))]
ws_base_trim = kit.tube('ws_base_trim', ws_base, 0.008, mat=black, verts=6, smooth=2)
console += [ws_frame, ws_grab, ws_base_trim] + ws_posts + ws_side

# compass on top behind the screen
console.append(kit.cylinder('compass_base', 0.055, 0.03, (0, -0.50, CON_TOP + 0.012), mat=black, verts=20, bevel=0.006))
console.append(kit.sphere('compass_dome', 0.05, (0, -0.50, CON_TOP + 0.03), mat=kit.material('compass_glass', '#16191c', rough=0.08), segments=18, rings=8, scale=(1, 1, 0.7)))

# the dash: chart display, two gauges, a switch panel, the key
dash = []
mfd_c, mfd_n = dash_point(0.13, 0.88, 0.006)
mfd_rot = (math.atan2(mfd_n.y, mfd_n.z) * -1 + 0.0, 0, 0)
# a plane facing the dash normal: build in local coordinates then rotate
def dash_plate(name, u, h, w, hh, depth, mat, bevel=0.004, out=0.0):
    c, n = dash_point(u, h, out + depth / 2)
    ang = math.atan2(n.y, n.z)            # tilt about X from facing up (+Z) towards aft (+Y)
    o = kit.box(name, (w, hh, depth), (0, 0, 0), mat=mat, bevel=bevel)
    o.rotation_euler = (-ang + math.pi / 2 - math.pi / 2, 0, 0)
    # the box's thin axis is Z: turn it so Z points along n
    q = Vector((0, 0, 1)).rotation_difference(n)
    o.rotation_euler = q.to_euler()
    o.location = c
    kit.apply_transform(o, location=True)
    return o


dash.append(dash_plate('mfd_bezel', 0.13, 0.875, 0.27, 0.18, 0.022, black, bevel=0.006))
dash.append(dash_plate('mfd_screen', 0.13, 0.88, 0.225, 0.135, 0.0025, None, bevel=0.0, out=0.022))
for k, u in enumerate((-0.27, -0.13)):
    dash.append(dash_plate('gauge_bezel_%d' % k, u, 0.90, 0.098, 0.098, 0.012, chrome, bevel=0.004))
    dash.append(dash_plate('gauge_face_%d' % k, u, 0.90, 0.084, 0.084, 0.002, None, bevel=0.0, out=0.012))
dash.append(dash_plate('switch_panel', 0.13, 0.70, 0.26, 0.07, 0.008, black, bevel=0.003))
for k in range(6):
    dash.append(dash_plate('switch_%d' % k, 0.03 + k * 0.04, 0.70, 0.016, 0.03, 0.006, grey_pl, bevel=0.002, out=0.008))
dash.append(dash_plate('key_bezel', -0.30, 0.72, 0.04, 0.04, 0.008, chrome, bevel=0.003))
console += dash

# the helm: a tilt helm on the dash, a stainless wheel with a spinner knob
HUB_C, HUB_N = dash_point(-0.12, 0.72, 0.11)
helm_base_c, _ = dash_point(-0.12, 0.72, 0.0)
console.append(kit.tube('helm_column', [tuple(helm_base_c), tuple(HUB_C - HUB_N * 0.03)], [0.05, 0.036], mat=black, verts=16))
console.append(kit.cylinder('helm_bezel', 0.065, 0.012, tuple(helm_base_c + HUB_N * 0.004), rot=Vector((0, 0, 1)).rotation_difference(HUB_N).to_euler(), mat=black, verts=24, bevel=0.003))
wheel = []
WR = 0.175
rim = kit.tube('wheel_rim', [(WR * math.cos(a), WR * math.sin(a), 0) for a in np.linspace(0, TAU, 33)[:-1]], 0.012, mat=stainless, verts=10, closed=True)
grip = kit.tube('wheel_grip', [((WR) * math.cos(a), (WR) * math.sin(a), 0) for a in np.linspace(0.3, TAU - 0.3, 27)], 0.0145, mat=kit.material('wheel_grip', '#202224', rough=0.55, detail='grunge', detail_strength=0.4), verts=10, smooth=1)
wheel += [rim, grip]
for k in range(5):
    a = math.pi / 2 + k * TAU / 5
    wheel.append(kit.tube('spoke_%d' % k, [(0.03 * math.cos(a), 0.03 * math.sin(a), 0.035), (0.10 * math.cos(a), 0.10 * math.sin(a), 0.012), ((WR - 0.008) * math.cos(a), (WR - 0.008) * math.sin(a), 0)], 0.0075, mat=stainless, verts=8, smooth=2))
wheel.append(kit.lathe('wheel_hub', [(0, 0.06), (0.028, 0.058), (0.036, 0.045), (0.04, 0.02), (0.034, 0.0), (0.0, 0.0)], steps=20, mat=stainless))
wheel.append(kit.cylinder('wheel_cap', 0.024, 0.006, (0, 0, 0.063), mat=black, verts=16, bevel=0.002))
knob_a = math.pi / 2 + TAU / 10
wheel.append(kit.tube('wheel_knob', [((WR) * math.cos(knob_a), WR * math.sin(knob_a), 0.0), ((WR) * math.cos(knob_a), WR * math.sin(knob_a), 0.075)], [0.009, 0.016], mat=black, verts=12))
# stand the wheel on its axle
wq = Vector((0, 0, 1)).rotation_difference(HUB_N)
for o in wheel:
    o.matrix_world = Matrix.Translation(HUB_C) @ wq.to_matrix().to_4x4() @ o.matrix_world
    kit.apply_transform(o, location=True)

# the throttle: a side-mount binnacle on the starboard side of the console, the lever pivots fore and aft
TH_P = Vector((-0.455, -0.36, DECK + 0.80))
binn = kit.box('binnacle', (0.05, 0.13, 0.10), (TH_P.x + 0.012, TH_P.y, TH_P.z - 0.02), mat=black, bevel=0.012)
console.append(binn)
console.append(kit.cylinder('binnacle_hub', 0.038, 0.03, (TH_P.x - 0.012, TH_P.y, TH_P.z), axis='x', mat=black, verts=20, bevel=0.004))
throttle = [kit.tube('throttle_arm', [(TH_P.x - 0.03, TH_P.y, TH_P.z), (TH_P.x - 0.03, TH_P.y + 0.01, TH_P.z + 0.10), (TH_P.x - 0.03, TH_P.y + 0.025, TH_P.z + 0.17)], 0.008, mat=stainless, verts=8, smooth=2),
            kit.tube('throttle_grip', [(TH_P.x - 0.03, TH_P.y + 0.025, TH_P.z + 0.16), (TH_P.x - 0.09, TH_P.y + 0.03, TH_P.z + 0.175)], 0.014, mat=black, verts=12)]
throttle.append(kit.cylinder('throttle_trim_btn', 0.006, 0.006, (TH_P.x - 0.09, TH_P.y + 0.03, TH_P.z + 0.19), mat=grey_pl, verts=8))


# ───────────────────────── seats: cooler, leaning post, bow seat, stern bench ─────────────────────────
seats = []
# cooler in front of the console, strapped to the sole, with a cushion on its lid
CO = dict(y0=-1.47, y1=-1.03, hx=0.37)
cy_ = (CO['y0'] + CO['y1']) / 2
cooler = loft_rings('cooler', [[(x, y, DECK + z) for x, y in rrect(0, cy_, CO['hx'] - 0.01 * (1 - z / 0.4), (CO['y1'] - CO['y0']) / 2 - 0.01 * (1 - z / 0.4), 0.05, 3)] for z in (0.0, 0.02, 0.33)], cooler_pl)
kit.bevel(cooler, 0.006, angle=35)
clid = loft_rings('cooler_lid', [[(x, y, DECK + z) for x, y in rrect(0, cy_, CO['hx'] + 0.006, (CO['y1'] - CO['y0']) / 2 + 0.006, 0.055, 3)] for z in (0.335, 0.40)], cooler_pl)
kit.bevel(clid, 0.008, angle=35)
seats += [cooler, clid]
seats += cushion('cooler_cushion', 0, cy_, DECK + 0.40, CO['hx'] - 0.005, (CO['y1'] - CO['y0']) / 2 - 0.005, 0.11, r=0.05)
for sx in (1, -1):
    seats.append(kit.box('cooler_latch_%d' % sx, (0.045, 0.018, 0.07), (sx * 0.2, CO['y0'] - 0.006, DECK + 0.33), mat=rubber, bevel=0.005))
    seats.append(kit.tube('cooler_handle_%d' % sx, [(sx * (CO['hx'] + 0.0), cy_ - 0.09, DECK + 0.30), (sx * (CO['hx'] + 0.03), cy_ - 0.07, DECK + 0.25), (sx * (CO['hx'] + 0.035), cy_, DECK + 0.235), (sx * (CO['hx'] + 0.03), cy_ + 0.07, DECK + 0.25), (sx * (CO['hx'] + 0.0), cy_ + 0.09, DECK + 0.30)], 0.006, mat=rope, verts=6, smooth=3))
    seats.append(kit.tube('cooler_grip_%d' % sx, [(sx * (CO['hx'] + 0.035), cy_ - 0.04, DECK + 0.236), (sx * (CO['hx'] + 0.035), cy_ + 0.04, DECK + 0.236)], 0.013, mat=black, verts=10))
    seats.append(kit.box('cooler_strap_%d' % sx, (0.04, 0.5, 0.003), (sx * 0.24, cy_, DECK + 0.0015), mat=black))

# leaning post: a tackle station under a padded seat and backrest on an aluminium tube frame, rod holders behind
LP = dict(y0=0.60, y1=1.04, hx=0.40)
lpc = (LP['y0'] + LP['y1']) / 2
tackle = loft_rings('tackle_box', [[(x, y, DECK + z) for x, y in rrect(0, lpc + 0.02, 0.34, 0.19, 0.03, 3)] for z in (0.0, 0.42)], white_pl)
kit.bevel(tackle, 0.006, angle=35)
seats.append(tackle)
for k in range(3):
    zc = DECK + 0.08 + k * 0.12
    seats.append(kit.box('drawer_%d' % k, (0.56, 0.012, 0.10), (0, lpc + 0.02 - 0.19 - 0.005, zc + 0.01), mat=grey_pl, bevel=0.004))
    seats.append(kit.box('drawer_pull_%d' % k, (0.12, 0.014, 0.016), (0, lpc + 0.02 - 0.19 - 0.016, zc + 0.04), mat=black, bevel=0.004))
lp_frame = []
for sx in (1, -1):
    x = sx * 0.33
    lp_frame.append(kit.tube('lp_side_%d' % sx, [(x, LP['y0'] + 0.04, DECK + 0.42), (x, LP['y0'] + 0.04, DECK + 0.72), (x, LP['y1'] - 0.06, DECK + 0.76), (x, LP['y1'] - 0.03, DECK + 1.10), (x * 0.92, LP['y1'] - 0.03, DECK + 1.16)], 0.016, mat=alu, verts=10, smooth=2))
    lp_frame.append(kit.tube('lp_leg_%d' % sx, [(x, LP['y1'] - 0.06, DECK + 0.42), (x, LP['y1'] - 0.06, DECK + 0.76)], 0.016, mat=alu, verts=10))
lp_frame.append(kit.tube('lp_top_rail', [(0.33 * 0.92, LP['y1'] - 0.03, DECK + 1.16), (0.0, LP['y1'] - 0.025, DECK + 1.175), (-0.33 * 0.92, LP['y1'] - 0.03, DECK + 1.16)], 0.016, mat=alu, verts=10, smooth=2))
seats += lp_frame
seats += cushion('lp_seat', 0, LP['y0'] + 0.22, DECK + 0.72, 0.36, 0.16, 0.09, r=0.05)
back = cushion('lp_back', 0, LP['y1'] - 0.075, DECK + 0.84, 0.35, 0.03, 0.24, r=0.025, piping=False)
seats += back
for k, x in enumerate((-0.24, -0.08, 0.08, 0.24)):
    seats.append(kit.tube('lp_rodholder_%d' % k, [(x, LP['y1'] - 0.0, DECK + 0.62), (x, LP['y1'] + 0.07, DECK + 1.02)], 0.022, mat=white_pl, verts=12, caps=False))
    seats.append(kit.tube('lp_rodrim_%d' % k, [(x, LP['y1'] + 0.07, DECK + 1.02), (x, LP['y1'] + 0.072, DECK + 1.03)], 0.025, mat=alu, verts=12))

# bow seat: a moulded locker across the forward cockpit with a cushion
BS = dict(y0=FORE_Y + 0.02, y1=-2.20)
bs_poly = [(-(half(y) - 0.15), y) for y in np.linspace(BS['y0'], BS['y1'], 6)] + [((half(y) - 0.15), y) for y in np.linspace(BS['y1'], BS['y0'], 6)]
bowseat = kit.extrude('bow_seat', bs_poly, BOWSEAT - DECK, mat=gel_liner, loc=(0, 0, DECK))
kit.fix_normals(bowseat); kit.bevel(bowseat, 0.012, angle=35)
seats.append(bowseat)
bsy = (BS['y0'] + BS['y1']) / 2
seats += cushion('bow_cushion', 0, bsy + 0.01, BOWSEAT, half(BS['y1']) - 0.21, (BS['y1'] - BS['y0']) / 2 - 0.03, 0.08, r=0.05)

# stern bench: moulded into the liner against the transom, a seat cushion and a backrest on stainless arms
SB = dict(y0=2.04, h=0.42)
sb_poly = [(-(half(y) - 0.15), y) for y in np.linspace(SB['y0'], AFT_Y, 5)] + [((half(y) - 0.15), y) for y in np.linspace(AFT_Y, SB['y0'], 5)]
bench = kit.extrude('stern_bench', sb_poly, SB['h'], mat=gel_liner, loc=(0, 0, DECK))
kit.fix_normals(bench); kit.bevel(bench, 0.012, angle=35)
seats.append(bench)
seats += cushion('stern_cushion', 0, (SB['y0'] + 2.62) / 2, DECK + SB['h'], half(2.3) - 0.22, (2.62 - SB['y0']) / 2 - 0.02, 0.08, r=0.05)
sb_back = cushion('stern_back_l', 0.52, 2.675, sheer(0) + 0.05, 0.30, 0.028, 0.19, r=0.025, piping=False) + \
    cushion('stern_back_r', -0.52, 2.675, sheer(0) + 0.05, 0.30, 0.028, 0.19, r=0.025, piping=False)
for o in sb_back:
    piv = Vector((0, 2.675, sheer(0) + 0.05))
    o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(-0.14, 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
    kit.apply_transform(o, location=True)
seats += sb_back
for sx in (1, -1):
    for x in (0.34, 0.70):
        seats.append(kit.tube('stern_back_arm_%d_%d' % (sx, int(x * 100)), [(sx * x, 2.70, sheer(0) - 0.002), (sx * x, 2.712, sheer(0) + 0.08), (sx * x, 2.72, sheer(0) + 0.18)], 0.009, mat=stainless, verts=8, smooth=2))
# the splash-well opening in the bench back where the rigging comes in
seats.append(kit.cylinder('rigging_grommet', 0.045, 0.012, (0.0, AFT_Y - 0.002, DECK + 0.30), axis='y', mat=rubber, verts=16, bevel=0.003))


# ───────────────────────── the T-top ─────────────────────────
TT = dict(x=0.62, y0=-0.58, y1=1.18, z=2.42)
ttop = []
legs = []
for sx in (1, -1):
    for k, (yb, yt) in enumerate(((-0.78, TT['y0'] + 0.10), (-0.22, TT['y1'] - 0.08))):
        base = (sx * 0.47, yb, DECK)
        p = [base, (sx * 0.47, yb, DECK + 0.6), (sx * 0.50, yb + (yt - yb) * 0.15, DECK + 1.05), (sx * 0.58, yb + (yt - yb) * 0.6, TT['z'] - 0.35), (sx * TT['x'], yt, TT['z'] - 0.02)]
        legs.append(kit.tube('ttop_leg_%d_%d' % (sx, k), p, 0.0254, mat=alu, verts=12, smooth=3))
        legs.append(kit.cylinder('ttop_foot_%d_%d' % (sx, k), 0.055, 0.012, (sx * 0.47, yb, DECK + 0.006), mat=alu, verts=16, bevel=0.003))
        for a in range(4):
            aa = a * TAU / 4 + 0.4
            legs.append(kit.rivet('ttop_foot_bolt_%d_%d_%d' % (sx, k, a), (sx * 0.47 + 0.04 * math.cos(aa), yb + 0.04 * math.sin(aa), DECK + 0.012), (0, 0, 1), 0.006, mat=stainless, segments=6))
    # side braces between the legs
    legs.append(kit.tube('ttop_brace_%d' % sx, [(sx * 0.47, -0.78, DECK + 0.52), (sx * 0.47, -0.22, DECK + 0.52)], 0.019, mat=alu, verts=10))
    legs.append(kit.tube('ttop_brace2_%d' % sx, [(sx * 0.50, -0.69, DECK + 1.05), (sx * 0.50, -0.07, DECK + 1.05)], 0.019, mat=alu, verts=10))
# the top frame: a rounded rectangle of tube
frame = [(x, y, TT['z']) for x, y in rrect(0, (TT['y0'] + TT['y1']) / 2, TT['x'], (TT['y1'] - TT['y0']) / 2, 0.16, 5)]
ttop_frame = kit.tube('ttop_frame', frame, 0.0254, mat=alu, verts=12, closed=True)
ttop += legs + [ttop_frame]
for k, y in enumerate((-0.02, 0.58)):
    ttop.append(kit.tube('ttop_bow_%d' % k, [(TT['x'], y, TT['z']), (0, y, TT['z'] + 0.07), (-TT['x'], y, TT['z'])], 0.016, mat=alu, verts=10, smooth=3))
# welds: a bead where each leg meets the frame
welds = []
for sx in (1, -1):
    for yt in (TT['y0'] + 0.10, TT['y1'] - 0.08):
        welds.append(kit.tube('weld_%d_%d' % (sx, int(yt * 100)), [(sx * TT['x'] + 0.034 * math.cos(a) * 0.8, yt + 0.034 * math.sin(a), TT['z'] - 0.022) for a in np.linspace(0, TAU, 13)[:-1]], 0.006, mat=alu, verts=6, closed=True))
ttop += welds


# the canvas: stretched over the frame, a little crown and a slight sag between the bows, hems wrapped round the tube
def canvas_fn(u, v):
    x = (u * 2 - 1) * (TT['x'] + 0.03)
    y = TT['y0'] - 0.03 + v * (TT['y1'] - TT['y0'] + 0.06)
    # rounded corners of the frame: pull the corners in
    ex = np.abs(u * 2 - 1); ey = np.abs(v * 2 - 1)
    corner = np.clip((ex - 0.74) / 0.26, 0, 1) * np.clip((ey - 0.80) / 0.20, 0, 1)
    x = x * (1 - 0.10 * corner ** 1.5); y = (y - (TT['y0'] + TT['y1']) / 2) * (1 - 0.06 * corner ** 1.5) + (TT['y0'] + TT['y1']) / 2
    crown = 0.07 * (1 - (u * 2 - 1) ** 2)
    sag = -0.012 * np.sin(np.pi * np.clip(v / 0.33, 0, 1)) ** 2 * (v < 0.33) - 0.012 * np.sin(np.pi * np.clip((v - 0.33) / 0.33, 0, 1)) ** 2 * ((v >= 0.33) & (v < 0.66)) - 0.012 * np.sin(np.pi * np.clip((v - 0.66) / 0.34, 0, 1)) ** 2 * (v >= 0.66)
    z = TT['z'] + 0.027 + crown + sag * (1 - (u * 2 - 1) ** 2)
    return x, y, z


cv = kit.surface('ttop_canvas', canvas_fn, 16, 24, mat=canvas)
kit.rim(cv, 0.06)
ttop.append(cv)
hem_pts = [(x * 1.045, (y - (TT['y0'] + TT['y1']) / 2) * 1.02 + (TT['y0'] + TT['y1']) / 2, TT['z'] - 0.015) for x, y, _ in frame]
hem = kit.tube('ttop_hem', hem_pts, 0.012, mat=canvas, verts=8, closed=True, squash=(0.6, 1.0))
ttop.append(hem)
# stitching: a running seam along the hem, small dashes of pale thread
stitches = []
P_ = np.array(hem_pts + [hem_pts[0]])
seg = np.linalg.norm(np.diff(P_, axis=0), axis=1); arc = np.concatenate([[0], np.cumsum(seg)])
nst = int(arc[-1] / 0.035)
st_pts = []
for k in range(nst):
    s = k * 0.035
    i = min(np.searchsorted(arc, s) - 1, len(seg) - 1); f = (s - arc[i]) / max(seg[i], 1e-6)
    p = P_[i] + (P_[i + 1] - P_[i]) * f
    d = (P_[i + 1] - P_[i]) / max(seg[i], 1e-6)
    out = np.array([p[0], p[1] - (TT['y0'] + TT['y1']) / 2, 0]); out /= max(np.linalg.norm(out), 1e-6)
    q = p + out * 0.0122 + np.array([0, 0, 0.026])
    st_pts.append((q - d * 0.009, q + d * 0.009))
sv, sf = [], []
for a, b in st_pts:
    n0 = len(sv)
    sv += [tuple(a + [0, 0, -0.0012]), tuple(b + [0, 0, -0.0012]), tuple(b + [0, 0, 0.0012]), tuple(a + [0, 0, 0.0012])]
    sf.append((n0, n0 + 1, n0 + 2, n0 + 3))
stitch = kit.mesh_object('ttop_stitches', sv, sf, thread)
kit.uv_box(stitch)
ttop.append(stitch)
# under the canvas: a spreader light, an electronics box, the VHF antenna on its ratchet mount at the forward corner
ttop.append(kit.box('ttop_box', (0.40, 0.30, 0.09), (0, 0.24, TT['z'] - 0.035), mat=black, bevel=0.012))
ttop.append(kit.box('ttop_light', (0.16, 0.05, 0.02), (0, 1.10, TT['z'] - 0.02), mat=white_pl, bevel=0.006))
ant_base = (TT['x'] - 0.04, TT['y0'] + 0.22, TT['z'] + 0.05)
ttop.append(kit.box('ant_mount', (0.05, 0.06, 0.05), ant_base, mat=stainless, bevel=0.008))
ttop.append(kit.tube('antenna', [(ant_base[0], ant_base[1], ant_base[2] + 0.02), (ant_base[0], ant_base[1] + 0.04, ant_base[2] + 0.6), (ant_base[0], ant_base[1] + 0.10, ant_base[2] + 2.2)],
                     [0.014, 0.009, 0.004], mat=white_pl, verts=8, smooth=2))
LANTERN_HOOK = (0, TT['y1'] - 0.0, TT['z'] - 0.0)


# ───────────────────────── fittings: bow rail, cleats, rod holders, lights, ladder ─────────────────────────
fit = []
fit_pts = []                   # where fittings are fastened (rust stains run down from them)


def cleat(name, loc, length, yaw=0.0, z_n=(0, 0, 1)):
    L2 = length / 2
    parts = [kit.box(name + '_base', (0.032, length * 0.45, 0.012), (0, 0, 0.006), mat=stainless, bevel=0.005)]
    parts.append(kit.tube(name + '_horns', [(0, -L2, 0.026), (0, -L2 * 0.6, 0.034), (0, -L2 * 0.25, 0.030), (0, 0, 0.028), (0, L2 * 0.25, 0.030), (0, L2 * 0.6, 0.034), (0, L2, 0.026)], [0.007, 0.010, 0.011, 0.011, 0.011, 0.010, 0.007], mat=stainless, verts=10, smooth=2))
    for s in (-1, 1):
        parts.append(kit.tube(name + '_leg_%d' % s, [(0, s * L2 * 0.2, 0.006), (0, s * L2 * 0.24, 0.028)], [0.012, 0.010], mat=stainless, verts=10))
    for o in parts:
        o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z') @ o.matrix_world
        kit.apply_transform(o, location=True)
    fit_pts.append(loc)
    return parts


tb = tof(-2.82)
fit += cleat('bow_cleat', (0, -2.82, sheer(tb) + 0.012 + 0.035), 0.20)
for sx in (1, -1):
    y = 0.15; t = tof(y)
    fit += cleat('spring_cleat_%d' % sx, (sx * (half_t(t) - 0.05), y, sheer(t) + 0.016), 0.15)
    y = 2.50; t = tof(y)
    fit += cleat('stern_cleat_%d' % sx, (sx * (half_t(t) - 0.05), y, sheer(t) + 0.016), 0.15, yaw=0.25 * sx)

# bow rail on stanchions, the two sides meeting in a pulpit at the stem
RAIL_H = 0.34
rail_pts = []
for sx in (1, -1):
    side = []
    for y in np.linspace(-0.95, -2.78, 10):
        t = tof(y)
        side.append((sx * (half_t(t) - 0.055), y, sheer(t) + RAIL_H))
    rail_pts.append(side)
port, stbd = rail_pts
bowrail_path = [(p[0], p[1], p[2] - RAIL_H + 0.02) for p in port[:1]] + port + [(0, -2.98, sheer(0.98) + RAIL_H - 0.01)] + list(reversed(stbd)) + [(p[0], p[1], p[2] - RAIL_H + 0.02) for p in stbd[:1]]
bowrail_path[1] = (port[0][0], port[0][1] - 0.08, port[0][2] - 0.04)
bowrail_path[-2] = (stbd[0][0], stbd[0][1] - 0.08, stbd[0][2] - 0.04)
fit.append(kit.tube('bow_rail', bowrail_path, 0.0127, mat=stainless, verts=10, smooth=3))
for sx, side in ((1, port), (-1, stbd)):
    for k, i in enumerate((3, 6, 9)):
        p = side[i]
        z0 = sheer(tof(p[1])) + 0.014
        fit.append(kit.tube('stanchion_%d_%d' % (sx, k), [(p[0], p[1], z0), (p[0], p[1], p[2])], 0.011, mat=stainless, verts=8))
        fit.append(kit.cylinder('stanchion_base_%d_%d' % (sx, k), 0.028, 0.012, (p[0], p[1], z0 + 0.004), mat=stainless, verts=14, bevel=0.003))
        fit_pts.append((p[0], p[1], z0))
    p = side[0]
    fit.append(kit.cylinder('rail_base_%d' % sx, 0.028, 0.012, (p[0], p[1], sheer(tof(p[1])) + 0.018), mat=stainless, verts=14, bevel=0.003))
fit.append(kit.tube('pulpit_leg', [(0, -2.95, sheer(0.975) + 0.05), (0, -2.975, sheer(0.98) + RAIL_H - 0.02)], 0.011, mat=stainless, verts=8))
# anchor locker hatch on the foredeck
fd_lid = kit.extrude('anchor_hatch', rrect(0, -2.73, 0.17, 0.075, 0.03, 3), 0.012, mat=gel, loc=(0, 0, sheer(tof(-2.73)) + 0.012 + 0.035 - 0.002))
kit.bevel(fd_lid, 0.004, angle=40)
fit.append(fd_lid)
fit.append(kit.extrude('anchor_hatch_gap', rrect(0, -2.73, 0.178, 0.083, 0.034, 3), 0.008, mat=black, loc=(0, 0, sheer(tof(-2.73)) + 0.012 + 0.035 - 0.004)))
fit.append(kit.box('anchor_hatch_pull', (0.06, 0.016, 0.006), (0, -2.67, sheer(tof(-2.73)) + 0.012 + 0.035 + 0.012), mat=stainless, bevel=0.002))
# flush rod holders in the aft gunwales
for sx in (1, -1):
    for k, y in enumerate((1.55, 2.15)):
        t = tof(y); x = sx * (half_t(t) - 0.055)
        fit.append(kit.tube('rodholder_%d_%d' % (sx, k), [(x + sx * 0.012 * math.cos(a), y + 0.022 * math.sin(a), sheer(t) + 0.017) for a in np.linspace(0, TAU, 15)[:-1]], 0.0045, mat=stainless, verts=6, closed=True))
        fit.append(kit.cylinder('rodholder_hole_%d_%d' % (sx, k), 0.02, 0.004, (x, y, sheer(t) + 0.0155), mat=black, verts=12))
# navigation lights: red to port (Blender +X), green to starboard, on the bow flanks; a white all-round light at the stern
nav = kit.material('nav_lens', '#ffffff', rough=0.2, own=True)
lens_objs = []
for sx, col in ((1, '#ff2a1a'), (-1, '#1cff5a')):
    y = -2.56; t = tof(y); hb, ys = half_t(t), sheer(t)
    hp = (sx * (hb + 0.012), y, ys - 0.035)
    fit.append(kit.box('navlight_body_%d' % sx, (0.028, 0.11, 0.05), hp, rot=(0, 0, -sx * 0.32), mat=chrome, bevel=0.010))
    lens = kit.box('navlight_lens_%d' % sx, (0.02, 0.07, 0.034), (hp[0] + sx * 0.012, hp[1] - 0.004, hp[2]), rot=(0, 0, -sx * 0.32), mat=nav, bevel=0.008)
    kit.tint(lens, col)
    lens_objs.append(lens)
    fit_pts.append(hp)
SL = (0.86, 2.56)
t = tof(SL[1])
fit.append(kit.cylinder('stern_light_socket', 0.022, 0.03, (SL[0], SL[1], sheer(t) + 0.02), mat=stainless, verts=12, bevel=0.003))
fit.append(kit.tube('stern_light_pole', [(SL[0], SL[1], sheer(t) + 0.02), (SL[0], SL[1], sheer(t) + 0.95)], 0.011, mat=stainless, verts=8))
fit.append(kit.cylinder('stern_light_base', 0.026, 0.03, (SL[0], SL[1], sheer(t) + 0.96), mat=black, verts=14, bevel=0.004))
wl = kit.lathe('stern_light_lens', [(0.0, 0.0), (0.024, 0.0), (0.026, 0.02), (0.022, 0.045), (0.0, 0.055)], steps=14, mat=nav, loc=(SL[0], SL[1], sheer(t) + 0.975))
kit.tint(wl, '#fffbe8')
lens_objs.append(wl)
fit.append(kit.cylinder('stern_light_cap', 0.016, 0.01, (SL[0], SL[1], sheer(t) + 1.035), mat=black, verts=12, bevel=0.003))
fit_pts.append((SL[0], SL[1], sheer(t)))
# headlights: chrome pods on the bow flanks (the game adds the lens and the beam)
HEAD = []
for sx in (1, -1):
    y = -2.30; t = tof(y)
    z = 1.12
    hs = section(t); xs_ = [p[0] for p in hs[15:]]; zs_ = [p[1] for p in hs[15:]]
    x = sx * (float(np.interp(z, zs_, xs_)) + 0.03)
    fit.append(kit.lathe('headlight_pod_%d' % sx, [(0.0, -0.06), (0.024, -0.056), (0.04, -0.032), (0.046, 0.0), (0.047, 0.01), (0.04, 0.013), (0.0, 0.013)], steps=20, mat=chrome,
                         loc=(x, y, z), rot=(math.pi / 2, 0, 0)))
    fit.append(kit.box('headlight_mount_%d' % sx, (0.03, 0.07, 0.04), (x - sx * 0.025, y + 0.025, z), mat=chrome, bevel=0.01))
    HEAD.append((x, y - 0.014, z))
    fit_pts.append((x, y, z))
# swim ladder on the port side of the transom, folded up
LAD = 0.62
for sx in (1, -1):
    fit.append(kit.tube('ladder_rail_%d' % sx, [(LAD + sx * 0.09, ZS - 0.02, sheer(0) + 0.015), (LAD + sx * 0.09, ZS + 0.06, sheer(0) - 0.03), (LAD + sx * 0.09, ZS + 0.07, 0.56)], 0.011, mat=stainless, verts=8, smooth=2))
for k, z in enumerate((0.62, 0.76, 0.90)):
    fit.append(kit.box('ladder_step_%d' % k, (0.20, 0.05, 0.012), (LAD, ZS + 0.07 + (0.9 - z) * 0.0, z), mat=stainless, bevel=0.004))
fit_pts.append((LAD, ZS, sheer(0)))
# scuppers through the transom: a chrome rim and a black rubber flap over each
SCUP = []
for sx in (1, -1):
    sp = (sx * 0.44, ZS + 0.003, 0.50)
    fit.append(kit.cylinder('scupper_rim_%d' % sx, 0.042, 0.010, sp, axis='y', mat=chrome, verts=18, bevel=0.003))
    fit.append(kit.box('scupper_flap_%d' % sx, (0.07, 0.006, 0.075), (sp[0], ZS + 0.011, sp[2] - 0.008), rot=(-0.1, 0, 0), mat=rubber, bevel=0.003))
    SCUP.append((sp[0], ZS + 0.02, sp[2]))
    fit_pts.append(sp)
# bilge pump outlet, drain plug, transducer
fit.append(kit.cylinder('bilge_outlet', 0.016, 0.012, (-(half(1.2) + 0.0), 1.2, 0.80), axis='x', mat=chrome, verts=12, bevel=0.003))
fit_pts.append((-(half(1.2)), 1.2, 0.80))
fit.append(kit.cylinder('drain_plug', 0.02, 0.012, (0.12, ZS + 0.004, 0.10), axis='y', mat=kit.lib('brass'), verts=12, bevel=0.003))
fit.append(kit.box('transducer', (0.05, 0.10, 0.04), (-0.62, ZS + 0.05, 0.23), mat=black, bevel=0.012))
fit.append(kit.box('transducer_bracket', (0.04, 0.05, 0.06), (-0.62, ZS + 0.02, 0.28), mat=stainless, bevel=0.006))


# ───────────────────────── the outboard ─────────────────────────
AX_Y = 2.96                   # the steering axis
CL_Z = NOTCH_Z                # top of the transom where the clamp brackets hang
PLATE_Z = 0.085               # the anti-ventilation plate (25" shaft)
SHAFT_Z = -0.075              # the propeller shaft
eng_static, eng, ram = [], [], []

# clamp brackets bolted through the transom, the tilt tube across them, the trim unit between, the swivel bracket
for sx in (1, -1):
    br = [(ZS, CL_Z + 0.06), (ZS + 0.02, CL_Z + 0.07), (ZS + 0.13, CL_Z + 0.03), (ZS + 0.15, CL_Z - 0.04), (ZS + 0.06, CL_Z - 0.40), (ZS, CL_Z - 0.42)]
    b = kit.extrude('clamp_bracket_%d' % sx, [(y, z) for y, z in br], 0.022, mat=eng_low)
    b.matrix_world = Matrix(((0, 0, 1, sx * 0.17 - 0.011), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    kit.apply_transform(b, location=True); kit.fix_normals(b); kit.bevel(b, 0.004, angle=40)
    eng_static.append(b)
    eng_static.append(kit.box('clamp_lip_%d' % sx, (0.05, 0.07, 0.02), (sx * 0.17, ZS - 0.02, CL_Z + 0.06), mat=eng_low, bevel=0.005))
    for k, z in enumerate((CL_Z - 0.05, CL_Z - 0.30)):
        for kk, yy in enumerate((ZS + 0.025, ZS + 0.06)):
            eng_static.append(kit.rivet('clamp_bolt_%d_%d_%d' % (sx, k, kk), (sx * 0.17 + sx * 0.012, yy, z), (sx, 0, 0), 0.009, mat=stainless, segments=6, washer=0.004))
    fit_pts.append((sx * 0.17, ZS, CL_Z - 0.05))
TILT = (ZS + 0.11, CL_Z + 0.0)
eng_static.append(kit.cylinder('tilt_tube', 0.022, 0.42, (0, TILT[0], TILT[1]), axis='x', mat=stainless, verts=14))
for sx in (1, -1):
    eng_static.append(kit.cylinder('tilt_nut_%d' % sx, 0.03, 0.018, (sx * 0.20, TILT[0], TILT[1]), axis='x', mat=stainless, verts=6, bevel=0.003))
eng_static.append(kit.cylinder('trim_motor', 0.045, 0.16, (0.0, ZS + 0.07, CL_Z - 0.36), axis='x', mat=eng_low, verts=16, bevel=0.006))
eng_static.append(kit.cylinder('trim_reservoir', 0.035, 0.10, (0.0, ZS + 0.07, CL_Z - 0.28), mat=eng_low, verts=14, bevel=0.005))
eng_static.append(kit.tube('trim_ram', [(0.0, ZS + 0.08, CL_Z - 0.24), (0.0, AX_Y - 0.02, CL_Z - 0.10)], 0.028, mat=eng_low, verts=14))
eng_static.append(kit.tube('trim_rod', [(0.0, AX_Y - 0.02, CL_Z - 0.10), (0.0, AX_Y + 0.0, CL_Z - 0.06)], 0.012, mat=chrome, verts=10))
eng_static.append(kit.cylinder('swivel_housing', 0.05, 0.42, (0, AX_Y, CL_Z - 0.17), mat=eng_low, verts=18, bevel=0.008))
for sx in (1, -1):
    eng_static.append(kit.box('swivel_cheek_%d' % sx, (0.02, 0.14, 0.09), (sx * 0.06, (TILT[0] + AX_Y) / 2, CL_Z - 0.02), mat=eng_low, bevel=0.006))

# hydraulic steering: the rod runs through the tilt tube's line between the brackets, the cylinder slides on it
RAM_Z, RAM_Y = CL_Z + 0.075, ZS + 0.105
eng_static.append(kit.tube('ram_rod', [(-0.24, RAM_Y, RAM_Z), (0.24, RAM_Y, RAM_Z)], 0.0095, mat=chrome, verts=10))
for sx in (1, -1):
    eng_static.append(kit.box('ram_rod_bracket_%d' % sx, (0.02, 0.05, 0.09), (sx * 0.245, RAM_Y, RAM_Z - 0.04), mat=stainless, bevel=0.005))
ram.append(kit.cylinder('ram_cyl', 0.03, 0.26, (0, RAM_Y, RAM_Z), axis='x', mat=kit.lib('aluminium', 'ram_alu', rough=0.45), verts=16, bevel=0.005))
for sx in (1, -1):
    ram.append(kit.cylinder('ram_cap_%d' % sx, 0.034, 0.024, (sx * 0.13, RAM_Y, RAM_Z), axis='x', mat=black, verts=16, bevel=0.004))
    ram.append(kit.tube('ram_hose_%d' % sx, [(sx * 0.11, RAM_Y - 0.0, RAM_Z + 0.03), (sx * 0.10, RAM_Y - 0.06, RAM_Z + 0.10), (sx * 0.06, ZS - 0.05, NOTCH_Z + 0.12), (sx * 0.05, AFT_Y - 0.01, DECK + 0.33)], 0.0075, mat=hose_mat, verts=8, smooth=4))
ram.append(kit.box('ram_link_lug', (0.03, 0.05, 0.035), (0, RAM_Y + 0.035, RAM_Z - 0.01), mat=stainless, bevel=0.005))

# ── the engine itself (turns with the steering) ──
# steering arm and link: from the top of the swivel tube forward to the ram's lug
eng.append(kit.tube('steer_arm', [(0, AX_Y, CL_Z + 0.06), (0, AX_Y - 0.06, CL_Z + 0.075), (0, RAM_Y + 0.05, RAM_Z - 0.01)], 0.017, mat=eng_low, verts=10, smooth=2))
eng.append(kit.cylinder('swivel_top', 0.042, 0.05, (0, AX_Y, CL_Z + 0.06), mat=eng_low, verts=16, bevel=0.006))
eng.append(kit.cylinder('swivel_bottom', 0.042, 0.05, (0, AX_Y, CL_Z - 0.40), mat=eng_low, verts=16, bevel=0.006))
# mid-section (driveshaft and exhaust housing), from under the lower cowl down to the plate
MS_TOP, MS_BOT = 0.93, PLATE_Z + 0.006


def foil(cx, y_le, chord, half_t, n=14, blunt=0.25):
    """a symmetric section (plan), leading edge forward (-Y), a blunt trailing edge; returns a closed ring (x, y)"""
    pts = []
    for k in range(n + 1):
        s = k / n
        x_ = s ** 1.6
        th = 5 * 0.2 * (0.2969 * math.sqrt(x_) - 0.126 * x_ - 0.3516 * x_ ** 2 + 0.2843 * x_ ** 3 - 0.1036 * x_ ** 4) / 0.2
        th = max(th, blunt * (x_ ** 2))
        pts.append((cx + half_t * th / 0.5 * 0.5 * 2, y_le + chord * x_))
    up = pts
    dn = [(2 * cx - x, y) for x, y in reversed(pts[1:-1])]
    return up + dn


def foil_ring(z, y_le, chord, ht):
    return [(x, y, z) for x, y in foil(0, y_le, chord, ht)]


ms_rings = []
for z in np.linspace(MS_TOP, MS_BOT, 9):
    f = (MS_TOP - z) / (MS_TOP - MS_BOT)
    ms_rings.append(foil_ring(z, AX_Y + 0.05 + 0.0 * f, 0.36 - 0.06 * f, 0.09 - 0.025 * f))
mid = loft_rings('midsection', ms_rings, eng_low, cap_top=True, cap_bottom=True)
kit.shade_smooth(mid, 50)
eng.append(mid)
# the mounts that tie the mid-section to the swivel shaft
for z in (CL_Z + 0.02, CL_Z - 0.38):
    eng.append(kit.box('mount_%d' % int(z * 100), (0.12, 0.08, 0.05), (0, AX_Y + 0.04, z), mat=eng_low, bevel=0.01))
# exhaust relief and tell-tale outlets
for sx in (1, -1):
    eng.append(kit.box('relief_%d' % sx, (0.006, 0.05, 0.016), (sx * 0.077, AX_Y + 0.33, 0.70), mat=black, bevel=0.003))
eng.append(kit.cylinder('telltale', 0.006, 0.006, (0.062, AX_Y + 0.08, 0.96), axis='x', mat=black, verts=8))
# anti-ventilation plate
plate_out = [(0.06, AX_Y + 0.06), (0.15, AX_Y + 0.16), (0.175, AX_Y + 0.30), (0.17, AX_Y + 0.44), (0.12, AX_Y + 0.52), (0.0, AX_Y + 0.54),
             (-0.12, AX_Y + 0.52), (-0.17, AX_Y + 0.44), (-0.175, AX_Y + 0.30), (-0.15, AX_Y + 0.16), (-0.06, AX_Y + 0.06)]
plate = kit.extrude('av_plate', plate_out, 0.012, mat=eng_low, loc=(0, 0, PLATE_Z - 0.006))
kit.fix_normals(plate); kit.bevel(plate, 0.004, angle=40)
eng.append(plate)
eng.append(kit.box('trim_tab', (0.012, 0.10, 0.04), (0, AX_Y + 0.40, PLATE_Z - 0.03), rot=(0, 0, 0.04), mat=zinc, bevel=0.004))
# gearcase strut and torpedo
gs_rings = []
for z in np.linspace(PLATE_Z - 0.004, SHAFT_Z + 0.02, 6):
    f = (PLATE_Z - z) / (PLATE_Z - SHAFT_Z)
    gs_rings.append(foil_ring(z, AX_Y + 0.07 + 0.02 * f, 0.27 - 0.04 * f, 0.055 - 0.012 * f))
strut = loft_rings('gear_strut', gs_rings, eng_low, cap_top=True, cap_bottom=True)
kit.shade_smooth(strut, 50)
eng.append(strut)
TORP0, TORP1 = AX_Y + 0.02, AX_Y + 0.36
torp = kit.lathe('torpedo', [(0.0, TORP0 - 0.02), (0.035, TORP0), (0.055, TORP0 + 0.04), (0.066, TORP0 + 0.10), (0.068, TORP0 + 0.2), (0.062, TORP1 - 0.04), (0.054, TORP1), (0.0, TORP1)],
                 steps=20, mat=eng_low, loc=(0, 0, SHAFT_Z), rot=(-math.pi / 2, 0, 0))
eng.append(torp)
# skeg, with a worn leading edge
sk = [(TORP0 + 0.16, SHAFT_Z - 0.03), (TORP0 + 0.30, SHAFT_Z - 0.04), (TORP0 + 0.30, SHAFT_Z - 0.21), (TORP0 + 0.25, SHAFT_Z - 0.235), (TORP0 + 0.21, SHAFT_Z - 0.22)]
skeg = kit.extrude('skeg', [(y, z) for y, z in sk], 0.016, mat=eng_low)
skeg.matrix_world = Matrix(((0, 0, 1, -0.008), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
kit.apply_transform(skeg, location=True); kit.fix_normals(skeg); kit.bevel(skeg, 0.006, angle=30)
eng.append(skeg)
# water intake slots on the strut, an anode on the gearcase
for sx in (1, -1):
    for k in range(5):
        eng.append(kit.box('intake_%d_%d' % (sx, k), (0.004, 0.006, 0.045), (sx * 0.048, AX_Y + 0.13 + k * 0.016, SHAFT_Z + 0.075), mat=black, bevel=0.0015))
eng.append(kit.box('anode', (0.05, 0.05, 0.018), (0, TORP0 + 0.10, SHAFT_Z - 0.075), mat=zinc, bevel=0.006))
# lower cowl (the "chaps") and the top cowling
COWL = dict(y0=AX_Y - 0.12, y1=AX_Y + 0.62, split=1.14, bot=0.92, top=1.60, w=0.25)


def supq(c, e):
    return np.sign(c) * np.abs(c) ** e


def cowl_fn(u, v):
    """the top cowling: u front -> back, v round from the port side over the top to starboard (z above the split)"""
    phi = (u - 0.5) * np.pi
    sy = supq(np.sin(phi), 0.45); cy = np.abs(np.cos(phi)) ** 0.45
    th = (1 - (1 - np.cos(np.pi * v)) / 2) * np.pi       # crowded towards the sides, where the section turns
    w = COWL['w'] * (0.94 + 0.06 * np.sin(np.pi * u)) * (1 - 0.10 * u)
    hz = (COWL['top'] - COWL['split']) * (0.86 + 0.16 * u - 0.12 * u ** 3)
    yc = (COWL['y0'] + COWL['y1']) / 2; ly = (COWL['y1'] - COWL['y0']) / 2
    x = w * cy * supq(np.cos(th), 0.42)
    y = yc + ly * sy
    z = COWL['split'] + hz * cy ** 0.7 * np.abs(np.sin(th)) ** 0.42
    return x, y, z


cowl = kit.surface('cowl_top', cowl_fn, 36, 24, mat=eng_paint, smooth=60)
kit.fix_normals(cowl)
eng.append(cowl)


def lcowl_fn(u, v):
    phi = (u - 0.5) * np.pi
    sy = supq(np.sin(phi), 0.45); cy = np.abs(np.cos(phi)) ** 0.45
    th = v * np.pi
    s = (1 - 0.0)
    w = COWL['w'] * 0.985 * (1 - 0.10 * u)
    yc = (COWL['y0'] + COWL['y1']) / 2; ly = (COWL['y1'] - COWL['y0']) / 2 * 0.985
    x = w * cy * supq(np.cos(th), 0.42)
    y = yc + ly * sy
    dz = (COWL['split'] - 0.006 - COWL['bot'])
    z = COWL['split'] - 0.006 - dz * cy ** 0.25 * np.abs(np.sin(th)) ** 0.6
    # the bottom tucks in to meet the mid-section
    tuck = np.clip((COWL['split'] - 0.03 - z) / dz, 0, 1)
    x = x * (1 - 0.35 * tuck ** 1.5)
    return x, y, z


lcowl = kit.surface('cowl_lower', lcowl_fn, 30, 10, mat=eng_paint, smooth=60)
kit.fix_normals(lcowl)
eng.append(lcowl)
# the split line: a dark seal band just inside the gap
seal_pts = [cowl_fn(np.array(u), np.array(0.0)) for u in np.linspace(0.02, 0.98, 24)] + [cowl_fn(np.array(u), np.array(1.0)) for u in np.linspace(0.98, 0.02, 24)]
seal = kit.tube('cowl_seal', [(float(x) * 0.985, float(y), COWL['split'] - 0.003) for x, y, z in seal_pts], 0.006, mat=rubber, verts=6, closed=True)
eng.append(seal)
# side panel inserts (satin silver) with a gap round them, and the intake grille on the top rear
cowl_bvh = None


def on_cowl(u, v, off):
    """point on the top cowling at (u, v) pushed `off` metres out along its normal"""
    e = 1e-3
    p = np.array(cowl_fn(np.array(u), np.array(v)), float)
    pu = np.array(cowl_fn(np.array(min(u + e, 0.999)), np.array(v)), float) - np.array(cowl_fn(np.array(max(u - e, 0.001)), np.array(v)), float)
    pv = np.array(cowl_fn(np.array(u), np.array(min(v + e, 0.999))), float) - np.array(cowl_fn(np.array(u), np.array(max(v - e, 0.001))), float)
    n = np.cross(pu, pv); n /= max(np.linalg.norm(n), 1e-9)
    if np.dot(n, p - np.array([0, (COWL['y0'] + COWL['y1']) / 2, COWL['split']])) < 0:
        n = -n
    return tuple(p + n * off), n


def cowl_patch(name, u0, u1, v0, v1, off, mat, nu=10, nv=4, uv=None):
    vs, fs, uvs = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u = u0 + (u1 - u0) * i / nu; v = v0 + (v1 - v0) * j / nv
            vs.append(on_cowl(u, v, off)[0])
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            fs.append((a, a + nv + 1, a + nv + 2, a + 1))
            if uv:
                (ua, ub), (va, vb) = uv
                for (ii, jj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    uvs.append((ua + (ub - ua) * ii / nu, va + (vb - va) * jj / nv))
    o = kit.mesh_object(name, vs, fs, mat, uvs=uvs if uv else None)
    kit.fix_normals(o)
    return o


for side, (v0, v1) in (('l', (0.035, 0.125)), ('r', (0.875, 0.965))):
    pnl = cowl_patch('cowl_panel_' + side, 0.16, 0.90, v0, v1, 0.0035, silver, nu=16, nv=5)
    kit.rim(pnl, 0.004)
    kit.shade_smooth(pnl, 40)
    eng.append(pnl)
grille = cowl_patch('cowl_grille', 0.70, 0.93, 0.36, 0.64, 0.002, black, nu=6, nv=6)
kit.rim(grille, 0.003)
eng.append(grille)
for k in range(5):
    u = 0.725 + k * 0.045
    a, _ = on_cowl(u, 0.37, 0.004); b, _ = on_cowl(u, 0.63, 0.004)
    eng.append(kit.tube('grille_slat_%d' % k, [a, b], 0.0045, mat=eng_paint, verts=6, squash=(1.0, 0.5)))
# rigging boot on the lower cowl front, the cowl latch, a flush port, the rear handle
boot_p = (0.0, COWL['y0'] + 0.03, 1.00)
eng.append(kit.lathe('rigging_boot', [(0.0, -0.02), (0.045, -0.02), (0.05, 0.0), (0.04, 0.03), (0.032, 0.05), (0.0, 0.05)], steps=16, mat=rubber, loc=boot_p, rot=(math.pi / 2, 0, 0)))
eng.append(kit.box('cowl_latch', (0.08, 0.02, 0.03), (0, COWL['y0'] + 0.004, COWL['split'] + 0.005), mat=black, bevel=0.006))
eng.append(kit.tube('cowl_handle', [(0.07, COWL['y1'] - 0.01, 1.08), (0.06, COWL['y1'] + 0.03, 1.06), (-0.06, COWL['y1'] + 0.03, 1.06), (-0.07, COWL['y1'] - 0.01, 1.08)], 0.011, mat=black, verts=8, smooth=2))
eng.append(kit.cylinder('flush_port', 0.016, 0.01, (0.21, COWL['y0'] + 0.25, 1.00), axis='x', mat=kit.lib('brass', 'flush_brass'), verts=10))

# rigging: control cables and harness in a corrugated sleeve, and the fuel line with its primer bulb
rig_pts = [(0.0, boot_p[1] - 0.05, boot_p[2]), (0.0, ZS + 0.06, 0.93), (0.0, ZS - 0.01, NOTCH_Z + 0.10), (0.0, AFT_Y - 0.004, DECK + 0.30)]
eng.append(kit.tube('rigging_sleeve', rig_pts, 0.026, mat=hose_mat, verts=10, smooth=4))
fuel = [(0.03, boot_p[1] - 0.04, boot_p[2] - 0.02), (0.08, ZS + 0.07, 0.88), (0.10, ZS + 0.01, NOTCH_Z + 0.04), (0.12, ZS - 0.01, NOTCH_Z + 0.10), (0.16, AFT_Y - 0.004, DECK + 0.28)]
eng.append(kit.tube('fuel_line', fuel, 0.0085, mat=hose_mat, verts=8, smooth=4))
eng.append(kit.sphere('primer_bulb', 0.024, (0.10, ZS + 0.02, NOTCH_Z + 0.055), mat=rubber, segments=12, rings=8, scale=(1, 1, 1.6)))

# the propeller: three cupped blades on a through-hub-exhaust barrel, a nut and a cotter pin
prop = []
PY0, PY1 = TORP1, TORP1 + 0.16
hub = kit.lathe('prop_hub', [(0.040, PY0), (0.050, PY0 + 0.01), (0.050, PY0 + 0.08), (0.046, PY1), (0.034, PY1 + 0.0), (0.034, PY1 - 0.02), (0.0, PY1 - 0.02)],
                steps=20, mat=prop_steel, loc=(0, 0, SHAFT_Z), rot=(-math.pi / 2, 0, 0))
kit.transform(hub, Matrix.Translation((0, 0, 0)))
prop.append(hub)
prop.append(kit.cylinder('prop_exhaust', 0.034, 0.004, (0, PY1 + 0.001, SHAFT_Z), axis='y', mat=black, verts=16))
prop.append(kit.cylinder('prop_nut', 0.018, 0.03, (0, PY1 - 0.005, SHAFT_Z), axis='y', mat=prop_steel, verts=6, bevel=0.003))
prop.append(kit.tube('cotter', [(-0.022, PY1 + 0.008, SHAFT_Z), (0.022, PY1 + 0.008, SHAFT_Z)], 0.002, mat=stainless, verts=6))
PR = 0.183
PITCH = 0.48


def blade_fn(u, v, k):
    """u: root (0) .. tip (1); v: leading (0) .. trailing (1) edge"""
    r = 0.046 + (PR - 0.046) * u
    chord = (0.085 + 0.085 * np.sin(np.pi * np.clip(u * 0.92, 0, 1)) ** 0.8) * (1 - 0.65 * u ** 3)
    beta = np.arctan(PITCH / (2 * np.pi * r))
    s = (v - 0.5 - 0.10 * u ** 1.5) * chord        # skew: the tip swept back
    th0 = k * TAU / 3
    th = th0 + s * np.cos(beta) / r
    y = (PY0 + PY1) / 2 - 0.01 + s * np.sin(beta) + 0.20 * (r - 0.046)       # aft rake
    # a little camber and cup towards the trailing edge
    y = y + 0.004 * np.sin(np.pi * v) + 0.003 * v ** 4 * u
    x = r * np.cos(th); z = SHAFT_Z + r * np.sin(th)
    return x, y, z


for k in range(3):
    bl = kit.surface('blade_%d' % k, lambda u, v, k=k: blade_fn(u, v, k), 8, 6, mat=prop_steel, thickness=0.0045, smooth=70)
    prop.append(bl)


# ───────────────────────── fenders (hung on the starboard side when moored) ─────────────────────────
fenders = []
for k, y in enumerate((-1.1, 0.4, 1.8)):
    t = tof(y); hb, ys = half_t(t), sheer(t)
    x = -(hb + 0.10)
    fz = ys - 0.38
    prof = [(0.0, -0.25), (0.03, -0.248), (0.06, -0.235), (0.082, -0.20), (0.09, -0.15), (0.092, 0.0), (0.09, 0.15), (0.082, 0.20), (0.06, 0.235), (0.03, 0.248), (0.0, 0.25)]
    f = kit.lathe('fender_%d' % k, prof, steps=16, mat=fender_pl, loc=(x, y, fz))
    fenders.append(f)
    for kk, zz in enumerate((-0.07, 0.07)):
        fenders.append(kit.tube('fender_rib_%d_%d' % (k, kk), [(x + 0.0925 * math.cos(a), y + 0.0925 * math.sin(a), fz + zz) for a in np.linspace(0, TAU, 17)[:-1]], 0.004, mat=fender_pl, verts=5, closed=True))
    fenders.append(kit.tube('fender_eye_%d' % k, [(x, y, fz + 0.25), (x, y, fz + 0.29)], 0.012, mat=fender_pl, verts=8))
    fenders.append(kit.tube('fender_line_%d' % k, [(x, y, fz + 0.29), (x + 0.03, y, ys + 0.05), (-(hb - 0.05), y + 0.02, ys + 0.03)], 0.005, mat=rope, verts=6, smooth=2))


# ───────────────────────── decals: one picture for the lettering, the gauges and the chart ─────────────────────────
from PIL import Image, ImageDraw, ImageFont
AW, AH = 1024, 1024
atlas = Image.new('RGBA', (AW, AH), (0, 0, 0, 0))
dr = ImageDraw.Draw(atlas)
FONT = '/usr/share/fonts/truetype/dejavu/'


def font(name, size):
    try:
        return ImageFont.truetype(name if name.startswith('/') else FONT + name, size)
    except OSError:
        return ImageFont.load_default()


REG = (0, 0, 1024, 128)
NAME = (0, 128, 1024, 256)
BRAND = (0, 384, 1024, 192)
GAUGE = [(0, 576, 256, 256), (256, 576, 256, 256)]
CHART = (512, 576, 512, 320)
navy = (24, 38, 70, 255)
# registration number: block letters, as the rules want them
f = font('DejaVuSans-Bold.ttf', 104)
dr.text((512, 64), 'BP 4127 SB', font=f, fill=navy, anchor='mm')
# name and hailing port
f = font('/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf', 170)
dr.text((512, 128 + 104), 'Sea Breeze', font=f, fill=navy, anchor='mm')
dr.rectangle((210, 128 + 190, 814, 128 + 198), fill=(176, 138, 62, 255))
f = font('DejaVuSans-Bold.ttf', 40)
dr.text((512, 128 + 228), 'PARADISE  ISLAND', font=f, fill=navy, anchor='mm')
# the maker's decal on the cowling: an invented make
by = BRAND[1]
f = font('/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf', 124)
dr.polygon([(40, by + 150), (110, by + 40), (140, by + 40), (70, by + 150)], fill=(200, 32, 38, 255))
dr.polygon([(90, by + 150), (160, by + 40), (176, by + 40), (106, by + 150)], fill=(200, 32, 38, 255))
dr.text((200, by + 96), 'HALCYON', font=f, fill=(236, 238, 240, 255), anchor='lm')
f = font('DejaVuSans-Bold.ttf', 70)
dr.text((990, by + 82), '150', font=f, fill=(236, 238, 240, 255), anchor='rm')
f = font('DejaVuSans.ttf', 30)
dr.text((990, by + 146), 'FOUR STROKE', font=f, fill=(200, 202, 206, 255), anchor='rm')
dr.rectangle((200, by + 160, 760, by + 166), fill=(200, 32, 38, 255))


def gauge(box, label, maxv, step):
    x0, y0, w, h = box
    cx, cy, r = x0 + w / 2, y0 + h / 2, w / 2 - 4
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(12, 13, 15, 255))
    fsm = font('DejaVuSans-Bold.ttf', 22)
    for k in range(0, maxv + 1, step):
        a = math.radians(225 - 270 * k / maxv)
        dr.line((cx + 0.82 * r * math.cos(a), cy - 0.82 * r * math.sin(a), cx + 0.95 * r * math.cos(a), cy - 0.95 * r * math.sin(a)), fill=(235, 235, 235, 255), width=4)
        dr.text((cx + 0.64 * r * math.cos(a), cy - 0.64 * r * math.sin(a)), str(k), font=fsm, fill=(235, 235, 235, 255), anchor='mm')
    for k in range(0, maxv * 2 + 1):
        a = math.radians(225 - 270 * k / (maxv * 2))
        dr.line((cx + 0.88 * r * math.cos(a), cy - 0.88 * r * math.sin(a), cx + 0.95 * r * math.cos(a), cy - 0.95 * r * math.sin(a)), fill=(200, 200, 200, 255), width=2)
    a = math.radians(225 - 270 * 0.32)
    dr.line((cx, cy, cx + 0.8 * r * math.cos(a), cy - 0.8 * r * math.sin(a)), fill=(240, 60, 30, 255), width=6)
    dr.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(40, 40, 42, 255))
    dr.text((cx, cy + 0.42 * r), label, font=font('DejaVuSans.ttf', 18), fill=(200, 200, 200, 255), anchor='mm')


gauge(GAUGE[0], 'RPM x1000', 7, 1)
gauge(GAUGE[1], 'KNOTS', 60, 10)
# the chart plotter: shallow water, a reef, the island's shore, depth contours, the boat and its track
cx0, cy0, cw, ch = CHART
dr.rectangle((cx0, cy0, cx0 + cw, cy0 + ch), fill=(18, 24, 32, 255))
dr.rectangle((cx0 + 6, cy0 + 30, cx0 + cw - 6, cy0 + ch - 6), fill=(120, 170, 205, 255))
crng = np.random.default_rng(3)
for k in range(5):
    pts = [(cx0 + 6 + i * (cw - 12) / 20, cy0 + 60 + k * 45 + 18 * math.sin(i * 0.6 + k) + crng.uniform(-4, 4)) for i in range(21)]
    dr.line(pts, fill=(80 + 12 * k, 130 + 10 * k, 180 + 8 * k, 255), width=2)
dr.polygon([(cx0 + 300, cy0 + ch - 6), (cx0 + 330, cy0 + 200), (cx0 + 380, cy0 + 150), (cx0 + 450, cy0 + 130), (cx0 + cw - 6, cy0 + 110), (cx0 + cw - 6, cy0 + ch - 6)], fill=(222, 206, 150, 255))
dr.polygon([(cx0 + 360, cy0 + ch - 6), (cx0 + 390, cy0 + 240), (cx0 + 440, cy0 + 200), (cx0 + cw - 6, cy0 + 180), (cx0 + cw - 6, cy0 + ch - 6)], fill=(150, 170, 110, 255))
dr.line([(cx0 + 60, cy0 + 260), (cx0 + 120, cy0 + 220), (cx0 + 190, cy0 + 200), (cx0 + 250, cy0 + 170)], fill=(220, 40, 40, 255), width=4)
dr.polygon([(cx0 + 250, cy0 + 160), (cx0 + 262, cy0 + 182), (cx0 + 238, cy0 + 182)], fill=(30, 30, 30, 255))
dr.rectangle((cx0, cy0, cx0 + cw, cy0 + 28), fill=(28, 34, 44, 255))
fsm = font('DejaVuSans-Bold.ttf', 20)
dr.text((cx0 + 12, cy0 + 14), 'SOG 0.0 kn   COG 274   DEPTH 4.2 m', font=fsm, fill=(230, 235, 240, 255), anchor='lm')
atlas_px = np.asarray(atlas)
kit.image('boat_decals', atlas_px, srgb=True, fmt='WEBP', quality=88, wrap='clamp')
decal = kit.material('decal', '#ffffff', rough=0.35, blend='cutout', alpha_test=0.5, map='boat_decals')
scr = kit.material('screen', '#ffffff', rough=0.12, map='boat_decals', emissive='#ffffff', emissive_strength=0.25, own=True)


def uvr(box):
    x, y, w, h = box
    return (x / AW, (x + w) / AW), (1 - (y + h) / AH, 1 - y / AH)


def picture_on(obj_name, box, inset=0.0):
    """map a flat face-on box made by dash_plate to a region of the atlas"""
    o = bpy.data.objects[obj_name]
    me = o.data
    (u0, u1), (v0, v1) = uvr(box)
    layer = me.uv_layers.active or me.uv_layers.new(name='UVMap')
    # the box was built as width (X), height (local Y) then turned to face n: project with its own axes
    vs = np.array([v.co for v in me.vertices])
    lo, hi = vs.min(0), vs.max(0)
    for poly in me.polygons:
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            fx = (p.x - lo[0]) / max(hi[0] - lo[0], 1e-6)
            fz = (p.z - lo[2]) / max(hi[2] - lo[2], 1e-6)
            layer.data[li].uv = (u0 + (u1 - u0) * (1 - fx), v0 + (v1 - v0) * fz)
    kit.set_material(o, scr)


picture_on('mfd_screen', CHART)
picture_on('gauge_face_0', GAUGE[0])
picture_on('gauge_face_1', GAUGE[1])
dash_lit = [bpy.data.objects[n] for n in ('mfd_screen', 'gauge_face_0', 'gauge_face_1')]

kit._update()
# lettering on the hull: ray-cast onto the shell so each letter lies on the flare of the topsides
deps = bpy.context.evaluated_depsgraph_get()


def hull_decal(name, box, side, y0, y1, z0, z1, target, nu=12, nv=3, off=0.0025, flip=False):
    """a decal patch conforming to `target`: seen from `side` (+1 port / -1 starboard along X, or 'aft')"""
    vs, fs, uvs = [], [], []
    (ua, ub), (va, vb) = uvr(box)
    inv = target.matrix_world.inverted()
    for i in range(nu + 1):
        for j in range(nv + 1):
            a = i / nu; b = j / nv
            y = y0 + (y1 - y0) * a; z = z0 + (z1 - z0) * b
            if side == 'aft':
                org = Vector((y, ZS + 1.0, z)); d = Vector((0, -1, 0))
            else:
                org = Vector((side * 2.0, y, z)); d = Vector((-side, 0, 0))
            ok, loc, nrm, _ = target.ray_cast(inv @ org, inv.to_3x3() @ d)
            if not ok:
                loc = inv @ (org + d * (2.0 - 1.1)); nrm = -d
            p = target.matrix_world @ loc
            n = (target.matrix_world.to_3x3() @ nrm).normalized()
            vs.append(tuple(p + n * off))
    for i in range(nu):
        for j in range(nv):
            q = i * (nv + 1) + j
            fs.append((q, q + nv + 1, q + nv + 2, q + 1))
            for (ii, jj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                fa = ii / nu
                if flip:
                    fa = 1 - fa
                uvs.append((ua + (ub - ua) * fa, va + (vb - va) * jj / nv))
    o = kit.mesh_object(name, vs, fs, decal, uvs=uvs)
    kit.fix_normals(o)
    return o


decals = []
# registration numbers on both bows: read from the bow aft on the port side, the other way on the starboard side
decals.append(hull_decal('reg_port', REG, 1, -1.95, -0.95, 0.93, 1.055, hull, flip=False))
decals.append(hull_decal('reg_stbd', REG, -1, -1.95, -0.95, 0.93, 1.055, hull, flip=True))
# name and hailing port on the transom, beside the engine
decals.append(hull_decal('name_transom', NAME, 'aft', -0.36, -0.98, 0.72, 0.96, tr, nu=8, nv=2, off=0.002, flip=False))
for o in decals[2:]:
    pass

# the maker's decal on each side of the cowling
dec_cowl = []
for side, (v0, v1) in (('r', (0.135, 0.205)), ('l', (0.795, 0.865))):
    (ua, ub), (va, vb) = uvr(BRAND)
    # starboard (small v): read from the stern forwards, letters up with v; port: the other way round
    o = cowl_patch('cowl_decal_' + side, 0.20, 0.80, v0, v1, 0.0015, decal, nu=10, nv=2, uv=((ub, ua), (va, vb)) if side == 'r' else ((ua, ub), (vb, va)))
    dec_cowl.append(o)
eng += dec_cowl


# ───────────────────────── parts ─────────────────────────
p_engine = kit.part('engine', eng, pivot=(0, AX_Y, 0))
p_prop = kit.part('prop', prop, pivot=(0, (PY0 + PY1) / 2, SHAFT_Z), parent_part=p_engine)
p_ram = kit.part('ram', ram, pivot=(0, RAM_Y, RAM_Z))
p_wheel = kit.part('wheel', wheel, pivot=tuple(HUB_C), rot=wq.to_euler())
p_thr = kit.part('throttle', throttle, pivot=tuple(TH_P))
p_fend = kit.part('fenders', fenders, pivot=(0, 0, 0))


# ───────────────────────── surfaces: UVs, colour, wear ─────────────────────────
every = [o for o in kit.export_objects()]
tubes_with_uv = set()
for o in every:
    if o.data.uv_layers:
        tubes_with_uv.add(o.name)
kit.uv_box([o for o in every if o.name not in tubes_with_uv and not o.name.startswith(('reg_', 'name_', 'cowl_decal'))])

gelcoat_objs = [o for o in every if any(m and m.name in ('hull_gel', 'liner_gel', 'stripe_navy') for m in o.data.materials)]
kit.vary(gelcoat_objs, value=0.02, hue=0.01, noise=0.03, scale=0.6, seed=4)
# faded gelcoat: chalky and a touch yellow where the sun hits it all day
kit.coat(gelcoat_objs, lambda P, N: np.clip(N[:, 2], 0, 1) ** 1.5 * np.clip((kit.noise3(P, 0.5, 3, 11) - 0.35) / 0.4, 0, 1) * 0.85, color='#e6e2d4', rough=0.5)
kit.coat([hull], lambda P, N: np.clip((kit.noise3(P * np.array([0.3, 1, 1]), 0.6, 3, 12) - 0.45) / 0.3, 0, 1) * 0.5 * (P[:, 2] > 0.55), color='#e8e5da', rough=0.42)
# scuffs and dock rash below the rub rail, worst amidships where she lies against the dock
def scuff(P, N):
    t = (ZS - P[:, 1]) / LEN
    ys = 1.02 + 0.34 * t * t
    band = np.clip(1 - (ys - P[:, 2]) / 0.16, 0, 1) ** 2
    mid = np.exp(-((t - 0.5) / 0.28) ** 2)
    streak = np.clip((kit.noise3(P * np.array([1, 0.25, 4.0]), 0.12, 3, 21) - 0.58) / 0.12, 0, 1)
    return band * mid * streak * 0.8


kit.coat([hull], scuff, color='#6d6a64', rough=0.6)
# tea stains: rust weeping down from the fittings
FP = np.array(fit_pts, float)


def rust(P, N):
    m = np.zeros(len(P))
    for f in FP:
        dx = np.abs(P[:, 0] - f[0]); dy = np.abs(P[:, 1] - f[1]); dz = f[2] - P[:, 2]
        wide = 0.012 + 0.025 * np.clip(dz, 0, 0.4)
        r = np.exp(-(np.hypot(dx, dy) / wide) ** 2) * np.clip(dz + 0.01, 0, 1) * np.exp(-np.clip(dz, 0, 9) / 0.22)
        m = np.maximum(m, r)
    return np.clip(m * (0.6 + 0.6 * kit.noise3(P, 0.03, 2, 31)), 0, 0.85)


kit.coat(gelcoat_objs, rust, color='#a0703c', rough=0.5)
# green-brown scum at the waterline, and the antifouling worn chalky
kit.coat([hull, tr], lambda P, N: np.exp(-((P[:, 2] - (0.40 + 0.05 * (ZS - P[:, 1]) / LEN + 0.005)) / 0.02) ** 2) * (0.45 + 0.5 * kit.noise3(P, 0.2, 2, 41)), color='#8d8a62', rough=0.7)
kit.coat([hull, tr], lambda P, N: (P[:, 2] < 0.40) * np.clip((kit.noise3(P, 0.35, 3, 42) - 0.4) / 0.4, 0, 1) * 0.6, color='#33405a', rough=0.9)
kit.wear(gelcoat_objs, amount=0.45, lighten=0.06, breakup=0.7, scale=0.08)
kit.wear(rub[:2] + rub[2:4], amount=0.6, color='#9a978e', rough=0.6, breakup=0.6, scale=0.1)
kit.vary(panels + [lid_ns], value=0.03, noise=0.04, scale=0.4, seed=7)
kit.coat(panels + [lid_ns], lambda P, N: np.clip((kit.noise3(P, 0.35, 3, 51) - 0.45) / 0.35, 0, 1) * 0.55, color='#cfcabb', rough=0.75)     # foot traffic and sand
# cushions: sun-faded on top, grubby where people sit
cush = [o for o in every if o.name.startswith(('cooler_cushion', 'lp_seat', 'lp_back', 'bow_cushion', 'stern_cushion', 'stern_back')) and not o.name.endswith('_welt')]
kit.vary(cush, value=0.03, noise=0.04, scale=0.3, seed=5)
kit.coat(cush, lambda P, N: np.clip(N[:, 2], 0, 1) * np.clip((kit.noise3(P, 0.25, 3, 61) - 0.4) / 0.4, 0, 1) * 0.5, color='#d9cfb8', rough=0.5)
# aluminium and stainless: salt-dulled, bright where hands rub
metal_objs = [o for o in every if any(m and m.name in ('ttop_alu', 'stainless', 'chrome', 'ram_alu') for m in o.data.materials)]
kit.coat(metal_objs, lambda P, N: np.clip((kit.noise3(P, 0.08, 3, 71) - 0.5) / 0.3, 0, 1) * 0.5, color='#a7a49c', rough=0.55)
kit.wear(metal_objs, amount=0.5, lighten=0.2, breakup=0.6)
# the engine: clean paint up top, the lower unit scaled and scrubbed at the waterline, bare metal on the skeg's leading edge
eng_obj = [o for o in eng if o.type == 'MESH']
kit.vary(eng_obj, value=0.02, noise=0.03, scale=0.3, seed=8)
lower = [o for o in eng_obj if any(m and m.name == 'engine_lower' for m in o.data.materials)]
kit.coat(lower, lambda P, N: np.clip((0.36 - P[:, 2]) / 0.1, 0, 1) * np.clip((kit.noise3(P, 0.05, 3, 81) - 0.45) / 0.35, 0, 1) * 0.45, color='#4c4b40', rough=0.85)
kit.coat(lower, lambda P, N: np.exp(-((P[:, 2] - 0.42) / 0.02) ** 2) * (0.1 + 0.25 * kit.noise3(P, 0.04, 2, 82)), color='#a9a69c', rough=0.8)   # salt line
kit.wear([skeg, plate], amount=0.8, color=kit.linear(0.6, 0.6, 0.6), rough=0.4, metal=1.0, breakup=0.5, scale=0.03)
kit.wear([cowl, lcowl], amount=0.25, lighten=0.15, breakup=0.8)
kit.coat(prop, lambda P, N: np.clip((kit.noise3(P, 0.02, 2, 91) - 0.6) / 0.2, 0, 1) * 0.5, color='#8b8a86', rough=0.35)
kit.vary([o for o in fenders if o.type == 'MESH'], value=0.04, noise=0.05, seed=9)
kit.coat([o for o in fenders if o.type == 'MESH'], lambda P, N: np.clip((0.95 - P[:, 2]) / 0.3, 0, 1) * 0.35, color='#c9c4b3', rough=0.5)
# the canvas: faded on top
kit.coat([cv, hem], lambda P, N: np.clip(N[:, 2], 0, 1) * (0.3 + 0.5 * kit.noise3(P, 0.4, 3, 99)) * 0.5, color='#36445e', rough=0.95)
kit.set_pbr([cv], fn=lambda P, N: dict(weight=np.clip(1 - (np.abs(P[:, 0]) / TT['x']) ** 4, 0, 1) * np.clip(1 - (np.abs(P[:, 1] - (TT['y0'] + TT['y1']) / 2) / ((TT['y1'] - TT['y0']) / 2)) ** 4, 0, 1)))

# small things only in the full detail
small = [o for o in every if o.name.startswith(('clamp_bolt', 'ttop_foot_bolt', 'drain_bar', 'switch_', 'intake_', 'cotter', 'telltale', 'relief', 'rodholder_hole', 'weld_', 'door_hinge', 'drawer_pull', 'hatch_ring', 'cooler_strap'))]
kit.detail_only(small, upto=0)
kit.detail_only([stitch], upto=0)
kit.detail_only(decals + dec_cowl + dash_lit, upto=1)

# ───────────────────────── shade ─────────────────────────
if FASTAO:
    kit.bake_ao(distance=0.5, samples=8, refine=0.0, spacing=0.08)
else:
    kit.bake_ao(distance=0.5, samples=32, refine=0.12)
kit.dirt([o for o in gelcoat_objs + panels + [lid_ns, sole]], amount=0.35, color='#6a604f')

# ───────────────────────── what the game reads ─────────────────────────
kit.anchor('helm', (0, 0.72, 2.02))
kit.anchor('stand', (-0.18, 0.32, DECK + 0.02))
kit.anchor('lantern', LANTERN_HOOK)
for side, (x, y, z) in zip(('l', 'r'), HEAD):
    kit.anchor('headlight_' + side, (x, y, z))
for side, p in zip(('l', 'r'), SCUP):
    kit.anchor('scupper_' + side, p)
kit.anchor('bow', (0, ZB + 0.02, sheer(1)))
kit.anchor('exhaust', (0, PY1 + 0.01, SHAFT_Z), parent_part=p_prop)

deck_boxes = [
    dict(name='console', hx=0.45, z0=-0.88, z1=-0.12, h=1.0),
    dict(name='leaning_post', hx=0.40, z0=LP['y0'], z1=LP['y1'], h=0.82),
    dict(name='stern_bench', hx=0.86, z0=SB['y0'], z1=2.70, h=SB['h'] + 0.08),
    dict(name='cooler_seat', hx=CO['hx'] + 0.02, z0=CO['y0'], z1=CO['y1'], h=0.51),
    dict(name='bow_seat', hx=0.9, z0=FORE_Y, z1=BS['y1'], h=BOWSEAT - DECK + 0.08),
]
meta = dict(kind='boat', hull=dict(zs=ZS, zb=ZB, beam=1.12, deck=DECK, fore=FORE_Y, aft=AFT_Y, rake=RAKE), deck_boxes=deck_boxes,
            ttop=dict(x=TT['x'], y0=TT['y0'], y1=TT['y1'], z=TT['z']), engine=dict(axis_z=AX_Y, steer_arm=round(AX_Y - RAM_Y - 0.05, 3)))

stats = kit.export_bpk('motorboat', lods=[(0.42, 16), (0.13, 48)], meta=meta)

if '--no-preview' not in sys.argv:
    if QUICK and '--views' not in sys.argv:
        kit.preview('motorboat', views=('hero', 'hero_back'), size=(640, 420), samples=12, ground=-0.4)
    else:
        kit.preview('motorboat', views=('hero', 'hero_back', 'side', 'top', 'low'), extra=('ao', 'wire'), size=(800, 520), samples=16, ground=-0.4,
                    closeups={'engine': ((0, 3.1, 0.7), 0.95, 110, 12), 'engine_side': ((0, 3.1, 0.8), 0.95, 80, 5), 'prop': ((0, 3.35, -0.06), 0.3, 140, 10),
                              'console': ((0, -0.3, 1.3), 0.7, 170, 25), 'bow': ((0, -2.6, 1.2), 0.9, -50, 20), 'transom': ((0, 2.75, 0.7), 1.2, 160, 8),
                              'cockpit': ((0, 0.3, 0.9), 2.2, 155, 38), 'bow_side': ((0, -2.5, 0.75), 0.9, 90, 2), 'helm': ((0, -0.3, 1.25), 0.55, 180, 30)})
