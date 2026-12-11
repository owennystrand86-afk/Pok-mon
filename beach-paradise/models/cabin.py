"""The log cabin (src/52-cabin.js): the building itself, the spawn point of the game.

A hand-built cabin of round peeled logs on a fieldstone foundation: saddle-notched corners with log ends of
varying length, chinking between the courses, log gables carrying a ridge beam and two purlins, sawn rafters
under tongue-and-groove roof boards and a standing-seam steel roof (forest green) with fascia, barge boards,
drip edges, a ridge cap, half-round gutters and downpipes. A covered porch across the front on log posts with
knee braces, pole railings and a staircase down to the sand (stringers, treads, risers, handrails, newel posts
with lanterns). A fieldstone chimney on the left gable with the fireplace inside (stone breast, firebox, raised
hearth, mantel beam). Plank doors with iron strap hinges and a thumb latch, casement windows with muntins, sills
and trim, a stovepipe through the roof, flower boxes, porch lanterns and string lights, a woodpile, two
Adirondack chairs. The sunny front is silvered, the logs low down are mossy and stained.

Frame: the game's cabin frame (see models/cabin_layout.py): origin on the floor in the middle of the log walls,
the porch and the front door towards -z (Blender -Y), the fireplace wall at game -x (Blender +X after export).
Measures the game relies on (walls, openings, porch, stairs, roof) are in cabin_layout.py and in meta.

Moving parts (all turn about their own vertical axis: assetPose(m, part, 0, angle, 0)):
  'door'                         the front door, hinged at game x = +0.37; meta.door.sign * angle opens it outward
  'sash_a1' 'sash_a2' ... 'sash_d2'   the casements of windows a (front left), b (front right), c (back),
                                 d (right gable); meta.windows[].sashes[].sign * angle swings each one out
  'stairs'                       the porch stairs, pivot at the top of the stair (0, 0, -CPORCH): the game
                                 scales it vertically to the real drop (meta.stairs.drop is what it was built for)
Materials the game changes: 'window_glass' (replaced by the rain-on-glass shader), 'cabin_bulb' (porch lanterns
and string lights: lit at night).
Anchors: 'lantern_l' 'lantern_r' (porch lanterns), 'newel_l' 'newel_r' (stair lanterns, on 'stairs'),
'fire' (the middle of the firebox floor), 'fire_light' (where the fire's light is), 'kettle_pipe' (stovepipe
cap), 'seat_porch_1' 'seat_porch_2' (eyes of someone in the porch chairs).

    /opt/bl/venv/bin/python models/cabin.py [--quick | --no-preview | --fastao]  -> models/out/cabin.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpkit as kit
import numpy as np
from cabin_layout import *

QUICK = '--quick' in sys.argv
FASTAO = QUICK or '--fastao' in sys.argv
kit.reset()
rng = np.random.default_rng(31)
TAU = 2 * math.pi
R = lambda a, b: float(rng.uniform(a, b))

# ───────────────────────── materials ─────────────────────────
M_LOG = kit.material('log', '#a7835a', rough=0.78, detail='wood', detail_strength=0.85, detail_scale=1.4)
M_LOGEND = kit.material('log_end', '#b99a6e', rough=0.85, detail='grunge', detail_strength=0.6)
M_CHINK = kit.material('chinking', '#b9b09c', rough=0.95, detail='grunge', detail_strength=0.6)
M_STONE = kit.material('fieldstone', '#8e887e', rough=0.9, detail='grunge', detail_strength=0.8, detail_scale=0.7)
M_MORTAR = kit.material('mortar', '#9d978b', rough=0.97, detail='grunge', detail_strength=0.7)
M_FLAG = kit.material('flagstone', '#7c776f', rough=0.8, detail='grunge', detail_strength=0.6)
M_SOOT = kit.material('soot', '#2a2522', rough=0.95, detail='grunge', detail_strength=0.6)
M_TIMBER = kit.material('timber', '#8d6a45', rough=0.72, detail='wood', detail_strength=0.8)       # sawn: rafters, joists, boards
M_FLOOR = kit.material('floorboard', '#9a6c42', rough=0.55, detail='wood', detail_strength=0.7)
M_DECK = kit.material('deckboard', '#8f8576', rough=0.86, detail='wood', detail_strength=0.9)
M_ROOF = kit.paint('roof_steel', '#2f4b3c', gloss=0.45)
M_ROOF_IN = kit.material('roof_steel_under', '#6b6e6c', rough=0.6, metal=0.3)
M_TRIM = kit.paint('trim_cream', '#e4dac3', gloss=0.35, detail='wood', detail_strength=0.35)
M_DOOR = kit.paint('door_red', '#7b2d22', gloss=0.4, detail='wood', detail_strength=0.45)
M_IRON = kit.lib('cast_iron', 'black_iron', rough=0.62)
M_GALV = kit.lib('galvanised')
M_GLASS = kit.material('window_glass', '#cfe6e6', rough=0.04, alpha=0.28, blend='blend', double_sided=True, own=True, cast_shadow=False)
M_LGLASS = kit.lib('glass', 'lantern_glass', cast_shadow=False)
M_BULB = kit.material('cabin_bulb', '#fff1d8', rough=0.4, emissive='#ffb35c', emissive_strength=0.4, own=True, cast_shadow=False)
M_SOIL = kit.material('planter_soil', '#3b2e24', rough=1.0, detail='grunge', detail_strength=0.6)
M_LEAF = kit.material('leaf', '#3f6b2e', rough=0.7, double_sided=True)
M_PETAL = kit.material('petal', '#ffffff', rough=0.6)
M_CHAIR = kit.paint('chair_white', '#e9e5da', gloss=0.3, detail='wood', detail_strength=0.4)
M_MAT = kit.material('doormat', '#8a6a44', rough=1.0, detail='weave', detail_strength=1.0, detail_scale=1.6)
M_CABLE = kit.lib('rubber', 'cable')

ALL = {}
def keep(group, o):
    ALL.setdefault(group, []).extend(o if isinstance(o, list) else [o])
    return o

# Blender authoring frame here: X = game x, Y = game z, Z = up (mirrored into the exporter frame at the end)
def V(x, y, z):
    return (x, z, y)

def gbox(name, sx, sy, sz, x, y, z, mat, bevel=0.004, segments=1, group='misc'):
    return keep(group, kit.box(name, (sx, sz, sy), V(x, y, z), mat=mat, bevel=bevel, segments=segments))

def nrm(v):
    v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)

def beam(name, p0, p1, w, h, mat, up=(0, 1, 0), bevel=0.006, group='misc'):
    """a squared timber from game point p0 to p1: w wide (sideways), h deep (towards `up`, game frame)"""
    A, B = np.array(V(*p0)), np.array(V(*p1)); upb = np.array(V(*up))
    a = nrm(B - A); s = nrm(np.cross(a, upb)); u = np.cross(s, a)
    vs = []
    for P in (A, B):
        for (i, j) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(tuple(P + s * i * w / 2 + u * j * h / 2))
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = kit.mesh_object(name, vs, f, mat)
    kit.fix_normals(o)
    if bevel:
        kit.bevel(o, bevel)
    return keep(group, o)

def quad_beam(name, pts, w, mat, bevel=0.005, group='misc'):
    """a board of width w (along game x) whose side outline is the 4 points pts [(z, y), ...] (counter-clockwise), at x"""
    x0, x1 = w
    vs = [V(x0, y, z) for (z, y) in pts] + [V(x1, y, z) for (z, y) in pts]
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = kit.mesh_object(name, vs, f, mat)
    kit.fix_normals(o)
    if bevel:
        kit.bevel(o, bevel)
    return keep(group, o)

# ───────────────────────── logs ─────────────────────────
def log(name, p0, p1, w=LOG_W, h=LOG_H, n=10, seg=0.62, ends=None, seed=None, mat=M_LOG, endmat=M_LOGEND, group='logs', taper=True):
    """A peeled log from game point p0 to p1 (horizontal), oval w x h, never quite round or straight.
    ends: optional fn(dz) -> (start, end) offsets along the axis per height offset dz (sloped gable cuts)."""
    r = np.random.default_rng(seed if seed is not None else int(rng.integers(1 << 30)))
    A, B = np.array(V(*p0), float), np.array(V(*p1), float)
    L = float(np.linalg.norm(B - A)); a = (B - A) / L
    up = np.array([0, 0, 1.0]); s = nrm(np.cross(a, up))
    k = max(2, int(math.ceil(L / seg)))
    tp = r.uniform(-0.06, 0.06) if taper else 0.0
    ph = r.uniform(0, TAU, 8)
    bow = r.uniform(-0.018, 0.018); sag = r.uniform(-0.01, 0.006)
    th = np.arange(n) * TAU / n
    oor = 1 + 0.03 * np.sin(2 * th + ph[0]) + 0.015 * np.sin(3 * th + ph[1]) + 0.008 * np.sin(5 * th + ph[2])
    cs, sn = np.cos(th), np.sin(th)
    dz = sn * h
    if ends is not None:
        st = np.array([ends(z)[0] for z in dz]); en = np.array([ends(z)[1] for z in dz])
    else:
        st = np.zeros(n); en = np.full(n, L)
    verts, uvs_v = [], []
    for i in range(k + 1):
        t = i / k
        along = st + (en - st) * t
        tt = along / L
        rad = (1 + tp * (tt - 0.5) * 2 + 0.022 * np.sin(tt * L * 1.1 + ph[3]) + 0.012 * np.sin(tt * L * 2.9 + ph[4])) * oor
        off_s = bow * np.sin(tt * math.pi + ph[5] * 0.2)
        off_u = sag * np.sin(tt * math.pi)
        for j in range(n):
            P = A + a * along[j] + s * (cs[j] * w * rad[j] + off_s[j]) + up * (sn[j] * h * rad[j] + off_u[j])
            verts.append(tuple(P))
    faces, uv = [], []
    circ = TAU * (w + h) / 2
    for i in range(k):
        for j in range(n):
            j2 = (j + 1) % n
            q = (i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j)
            faces.append(q)
            u0, u1 = i / k * L, (i + 1) / k * L
            v0, v1 = j / n * circ, (j + 1) / n * circ
            uv += [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    # chamfered ends: a ring pulled in by 12 mm and pushed out by 8 mm, then the sawn face
    nv = len(verts)
    for end, i in ((0, 0), (1, k)):
        sgn = -1 if end == 0 else 1
        ring = []
        for j in range(n):
            P = np.array(verts[i * n + j])
            c = A + a * ((st[j] if end == 0 else en[j])) + up * 0
            # inset towards the log axis
            axisP = A + a * float(np.dot(P - A, a))
            P2 = P + (axisP - P) * (0.014 / max(np.linalg.norm(P - axisP), 1e-6)) + a * sgn * 0.008
            ring.append(len(verts)); verts.append(tuple(P2))
        for j in range(n):
            j2 = (j + 1) % n
            o0, o1 = i * n + j, i * n + j2
            q = (o0, ring[j], ring[j2], o1) if end == 0 else (o0, o1, ring[j2], ring[j])
            faces.append(q)
            uv += [(0, 0), (0, 0.01), (0.01, 0.01), (0.01, 0)]
        cap = tuple(reversed(ring)) if end == 0 else tuple(ring)
        faces.append(cap)
        for vi in cap:
            P = np.array(verts[vi]); uv.append((float(np.dot(P, s)), float(P[2])))
    o = kit.mesh_object(name, verts, faces, mat, uvs=uv)
    o.data.materials.append(endmat)
    me = o.data
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
        if len(p.vertices) > 4:
            p.material_index = 1
    kit.fix_normals(o)
    me.set_sharp_from_angle(angle=math.radians(38))
    return keep(group, o)

def cut_spans(a0, a1, y, axis_wall):
    """pieces [a, b] of a log at height y running from a0 to a1, with the openings of that wall left out"""
    segs = [[a0, a1]]
    for (wall, b0, b1, y0, y1) in OPENINGS:
        if wall != axis_wall:
            continue
        if not (y - LOG_H < y1 - 0.03 and y + LOG_H > y0 + 0.03):
            continue
        out = []
        for (p, q) in segs:
            if b1 <= p or b0 >= q:
                out.append([p, q]); continue
            if b0 > p: out.append([p, b0])
            if b1 < q: out.append([b1, q])
        segs = out
    return [s for s in segs if s[1] - s[0] > 0.15]

def gable_ends(yc, full0, full1):
    """sloped end offsets for a gable log centred at height yc spanning game z from full0 to full1 (full length)"""
    def f(dz):
        y = yc + dz + 0.02
        lim = CD - (y - SEAT_Y - (RV if y > SEAT_Y else 0.0)) / SLOPE     # in the gable: up to the roof boards; outside it: under the rafters
        z0 = max(full0, -lim); z1 = min(full1, lim)
        return (z0 - full0, z1 - full0)
    return f

walls_logs = []
# front and back walls (logs along x)
for k in range(10):
    y = Y_FB0 + k * COURSE
    for zw, wall in ((-CD, 'front'), (CD, 'back')):
        e0, e1 = -CW - R(0.26, 0.5), CW + R(0.26, 0.5)
        if k == 9:
            e0, e1 = -GABLE_X + 0.02, GABLE_X - 0.02       # the eave plates run out under the gable overhang
        for (a, b) in cut_spans(e0, e1, y, wall):
            walls_logs.append(log('log_%s_%d_%d' % (wall, k, int(a * 10)), (a, y, zw), (b, y, zw)))
# side walls and gables (logs along z)
yk = Y_S0
k = 0
while yk + LOG_H < RIDGE_UNDER - RV - 0.1:
    for xw, wall in ((-CW, 'left'), (CW, 'right')):
        e0, e1 = -CD - R(0.26, 0.5), CD + R(0.26, 0.5)
        bot = yk - LOG_H + 0.02
        lim = CD - (bot - SEAT_Y - (RV if bot > SEAT_Y else 0.0)) / SLOPE
        if lim < 0.3:
            continue
        e0, e1 = max(e0, -lim), min(e1, lim)
        for (a, b) in cut_spans(e0, e1, yk, wall):
            walls_logs.append(log('log_%s_%d_%d' % (wall, k, int(a * 10)), (xw, yk, a), (xw, yk, b), ends=gable_ends(yk, a, b)))
    yk += COURSE; k += 1

# chinking between the courses of each wall (a flat mortar band, recessed behind the log crowns)
chink = []
def chink_run(name, p0, p1, y, wall, axis):
    for (a, b) in cut_spans(p0, p1, y, wall):
        if axis == 'x':
            chink.append(gbox(name + '_%d' % int(a * 10), b - a, 0.1, 0.2, (a + b) / 2, y, p_const[0], M_CHINK, bevel=0.012, group='chink'))
        else:
            chink.append(gbox(name + '_%d' % int(a * 10), 0.2, 0.1, b - a, p_const[0], y, (a + b) / 2, M_CHINK, bevel=0.012, group='chink'))
for k in range(9):
    yb = Y_FB0 + k * COURSE + COURSE / 2
    for zw, wall in ((-CD, 'front'), (CD, 'back')):
        p_const = (zw,)
        chink_run('chink_%s_%d' % (wall, k), -CW + 0.05, CW - 0.05, yb, wall, 'x')
yk = Y_S0 + COURSE / 2
k = 0
while yk < CWALL + 1.9:
    for xw, wall in ((-CW, 'left'), (CW, 'right')):
        top = yk + 0.05
        lim = CD - (top - SEAT_Y - RV + 0.03) / SLOPE if top > SEAT_Y else CD - 0.05
        if lim < 0.4:
            continue
        p_const = (xw,)
        chink_run('chink_%s_%d' % (wall, k), -min(lim, CD - 0.05), min(lim, CD - 0.05), yk, wall, 'z')
    yk += COURSE; k += 1

# ───────────────────────── sills, floor, porch deck ─────────────────────────
for zw in (-CD, CD):
    gbox('sill_%d' % zw, 2 * CW + 0.3, 0.16, 0.3, 0, -0.18, zw, M_TIMBER, bevel=0.01, group='timber')
for i, x in enumerate(np.arange(-CW + 0.165 + 0.08, CW - 0.165, 0.162)):
    gbox('floor_%d' % i, 0.158, 0.032, 2 * CD - 0.33, x + R(-0.003, 0.003), -0.016, 0, M_FLOOR, bevel=0.003, group='floor')
# the porch: joists on a rim log, deck boards along the front wall
for i, x in enumerate(np.arange(-CW + 0.1, CW, 0.62)):
    gbox('pjoist_%d' % i, 0.05, 0.2, CPORCH - CD - 0.25, x, -0.14, -(CD + CPORCH) / 2 - 0.05, M_TIMBER, bevel=0.004, group='timber')
log('porch_rim_front', (-CW - 0.2, -0.17, -CPORCH + 0.07), (CW + 0.2, -0.17, -CPORCH + 0.07), w=0.12, h=0.12, group='logs')
for sx in (-1, 1):
    log('porch_rim_%d' % sx, (sx * (CW + 0.02), -0.19, -CD - 0.05), (sx * (CW + 0.02), -0.19, -CPORCH + 0.1), w=0.12, h=0.11, group='logs')
zz = -CD - 0.2
i = 0
while zz > -CPORCH + 0.02:
    wdt = 0.138
    gbox('deck_%d' % i, 2 * CW + 0.22 + R(-0.03, 0.03), 0.034, wdt, R(-0.02, 0.02), -0.017, zz - wdt / 2, M_DECK, bevel=0.004, group='deck')
    zz -= wdt + 0.007; i += 1
gbox('deck_nosing', 2 * CW + 0.26, 0.04, 0.05, 0, -0.02, -CPORCH - 0.01, M_DECK, bevel=0.006, group='deck')
# threshold of the front door and the back doorway
gbox('threshold_front', DOOR[2] - DOOR[1] + 0.08, 0.035, 0.36, (DOOR[1] + DOOR[2]) / 2, 0.005, -CD, M_TIMBER, bevel=0.006, group='timber')
gbox('threshold_back', BACKDOOR[2] - BACKDOOR[1] + 0.08, 0.035, 0.36, (BACKDOOR[1] + BACKDOOR[2]) / 2, 0.005, CD, M_TIMBER, bevel=0.006, group='timber')

# ───────────────────────── stone: foundation, piers, chimney, fireplace ─────────────────────────
stones = []
def stone(name, size, loc, yaw=0.0, jit=0.03, mat=M_STONE, back=None):
    """a rough block; back: the (game frame) direction of its face that is buried in mortar, which is left out"""
    o = kit.box(name, size, loc, rot=(R(-0.03, 0.03), R(-0.03, 0.03), yaw), mat=mat)
    rr = np.random.default_rng(int(rng.integers(1 << 30)))
    sx, sy, sz = size
    J = rr.uniform(-1, 1, (8, 3)) * np.array([min(jit, sx * 0.15), min(jit, sy * 0.15), min(jit, sz * 0.18)])
    kit.deform(o, lambda P: P + J[:len(P)])
    if back is not None:
        import bmesh
        from mathutils import Vector
        d = Vector(V(*back)).normalized(); Rm = o.matrix_world.to_3x3()
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (Rm @ f.normal).normalized().dot(d) > 0.9], context='FACES')
        bm.to_mesh(o.data); bm.free()
    stones.append(o)
    return o

def stone_face(name, o, a, nrm_, w, y0, y1, hmin=0.18, hmax=0.3, lmin=0.3, lmax=0.62, depth=0.22, skip=None):
    """a face of fieldstone: rows of stones along a (unit, horizontal, game frame) from o for w metres, out along nrm_"""
    o, a, nrm_ = np.array(o, float), np.array(a, float), np.array(nrm_, float)
    y = y0; row = 0
    while y < y1 - 0.04:
        hh = min(R(hmin, hmax), y1 - y)
        if y1 - y - hh < hmin * 0.6:
            hh = y1 - y
        u = -R(0, lmax * 0.6) if row % 2 else 0.0
        while u < w - 0.03:
            ln = min(R(lmin, lmax), w - u)
            if ln < 0.08:
                break
            cu = max(u, 0) + (min(u + ln, w) - max(u, 0)) / 2
            lnc = min(u + ln, w) - max(u, 0)
            c = o + a * cu + nrm_ * R(-0.012, 0.025)
            if not (skip and skip(c, y + hh / 2)):
                g = V(c[0], y + hh / 2, c[2])
                yaw = math.atan2(a[2], a[0])
                stone('%s_%d_%d' % (name, row, int(u * 100)), (lnc - 0.025, depth, hh - 0.025), g, yaw=yaw, back=-nrm_)
            u += ln
        y += hh; row += 1

FOUND_Y0, FOUND_Y1 = -1.25, -0.25
# the foundation wall under the logs: stones on the outer faces round a mortar core
for (o, a, nn, w) in (((-CW - 0.24, 0, -CD - 0.24), (1, 0, 0), (0, 0, -1), 2 * CW + 0.48),
                      ((CW + 0.24, 0, CD + 0.24), (-1, 0, 0), (0, 0, 1), 2 * CW + 0.48),
                      ((-CW - 0.24, 0, CD + 0.24), (0, 0, -1), (-1, 0, 0), 2 * CD + 0.48),
                      ((CW + 0.24, 0, -CD - 0.24), (0, 0, 1), (1, 0, 0), 2 * CD + 0.48)):
    o2 = np.array(o) + np.array(nn) * -0.1
    stone_face('fnd_%d_%d' % (a[0], a[2]), o2, a, nn, w, FOUND_Y0, FOUND_Y1,
               skip=(lambda c, y: abs(c[2]) < 0.9 and c[0] < -CW - 0.1) if a[2] != 0 and nn[0] < 0 else None)
for zw in (-CD, CD):
    gbox('fnd_core_%d' % zw, 2 * CW + 0.3, FOUND_Y1 - FOUND_Y0 - 0.02, 0.36, 0, (FOUND_Y0 + FOUND_Y1) / 2, zw, M_MORTAR, bevel=0, group='mortar')
for xw in (-CW, CW):
    gbox('fnd_core_x%d' % xw, 0.36, FOUND_Y1 - FOUND_Y0 - 0.02, 2 * CD, xw, (FOUND_Y0 + FOUND_Y1) / 2, 0, M_MORTAR, bevel=0, group='mortar')
# piers under the porch rim
for i, x in enumerate((-CW, ) + POST_X[1:3] + (CW, )):
    for z in (-CPORCH + 0.08, -(CD + CPORCH) / 2 - 0.1) if abs(x) > 4 else (-CPORCH + 0.08, ):
        for j, (y0, y1) in enumerate(((FOUND_Y0, -0.62), (-0.62, -0.27))):
            stone('pier_%d_%d_%d' % (i, int(z * 10), j), (0.46 + R(-0.03, 0.03), 0.46 + R(-0.03, 0.03), y1 - y0 - 0.02), V(x, (y0 + y1) / 2, z), yaw=R(-0.1, 0.1))

# the chimney: a wide firebox base, sloped shoulders, then the stack, all fieldstone
CH_X0, CH_X1, CH_Z = -CW - 0.17, -CW - 1.35, 0.86           # base: from the wall out, half width
ST_X0, ST_X1, ST_Z = -CW - 0.64, -CW - 1.34, 0.36           # stack
CH_BASE_TOP, SHOULDER_TOP, CH_TOP = 1.65, 2.45, RIDGE_UNDER + 0.95
for (o, a, nn, w, y0, y1) in (
        ((CH_X0, 0, -CH_Z), (-1, 0, 0), (0, 0, -1), CH_X0 - CH_X1, FOUND_Y0, CH_BASE_TOP),
        ((CH_X1, 0, CH_Z), (1, 0, 0), (0, 0, 1), CH_X0 - CH_X1, FOUND_Y0, CH_BASE_TOP),
        ((CH_X1, 0, -CH_Z), (0, 0, 1), (-1, 0, 0), 2 * CH_Z, FOUND_Y0, CH_BASE_TOP)):
    stone_face('chb_%d_%d' % (a[0], a[2]), o, a, nn, w, y0, y1, hmin=0.2, hmax=0.32, lmin=0.3, lmax=0.6, depth=0.3)
# shoulders: courses stepping in from the base to the stack
ys = CH_BASE_TOP
steps = 4
for s_ in range(steps):
    t = (s_ + 1) / steps
    hz = CH_Z + (ST_Z - CH_Z) * t; x0 = CH_X0 + (ST_X0 - CH_X0) * t
    hh = (SHOULDER_TOP - CH_BASE_TOP) / steps
    for (o, a, nn, w) in (((x0, 0, -hz), (-1, 0, 0), (0, 0, -1), x0 - CH_X1), ((CH_X1, 0, hz), (1, 0, 0), (0, 0, 1), x0 - CH_X1),
                          ((CH_X1, 0, -hz), (0, 0, 1), (-1, 0, 0), 2 * hz)):
        stone_face('chs_%d_%d_%d' % (s_, a[0], a[2]), o, a, nn, w, ys, ys + hh, hmin=hh * 0.95, hmax=hh, lmin=0.26, lmax=0.5, depth=0.26)
    # a sloped mortar wash on each step
    gbox('chwash_%d' % s_, x0 - CH_X1 + 0.04, 0.05, 2 * hz + 0.04, (x0 + CH_X1) / 2, ys + hh - 0.02, 0, M_MORTAR, bevel=0.015, group='mortar')
    ys += hh
for (o, a, nn, w) in (((ST_X0, 0, -ST_Z), (-1, 0, 0), (0, 0, -1), ST_X0 - ST_X1), ((ST_X1, 0, ST_Z), (1, 0, 0), (0, 0, 1), ST_X0 - ST_X1),
                      ((ST_X1, 0, -ST_Z), (0, 0, 1), (-1, 0, 0), 2 * ST_Z), ((ST_X0, 0, ST_Z), (0, 0, -1), (1, 0, 0), 2 * ST_Z)):
    stone_face('chst_%d_%d' % (a[0], a[2]), o, a, nn, w, SHOULDER_TOP, CH_TOP, hmin=0.16, hmax=0.26, lmin=0.24, lmax=0.42, depth=0.2)
BR_X = -CW + 0.165 + 0.42                       # face of the breast in the room
FB_HW, FB_Y0, FB_Y1, FB_BACK = 0.46, 0.17, 0.98, -CW - 0.72
def core(name, x0, x1, y0, y1, z0, z1):
    """a mortar core box, with the firebox left hollow where it passes through"""
    hx0, hx1, hy0, hy1, hz = FB_BACK - 0.02, BR_X + 0.02, FB_Y0 - 0.06, FB_Y1 + 0.26, FB_HW
    def b(nm, a0, a1, b0, b1, c0, c1):
        if a1 - a0 > 0.01 and b1 - b0 > 0.01 and c1 - c0 > 0.01:
            gbox(nm, a1 - a0, b1 - b0, c1 - c0, (a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2, M_MORTAR, bevel=0, group='mortar')
    if x1 <= hx0 or x0 >= hx1:
        return b(name, x0, x1, y0, y1, z0, z1)
    b(name + '_lo', x0, x1, y0, max(y0, hy0), z0, z1); b(name + '_hi', x0, x1, min(y1, hy1), y1, z0, z1)
    ya, yb = max(y0, hy0), min(y1, hy1)
    b(name + '_l', x0, x1, ya, yb, z0, -hz); b(name + '_r', x0, x1, ya, yb, hz, z1)
    b(name + '_back', x0, hx0, ya, yb, -hz, hz)
core('ch_core', CH_X1 + 0.05, CH_X0 - 0.05, FOUND_Y0, CH_BASE_TOP, -CH_Z + 0.05, CH_Z - 0.05)
gbox('st_core', ST_X0 - ST_X1 - 0.08, CH_TOP - SHOULDER_TOP + 0.6, 2 * ST_Z - 0.08, (ST_X0 + ST_X1) / 2, (CH_TOP + SHOULDER_TOP - 0.6) / 2, 0, M_MORTAR, bevel=0, group='mortar')
# the cap: a flat stone slab on stone corner posts, the flue showing dark between
gbox('ch_cap', ST_X0 - ST_X1 + 0.14, 0.07, 2 * ST_Z + 0.14, (ST_X0 + ST_X1) / 2, CH_TOP + 0.05, 0, M_FLAG, bevel=0.015, group='flag')
gbox('ch_flue', ST_X0 - ST_X1 - 0.3, 0.06, 2 * ST_Z - 0.3, (ST_X0 + ST_X1) / 2, CH_TOP - 0.005, 0, M_SOOT, bevel=0, group='soot')
for sx in (-1, 1):
    for sz in (-1, 1):
        stone('ch_post_%d_%d' % (sx, sz), (0.14, 0.14, 0.2), V((ST_X0 + ST_X1) / 2 + sx * 0.25, CH_TOP + 0.18, sz * (ST_Z - 0.08)), jit=0.01)
gbox('ch_cap2', ST_X0 - ST_X1 + 0.2, 0.08, 2 * ST_Z + 0.2, (ST_X0 + ST_X1) / 2, CH_TOP + 0.32, 0, M_FLAG, bevel=0.02, group='flag')

# the fireplace inside: a stone breast round the firebox, a raised flagstone hearth, a mantel beam
BR_HW, BR_TOP = 1.0, 2.55
def breast_skip(c, y):
    return abs(c[2]) < FB_HW + 0.02 and y < FB_Y1 + 0.02
stone_face('breast_front', (BR_X, 0, -BR_HW), (0, 0, 1), (1, 0, 0), 2 * BR_HW, 0.17, BR_TOP, hmin=0.18, hmax=0.27, lmin=0.24, lmax=0.5, depth=0.24, skip=breast_skip)
for sz in (-1, 1):
    stone_face('breast_side_%d' % sz, (-CW + 0.16, 0, sz * BR_HW), (1, 0, 0), (0, 0, sz), BR_X - (-CW + 0.16), 0.17, BR_TOP, hmin=0.18, hmax=0.27, lmin=0.2, lmax=0.4, depth=0.22)
core('breast_core', -CW + 0.1, BR_X - 0.08, 0.1, BR_TOP, -BR_HW + 0.04, BR_HW - 0.04)
# firebox: sooty stone cheeks splayed towards the back, a back wall, a floor of firebrick
fb = []
for sz in (-1, 1):
    fb.append(keep('soot', kit.mesh_object('fb_cheek_%d' % sz, [V(BR_X + 0.01, FB_Y0, sz * FB_HW), V(FB_BACK, FB_Y0, sz * (FB_HW - 0.16)), V(FB_BACK, FB_Y1 + 0.25, sz * (FB_HW - 0.16)), V(BR_X + 0.01, FB_Y1, sz * FB_HW)],
                                       [(0, 1, 2, 3)], M_SOOT)))
fb.append(keep('soot', kit.mesh_object('fb_back', [V(FB_BACK, FB_Y0, -FB_HW + 0.16), V(FB_BACK, FB_Y0, FB_HW - 0.16), V(FB_BACK, FB_Y1 + 0.25, FB_HW - 0.16), V(FB_BACK, FB_Y1 + 0.25, -FB_HW + 0.16)], [(0, 1, 2, 3)], M_SOOT)))
fb.append(keep('soot', kit.mesh_object('fb_top', [V(BR_X + 0.01, FB_Y1, -FB_HW), V(BR_X + 0.01, FB_Y1, FB_HW), V(FB_BACK, FB_Y1 + 0.25, FB_HW - 0.16), V(FB_BACK, FB_Y1 + 0.25, -FB_HW + 0.16)], [(0, 1, 2, 3)], M_SOOT)))
FB_C = np.array(V((BR_X + FB_BACK) / 2, (FB_Y0 + FB_Y1) / 2, 0.0))
for o in fb:                                   # single faces: make each one face into the firebox
    p = o.data.polygons[0]
    if np.dot(FB_C - np.array(p.center), np.array(p.normal)) < 0:
        o.data.flip_normals()
for o in fb:
    # all faces must look into the firebox (towards +x of the back wall)
    me = o.data
    c = np.mean([v.co for v in me.vertices], axis=0)
    n = me.polygons[0].normal
    inward = np.array([1.0, 0, 0]) if o.name == 'fb_back' else (np.array([0, -np.sign(c[1]), 0]) if 'cheek' in o.name else np.array([0, 0, -1.0]))
    if np.dot(np.array(n), inward) < 0:
        me.flip_normals()
for i, x in enumerate(np.arange(FB_BACK + 0.06, BR_X, 0.11)):
    gbox('firebrick_%d' % i, 0.105, 0.05, 2 * FB_HW - 0.03, x + 0.05, FB_Y0 - 0.025, 0, M_SOOT, bevel=0.004, group='soot')
# hearth: a raised slab of flagstones on a stone kerb in front of the firebox
HR_X1, HR_HW = BR_X + 0.62, 1.12
for i in range(3):
    for j in range(2):
        z0 = -HR_HW + i * (2 * HR_HW / 3); x0 = BR_X + j * 0.31
        o = keep('flag', kit.box('hearth_%d_%d' % (i, j), (0.305, 2 * HR_HW / 3 - 0.008, 0.05), V(x0 + 0.155, 0.145, z0 + HR_HW / 3), mat=M_FLAG, bevel=0.01))
for i, (a, b, c_, w) in enumerate(((BR_X + 0.62, -HR_HW, BR_X + 0.62, HR_HW), )):
    pass
gbox('hearth_kerb', HR_X1 - BR_X + 0.02, 0.12, 2 * HR_HW + 0.02, (HR_X1 + BR_X) / 2, 0.06, 0, M_STONE, bevel=0.015, group='stone_box')
# the mantel: a hewn beam on the breast
log('mantel', (BR_X + 0.06, 1.32, -BR_HW - 0.12), (BR_X + 0.06, 1.32, BR_HW + 0.12), w=0.13, h=0.11, n=10, taper=False, group='logs')
gbox('mantel_top', 0.26, 0.04, 2 * BR_HW + 0.3, BR_X + 0.06, 1.45, 0, M_TIMBER, bevel=0.008, group='timber')

# ───────────────────────── openings: bucks, rough sills, headers, trim, sills ─────────────────────────
def opening_frame(op, name, door=False):
    wall, a0, a1, y0, y1 = op
    if wall in ('front', 'back'):
        zw = -CD if wall == 'front' else CD; out = -1 if wall == 'front' else 1
        P = lambda a, y, d: (a, y, zw + out * d)               # along, height, depth outwards
        S = lambda sa, sy, sd: (sa, sy, sd)
    else:
        xw = CW if wall == 'right' else -CW; out = 1 if wall == 'right' else -1
        P = lambda a, y, d: (xw + out * d, y, a)
        S = lambda sa, sy, sd: (sd, sy, sa)
    T = 2 * LOG_W
    def box(nm, sa, sy, sd, a, y, d, mat, bevel=0.006, group='trim'):
        sx_, sy_, sz_ = S(sa, sy, sd); x, yy, z = P(a, y, d)
        return gbox(name + '_' + nm, sx_, sy_, sz_, x, yy, z, mat, bevel=bevel, group=group)
    # bucks: planks across the wall thickness on the sides and the head, the cut log ends behind them
    box('buck_l', 0.05, y1 - y0 + 0.05, T, a0 + 0.025, (y0 + y1) / 2, 0, M_TIMBER, group='timber')
    box('buck_r', 0.05, y1 - y0 + 0.05, T, a1 - 0.025, (y0 + y1) / 2, 0, M_TIMBER, group='timber')
    box('buck_h', a1 - a0, 0.05, T, (a0 + a1) / 2, y1 - 0.025, 0, M_TIMBER, group='timber')
    # the gap up to the log above and down to the log below: blocking
    wall_y0 = Y_FB0 if wall in ('front', 'back') else Y_S0
    ycs = [wall_y0 + k * COURSE for k in range(20)]
    uncut = [yc for yc in ycs if not (yc - LOG_H < y1 - 0.03 and yc + LOG_H > y0 + 0.03)]
    above = min([yc - LOG_H for yc in uncut if yc > y1] + [y1 + 0.2])
    if above > y1 + 0.01:
        box('header', a1 - a0 + 0.1, above - y1 + 0.03, T - 0.06, (a0 + a1) / 2, (above + y1) / 2, 0, M_TIMBER, bevel=0.004, group='timber')
    if not door:
        below = max([yc + LOG_H for yc in uncut if yc < y0] + [y0 - 0.2])
        if below < y0 - 0.01:
            box('rsill', a1 - a0 + 0.1, y0 - below + 0.02, T - 0.06, (a0 + a1) / 2, (below + y0) / 2, 0, M_TIMBER, bevel=0.004, group='timber')
        # sloped exterior sill and the stool inside
        box('sill', a1 - a0 + 0.24, 0.045, 0.12, (a0 + a1) / 2, y0 - 0.02, T / 2 + 0.04, M_TRIM, bevel=0.006)
        box('stool', a1 - a0 + 0.2, 0.035, 0.1, (a0 + a1) / 2, y0 - 0.005, -T / 2 - 0.03, M_TRIM, bevel=0.006)
        box('apron', a1 - a0 + 0.1, 0.11, 0.022, (a0 + a1) / 2, y0 - 0.09, -T / 2 - 0.012, M_TRIM, bevel=0.004)
    # casings on both faces; outside a head casing with a drip cap
    for side, d in ((1, T / 2 + 0.012), (-1, -T / 2 - 0.012)):
        ytop = y1 + 0.1
        ybot = y0 if door or side < 0 else y0 - 0.0
        box('cas_l_%d' % side, 0.1, ytop - ybot, 0.024, a0 - 0.05 + 0.0, (ytop + ybot) / 2, d, M_TRIM)
        box('cas_r_%d' % side, 0.1, ytop - ybot, 0.024, a1 + 0.05, (ytop + ybot) / 2, d, M_TRIM)
        box('cas_h_%d' % side, a1 - a0 + 0.26, 0.13, 0.026, (a0 + a1) / 2, y1 + 0.065, d, M_TRIM)
        if side > 0:
            box('drip', a1 - a0 + 0.3, 0.025, 0.05, (a0 + a1) / 2, y1 + 0.14, d + 0.012, M_TRIM)
    return P

for nm, op in (('win_a', WIN_A), ('win_b', WIN_B), ('win_c', WIN_C), ('win_d', WIN_D)):
    opening_frame(op, nm)
opening_frame(DOOR, 'door', door=True)
opening_frame(BACKDOOR, 'bdoor', door=True)

# ───────────────────────── window sashes (moving parts) ─────────────────────────
sash_parts, win_meta = [], []
LITES = {'a': (2, 3), 'b': (2, 3), 'c': (1, 2), 'd': (2, 3)}
for wid, op in WINDOWS.items():
    wall, a0, a1, y0, y1 = op
    ca0, ca1, cy0, cy1 = a0 + 0.05, a1 - 0.05, y0 + 0.0, y1 - 0.05      # inside the bucks and over the sill
    if wall in ('front', 'back'):
        zw = -CD if wall == 'front' else CD; out = -1 if wall == 'front' else 1
        P = lambda a, y, d, zw=zw, out=out: (a, y, zw + out * d)
        S = lambda sa, sy, sd: (sa, sy, sd)
        nvec = (0, 0, out)
    else:
        xw = CW if wall == 'right' else -CW; out = 1 if wall == 'right' else -1
        P = lambda a, y, d, xw=xw, out=out: (xw + out * d, y, a)
        S = lambda sa, sy, sd: (sd, sy, sa)
        nvec = (out, 0, 0)
    DPL = LOG_W + 0.012 - 0.0225                    # sash centre plane, flush with the outer casings
    half = (ca1 - ca0) / 2
    nc, nr = LITES[wid]
    sashes = []
    for k_, (h0, h1, hinge) in enumerate(((ca0, ca0 + half, ca0), (ca0 + half, ca1, ca1))):
        objs = []
        def sb(nm, sa, sy, sd, a, y, d, mat=M_TRIM, bevel=0.004):
            sx_, sy_, sz_ = S(sa, sy, sd); x, yy, z = P(a, y, d)
            o = kit.box('sash_%s%d_%s' % (wid, k_ + 1, nm), (sx_, sz_, sy_), V(x, yy, z), mat=mat, bevel=bevel)
            objs.append(o); return o
        st, rl, th = 0.055, 0.065, 0.045
        w_ = h1 - h0 - 0.006; c_ = (h0 + h1) / 2; hh = cy1 - cy0 - 0.006; cyy = (cy0 + cy1) / 2
        sb('stile_a', st, hh, th, h0 + 0.003 + st / 2, cyy, DPL)
        sb('stile_b', st, hh, th, h1 - 0.003 - st / 2, cyy, DPL)
        sb('rail_t', w_ - 2 * st, rl, th, c_, cy1 - 0.003 - rl / 2, DPL)
        sb('rail_b', w_ - 2 * st, rl + 0.025, th, c_, cy0 + 0.003 + (rl + 0.025) / 2, DPL)
        gx0, gx1, gy0, gy1 = h0 + 0.003 + st, h1 - 0.003 - st, cy0 + 0.003 + rl + 0.025, cy1 - 0.003 - rl
        for i in range(1, nc):
            sb('mv_%d' % i, 0.022, gy1 - gy0, 0.03, gx0 + (gx1 - gx0) * i / nc, (gy0 + gy1) / 2, DPL, bevel=0.003)
        for i in range(1, nr):
            sb('mh_%d' % i, gx1 - gx0, 0.022, 0.03, (gx0 + gx1) / 2, gy0 + (gy1 - gy0) * i / nr, DPL, bevel=0.003)
        # the glass: one pane behind the muntins
        sx_, sy_, sz_ = S(gx1 - gx0 + 0.02, gy1 - gy0 + 0.02, 0.004)
        x, yy, z = P((gx0 + gx1) / 2, (gy0 + gy1) / 2, DPL - 0.004)
        g = kit.box('sash_%s%d_glass' % (wid, k_ + 1), (sx_, sz_, sy_), V(x, yy, z), mat=M_GLASS)
        objs.append(g)
        # a small iron handle (on the free stile, inside) and two butt hinges on the hinged stile
        free_a = h1 - 0.03 if hinge == h0 else h0 + 0.03
        for o in [sb('handle', 0.018, 0.1, 0.03, free_a, cyy, DPL - 0.04, mat=M_IRON, bevel=0.004)]:
            pass
        for yh in (cy0 + 0.12, cy1 - 0.12):
            hx, hy, hz = P(hinge, yh, DPL + 0.03)
            objs.append(kit.cylinder('sash_%s%d_hinge_%d' % (wid, k_ + 1, int(yh * 100)), 0.008, 0.08, V(hx, hy, hz), mat=M_IRON, verts=8))
        hx, hy, hz = P(hinge, cyy, DPL + 0.03)
        pivot = V(hx, hy, hz)
        # which way swings the free end out (rotation about game y: x' = x cos t + z sin t, z' = -x sin t + z cos t)
        dfree = np.array(P(c_, 0, DPL)) - np.array(P(hinge, 0, DPL)); dfree[1] = 0
        def end(t):
            return np.array([dfree[0] * math.cos(t) + dfree[2] * math.sin(t), 0, -dfree[0] * math.sin(t) + dfree[2] * math.cos(t)])
        sign = 1 if end(1.2) @ np.array(nvec) > end(-1.2) @ np.array(nvec) else -1
        nm = 'sash_%s%d' % (wid, k_ + 1)
        sashes.append(dict(name=nm, sign=sign, hinge=[round(v, 4) for v in (hx, hy, hz)]))
        sash_parts.append((nm, objs, pivot))
        keep('sash', objs)
    cpt = P((a0 + a1) / 2, (y0 + y1) / 2, 0)
    win_meta.append(dict(id=wid, wall=wall, rect=[a0, a1, y0, y1], centre=[round(v, 4) for v in cpt], normal=list(nvec), sashes=sashes))

# ───────────────────────── the front door (moving part) ─────────────────────────
door_objs = []
D0, D1, DH = DOOR[1] + 0.05, DOOR[2] - 0.05, DOOR[4] - 0.05
DFACE = -CD - LOG_W - 0.012 - 0.012                 # outer face of the leaf, flush with the casings
DT = 0.045
nb = 6
bw = (D1 - D0 - 0.006) / nb
for i in range(nb):
    o = kit.box('door_board_%d' % i, (bw - 0.004, DT, DH - 0.012), V(D0 + 0.003 + bw * (i + 0.5), DH / 2 + 0.004, DFACE + DT / 2), mat=M_DOOR, bevel=0.006, segments=2)
    door_objs.append(o)
# ledges and a brace on the inside face
for y in (0.28, 1.06, DH - 0.26):
    door_objs.append(kit.box('door_ledge_%d' % int(y * 100), (D1 - D0 - 0.1, 0.03, 0.15), V((D0 + D1) / 2, y, DFACE + DT + 0.015), mat=M_DOOR, bevel=0.008))
for i, (ya, yb) in enumerate(((0.36, 0.98), (1.14, DH - 0.34))):
    door_objs.append(beam('door_brace_%d' % i, (D1 - 0.1, ya, DFACE + DT + 0.015), (D0 + 0.1, yb, DFACE + DT + 0.015), 0.03, 0.13, M_DOOR, up=(0, 0, 1), bevel=0.007, group='door'))
# strap hinges on the outside face, with the pintles on the frame (the pintles stay with the frame)
hinge_x = D1 + 0.01
for y in (0.32, DH - 0.3):
    strap = kit.strap('door_strap_%d' % int(y * 100), [V(hinge_x - 0.005, y, DFACE - 0.004), V(hinge_x - 0.35, y, DFACE - 0.004), V(D0 + 0.2, y, DFACE - 0.004)],
                      [0.055, 0.048, 0.03], 0.005, mat=M_IRON, width_axis=(0, 0, 1))
    door_objs.append(strap)
    door_objs.append(kit.cylinder('door_knuckle_%d' % int(y * 100), 0.014, 0.075, V(hinge_x + 0.004, y, DFACE - 0.012), mat=M_IRON, verts=10))
    for k_, xx in enumerate((D1 - 0.08, D1 - 0.3, D1 - 0.55, D0 + 0.26)):
        door_objs.append(kit.rivet('door_nail_%d_%d' % (int(y * 100), k_), V(xx, y, DFACE - 0.009), (0, -1, 0), 0.008, mat=M_IRON))
    keep('frame_iron', kit.box('door_pintle_%d' % int(y * 100), (0.05, 0.04, 0.02), V(hinge_x + 0.04, y - 0.05, DFACE - 0.01), mat=M_IRON, bevel=0.003))
# thumb latch outside, a bar and keeper inside
LX = D0 + 0.1
door_objs.append(kit.strap('door_latch_plate', [V(LX, 0.98, DFACE - 0.003), V(LX, 1.24, DFACE - 0.003)], [0.03, 0.03], 0.004, mat=M_IRON, width_axis=(1, 0, 0)))
door_objs.append(kit.tube('door_latch_grip', [V(LX, 1.0, DFACE - 0.005), V(LX, 1.02, DFACE - 0.05), V(LX, 1.12, DFACE - 0.06), V(LX, 1.21, DFACE - 0.05), V(LX, 1.23, DFACE - 0.005)], 0.009, mat=M_IRON, verts=8, smooth=3))
door_objs.append(kit.box('door_thumb', (0.02, 0.07, 0.012), V(LX, 1.255, DFACE - 0.02), rot=(0.4, 0, 0), mat=M_IRON, bevel=0.002))
door_objs.append(kit.box('door_bar', (0.26, 0.012, 0.025), V(D0 + 0.12, 1.2, DFACE + DT + 0.02), mat=M_IRON, bevel=0.003))
keep('frame_iron', kit.box('door_keeper', (0.05, 0.03, 0.06), V(D0 - 0.03, 1.2, DFACE + DT + 0.02), mat=M_IRON, bevel=0.004))
keep('door', door_objs)
DOOR_PIVOT = V(hinge_x + 0.004, DH / 2, DFACE - 0.012)
dfree = np.array([D0 - hinge_x, 0, 0])
door_sign = 1 if (-dfree[0] * math.sin(1.2)) * -1 > (-dfree[0] * math.sin(-1.2)) * -1 else -1      # free end towards -z (out onto the porch)

# ───────────────────────── roof: ridge, purlins, rafters, boards, steel ─────────────────────────
RIDGE_Y = rafter_bottom(0) - 0.17
log('ridge', (-GABLE_X + 0.25, RIDGE_Y, 0), (GABLE_X + 0.05, RIDGE_Y, 0), w=0.17, h=0.17, n=16, group='logs')
PURLIN_Z = 1.75
for sz in (-1, 1):
    yp = rafter_bottom(PURLIN_Z) - 0.14
    log('purlin_%d' % sz, (-GABLE_X + 0.1 if sz > 0 else -GABLE_X + 0.25, yp, sz * PURLIN_Z), (GABLE_X + 0.05, yp, sz * PURLIN_Z), w=0.14, h=0.14, n=14, group='logs')
# rafters every 61 cm, and barge rafters out on the gable overhang
RAFTER_X = list(np.linspace(-CW + 0.3, CW - 0.3, 17)) + [-GABLE_X + 0.04, GABLE_X - 0.04]
RW = 0.065
for i, x in enumerate(RAFTER_X):
    # back slope: from the ridge to the eave, tail cut plumb
    zt = EAVE_Z
    pts = [(0.0, rafter_bottom(0)), (zt, rafter_bottom(zt)), (zt, rafter_bottom(zt) + RV), (0.0, rafter_bottom(0) + RV)]
    quad_beam('rafter_b_%d' % i, pts, (x - RW / 2, x + RW / 2), M_TIMBER, group='timber')
    # front slope: from the ridge down to the front wall plate
    pts = [(-CD, rafter_bottom(CD)), (0.0, rafter_bottom(0)), (0.0, rafter_bottom(0) + RV), (-CD, rafter_bottom(CD) + RV)]
    quad_beam('rafter_f_%d' % i, pts, (x - RW / 2, x + RW / 2), M_TIMBER, group='timber')
    # porch rafter: from the plate down over the porch beam, the tail cut plumb
    if abs(x) > CW + 0.3:
        continue
    zt = -PORCH_EAVE
    top0, top1 = roof_under(-CD - 0.001), roof_under(zt)
    pts = [(zt, top1 - PORCH_RAFTER), (-CD, SEAT_Y + 0.03), (-CD, top0), (zt, top1)]
    quad_beam('rafter_p_%d' % i, pts, (x - RW / 2, x + RW / 2), M_TIMBER, group='timber')
for zw in (-CD, CD):
    gbox('blocking_%d' % zw, 2 * CW + 0.3, roof_under(zw) - SEAT_Y + 0.04, 0.05, 0, (roof_under(zw) + SEAT_Y - 0.04) / 2, zw + 0.06 * (1 if zw > 0 else -1) * 0, M_TIMBER, bevel=0.004, group='timber')
# collar ties across the room at every third rafter pair (and to carry the fan)
for i, x in enumerate(RAFTER_X[2:15:4]):
    yc = 3.75
    zc = CD - (yc - SEAT_Y) / SLOPE
    gbox('collar_%d' % i, 0.05, 0.16, 2 * zc + 0.1, x + RW / 2 + 0.025, yc + 0.08, 0, M_TIMBER, bevel=0.005, group='timber')
# tie beams (logs) across the room at the eaves
for x in (-2.95, PART_X):
    log('tie_%d' % int(x * 10), (x, CWALL + 0.02, -CD - 0.1), (x, CWALL + 0.02, CD + 0.1), w=0.12, h=0.12, n=12, group='logs')
# roof boards: tongue-and-groove boards across the rafters, seen from inside
def boards_on(name, z0, z1, ytop, w=0.14, x0=-GABLE_X - 0.04, x1=GABLE_X + 0.04):
    """boards along x on the plane y = ytop(z) between z0 and z1 (z0 < z1)"""
    L = 0
    zs = [z0]
    n = 0
    z = z0
    while z < z1 - 0.01:
        dz = w / math.hypot(1, (ytop(z + 0.01) - ytop(z)) / 0.01)
        z2 = min(z + dz, z1)
        pts = [(z + 0.002, ytop(z + 0.002)), (z2 - 0.002, ytop(z2 - 0.002)), (z2 - 0.002, ytop(z2 - 0.002) + SHEATH), (z + 0.002, ytop(z + 0.002) + SHEATH)]
        quad_beam('%s_%d' % (name, n), pts, (x0 + R(-0.01, 0.01), x1 + R(-0.01, 0.01)), M_TIMBER, bevel=0.0035, group='boards')
        z = z2; n += 1
boards_on('board_b', 0.0, EAVE_Z + 0.03, lambda z: rafter_bottom(z) + RV)
boards_on('board_f', -CD, 0.0, lambda z: rafter_bottom(z) + RV)
boards_on('board_p', -PORCH_EAVE - 0.03, -CD, lambda z: roof_under(z), x0=-CW - 0.35, x1=CW + 0.35)
# inside each gable a frieze board runs up under the roof boards, over the sloped log cuts (the sky showed through there)
for sx in (-1, 1):
    xf = sx * (CW - LOG_W - 0.014)
    for z0, z1 in ((-CD + 0.06, 0.0), (0.0, CD - 0.06)):
        hh = 0.2
        y0_, y1_ = rafter_bottom(z0) + RV - hh / 2 + 0.01, rafter_bottom(z1) + RV - hh / 2 + 0.01
        beam('frieze_%d_%d' % (sx, int(z0 * 10)), (xf, y0_, z0), (xf, y1_, z1), 0.028, hh, M_TIMBER, up=(0, 1, 0), bevel=0.004, group='timber')
    # and a mortar backing inside the gable logs, so no chink at the sloped log ends or beside the ridge pole lets the sky in
    for sz in (-1, 1):
        zz = sz * (CD + 0.02)
        pts = [(0.0, SEAT_Y - 0.05), (zz, SEAT_Y - 0.05), (zz, rafter_bottom(CD) + RV + 0.02), (0.0, rafter_bottom(0) + RV + 0.02)]
        if sz < 0:
            pts = pts[::-1]
        quad_beam('gable_back_%d_%d' % (sx, sz), pts, (sx * (CW - 0.06), sx * (CW - 0.035)) if sx > 0 else (sx * (CW - 0.035), sx * (CW - 0.06)), M_CHINK, bevel=0, group='chink')

# the steel: panels with standing seams, a ridge cap, drip edges, rake trim
steel = []
def steel_plane(name, z0, z1, ytop, x0, x1, seam_dx=0.42):
    """a sheet on top of the boards from z0 to z1 (game), with standing seams running down the slope"""
    y = lambda z: ytop(z) + SHEATH + 0.004
    nz = 2
    vs, fs = [], []
    zs = [z0, z1]
    for x in (x0, x1):
        for z in zs:
            vs.append(V(x, y(z), z))
    sheet = kit.mesh_object(name, [V(x0, y(z0), z0), V(x0, y(z1), z1), V(x1, y(z1), z1), V(x1, y(z0), z0)], [(0, 1, 2, 3)], M_ROOF)
    kit.fix_normals(sheet)
    if sheet.data.polygons[0].normal[2] < 0:
        sheet.data.flip_normals()
    kit.solidify(sheet, 0.006)
    steel.append(sheet)
    x = x0 + seam_dx
    i = 0
    while x < x1 - 0.1:
        pts = [(z0 + 0.01, y(z0 + 0.01)), (z1 - 0.01, y(z1 - 0.01)), (z1 - 0.01, y(z1 - 0.01) + 0.032), (z0 + 0.01, y(z0 + 0.01) + 0.032)]
        if z0 > z1:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        steel.append(quad_beam('%s_seam_%d' % (name, i), pts, (x - 0.011, x + 0.011), M_ROOF, bevel=0.004, group='steel'))
        x += seam_dx; i += 1
steel_plane('steel_b', 0.0, EAVE_Z + 0.06, lambda z: rafter_bottom(z) + RV, -GABLE_X - 0.08, GABLE_X + 0.08)
steel_plane('steel_f', -CD, 0.0, lambda z: rafter_bottom(z) + RV, -GABLE_X - 0.08, GABLE_X + 0.08)
steel_plane('steel_p', -PORCH_EAVE - 0.06, -CD - 0.0001, lambda z: roof_under(z), -CW - 0.43, CW + 0.43)
keep('steel', steel)
# ridge cap: two bent strips over the ridge
for sz in (-1, 1):
    yc_ = rafter_bottom(0.12) + RV + SHEATH + 0.01 + 0.032 + 0.006
    beam('ridgecap_%d' % sz, (-GABLE_X - 0.1, yc_, sz * 0.12), (GABLE_X + 0.1, yc_, sz * 0.12), 0.26, 0.01, M_ROOF, up=(0, 1, sz * SLOPE), bevel=0.003, group='steel')
yr = rafter_bottom(0) + RV + SHEATH + 0.048
gbox('ridge_roll', 2 * GABLE_X + 0.2, 0.05, 0.08, 0, yr + 0.012, 0, M_ROOF, bevel=0.022, group='steel')
# the kink where the porch roof meets the main roof: a flashing strip
beam('kink_flash', (-CW - 0.43, roof_under(-CD) + SHEATH + 0.05, -CD - 0.04), (CW + 0.43, roof_under(-CD) + SHEATH + 0.05, -CD - 0.04), 0.3, 0.012, M_ROOF, up=(0, 1, -0.2), bevel=0.003, group='steel')
# fascia on the rafter tails, barge boards on the gables, drip edges
gbox('fascia_b', 2 * GABLE_X + 0.1, RV + SHEATH + 0.01, 0.03, 0, rafter_bottom(EAVE_Z) + (RV + SHEATH) / 2, EAVE_Z + 0.015, M_TIMBER, bevel=0.006, group='timber')
gbox('fascia_p', 2 * CW + 0.8, PORCH_RAFTER + SHEATH + 0.02, 0.03, 0, roof_under(-PORCH_EAVE) + (SHEATH - PORCH_RAFTER) / 2, -PORCH_EAVE - 0.015, M_TIMBER, bevel=0.006, group='timber')
for sx in (-1, 1):
    xb = sx * (GABLE_X + 0.035)
    for side, z0, z1 in (('b', 0.0, EAVE_Z + 0.03), ('f', -CD, 0.0)):
        p0 = (xb, rafter_bottom(z0) + RV - 0.07, z0); p1 = (xb, rafter_bottom(z1) + RV - 0.07, z1)
        beam('barge_%s_%d' % (side, sx), p0, p1, 0.03, 0.22, M_TIMBER, up=(0, 1, 0), bevel=0.006, group='timber')
    # the porch roof's sides
    xp = sx * (CW + 0.37)
    beam('barge_p_%d' % sx, (xp, roof_under(-CD) - 0.07, -CD), (xp, roof_under(-PORCH_EAVE) - 0.07, -PORCH_EAVE - 0.03), 0.03, 0.2, M_TIMBER, up=(0, 1, 0), bevel=0.006, group='timber')
    # rake trim (steel) over the barge boards
    for side, z0, z1 in (('b', 0.0, EAVE_Z + 0.06), ('f', -CD - 0.05, 0.0)):
        y0_, y1_ = rafter_bottom(z0) + RV + SHEATH + 0.02, rafter_bottom(z1) + RV + SHEATH + 0.02
        beam('rake_%s_%d' % (side, sx), (sx * (GABLE_X + 0.07), y0_, z0), (sx * (GABLE_X + 0.07), y1_, z1), 0.05, 0.06, M_ROOF, up=(0, 1, 0), bevel=0.004, group='steel')
    beam('rake_p_%d' % sx, (sx * (CW + 0.42), roof_under(-CD) + SHEATH + 0.02, -CD + 0.1), (sx * (CW + 0.42), roof_under(-PORCH_EAVE) + SHEATH + 0.02, -PORCH_EAVE - 0.06), 0.05, 0.06, M_ROOF, up=(0, 1, 0), bevel=0.004, group='steel')
# gable end walls above the logs: the triangle between the top gable log and the roof is closed by the barge rafter

# gutters: half-round galvanised troughs on hangers, end caps, downpipes
galv = []
def gutter(name, x0, x1, z, y):
    def fn(u, v):
        th = math.pi * v
        return (x0 + (x1 - x0) * u, z + np.cos(th) * 0.07 * np.sign(z), y - np.sin(th) * 0.07)
    g = kit.surface(name, lambda u, v: (x0 + (x1 - x0) * u, z + np.sign(z) * 0.07 * np.cos(math.pi * v) + np.sign(z) * 0.07, y - 0.07 * np.sin(math.pi * v)), 1, 10, mat=M_GALV, thickness=0.0025)
    galv.append(g)
    for i, x in enumerate(np.arange(x0 + 0.2, x1, 0.75)):
        galv.append(kit.strap('%s_hanger_%d' % (name, i), [V(x, y + 0.01, z - np.sign(z) * 0.02), V(x, y + 0.005, z + np.sign(z) * 0.03), V(x, y - 0.06, z + np.sign(z) * 0.1), V(x, y + 0.01, z + np.sign(z) * 0.15)], 0.02, 0.003, mat=M_GALV, width_axis=(1, 0, 0), smooth=3))
    for xe in (x0, x1):
        galv.append(kit.cylinder('%s_cap_%d' % (name, int(xe * 10)), 0.072, 0.004, V(xe, y - 0.005, z + np.sign(z) * 0.07), mat=M_GALV, verts=14, axis='x'))
GY_B = rafter_bottom(EAVE_Z) + RV - 0.13
gutter('gutter_b', -GABLE_X, GABLE_X, EAVE_Z + 0.03, GY_B)
GY_P = roof_under(-PORCH_EAVE) - 0.11
gutter('gutter_p', -CW - 0.4, CW + 0.4, -PORCH_EAVE - 0.03, GY_P)
def downpipe(name, pts, r=0.038):
    galv.append(kit.tube(name, pts, r, mat=M_GALV, verts=12, smooth=3))
DP_B = (CW + 0.32, EAVE_Z + 0.1)
downpipe('dp_b', [V(DP_B[0], GY_B - 0.05, DP_B[1]), V(DP_B[0], GY_B - 0.2, DP_B[1]), V(DP_B[0], GY_B - 0.35, CD + LOG_W + 0.06), V(DP_B[0], GY_B - 0.5, CD + LOG_W + 0.06), V(DP_B[0], 0.25, CD + LOG_W + 0.06), V(DP_B[0], 0.07, CD + LOG_W + 0.2), V(DP_B[0], 0.05, CD + LOG_W + 0.4)])
for y in (0.6, 1.4):
    galv.append(kit.strap('dp_b_clip_%d' % int(y * 10), [V(DP_B[0] - 0.05, y, CD + LOG_W), V(DP_B[0] - 0.045, y, CD + LOG_W + 0.06 + 0.04), V(DP_B[0] + 0.045, y, CD + LOG_W + 0.06 + 0.04), V(DP_B[0] + 0.05, y, CD + LOG_W)], 0.02, 0.003, mat=M_GALV, width_axis=(0, 0, 1), smooth=2))
DP_P = (-CW - 0.3, -PORCH_EAVE - 0.1)
downpipe('dp_p', [V(DP_P[0], GY_P - 0.05, DP_P[1]), V(DP_P[0], GY_P - 0.3, DP_P[1] + 0.12), V(DP_P[0], GY_P - 0.5, -CPORCH + 0.35), V(DP_P[0], -0.35, -CPORCH + 0.35), V(DP_P[0], -0.85, -CPORCH + 0.42), V(DP_P[0], -0.95, -CPORCH + 0.7)])
stone('splash_block', (0.32, 0.5, 0.06), V(DP_P[0], -1.0, -CPORCH + 0.82), jit=0.01, mat=M_FLAG)
keep('galv', galv)

# the stovepipe of the cook stove: up through the back slope, a storm collar and a rain cap
STOVE = (-1.52, 2.98)            # game x, z of the flue (cabin_interior.py puts the stove under it)
SP_Y0 = 1.32
sp = []
y_roof = rafter_bottom(STOVE[1]) + RV + SHEATH
sp.append(kit.cylinder('stovepipe', 0.075, y_roof + 0.75 - SP_Y0, V(STOVE[0], (y_roof + 0.75 + SP_Y0) / 2, STOVE[1]), mat=M_IRON, verts=16))
for y in (1.9, 2.6):
    sp.append(kit.cylinder('stovepipe_joint_%d' % int(y * 10), 0.079, 0.03, V(STOVE[0], y, STOVE[1]), mat=M_IRON, verts=16))
sp.append(kit.cylinder('stovepipe_collar', 0.13, 0.08, V(STOVE[0], y_roof + 0.1, STOVE[1]), mat=M_GALV, verts=16, radius2=0.085))
sp.append(kit.cylinder('stovepipe_cap', 0.16, 0.12, V(STOVE[0], y_roof + 0.85, STOVE[1]), mat=M_IRON, verts=16, radius2=0.02))
for k_ in range(3):
    a_ = k_ * TAU / 3
    sp.append(kit.cylinder('stovepipe_leg_%d' % k_, 0.006, 0.1, V(STOVE[0] + 0.07 * math.cos(a_), y_roof + 0.77, STOVE[1] + 0.07 * math.sin(a_)), mat=M_IRON, verts=6))
keep('iron', sp)

# ───────────────────────── the porch: posts, beam, braces, railings ─────────────────────────
log('porch_beam', (-CW - 0.3, roof_under(POST_Z) - PORCH_RAFTER - 0.105, POST_Z), (CW + 0.3, roof_under(POST_Z) - PORCH_RAFTER - 0.105, POST_Z), w=0.11, h=0.105, group='logs')
BEAM_BOT = roof_under(POST_Z) - PORCH_RAFTER - 0.21
posts = []
for i, x in enumerate(POST_X):
    o = kit.lathe('post_%d' % i, [(0.0, 0.0), (0.098, 0.0), (0.104, 0.03), (0.1, 0.4), (0.095, BEAM_BOT - 0.1), (0.1, BEAM_BOT - 0.02), (0.1, BEAM_BOT + 0.02), (0.0, BEAM_BOT + 0.02)], steps=14, mat=M_LOG, loc=V(x, 0, POST_Z))
    kit.uv_tube(o, axis='z')
    keep('logs', o); posts.append(o)
    for sx in (-1, 1):
        if abs(x + sx * 0.75) > CW + 0.2:
            continue
        beam('knee_%d_%d' % (i, sx), (x + sx * 0.06, BEAM_BOT - 0.55, POST_Z), (x + sx * 0.62, BEAM_BOT + 0.0, POST_Z), 0.09, 0.09, M_LOG, up=(0, 0, 1), bevel=0.02, group='braces')
# ledger under the porch rafters on the front wall
gbox('ledger', 2 * CW + 0.3, 0.12, 0.08, 0, SEAT_Y - 0.02, -CD - LOG_W - 0.02, M_TIMBER, bevel=0.006, group='timber')
# railings: two peeled pole rails, pole balusters
def railing(name, p0, p1, posts_at=()):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = np.linalg.norm(p1 - p0)
    for y, r in ((0.94, 0.045), (0.22, 0.04)):
        log('%s_rail_%d' % (name, int(y * 100)), (p0[0], y, p0[2]), (p1[0], y, p1[2]), w=r, h=r, n=10, seg=0.6, group='rails')
    n = int(L / 0.13)
    for i in range(1, n):
        t = i / n
        P = p0 + (p1 - p0) * t
        o = kit.cylinder('%s_bal_%d' % (name, i), 0.021 + R(-0.002, 0.003), 0.74, V(P[0] + R(-0.005, 0.005), 0.58, P[2]), mat=M_LOG, verts=7, rot=(R(-0.015, 0.015), R(-0.015, 0.015), 0))
        kit.uv_tube(o, axis='z')
        keep('rails', o)
    for P in posts_at:
        o = kit.lathe('%s_post_%d' % (name, int(P[0] * 10)), [(0.0, 0.0), (0.07, 0.0), (0.068, 1.0), (0.05, 1.04), (0.0, 1.06)], steps=12, mat=M_LOG, loc=V(P[0], 0, P[2]))
        kit.uv_tube(o, axis='z'); keep('rails', o)
RZ = POST_Z
railing('rail_fl', (-POST_X[3] + 0.1, 0, RZ), (POST_X[1] - 0.1, 0, RZ))
railing('rail_fr', (POST_X[2] + 0.1, 0, RZ), (POST_X[3] - 0.1, 0, RZ))
for sx in (-1, 1):
    x = sx * POST_X[3]
    railing('rail_s%d' % sx, (x, 0, RZ + 0.1), (x, 0, -CD - LOG_W - 0.4), posts_at=[(x, 0, -CD - LOG_W - 0.36)])

# ───────────────────────── the stairs (moving part: scaled to the real drop) ─────────────────────────
stair = []
rise = STAIR_DROP / STAIR_N
z_top = -CPORCH
for s in range(1, STAIR_N):
    y = -s * rise; z = z_top - (s - 0.5) * STAIR_RUN
    for b_ in range(2):
        zb = z + STAIR_RUN / 2 - 0.01 - (b_ + 0.5) * (STAIR_RUN + 0.04) / 2 - 0.0
        stair.append(kit.box('tread_%d_%d' % (s, b_), (2 * STAIR_HW - 0.02 + R(-0.01, 0.01), (STAIR_RUN + 0.04) / 2 - 0.008, 0.04), V(R(-0.005, 0.005), y - 0.02, zb), mat=M_DECK, bevel=0.005))
    stair.append(kit.box('riser_%d' % s, (2 * STAIR_HW - 0.06, 0.022, rise - 0.035), V(0, y + rise / 2 - 0.04 + 0.0, z + STAIR_RUN / 2 - 0.0), mat=M_TIMBER, bevel=0.003))
z_bot = z_top - STAIR_N * STAIR_RUN
for sx in (-1, 1):
    x = sx * (STAIR_HW + 0.03)
    # stringer: a sawn board from the porch rim to the ground
    pts = [(z_top + 0.05, 0.0 - 0.02), (z_top + 0.05, -0.36), (z_bot + 0.25, -STAIR_DROP - 0.08), (z_bot - 0.02, -STAIR_DROP - 0.08), (z_bot - 0.02, -STAIR_DROP + rise + 0.06)]
    # (a simple parallelogram board)
    o = quad_beam('stringer_%d' % sx, [(z_bot, -STAIR_DROP - 0.06), (z_top + 0.05, -0.32), (z_top + 0.05, 0.0), (z_bot, -STAIR_DROP + 0.3)], (x - 0.025, x + 0.025), M_TIMBER, group='stair_tmp')
    stair.append(o)
    # newel post at the bottom with a lantern on it, a handrail up to a post at the porch
    nb_ = kit.lathe('newel_%d' % sx, [(0.0, 0.0), (0.075, 0.0), (0.08, 0.04), (0.072, 1.0), (0.085, 1.02), (0.085, 1.05), (0.0, 1.05)], steps=12, mat=M_LOG, loc=V(x, -STAIR_DROP - 0.06, z_bot + 0.12))
    kit.uv_tube(nb_, axis='z'); stair.append(nb_)
    stair.append(beam('handrail_%d' % sx, (x, -STAIR_DROP + 0.93, z_bot + 0.12), (x, 0.93, z_top + 0.03), 0.06, 0.05, M_LOG, bevel=0.012, group='stair_tmp'))
    tp = kit.lathe('stairpost_%d' % sx, [(0.0, 0.0), (0.065, 0.0), (0.062, 1.0), (0.045, 1.04), (0.0, 1.06)], steps=12, mat=M_LOG, loc=V(x, 0, z_top + 0.03))
    kit.uv_tube(tp, axis='z'); stair.append(tp)
    for s in range(1, STAIR_N):
        y = -s * rise; z = z_top - (s - 0.5) * STAIR_RUN
        o = kit.cylinder('sbal_%d_%d' % (sx, s), 0.02, 0.0 + (0.93 - 0.0) - 0.06, V(x, y + 0.42, z), mat=M_LOG, verts=7)
        kit.uv_tube(o, axis='z'); stair.append(o)
    # the lantern: an iron cage with glass and a bulb
    ly = -STAIR_DROP - 0.06 + 1.05
    lc = (x, ly, z_bot + 0.12)
    stair.append(kit.box('nl_base_%d' % sx, (0.17, 0.17, 0.03), V(lc[0], lc[1] + 0.015, lc[2]), mat=M_IRON, bevel=0.004))
    stair.append(kit.box('nl_glass_%d' % sx, (0.12, 0.12, 0.17), V(lc[0], lc[1] + 0.115, lc[2]), mat=M_LGLASS))
    stair.append(kit.cylinder('nl_bulb_%d' % sx, 0.022, 0.07, V(lc[0], lc[1] + 0.09, lc[2]), mat=M_BULB, verts=8))
    for cx in (-1, 1):
        for cz in (-1, 1):
            stair.append(kit.box('nl_bar_%d_%d_%d' % (sx, cx, cz), (0.012, 0.012, 0.18), V(lc[0] + cx * 0.064, lc[1] + 0.12, lc[2] + cz * 0.064), mat=M_IRON))
    stair.append(kit.cylinder('nl_roof_%d' % sx, 0.13, 0.06, V(lc[0], lc[1] + 0.235, lc[2]), mat=M_IRON, verts=4, radius2=0.02, rot=(0, 0, math.pi / 4)))
    kit.anchor  # (anchors are made after the mirror)
for o in stair:
    if o.name not in [x.name for x in ALL.get('stair_tmp', [])]:
        pass
STAIR_LANTERNS = [(sx * (STAIR_HW + 0.03), -STAIR_DROP - 0.06 + 1.14, z_bot + 0.12) for sx in (-1, 1)]
ALL['stair_tmp'] = []
keep('stairs', stair)

# ───────────────────────── porch things: lanterns, string lights, chairs, table, mat, flower boxes ─────────────────────────
lanterns = []
LANTERN_POS = [(-1.02, 1.78), (0.72, 1.78)]
for i, (lx, ly) in enumerate(LANTERN_POS):
    zf = -CD - LOG_W - 0.04
    lanterns.append(kit.box('wl_plate_%d' % i, (0.1, 0.02, 0.2), V(lx, ly + 0.05, zf + 0.01), mat=M_IRON, bevel=0.004))
    lanterns.append(kit.tube('wl_arm_%d' % i, [V(lx, ly + 0.1, zf), V(lx, ly + 0.14, zf - 0.08), V(lx, ly + 0.14, zf - 0.16)], 0.008, mat=M_IRON, verts=6, smooth=2))
    c = (lx, ly, zf - 0.17)
    lanterns.append(kit.box('wl_base_%d' % i, (0.13, 0.13, 0.025), V(c[0], c[1] - 0.12, c[2]), mat=M_IRON, bevel=0.004))
    lanterns.append(kit.box('wl_glass_%d' % i, (0.1, 0.1, 0.16), V(c[0], c[1] - 0.025, c[2]), mat=M_LGLASS))
    lanterns.append(kit.cylinder('wl_bulb_%d' % i, 0.02, 0.06, V(c[0], c[1] - 0.05, c[2]), mat=M_BULB, verts=8))
    for cx in (-1, 1):
        for cz in (-1, 1):
            lanterns.append(kit.box('wl_bar_%d_%d_%d' % (i, cx, cz), (0.01, 0.01, 0.17), V(c[0] + cx * 0.052, c[1] - 0.025, c[2] + cz * 0.052), mat=M_IRON))
    lanterns.append(kit.cylinder('wl_roof_%d' % i, 0.1, 0.05, V(c[0], c[1] + 0.08, c[2]), mat=M_IRON, verts=4, radius2=0.015, rot=(0, 0, math.pi / 4)))
    lanterns.append(kit.tube('wl_hook_%d' % i, [V(c[0], c[1] + 0.105, c[2]), V(c[0], c[1] + 0.14, c[2]), V(c[0], c[1] + 0.14, c[2] + 0.01)], 0.006, mat=M_IRON, verts=6))
keep('iron', lanterns)
# string lights along the porch beam
cable_pts, bulbs = [], []
SL_Y = BEAM_BOT - 0.03
for i in range(17):
    t = i / 16
    x = -CW + 0.25 + t * (2 * CW - 0.5)
    seg = (i % 4) / 4
    y = SL_Y - 0.12 * math.sin(seg * math.pi) - 0.0
    cable_pts.append(V(x, y, POST_Z + 0.12))
for i in range(16):
    a, b = np.array(cable_pts[i]), np.array(cable_pts[i + 1])
    m = (a + b) / 2
    bulbs.append(kit.sphere('sl_bulb_%d' % i, 0.03, (m[0], m[1], m[2] - 0.06), mat=M_BULB, segments=8, rings=5, scale=(1, 1, 1.25)))
    bulbs.append(kit.cylinder('sl_sock_%d' % i, 0.014, 0.04, (m[0], m[1], m[2] - 0.02), mat=M_CABLE, verts=6))
cable = kit.tube('sl_cable', cable_pts, 0.005, mat=M_CABLE, verts=5, smooth=3)
keep('lights', bulbs + [cable])

# two Adirondack chairs and a little table with a lantern
def adirondack(name, cx, cz, yaw):
    objs = []
    def b(nm, sx, sy, sz, x, y, z, rx=0.0):
        o = kit.box('%s_%s' % (name, nm), (sx, sz, sy), V(x, y, z), rot=(-rx, 0, 0), mat=M_CHAIR, bevel=0.006)
        objs.append(o); return o
    # seat slats sloping back, back slats fanned, broad arms, legs
    for i in range(5):
        b('seat_%d' % i, 0.56, 0.022, 0.075, 0, 0.36 - i * 0.025, -0.22 + i * 0.09, rx=-0.15)
    for i in range(5):
        xx = -0.2 + i * 0.1
        o = b('back_%d' % i, 0.085, 0.82 - abs(i - 2) * 0.07, 0.022, xx, 0.72 - abs(i - 2) * 0.035, 0.34, rx=0.42)
    b('back_rail', 0.56, 0.06, 0.03, 0, 0.62, 0.28, rx=0.42)
    for sx in (-1, 1):
        b('arm_%d' % sx, 0.14, 0.022, 0.72, sx * 0.34, 0.6, -0.05)
        b('fleg_%d' % sx, 0.05, 0.6, 0.075, sx * 0.31, 0.3, -0.32)
        b('rail_%d' % sx, 0.03, 0.12, 0.8, sx * 0.3, 0.32, 0.0, rx=-0.32)
        b('rleg_%d' % sx, 0.05, 0.36, 0.08, sx * 0.29, 0.18, 0.28)
    for o in objs:
        o.location = (o.location[0] * math.cos(yaw) - o.location[1] * math.sin(yaw) + cx, o.location[0] * math.sin(yaw) + o.location[1] * math.cos(yaw) + cz, o.location[2])
        o.rotation_euler[2] += yaw
    keep('chairs', objs)
adirondack('chair1', -3.1, -4.85, 0.12)
adirondack('chair2', -1.7, -4.85, -0.1)
tb = []
tb.append(kit.box('ptable_top', (0.42, 0.42, 0.03), V(-2.4, 0.44, -4.6), mat=M_DECK, bevel=0.006))
for sx in (-1, 1):
    for sz in (-1, 1):
        tb.append(kit.box('ptable_leg_%d_%d' % (sx, sz), (0.04, 0.04, 0.43), V(-2.4 + sx * 0.17, 0.215, -4.6 + sz * 0.17), mat=M_DECK, bevel=0.005))
tb.append(kit.box('ptable_shelf', (0.36, 0.36, 0.02), V(-2.4, 0.12, -4.6), mat=M_DECK, bevel=0.004))
keep('deck', tb)
# hurricane lantern on the table
hl = [kit.lathe('plantern_tank', [(0.0, 0.0), (0.055, 0.0), (0.06, 0.02), (0.05, 0.045), (0.0, 0.045)], steps=14, mat=M_DOOR, loc=V(-2.4, 0.455, -4.6)),
      kit.lathe('plantern_globe', [(0.025, 0.0), (0.045, 0.04), (0.045, 0.08), (0.025, 0.115)], steps=14, mat=M_LGLASS, loc=V(-2.4, 0.5, -4.6)),
      kit.sphere('plantern_flame', 0.012, V(-2.4, 0.545, -4.6), mat=M_BULB, segments=8, rings=5, scale=(1, 1, 2)),
      kit.lathe('plantern_cap', [(0.0, 0.07), (0.03, 0.06), (0.045, 0.0), (0.0, 0.0)], steps=14, mat=M_DOOR, loc=V(-2.4, 0.615, -4.6)),
      kit.tube('plantern_bail', [V(-2.45, 0.62, -4.6), V(-2.44, 0.7, -4.6), V(-2.4, 0.73, -4.6), V(-2.36, 0.7, -4.6), V(-2.35, 0.62, -4.6)], 0.003, mat=M_IRON, verts=6, smooth=3)]
keep('iron', hl)
keep('deck', kit.box('doormat', (0.86, 0.56, 0.012), V(-0.15, 0.006, -CD - 0.6), mat=M_MAT, bevel=0.004))
# flower boxes under the front windows, geraniums in them
flowers = []
for nm, (a0, a1) in (('a', (WIN_A[1], WIN_A[2])), ('b', (WIN_B[1], WIN_B[2]))):
    zf = -CD - LOG_W - 0.17
    yb = 0.6
    L = a1 - a0 + 0.1
    for sz, zz in ((-1, zf - 0.11), (1, zf + 0.11)):
        flowers.append(kit.box('fbox_%s_%d' % (nm, sz), (L, 0.022, 0.2), V((a0 + a1) / 2, yb, zz), mat=M_DOOR, bevel=0.004))
    for sx in (-1, 1):
        flowers.append(kit.box('fbox_%s_e%d' % (nm, sx), (0.022, 0.22, 0.2), V((a0 + a1) / 2 + sx * L / 2, yb, zf), mat=M_DOOR, bevel=0.004))
    flowers.append(kit.box('fbox_%s_bot' % nm, (L, 0.22, 0.02), V((a0 + a1) / 2, yb - 0.09, zf), mat=M_DOOR, bevel=0.003))
    for sx in (-1, 1):
        flowers.append(kit.strap('fbox_%s_br%d' % (nm, sx), [V((a0 + a1) / 2 + sx * (L / 2 - 0.15), yb + 0.05, -CD - LOG_W - 0.02), V((a0 + a1) / 2 + sx * (L / 2 - 0.15), yb - 0.1, -CD - LOG_W - 0.02), V((a0 + a1) / 2 + sx * (L / 2 - 0.15), yb - 0.1, zf - 0.11)], 0.03, 0.004, mat=M_IRON, width_axis=(1, 0, 0)))
    soil = kit.box('fbox_%s_soil' % nm, (L - 0.05, 0.17, 0.02), V((a0 + a1) / 2, yb + 0.06, zf), mat=M_SOIL)
    flowers.append(soil)
    x = a0 + 0.08
    cols = ['#c8202a', '#e8443a', '#d81e5b', '#f2f0ea', '#c8202a']
    i = 0
    while x < a1 - 0.02:
        # a clump of leaves and a ball of blooms on a stalk
        lc = kit.sphere('leaf_%s_%d' % (nm, i), 0.085, V(x, yb + 0.12, zf + R(-0.04, 0.04)), mat=M_LEAF, segments=7, rings=4, scale=(1.2, 1.0, 0.6))
        kit.deform(lc, lambda P, rr=np.random.default_rng(i * 7 + len(nm)): P + rr.uniform(-0.02, 0.02, P.shape))
        flowers.append(lc)
        if i % 2 == 0 or R(0, 1) > 0.4:
            m = kit.material('petal_%s' % cols[i % len(cols)][1:], cols[i % len(cols)], rough=0.6)
            bl = kit.sphere('bloom_%s_%d' % (nm, i), 0.05, V(x + R(-0.03, 0.03), yb + 0.24 + R(0, 0.06), zf + R(-0.04, 0.04)), mat=m, segments=7, rings=4)
            kit.deform(bl, lambda P, rr=np.random.default_rng(i * 13 + len(nm)): P + rr.uniform(-0.012, 0.012, P.shape))
            flowers.append(bl)
        x += R(0.11, 0.16); i += 1
keep('flowers', flowers)
# a woodpile of split logs against the left wall, behind the chimney, on two sleepers
wp = []
WP_X, WP_Z0, WP_Z1, WP_Y = -CW - 0.62, 1.15, 2.75, -0.95
for sx in (-1, 1):
    wp.append(log('sleeper_%d' % sx, (WP_X + sx * 0.17, WP_Y + 0.04, WP_Z0 - 0.1), (WP_X + sx * 0.17, WP_Y + 0.04, WP_Z1 + 0.1), w=0.05, h=0.05, n=8, group='woodpile'))
row_y = WP_Y + 0.09
for row in range(6):
    z = WP_Z0 + (0.06 if row % 2 else 0)
    while z < WP_Z1 - 0.05:
        r_ = R(0.065, 0.085)
        k3 = int(rng.integers(0, 3))
        # a split piece: a third or a half of a round, bark on the curved side
        ang0 = R(0, TAU); span = [TAU / 3, TAU / 2, TAU / 4][k3]
        L = R(0.42, 0.5)
        n = 6
        prof = [(0.0, 0.0)] + [(r_ * math.cos(ang0 + span * j / n), r_ * math.sin(ang0 + span * j / n)) for j in range(n + 1)]
        vs = []
        for xx in (-L / 2, L / 2):
            for (pa, pb) in prof:
                vs.append(V(WP_X + xx + R(-0.01, 0.01) * 0, row_y + pb, z + pa))
        m_ = len(prof)
        fs = [tuple(range(m_ - 1, -1, -1)), tuple(range(m_, 2 * m_))] + [(i, (i + 1) % m_, m_ + (i + 1) % m_, m_ + i) for i in range(m_)]
        o = kit.mesh_object('split_%d_%d' % (row, int(z * 100)), vs, fs, M_LOG)
        o.data.materials.append(M_LOGEND)
        for p in o.data.polygons:
            if len(p.vertices) > 4:
                p.material_index = 1
        kit.fix_normals(o)
        o.data.set_sharp_from_angle(angle=math.radians(35))
        kit.uv_box(o, grain='x')
        wp.append(o)
        z += 2 * r_ * 0.95
    row_y += 0.135
keep('woodpile', wp)

# ───────────────────────── surfaces ─────────────────────────
kit.vary(stones, value=0.16, hue=0.07, noise=0.1, scale=0.15, seed=7)
# only the chimney and the fireplace, seen against the sky and from the sofa, get their edges knocked off
_soft = [o for o in stones if o.name.startswith(('chst', 'chs_', 'breast'))]
stone_obj = kit.join(_soft, 'stones')
kit.bevel(stone_obj, 0.028, segments=1, angle=30)
stone_obj = kit.join([stone_obj] + [o for o in stones if o not in _soft], 'stones')
kit.uv_box(stone_obj, world=True)
logs = ALL['logs']
for nm in ('mortar', 'chink', 'timber', 'floor', 'deck', 'boards', 'steel', 'trim', 'frame_iron', 'iron', 'galv', 'flag', 'soot', 'stone_box', 'chairs', 'flowers', 'braces', 'rails', 'stairs', 'door', 'sash', 'lights'):
    pass
box_like = [o for g in ('mortar', 'chink', 'timber', 'floor', 'deck', 'boards', 'trim', 'frame_iron', 'flag', 'soot', 'stone_box', 'chairs', 'braces', 'door', 'sash', 'steel') for o in ALL.get(g, []) if o.data.uv_layers.active is None]
kit.uv_tube(box_like)
for o in ALL.get('stairs', []) + ALL.get('iron', []) + ALL.get('galv', []) + ALL.get('flowers', []) + ALL.get('lights', []):
    if o.data.uv_layers.active is None:
        kit.uv_box(o)

# colour, large to small
kit.vary(logs, value=0.09, hue=0.03, noise=0.07, scale=0.6, seed=3)
kit.vary(ALL['timber'] + ALL['boards'], value=0.08, hue=0.03, noise=0.05, scale=0.3, seed=4)
kit.vary(ALL['floor'], value=0.1, hue=0.04, noise=0.06, scale=0.4, seed=5)
kit.vary(ALL['deck'], value=0.08, hue=0.02, noise=0.06, scale=0.4, seed=6)
kit.vary(ALL['chink'], value=0.04, noise=0.05, scale=0.5, seed=8)

def outside(P):
    """1 for points on the outside of the log walls"""
    return ((np.abs(P[:, 0]) > CW - 0.05) | (np.abs(P[:, 1]) > CD - 0.05) | (P[:, 2] > CWALL + 0.2)).astype(float)
# silvered by the sun: the front (the sunset side) and the tops of things outside, more where the rain reaches
def silver(P, N):
    face = np.clip(-N[:, 1] * 0.75 + N[:, 2] * 0.5 + np.abs(N[:, 0]) * 0.25, 0, 1)
    lowroof = np.clip((P[:, 2] - 0.0) / 1.0, 0, 1) * 0 + 1
    return np.clip(face * outside(P) * (0.55 + 0.6 * kit.noise3(P, 0.8, 3, 11)), 0, 1)
kit.coat(logs + ALL['braces'] + ALL['rails'] + [o for o in ALL['stairs'] if o.data.materials[0] == M_LOG], silver, color='#a39d92', rough=0.9)
kit.coat(ALL['deck'] + [o for o in ALL['stairs'] if o.data.materials[0] in (M_DECK, M_TIMBER)], lambda P, N: np.clip(N[:, 2], 0, 1) * (0.5 + 0.4 * kit.noise3(P, 0.5, 3, 12)), color='#a7a197', rough=0.92)
# warm, oiled logs inside
kit.coat(logs, lambda P, N: (1 - outside(P)) * 0.85, color='#9a6c43', rough=0.62)
# moss and damp staining low down on the logs and the stones
kit.gradient(logs + ALL['timber'], 'z', -0.3, 0.7, color_lo='#6b6656', color_hi='#ffffff')
def moss(P, N):
    low = np.clip((0.5 - P[:, 2]) / 0.8, 0, 1)
    up_ = np.clip(N[:, 2] + 0.3, 0, 1)
    return np.clip(low * up_ * outside(P) * np.clip((kit.noise3(P, 0.35, 3, 13) - 0.45) / 0.25, 0, 1), 0, 1)
kit.coat(logs, moss, color='#56622f', rough=0.95)
kit.coat(stone_obj, lambda P, N: np.clip((kit.noise3(P, 0.3, 3, 14) - 0.5) / 0.2, 0, 1) * np.clip(N[:, 2] + 0.2, 0, 1) * np.clip((0.0 - P[:, 2]) / 0.6 + 0.6, 0, 1), color='#5a6834', rough=0.95)
kit.gradient(stone_obj, 'z', -1.25, -0.2, color_lo='#6f685c', color_hi='#ffffff')
kit.coat(stone_obj, lambda P, N: np.clip((P[:, 2] - CH_TOP + 1.0) / 1.0, 0, 1) * np.clip(kit.noise3(P, 0.4, 3, 15) * 1.4 - 0.2, 0, 1), color='#3a3632', rough=0.9)   # soot near the top of the chimney
kit.coat(stone_obj, lambda P, N: ((np.abs(P[:, 0]) < CW - 0.1) & (np.abs(P[:, 1]) < 1.2)).astype(float) * np.clip((1.4 - P[:, 2]) / 1.2, 0, 1) * 0.6, color='#4a423b')   # smoke stains on the breast round the firebox
# roof: chalky on the sunny front slope, streaks of rust from the fasteners low on the panels
kit.coat(ALL['steel'], lambda P, N: np.clip(-N[:, 1] * 2, 0, 1) * (0.4 + 0.4 * kit.noise3(P, 1.2, 3, 16)), color='#4d6b5c', rough=0.62)
kit.coat(ALL['steel'], lambda P, N: np.clip((kit.noise3(P * np.array([4.0, 0.25, 0.25]), 0.3, 2, 17) - 0.62) / 0.15, 0, 1) * np.clip((3.2 - P[:, 2]) / 0.6, 0, 1) * 0.7, color='#6a4630', rough=0.85)
# iron: a little rust; galvanised: dull and white-rusted in patches
kit.coat(ALL['iron'] + ALL['frame_iron'] + [o for o in ALL['door'] if o.data.materials[0] == M_IRON], lambda P, N: np.clip((kit.noise3(P, 0.05, 3, 18) - 0.55) / 0.15, 0, 1), color='#6e3d24', rough=0.9, metal=0.1)
kit.coat(ALL['galv'], lambda P, N: np.clip((kit.noise3(P, 0.2, 3, 19) - 0.5) / 0.2, 0, 1) * 0.7, color='#b8bcbc', rough=0.75)
# painted things: worn to the wood at the edges, the door most where hands go
painted = ALL['trim'] + [o for o in ALL['sash'] if o.data.materials[0] == M_TRIM] + ALL['chairs']
kit.wear(painted, amount=0.55, color='#8a6a48', rough=0.75, breakup=0.6, scale=0.05)
door_paint = [o for o in ALL['door'] if o.data.materials[0] == M_DOOR]
kit.wear(door_paint, amount=0.7, color='#7a5a3a', rough=0.75, breakup=0.55, scale=0.04)
kit.coat(door_paint, lambda P, N: np.exp(-((P[:, 2] - 1.1) / 0.25) ** 2) * np.exp(-((P[:, 0] - (D0 + 0.12)) / 0.15) ** 2) * 0.8, color='#5e4030', rough=0.6)
kit.wear(ALL['timber'] + ALL['deck'] + ALL['floor'], amount=0.4, lighten=0.2, breakup=0.6)
kit.gradient(ALL['trim'], 'z', 0.0, 1.0, color_lo='#d8d0bd', color_hi='#ffffff')

# small things that vanish in the lighter levels
small = [o for o in ALL['door'] if 'nail' in o.name] + [o for o in ALL['sash'] if 'hinge' in o.name or 'handle' in o.name] + ALL['flowers'] + [o for o in ALL['galv'] if 'hanger' in o.name or 'clip' in o.name or 'cap_' in o.name]
kit.detail_only(small, upto=0)
kit.detail_only([o for o in ALL['lights'] if 'sock' in o.name] + [o for o in ALL['iron'] if 'leg' in o.name or 'bail' in o.name or 'hook' in o.name], upto=0)

# ───────────────────────── into the exporter's frame, parts, anchors ─────────────────────────
every = kit.export_objects()
to_export_frame(kit, every)
EXV = lambda p: ex((p[0], p[2], p[1]))            # an authoring-frame point (X = game x, Y = game z, Z = up) into the exporter frame
for nm, objs, pivot in sash_parts:
    kit.part(nm, objs, pivot=EXV(pivot))
kit.part('door', door_objs, pivot=EXV(DOOR_PIVOT))
p_stairs = kit.part('stairs', stair, pivot=ex((0.0, 0.0, -CPORCH)))
for i, (lx, ly) in enumerate(LANTERN_POS):
    kit.anchor('lantern_%s' % 'lr'[i], ex((lx, ly - 0.05, -CD - LOG_W - 0.21)))
for i, p in enumerate(STAIR_LANTERNS):
    kit.anchor('newel_%s' % 'lr'[i], ex(p), parent_part=p_stairs)
kit.anchor('fire', ex((FIRE[0], FB_Y0, FIRE[1])))
kit.anchor('fire_light', ex((BR_X - 0.15, 0.5, 0.0)))
kit.anchor('kettle_pipe', ex((STOVE[0], y_roof + 0.9, STOVE[1])))
kit.anchor('seat_porch_1', ex((-3.1, 1.2, -4.8)))
kit.anchor('seat_porch_2', ex((-1.7, 1.2, -4.8)))

kit.log('cabin shell: %d triangles in %d objects' % (kit.tri_count(), len(kit.export_objects())))
if QUICK or '--stats' in sys.argv:
    _ex = set(o.name for o in kit.export_objects())
    _tc = sorted(((kit.tri_count([o for o in v if o.name in _ex]), k) for k, v in ALL.items() if v), reverse=True)
    kit.log('  by group: ' + ', '.join('%s %d' % (k, n) for n, k in _tc[:24]) + ', stones %d' % kit.tri_count([stone_obj]))
if '--stats' in sys.argv:
    sys.exit(0)
_ex = set(o.name for o in kit.export_objects())
dirt_on = [o for o in logs + ALL['timber'] + ALL['deck'] + [stone_obj] + ALL['boards'] if o.name in _ex]
baked, dirt_on, leafy = join_for_bake(kit, [o for o in kit.export_objects()], dirt_on, [o for o in ALL['flowers'] if o.name in _ex])
kit.log('joined into %d objects for the bake' % len(baked))
if '--noao' in sys.argv:
    pass
elif FASTAO:
    kit.bake_ao(baked, distance=0.6, samples=6, refine=0.0, spacing=0.12)
else:
    kit.bake_ao(baked, distance=0.7, samples=16, refine=0.0, spacing=0.07)
if '--noao' not in sys.argv:
    soften_ao(kit, leafy)
    kit.dirt(dirt_on, amount=0.45)

meta = dict(kind='building',
            cw=CW, cd=CD, cwall=CWALL, porch=CPORCH, slope=SLOPE, seat_y=SEAT_Y, rv=round(RV, 4), porch_slope=PORCH_SLOPE,
            ridge_under=round(RIDGE_UNDER, 4), ridge_top=round(rafter_bottom(0) + RV + SHEATH + 0.09, 3),
            eave_back=[round(EAVE_Z, 3), round(GY_B, 3)], eave_porch=[round(-PORCH_EAVE, 3), round(GY_P, 3)], gable_x=GABLE_X,
            spouts=[[round(DP_B[0], 3), 0.05, round(CD + LOG_W + 0.4, 3)], [round(DP_P[0], 3), -0.95, round(-CPORCH + 0.7, 3)]],
            windows=win_meta, door=dict(rect=[DOOR[1], DOOR[2], DOOR[3], DOOR[4]], sign=door_sign, open=1.55),
            backdoor=[BACKDOOR[1], BACKDOOR[2], BACKDOOR[3], BACKDOOR[4]],
            stairs=dict(drop=STAIR_DROP, n=STAIR_N, run=STAIR_RUN, hw=STAIR_HW, top=-CPORCH),
            chimney=[CH_X1 - 0.05, CH_X0, -CH_Z - 0.05, CH_Z + 0.05, CH_TOP + 0.4],
            hearth=[-CW + 0.1, HR_X1, -HR_HW - 0.02, HR_HW + 0.02, 0.17], breast=[-CW + 0.1, BR_X, -BR_HW, BR_HW, BR_TOP],
            porch_posts=[list(POST_X), POST_Z], porch_beam=round(BEAM_BOT, 3), stovepipe=[STOVE[0], STOVE[1]],
            woodpile=[WP_X - 0.3, WP_X + 0.3, WP_Z0, WP_Z1, WP_Y + 0.9],
            chairs=[[-3.1, -4.85, 0.12], [-1.7, -4.85, -0.1]], table=[-2.4, -4.6])
stats = kit.export_bpk('cabin', lods=[(0.3, 22), (0.1, 60)], meta=meta, ao=False, pos_step=0.0005)

if '--no-preview' not in sys.argv:
    if QUICK:
        kit.preview('cabin', views=(('front3q', 205, 16), ('back3q', 30, 20)), size=(640, 420), samples=10, ground=-1.0)
    else:
        kit.preview('cabin', views=(('front3q', 205, 16), ('back3q', 30, 20), ('left', 270, 8), ('right', 90, 8), 'top'), extra=('ao', 'wire'), size=(800, 520), samples=16, ground=-1.0,
                    closeups={'corner': (ex((-5.0, 1.0, -3.5)), 1.4, 40, 10), 'door': (ex((0.0, 1.2, -3.8)), 1.5, 0, 5), 'chimney': (ex((-5.7, 2.0, 0.0)), 2.6, 90, 10),
                              'porch': (ex((-3.0, 1.0, -5.0)), 2.5, 340, 12), 'stairs': (ex((0.0, -0.4, -7.0)), 1.8, 15, 15)})
