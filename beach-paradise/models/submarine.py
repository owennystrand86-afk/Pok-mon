"""The submarine, outside (src/54-submarine.js): DSV-07 MERIDIAN, a 36-metre private research submarine.

A welded steel pressure hull of revolution (6.2 m across, a GRP sonar dome on the bow, a long tapering tail)
with a free-flooding outer casing along the top (flood holes in its sides, a non-skid walkway, ballast-tank
vent grates, bollards, recessed grab rails, a towing eye and a second, rescue hatch), a streamlined sail with
the boarding hatch, climbing rungs, a handrail, a mast with the masthead light, antennas, a camera and two
floodlights, sail-mounted dive planes, cruciform stern fins with a rudder and stern planes, a ducted
five-blade propeller with stators, bow and stern tunnel thrusters, thick acrylic viewports along both sides
(the saloon) and one each side of the control room, two searchlight pods under the bow, a chin sonar and the
bow camera, zinc anodes, hull markings (draft marks, thruster warnings, name and number) and paint: white
topsides, a graphite boot-top, red-brown anti-fouling below, rust weeping from the fittings and slime and
growth along the waterline. The hull's paint, seams and markings are one picture on the hull (sub_hull).

Game axes (the module's own): the hull axis along z, the bow at z = -18, the stern at +18, y up; she floats
with the hull axis 1.92 m below the water (src: SUB.y = surface - R * 0.62). In Blender: X to port (her
left), -Y forward, Z up; the origin is on the hull axis amidships. Radius 3.1 m (the water is cut away inside
|z| < 16.5, r < 3.0). The interior (models/sub_interior.py) lives inside, between z = -9.6 and -1.0.

Moving parts:
  'hatch'         the boarding hatch lid on the sail top, hinged at its forward edge (Blender X: opening
                  is a turn of -a about the game's x: assetPose(m, 'hatch', -a), a up to 1.9)
  'sail_planes'   the dive planes on the sail, one shaft through it (game x: assetPose(m, 'sail_planes', a),
                  positive = leading edge up = rise)
  'stern_planes'  the stern planes (same axis and sign as the sail planes)
  'rudder'        the upper and lower rudder (game y: assetPose(m, 'rudder', 0, a, 0), positive turns the
                  trailing edge to port = turn to port)
  'prop'          the five-blade propeller in its duct (game z: assetPose(m, 'prop', 0, 0, a))
Materials the game changes: 'lamp_lens' (the floodlights and searchlights), 'mast_light' (the red masthead
light). Anchors: 'hatch' (top of the open hatch, on the axis of the trunk), 'trunk' (the bottom of the trunk
where it enters the pressure hull), 'bow_camera' (the bow camera's lens, looking forward), 'light_l',
'light_r' (the searchlight lenses under the bow, looking forward and a little down), 'mast_light',
'vent_0' .. 'vent_7' (the ballast-tank vents in the casing deck: where air and spray come out when she dives).
meta: radius, length, waterline, viewports (for the interior), sizes.

    /opt/bl/venv/bin/python models/submarine.py [--quick | --no-preview]  -> models/out/submarine.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector

QUICK = '--quick' in sys.argv
kit.reset()
rng = np.random.default_rng(36)
TAU = 2 * math.pi

# ───────────────────────── materials ─────────────────────────
white = kit.paint('sub_white', '#e5e3dc', gloss=0.5)
orange = kit.paint('sail_orange', '#d9622b', gloss=0.5)
antifoul = kit.material('antifoul', '#6a2c23', rough=0.85, detail='grunge', detail_strength=0.6)
boot = kit.paint('boot_top', '#25292d', gloss=0.4)
nonskid = kit.material('walkway', '#a7aaa8', rough=0.8, detail='nonskid', detail_strength=1.0)
grp = kit.material('dome_grp', '#cfd1cb', rough=0.45, detail='grunge', detail_strength=0.25)
dark = kit.material('void', '#0c0e0f', rough=0.9)
acrylic = kit.material('acrylic', '#0c1719', rough=0.04, coat=1.0, coat_rough=0.03)
stainless = kit.lib('stainless')
steel_dark = kit.lib('steel_dark')
rubber = kit.lib('rubber')
bronze = kit.lib('bronze', 'prop_bronze', rough=0.3, detail_strength=0.3)
zinc = kit.lib('galvanised', 'zinc', color=kit.linear(0.55, 0.56, 0.55), rough=0.8)
black_pl = kit.lib('plastic_black')
whip = kit.material('whip', '#e9e8e2', rough=0.4)
red_lens = kit.material('nav_red', '#b0141a', rough=0.15)
green_lens = kit.material('nav_green', '#138a3a', rough=0.15)
lens = kit.material('lamp_lens', '#fff4dc', rough=0.05, emissive='#fff1d6', emissive_strength=0.0, own=True)
mast_lamp = kit.material('mast_light', '#ff3a28', rough=0.1, emissive='#ff3020', emissive_strength=0.0, own=True)

# ───────────────────────── measures ─────────────────────────
R, L = 3.1, 36.0
Y0, Y1 = -18.0, 18.0          # bow tip, stern end of the hull body
WL = 1.92                     # waterline at rest (Blender Z)
AF_TOP, BOOT_TOP = 1.55, 2.12
DOME_Y = -16.85               # joint between the GRP sonar dome and the steel hull
DECK_Z = 3.42                 # casing walkway
CY0, CY1 = -14.4, 9.2         # casing ends
SAIL_Y0, SAIL_Y1 = -8.05, -2.45
SAIL_TOP = 6.4
NAME_Z = 4.95
HATCH_Y = -5.2
HATCH_R = 0.42                # clear opening
HINGE_Y = 16.55               # rudder / stern plane hinge line
PROP_Y = 18.3


def hull_r(y):
    y = np.asarray(y, float)
    u1 = np.clip((y - Y0) / 6, 0, 1)
    bow = R * np.sqrt(np.maximum(0, 1 - (1 - u1) ** 2))
    u2 = np.clip((y - (Y1 - 12)) / 12, 0, 1)
    tail = R * (1 - 0.82 * u2 ** 2) - 0.1 * u2
    return np.where(y < Y0 + 6, bow, np.where(y < Y1 - 12, R, tail))


def hull_slope(y, h=1e-3):
    return (hull_r(y + h) - hull_r(y - h)) / (2 * h)


def hull_point(y, th, off=0.0):
    """point on the hull at station y, angle th from the keel (port = +th), pushed `off` out along the normal"""
    r = float(hull_r(y)); s = float(hull_slope(y))
    n = np.array([math.sin(th), -s, -math.cos(th)]); n /= np.linalg.norm(n)
    p = np.array([r * math.sin(th), y, -r * math.cos(th)])
    return p + n * off, n


def th_of(y, z, side):
    """angle from the keel of the point at height z on the hull at station y (side +1 port, -1 starboard)"""
    c = np.clip(-z / float(hull_r(y)), -1, 1)
    a = math.acos(c)
    return a if side > 0 else TAU - a


def conform(y, th, offset, a, b):
    """a point in the hull's surface near (y, th): a metres along the hull (y), b metres round it, `offset` out"""
    r = float(hull_r(y))
    return hull_point(y + a, th + b / max(r, 0.2), offset)[0]


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


steel_parts, fittings, small, weepers = [], [], [], []     # weepers: (point) where rust runs down from

# ───────────────────────── the pressure hull: a body of revolution, painted by one picture ─────────────────────────
_ys = np.linspace(DOME_Y, Y1, 4001)
_rs = hull_r(_ys)
_ss = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_ys), np.diff(_rs)))])
S_LEN = float(_ss[-1])


def y_of_s(s):
    return np.interp(s, _ss, _ys)


def s_of_y(y):
    return np.interp(y, _ys, _ss)


NU, NV = 118, 88


def hull_fn(U, V):
    y = y_of_s(U * S_LEN)
    r = hull_r(y); th = V * TAU
    return r * np.sin(th), y, -r * np.cos(th)


hull = kit.surface('hull', hull_fn, NU, NV, closed_v=True, uv_scale=(1.0, 1.0), smooth=60)
kit.fix_normals(hull)
steel_parts.append(hull)

# the sonar dome on the bow: GRP, the same lines, with a bolted joint ring
dome = kit.surface('sonar_dome', lambda U, V: (hull_r(Y0 + 1e-4 + (DOME_Y - Y0 - 1e-4) * U ** 0.7) * np.sin(V * TAU), Y0 + 1e-4 + (DOME_Y - Y0 - 1e-4) * U ** 0.7,
                                               -hull_r(Y0 + 1e-4 + (DOME_Y - Y0 - 1e-4) * U ** 0.7) * np.cos(V * TAU)), 14, NV, mat=grp, closed_v=True, smooth=70)
kit.fix_normals(dome)
rdome = float(hull_r(DOME_Y))
joint = kit.tube('dome_joint', [hull_point(DOME_Y, a, 0.012)[0] for a in np.linspace(0, TAU, 65)[:-1]], 0.022, mat=steel_dark, verts=5, closed=True, squash=(1.0, 0.45))
steel_parts.append(joint)
for k in range(20):
    p, n = hull_point(DOME_Y + 0.07, k / 20 * TAU, 0.0)
    small.append(kit.rivet('dome_bolt_%d' % k, tuple(p), tuple(n), 0.016, mat=stainless, segments=6))
# the bow camera in a small housing above the dome's nose, and the chin sonar under it
CAM = (0.0, Y0 + 0.08, 0.62)
cam_h = kit.cylinder('bowcam_housing', 0.1, 0.3, (0, CAM[1] + 0.12, CAM[2]), mat=steel_dark, axis='y', verts=16, bevel=0.012)
cam_l = kit.cylinder('bowcam_port', 0.075, 0.02, (0, CAM[1] - 0.04, CAM[2]), mat=acrylic, axis='y', verts=16)
fittings += [cam_h]
chin = kit.sphere('chin_sonar', 0.3, (0, -15.6, -float(hull_r(-15.6)) + 0.08), mat=grp, segments=20, rings=10, scale=(1, 1.4, 0.7))

# ───────────────────────── casing: a free-flooding outer shell along the top ─────────────────────────
def casing_k(y):
    return smooth(CY0, CY0 + 2.6, y) * (1 - smooth(CY1 - 3.2, CY1, y))


def casing_section(y):
    """the port half of the casing section at station y, bottom (on the hull) to the middle of the deck: (x, z) points"""
    k = float(casing_k(y)); r = float(hull_r(y))
    zt = r + 0.03 + (DECK_Z - R - 0.03) * k
    wt = 0.28 + (1.16 - 0.28) * k
    xb = wt + 0.52 * k + 0.04
    zb = math.sqrt(max(r * r - xb * xb, 0.01)) - 0.03
    rho = 0.05 + 0.1 * k
    pts = []
    for t in np.linspace(0, 1, 7):                       # the side wall: from the hull up, slightly flared
        pts.append((xb + (wt - xb) * t, zb + (zt - rho - zb) * t))
    for a in np.linspace(0, math.pi / 2, 6)[1:]:          # the rounded edge
        pts.append((wt - rho + rho * math.cos(a), zt - rho + rho * math.sin(a)))
    for t in np.linspace(0, 1, 6)[1:]:                   # the deck to the middle
        x0 = wt - rho
        pts.append((x0 * (1 - t), zt))
    return pts


cys = np.concatenate([np.linspace(CY0, CY0 + 2.6, 9), np.arange(CY0 + 2.6 + 0.9, CY1 - 3.2, 0.9), np.linspace(CY1 - 3.2, CY1, 9)])
cys = np.unique(np.round(cys, 4))
verts, faces, uvs = [], [], []
nsec = None
for i, y in enumerate(cys):
    half = casing_section(y)
    full = half + [(-x, z) for x, z in reversed(half[:-1])]
    nsec = len(full)
    arc = np.concatenate([[0], np.cumsum([math.hypot(full[j + 1][0] - full[j][0], full[j + 1][1] - full[j][1]) for j in range(nsec - 1)])])
    for (x, z), a in zip(full, arc):
        verts.append((x, y, z))
for i in range(len(cys) - 1):
    for j in range(nsec - 1):
        a = i * nsec + j
        faces.append((a, a + nsec, a + nsec + 1, a + 1))
casing = kit.mesh_object('casing', verts, faces, white)
kit.fix_normals(casing)
# the normals of a sheet: outward = away from the hull axis
me = casing.data
c = np.array([p.center for p in me.polygons]); nrm = np.array([p.normal for p in me.polygons])
if np.mean(np.sum(nrm[:, [0, 2]] * c[:, [0, 2]], axis=1)) < 0:
    for p in me.polygons:
        p.flip()
    me.update()
kit.solidify(casing, 0.012)
# flood holes along both sides: real holes through the plating
cut = []
FLOOD = [y for y in np.arange(-11.6, 7.2, 0.72) if not (-2.0 < y < -1.3)]
for side in (1, -1):
    for y in FLOOD:
        pts = casing_section(y)
        (xb, zb), (x1, z1) = pts[0], pts[6]
        zc = zb + 0.2
        xc = xb + (x1 - xb) * (zc - zb) / (z1 - zb)
        cut.append(kit.box('_flood_%d_%d' % (side, len(cut)), (0.5, 0.46, 0.13), (side * xc, y, zc), mat=dark, bevel=0.05, segments=2))
cutter = kit.join(cut, '_flood_cutter')
kit.boolean(casing, cutter)
kit.bevel(casing, 0.008, angle=35)
for y in FLOOD[::2]:
    for side in (1, -1):
        pts = casing_section(y)
        weepers.append((side * pts[0][0] * 1.0, y, pts[0][1] + 0.13))
# the walkway: non-skid down the middle of the deck
kit.set_material(casing, nonskid, where=lambda c, n: n.z > 0.97 and abs(c.x) < 0.72 and c.z > DECK_Z - 0.05 and -12.6 < c.y < 7.6 and not (SAIL_Y0 - 0.1 < c.y < SAIL_Y1 + 0.1))
steel_parts.append(casing)

# vent grates over the ballast tanks, both sides of the walkway, fore and aft: anchors for the bubbles
VENTS = []
for y in (-11.4, -10.3, 5.1, 6.2):
    for side in (1, -1):
        x = side * 0.9
        z = DECK_Z + 0.004
        fr = kit.box('vent_frame_%d' % len(VENTS), (0.36, 0.62, 0.03), (x, y, z), mat=steel_dark, bevel=0.008)
        hole = kit.box('vent_hole_%d' % len(VENTS), (0.3, 0.56, 0.012), (x, y, z + 0.012), mat=dark)
        bars = [kit.box('vent_bar_%d_%d' % (len(VENTS), b), (0.32, 0.025, 0.02), (x, y - 0.24 + b * 0.08, z + 0.02), mat=steel_dark) for b in range(7)]
        fittings += [fr] + bars; steel_parts.append(hole)
        weepers.append((x + side * 0.25, y, z))
        VENTS.append((x, y, z + 0.03))

# bollards (two pairs, forward and aft), recessed grab rails along the deck edges, a towing eye at the bow
for y in (-12.4, 7.0):
    for side in (1, -1):
        for dy in (-0.16, 0.16):
            b = kit.lathe('bollard_%d_%d_%d' % (int(y), side, int(dy * 100)), [(0.0, 0), (0.085, 0), (0.085, 0.02), (0.07, 0.04), (0.07, 0.17), (0.095, 0.19), (0.095, 0.22), (0.0, 0.225)],
                          steps=16, mat=steel_dark, loc=(side * 0.42, y + dy, DECK_Z))
            fittings.append(b)
        fittings.append(kit.box('bollard_base_%d_%d' % (int(y), side), (0.26, 0.52, 0.02), (side * 0.42, y, DECK_Z + 0.01), mat=steel_dark, bevel=0.006))
RAILS = [-12.9, -9.6, 0.6, 3.4, 6.0]
for side in (1, -1):
    for y in RAILS:
        x = side * 1.04
        fittings.append(kit.tube('grab_rail_%d_%d' % (side, int(y * 10)), [(x, y - 0.55, DECK_Z), (x, y - 0.5, DECK_Z + 0.085), (x, y + 0.5, DECK_Z + 0.085), (x, y + 0.55, DECK_Z)], 0.017, mat=stainless, verts=8, smooth=3))
tow_y = CY0 + 0.9
tz = float(casing_section(tow_y)[-1][1])
fittings.append(kit.tube('tow_eye', [(0.1, tow_y - 0.02, tz - 0.01), (0.1, tow_y - 0.06, tz + 0.12), (0, tow_y - 0.08, tz + 0.17), (-0.1, tow_y - 0.06, tz + 0.12), (-0.1, tow_y - 0.02, tz - 0.01)], 0.03, mat=steel_dark, verts=10, smooth=3))
# the rescue hatch on the aft casing (shut): a coaming, a lid with dogs, the rescue markings ring
RH = (0, 3.2, DECK_Z)
fittings.append(kit.lathe('rescue_coaming', [(0.0, 0.0), (0.56, 0.0), (0.56, 0.05), (0.53, 0.07), (0.0, 0.07)], steps=40, mat=steel_dark, loc=RH))
fittings.append(kit.lathe('rescue_lid', [(0.0, 0.07), (0.5, 0.07), (0.5, 0.1), (0.46, 0.12), (0.2, 0.135), (0.0, 0.14)], steps=40, mat=white, loc=RH))
for k in range(8):
    a = k / 8 * TAU
    fittings.append(kit.box('rescue_dog_%d' % k, (0.07, 0.04, 0.04), (0.53 * math.cos(a), RH[1] + 0.53 * math.sin(a), DECK_Z + 0.09), rot=(0, 0, a), mat=steel_dark, bevel=0.006))
rescue_ring = kit.lathe('rescue_ring', [(0.6, 0.002), (0.72, 0.002)], steps=40, mat=orange, loc=(0, RH[1], DECK_Z + 0.001))

# ───────────────────────── the sail ─────────────────────────
def naca(s):
    return 0.2969 * np.sqrt(s) - 0.126 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1015 * s ** 4


def sail_outline(z, inset=0.0, n=26):
    """closed outline (x, y) of the sail at height z, `inset` metres in from the skin"""
    f = (z - DECK_Z) / (SAIL_TOP - DECK_Z)
    yle = SAIL_Y0 + 0.32 * f + inset; yte = SAIL_Y1 - 0.12 * f - inset
    hw = 0.82 - 0.07 * f - inset
    c = yte - yle
    s = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    w = np.maximum(hw * naca(s) / 0.1001, 0) * (1 - 0.55 * s ** 6) + 0.0
    w = np.maximum(w, np.minimum(s * 40, 1) * 0.0)
    rte = max(hw * 0.28, 0.02)
    w = np.where(s > 0.82, np.maximum(w, rte * np.sqrt(np.clip(1 - ((s - 0.82) / 0.18) ** 2, 0, 1)) + (w - w) ), w)
    port = [(float(w[i]), yle + c * float(s[i])) for i in range(n)]
    return port + [(-x, y) for x, y in reversed(port[1:-1])]


def sail_halfwidth(z, y):
    o = sail_outline(z)
    pts = [p for p in o if p[0] >= 0]
    pts.sort(key=lambda p: p[1])
    return float(np.interp(y, [p[1] for p in pts], [p[0] for p in pts]))


rings = []
for z in np.linspace(DECK_Z - 0.2, SAIL_TOP - 0.1, 11):
    rings.append([(x, y, z) for x, y in sail_outline(z)])
for a in np.linspace(0, math.pi / 2, 5)[1:]:
    ins = 0.1 * (1 - math.cos(a)); z = SAIL_TOP - 0.1 + 0.1 * math.sin(a)
    rings.append([(x, y, z) for x, y in sail_outline(SAIL_TOP, ins)])
for ins in (0.2, 0.35):
    rings.append([(x, y, SAIL_TOP) for x, y in sail_outline(SAIL_TOP, ins)])
nr = len(rings[0])
verts = [p for r_ in rings for p in r_]
faces = [((i) * nr + j, (i) * nr + (j + 1) % nr, (i + 1) * nr + (j + 1) % nr, (i + 1) * nr + j) for i in range(len(rings) - 1) for j in range(nr)]
faces.append(tuple(range((len(rings) - 1) * nr, len(rings) * nr)))
faces.append(tuple(range(nr - 1, -1, -1)))
sail = kit.mesh_object('sail', verts, faces, white)
kit.fix_normals(sail)
kit.boolean(sail, kit.cylinder('_hatch_cut', HATCH_R + 0.03, 1.0, (0, HATCH_Y, SAIL_TOP), verts=32))
kit.shade_smooth(sail, 50)
kit.set_material(sail, orange, where=lambda c, n: c.z > SAIL_TOP - 0.06)
steel_parts.append(sail)
# a welded fillet where the sail meets the casing
fil = [(x * 1.01 + (0.025 if x > 0 else -0.025), y, DECK_Z + 0.01) for x, y in sail_outline(DECK_Z)]
fittings.append(kit.tube('sail_fillet', fil, 0.03, mat=white, verts=6, closed=True))

# the hatch: a coaming round the opening, the trunk down into the hull (dark inside), and the lid (a moving part)
coam = kit.lathe('hatch_coaming', [(HATCH_R, -0.6), (HATCH_R, 0.12), (HATCH_R + 0.015, 0.15), (HATCH_R + 0.07, 0.15), (HATCH_R + 0.085, 0.13), (HATCH_R + 0.085, -0.02)],
                 steps=40, mat=steel_dark, loc=(0, HATCH_Y, SAIL_TOP))
trunk = kit.cylinder('hatch_trunk', HATCH_R + 0.02, SAIL_TOP - 3.6, (0, HATCH_Y, (SAIL_TOP + 3.6) / 2), mat=dark, verts=24, caps=False)
kit.fix_normals(trunk)
for p in trunk.data.polygons:
    p.flip()
trunk.data.update()
trunk_floor = kit.cylinder('hatch_trunk_floor', HATCH_R + 0.02, 0.01, (0, HATCH_Y, 3.6), mat=dark, verts=24)
fittings.append(coam)
LID_Z = SAIL_TOP + 0.15
lid = [kit.lathe('hatch_lid', [(0.0, 0.0), (HATCH_R + 0.06, 0.0), (HATCH_R + 0.07, 0.02), (HATCH_R + 0.07, 0.06), (HATCH_R + 0.03, 0.09), (0.25, 0.115), (0.0, 0.125)],
                 steps=40, mat=white, loc=(0, HATCH_Y, LID_Z))]
lid.append(kit.lathe('hatch_lid_under', [(0.0, 0.0), (HATCH_R - 0.02, 0.0), (HATCH_R - 0.02, -0.04), (0.0, -0.05)], steps=32, mat=steel_dark, loc=(0, HATCH_Y, LID_Z)))
# the hand wheel on top that works the dogs, and the hinge lugs on the forward edge
wheel_pts = [(0.17 * math.cos(a), HATCH_Y + 0.17 * math.sin(a), LID_Z + 0.2) for a in np.linspace(0, TAU, 25)[:-1]]
lid.append(kit.tube('hatch_wheel', wheel_pts, 0.016, mat=stainless, verts=8, closed=True))
for k in range(3):
    a = k / 3 * TAU + 0.3
    lid.append(kit.tube('hatch_spoke_%d' % k, [(0, HATCH_Y, LID_Z + 0.2), (0.16 * math.cos(a), HATCH_Y + 0.16 * math.sin(a), LID_Z + 0.2)], 0.012, mat=stainless, verts=6))
lid.append(kit.cylinder('hatch_wheel_hub', 0.04, 0.09, (0, HATCH_Y, LID_Z + 0.16), mat=stainless, verts=12))
HINGE = (0, HATCH_Y - HATCH_R - 0.1, SAIL_TOP + 0.2)
for side in (1, -1):
    lid.append(kit.box('hatch_lug_%d' % side, (0.05, 0.16, 0.08), (side * 0.16, HINGE[1] + 0.06, HINGE[2] - 0.02), mat=steel_dark, bevel=0.01))
fittings.append(kit.cylinder('hatch_hinge_pin', 0.025, 0.42, HINGE, mat=stainless, axis='x', verts=10))
for side in (1, -1):
    fittings.append(kit.box('hatch_hinge_block_%d' % side, (0.06, 0.12, 0.16), (side * 0.24, HINGE[1], SAIL_TOP + 0.1), mat=steel_dark, bevel=0.01))

# a handrail round the back of the hatch, the mast with the masthead light, antennas, a camera, floodlights
rail = [(0.55, HATCH_Y + 0.25, SAIL_TOP), (0.55, HATCH_Y + 0.25, SAIL_TOP + 0.82), (0.5, HATCH_Y + 0.6, SAIL_TOP + 0.9), (0.0, HATCH_Y + 0.72, SAIL_TOP + 0.92),
        (-0.5, HATCH_Y + 0.6, SAIL_TOP + 0.9), (-0.55, HATCH_Y + 0.25, SAIL_TOP + 0.82), (-0.55, HATCH_Y + 0.25, SAIL_TOP)]
fittings.append(kit.tube('sail_handrail', rail, 0.02, mat=stainless, verts=8, smooth=3))
MAST_Y = -3.35
mast = kit.mesh_object('mast', *(lambda P, F: (P, F))(
    [(0.09 * math.cos(a) * (1 - 0.3 * h), MAST_Y + 0.22 * math.sin(a) * (1 - 0.25 * h) + 0.06 * h, SAIL_TOP - 0.05 + 1.45 * h) for h in (0, 1) for a in np.linspace(0, TAU, 17)[:-1]],
    [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)] + [tuple(range(31, 15, -1))]), white)
kit.fix_normals(mast); kit.shade_smooth(mast, 60)
steel_parts.append(mast)
MAST_TOP = SAIL_TOP + 1.4
fittings.append(kit.cylinder('mast_light_base', 0.05, 0.05, (0, MAST_Y + 0.06, MAST_TOP + 0.04), mat=black_pl, verts=12))
mlight = kit.cylinder('mast_light_lens', 0.045, 0.09, (0, MAST_Y + 0.06, MAST_TOP + 0.11), mat=mast_lamp, verts=12)
fittings.append(kit.cylinder('mast_light_cap', 0.05, 0.02, (0, MAST_Y + 0.06, MAST_TOP + 0.165), mat=black_pl, verts=12))
for side in (1, -1):
    fittings.append(kit.tube('vhf_whip_%d' % side, [(side * 0.06, MAST_Y + 0.1, MAST_TOP - 0.4), (side * 0.06, MAST_Y + 0.1, MAST_TOP + 2.2)], [0.014, 0.006], mat=whip, verts=6))
    fittings.append(kit.box('vhf_bracket_%d' % side, (0.1, 0.05, 0.06), (side * 0.04, MAST_Y + 0.1, MAST_TOP - 0.35), mat=stainless, bevel=0.005))
fittings.append(kit.lathe('gps_puck', [(0.0, 0.0), (0.03, 0.0), (0.03, 0.1), (0.09, 0.11), (0.08, 0.15), (0.0, 0.16)], steps=16, mat=whip, loc=(0.25, -3.0, SAIL_TOP)))
fittings.append(kit.lathe('satcom_dome', [(0.0, 0.0), (0.12, 0.0), (0.12, 0.12), (0.26, 0.14), (0.27, 0.22)] + [(0.27 * math.cos(a), 0.22 + 0.25 * math.sin(a)) for a in np.linspace(0.15, math.pi / 2, 6)],
                    steps=24, mat=whip, loc=(-0.2, -3.05, SAIL_TOP)))
CAMS = (0, SAIL_Y0 + 1.0, SAIL_TOP)
fittings.append(kit.cylinder('ptz_post', 0.04, 0.2, (CAMS[0], CAMS[1], SAIL_TOP + 0.1), mat=steel_dark, verts=10))
fittings.append(kit.box('ptz_body', (0.16, 0.24, 0.14), (CAMS[0], CAMS[1] - 0.02, SAIL_TOP + 0.27), mat=whip, bevel=0.03, segments=2))
fittings.append(kit.cylinder('ptz_lens', 0.045, 0.02, (CAMS[0], CAMS[1] - 0.145, SAIL_TOP + 0.27), mat=acrylic, axis='y', verts=12))
FLOODS = []
for side in (1, -1):
    z = SAIL_TOP - 0.55
    y = SAIL_Y0 + 0.62
    x = side * (sail_halfwidth(z, y) + 0.02)
    fittings.append(kit.box('flood_bracket_%d' % side, (0.06, 0.16, 0.06), (x + side * 0.03, y + 0.05, z), mat=steel_dark, bevel=0.01))
    fittings.append(kit.cylinder('flood_body_%d' % side, 0.095, 0.2, (x + side * 0.09, y - 0.05, z), mat=steel_dark, axis='y', verts=16, bevel=0.012))
    FLOODS.append(kit.cylinder('flood_lens_%d' % side, 0.075, 0.02, (x + side * 0.09, y - 0.155, z), mat=lens, axis='y', verts=16))
# navigation sidelights: red to port, green to starboard
for side, m in ((1, red_lens), (-1, green_lens)):
    z = SAIL_TOP - 0.35; y = SAIL_Y0 + 1.35
    x = side * (sail_halfwidth(z, y) + 0.01)
    fittings.append(kit.box('nav_box_%d' % side, (0.06, 0.2, 0.1), (x + side * 0.025, y, z), mat=black_pl, bevel=0.01))
    fittings.append(kit.box('nav_lens_%d' % side, (0.03, 0.12, 0.07), (x + side * 0.06, y - 0.01, z), mat=m, bevel=0.01))
# climbing rungs up both sides of the sail, aft, from the casing to the top
for side in (1, -1):
    y = SAIL_Y1 - 0.75
    for k, z in enumerate(np.arange(DECK_Z + 0.35, SAIL_TOP - 0.1, 0.32)):
        w = sail_halfwidth(z, y)
        p = [(side * (w - 0.01), y - 0.17, z), (side * (w + 0.11), y - 0.15, z), (side * (w + 0.11), y + 0.15, z), (side * (w - 0.01), y + 0.17, z)]
        fittings.append(kit.tube('rung_%d_%d' % (side, k), p, 0.016, mat=stainless, verts=6, smooth=2))
        weepers.append((side * (w + 0.01), y, z - 0.02))

# ───────────────────────── dive planes on the sail ─────────────────────────
def wing(name, sections, mat, nc=14, tip=True):
    """a symmetric foil swept through `sections`: (le_point, chord_vec, thick_dir, thickness) each; closed at both ends"""
    s = (1 - np.cos(np.linspace(0, math.pi, nc))) / 2
    loops = []
    for le, cv, td, th in sections:
        le, cv, td = np.asarray(le, float), np.asarray(cv, float), np.asarray(td, float)
        tdn = td / np.linalg.norm(td)
        half = th / 2 * naca(s) / 0.1001 * (1 - 0.5 * s ** 4) + 0.003 * s
        up = [le + cv * s[i] + tdn * half[i] for i in range(nc)]
        lo = [le + cv * s[i] - tdn * half[i] for i in range(nc - 2, 0, -1)]
        loops.append(up + lo)
    n = len(loops[0])
    V = [p for lp in loops for p in lp]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(loops) - 1) for j in range(n)]
    F.append(tuple(range(n - 1, -1, -1)))
    F.append(tuple(range((len(loops) - 1) * n, len(loops) * n)))
    o = kit.mesh_object(name, [tuple(v) for v in V], F, mat)
    kit.fix_normals(o)
    kit.shade_smooth(o, 50)
    return o


SP_Y, SP_Z = SAIL_Y0 + 1.25, SAIL_TOP - 1.15       # the sail planes' shaft
splanes = []
for side in (1, -1):
    w0 = sail_halfwidth(SP_Z, SP_Y) - 0.1
    secs = []
    for t in np.linspace(0, 1, 6):
        x = side * (w0 + 1.55 * t)
        c = 1.2 - 0.35 * t
        secs.append(((x, SP_Y - 0.38 + 0.18 * t, SP_Z), (0, c, 0), (0, 0, 1), 0.13 * (1 - 0.35 * t)))
    x = side * (w0 + 1.6)
    secs.append(((x, SP_Y - 0.2 + 0.18, SP_Z), (0, 0.72, 0), (0, 0, 1), 0.05))
    splanes.append(wing('sail_plane_%d' % side, secs, white))
splanes.append(kit.cylinder('sail_plane_shaft', 0.05, 2 * sail_halfwidth(SP_Z, SP_Y) + 0.1, (0, SP_Y, SP_Z), mat=steel_dark, axis='x', verts=12))
for side in (1, -1):
    w = sail_halfwidth(SP_Z, SP_Y)
    fittings.append(kit.lathe('sail_plane_boss_%d' % side, [(0.0, 0.0), (0.2, 0.0), (0.2, 0.03), (0.17, 0.05), (0.0, 0.05)], steps=24, mat=white,
                              loc=(side * (w - 0.01), SP_Y, SP_Z), rot=(0, side * math.pi / 2, 0)))

# ───────────────────────── stern: fins, rudder, stern planes, duct and propeller ─────────────────────────
def fin(name, ang, y_le_root, y_le_tip, y_te, r_tip, th, mat):
    """a fin (or control surface) standing out from the hull at angle `ang` round the axis (0 = up, pi/2 = port)"""
    er = np.array([math.sin(ang), 0, math.cos(ang)]); et = np.array([math.cos(ang), 0, -math.sin(ang)])
    secs = []
    for t in np.linspace(0, 1, 6):
        rr = 0.5 + (r_tip - 0.5) * t
        yle = y_le_root + (y_le_tip - y_le_root) * t
        secs.append((er * rr + np.array([0, yle, 0]), (0, y_te - yle, 0), et, th * (1 - 0.3 * t)))
    rr = r_tip + 0.05
    yle = y_le_tip + 0.12
    secs.append((er * rr + np.array([0, yle, 0]), (0, max(y_te - yle - 0.12, 0.1), 0), et, th * 0.35))
    return wing(name, secs, mat)


R_TIP = 2.75
fins_fixed, rudder, sterns = [], [], []
for k in range(4):
    ang = k * math.pi / 2
    fins_fixed.append(fin('fin_%d' % k, ang, 12.7, 14.6, HINGE_Y - 0.02, R_TIP, 0.2, white))
    mv = fin('ctrl_%d' % k, ang, HINGE_Y + 0.02, HINGE_Y + 0.02, 17.45, R_TIP, 0.13, white)
    (rudder if k % 2 == 0 else sterns).append(mv)
rudder.append(kit.cylinder('rudder_stock', 0.05, 2 * R_TIP - 0.4, (0, HINGE_Y + 0.07, 0), mat=steel_dark, verts=10))
sterns.append(kit.cylinder('stern_plane_stock', 0.05, 2 * R_TIP - 0.4, (0, HINGE_Y + 0.07, 0), mat=steel_dark, axis='x', verts=10))

# the duct (a Kort nozzle section turned round the shaft) and four stators holding it
duct_prof = [(1.43, 0.0), (1.36, 0.03), (1.31, 0.12), (1.27, 0.32), (1.255, 0.55), (1.26, 0.8), (1.285, 1.08), (1.3, 1.16), (1.335, 1.16), (1.40, 0.82), (1.46, 0.45), (1.49, 0.18), (1.48, 0.06), (1.43, 0.0)]
DUCT_Y = PROP_Y - 0.5
duct = kit.lathe('duct', duct_prof, steps=48, mat=antifoul, loc=(0, DUCT_Y, 0), rot=(-math.pi / 2, 0, 0), smooth=50)
steel_parts.append(duct)
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    er = np.array([math.sin(a), 0, math.cos(a)]); et = np.array([math.cos(a), 0, -math.sin(a)])
    secs = [(er * rr + np.array([0, DUCT_Y + 0.05, 0]), (0, 0.42, 0), et, 0.09) for rr in (0.3, 1.35)]
    steel_parts.append(wing('stator_%d' % k, secs, antifoul, nc=10))
# the fixed tail cone the hub turns on
tail = kit.lathe('tail_boss', [(0.0, 0.0), (0.47, 0.0), (0.47, 0.12), (0.43, 0.3), (0.0, 0.3)], steps=24, mat=antifoul, loc=(0, Y1 - 0.05, 0), rot=(-math.pi / 2, 0, 0))
steel_parts.append(tail)
prop = [kit.lathe('prop_hub', [(0.0, 0.0), (0.4, 0.0), (0.41, 0.1), (0.4, 0.45), (0.34, 0.62), (0.2, 0.78), (0.0, 0.84)], steps=24, mat=bronze, loc=(0, Y1 + 0.25, 0), rot=(-math.pi / 2, 0, 0))]
PITCH = 2.7
for b in range(5):
    phi = b / 5 * TAU
    er = np.array([math.sin(phi), 0, math.cos(phi)]); et = np.array([math.cos(phi), 0, -math.sin(phi)]); ea = np.array([0, 1.0, 0])
    secs = []
    for t in np.linspace(0, 1, 7):
        rr = 0.36 + (1.2 - 0.36) * t
        beta = math.atan2(PITCH, TAU * rr)
        cdir = math.cos(beta) * et + math.sin(beta) * ea
        tdir = -math.sin(beta) * et + math.cos(beta) * ea
        ch = 0.34 + 0.32 * math.sin(math.pi * min(t * 1.25, 1)) * (1 - 0.3 * t) - 0.22 * t ** 6
        skew = 0.24 * t ** 1.6
        centre = er * rr + et * skew + ea * (PROP_Y)
        secs.append((centre - cdir * ch / 2, cdir * ch, tdir, max(0.12 * (1 - t) * ch * 0.9, 0.012)))
    prop.append(wing('blade_%d' % b, secs, bronze, nc=10))

# ───────────────────────── viewports, thrusters, lights, anodes ─────────────────────────
VIEWPORTS = [dict(name='pilot', y=-6.0, z=0.25, r=0.27)] + [dict(name='saloon_%d' % i, y=0.4 + 1.2 * i, z=0.35, r=0.4) for i in range(5)]


def ring_on_hull(name, y0, z0, side, rad, off, tube_r, mat, n=40, squash=None):
    th0 = th_of(y0, z0, side); r0 = float(hull_r(y0))
    pts = [conform(y0, th0, off, rad * math.cos(a), rad * math.sin(a)) for a in np.linspace(0, TAU, n + 1)[:-1]]
    return kit.tube(name, pts, tube_r, mat=mat, verts=6, closed=True, squash=squash)


def disc_on_hull(name, y0, z0, side, rad, off, mat, bulge=0.0, inner=0.0, nu=32, nv=4):
    th0 = th_of(y0, z0, side)

    def fn(U, V):
        a = U * TAU; rr = inner + (rad - inner) * V
        P = np.zeros(U.shape + (3,))
        for idx in np.ndindex(U.shape):
            P[idx] = conform(y0, th0, off + bulge * (1 - (rr[idx] / rad) ** 2), rr[idx] * math.cos(a[idx]), rr[idx] * math.sin(a[idx]))
        return P[..., 0], P[..., 1], P[..., 2]
    o = kit.surface(name, fn, nu, nv, mat=mat, closed_u=True, smooth=60)
    kit.fix_normals(o)
    # face outward
    me = o.data
    cc = np.array([p.center for p in me.polygons]); nn = np.array([p.normal for p in me.polygons])
    out = np.array([math.sin(th0), 0, -math.cos(th0)])
    if np.mean(nn @ out) < 0:
        for p in me.polygons:
            p.flip()
        me.update()
    return o


for vp in VIEWPORTS:
    for side in (1, -1):
        tag = '%s_%d' % (vp['name'], side)
        rr = vp['r']
        fittings.append(disc_on_hull('vp_flange_' + tag, vp['y'], vp['z'], side, rr + 0.12, 0.018, steel_dark, inner=rr - 0.02, nv=2))
        fittings.append(ring_on_hull('vp_retainer_' + tag, vp['y'], vp['z'], side, rr - 0.005, 0.03, 0.022, steel_dark, n=28, squash=(1.0, 0.7)))
        fittings.append(disc_on_hull('vp_acrylic_' + tag, vp['y'], vp['z'], side, rr, 0.028, acrylic, bulge=0.025, nv=3))
        th0 = th_of(vp['y'], vp['z'], side)
        for k in range(12):
            a = (k + 0.5) / 12 * TAU
            p = conform(vp['y'], th0, 0.024, (rr + 0.065) * math.cos(a), (rr + 0.065) * math.sin(a))
            n = hull_point(vp['y'], th0)[1]
            small.append(kit.rivet('vp_bolt_%s_%d' % (tag, k), tuple(p), tuple(n), 0.014, mat=stainless, segments=6))
            if k in (4, 7):
                weepers.append(tuple(conform(vp['y'], th0, 0.0, (rr + 0.12) * math.cos(a), (rr + 0.12) * math.sin(a))))

THRUSTERS = [dict(y=-12.4, z=-0.9, r=0.36), dict(y=10.6, z=-0.5, r=0.32)]
for i, t in enumerate(THRUSTERS):
    for side in (1, -1):
        fittings.append(ring_on_hull('thr_lip_%d_%d' % (i, side), t['y'], t['z'], side, t['r'] + 0.02, 0.01, 0.025, antifoul, n=36, squash=(1.0, 0.6)))
        th0 = th_of(t['y'], t['z'], side)
        for k in (-1, 0, 1):
            a0, b0 = k * t['r'] * 0.5, -math.sqrt(t['r'] ** 2 - (k * t['r'] * 0.5) ** 2)
            fittings.append(kit.tube('thr_bar_%d_%d_%d' % (i, side, k), [conform(t['y'], th0, 0.012, a0, b0 * (1 - 2 * q)) for q in np.linspace(0, 1, 6)], 0.014, mat=antifoul, verts=6))

# searchlight pods under the bow: a bracket, a housing and the lens (lit by the game)
LIGHTS = []
for side in (1, -1):
    y = -14.6; th = 2.75 if side > 0 else TAU - 2.75
    th = math.pi - 2.7 if side > 0 else math.pi + 2.7          # down and out under the bow
    p, n = hull_point(y, th, 0.0)
    q = p + n * 0.22
    fittings.append(kit.tube('search_arm_%d' % side, [tuple(p - n * 0.05), tuple(q)], 0.05, mat=steel_dark, verts=8))
    fittings.append(kit.cylinder('search_body_%d' % side, 0.15, 0.36, (q[0], q[1] + 0.02, q[2]), mat=steel_dark, axis='y', verts=18, bevel=0.015))
    fittings.append(kit.lathe('search_bezel_%d' % side, [(0.0, 0.0), (0.155, 0.0), (0.155, 0.03), (0.125, 0.035), (0.0, 0.035)], steps=18, mat=stainless,
                              loc=(q[0], q[1] - 0.17, q[2]), rot=(math.pi / 2, 0, 0)))
    lo = kit.cylinder('search_lens_%d' % side, 0.122, 0.02, (q[0], q[1] - 0.2, q[2]), mat=lens, axis='y', verts=18)
    LIGHTS.append((q[0], q[1] - 0.22, q[2]))
    weepers.append(tuple(p))

# zinc anodes bolted to the stern, the fins and the duct
ANODES = [(11.8, 1.2), (11.8, -1.2), (13.4, 1.9), (13.4, -1.9), (12.4, 2.6), (12.4, -2.6), (9.5, 1.0), (9.5, -1.0), (-11.0, 1.4), (-11.0, -1.4)]
for i, (y, th) in enumerate(ANODES):
    thh = th if th > 0 else TAU + th
    p, n = hull_point(y, thh, 0.03)
    tg = np.array([0, 1.0, 0]) - n * n[1]; tg /= np.linalg.norm(tg)
    rot = Matrix((tuple(np.cross(tg, n)), tuple(tg), tuple(n))).transposed().to_euler()
    a = kit.box('anode_%d' % i, (0.13, 0.4, 0.05), tuple(p), rot=tuple(rot), mat=zinc, bevel=0.012)
    fittings.append(a)
    for d in (-0.14, 0.14):
        small.append(kit.rivet('anode_bolt_%d_%d' % (i, int(d * 100)), tuple(p + tg * d + n * 0.026), tuple(n), 0.014, mat=steel_dark, segments=6))
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    er = np.array([math.sin(a), 0, math.cos(a)])
    fittings.append(kit.box('duct_anode_%d' % k, (0.1, 0.3, 0.04), tuple(er * 1.5 + np.array([0, DUCT_Y + 0.6, 0])), rot=(0, a, 0), mat=zinc, bevel=0.01))

# ───────────────────────── decals on the sail and the casing (name, number, warnings) ─────────────────────────
from PIL import Image, ImageDraw, ImageFont
FONT = '/usr/share/fonts/truetype/dejavu/'


def font(name, size):
    try:
        return ImageFont.truetype(name if name.startswith('/') else FONT + name, size)
    except OSError:
        return ImageFont.load_default()


AW, AH = 1024, 512
atlas = Image.new('RGBA', (AW, AH), (0, 0, 0, 0))
dr = ImageDraw.Draw(atlas)
navy = (28, 40, 66, 255)
NAME = (0, 0, 1024, 150)
NUM = (0, 160, 512, 150)
BIGNUM = (512, 160, 512, 200)
NOSTEP = (0, 370, 512, 70)
RESCUE = (512, 370, 512, 70)
dr.text((NAME[0] + NAME[2] / 2, NAME[1] + NAME[3] / 2), 'MERIDIAN', font=font('DejaVuSans-Bold.ttf', 118), fill=navy, anchor='mm')
dr.text((NUM[0] + NUM[2] / 2, NUM[1] + NUM[3] / 2), 'DSV-07', font=font('DejaVuSans-Bold.ttf', 104), fill=navy, anchor='mm')
dr.text((BIGNUM[0] + BIGNUM[2] / 2, BIGNUM[1] + BIGNUM[3] / 2), '07', font=font('DejaVuSans-Bold.ttf', 190), fill=navy, anchor='mm')
dr.rectangle((NOSTEP[0] + 4, NOSTEP[1] + 4, NOSTEP[0] + NOSTEP[2] - 4, NOSTEP[1] + NOSTEP[3] - 4), outline=navy, width=5)
dr.text((NOSTEP[0] + NOSTEP[2] / 2, NOSTEP[1] + NOSTEP[3] / 2), 'NO STEP', font=font('DejaVuSans-Bold.ttf', 48), fill=navy, anchor='mm')
dr.text((RESCUE[0] + RESCUE[2] / 2, RESCUE[1] + RESCUE[3] / 2), 'RESCUE  HATCH', font=font('DejaVuSans-Bold.ttf', 48), fill=(26, 26, 26, 255), anchor='mm')
dpx = np.asarray(atlas).copy()
kit.image('sub_decals', dpx, srgb=True, fmt='WEBP', quality=90, wrap='clamp')
decal = kit.material('sub_decal', '#ffffff', rough=0.45, blend='cutout', alpha_test=0.5, map='sub_decals')


def uvr(box):
    x, y, w, h = box
    return (x / AW, (x + w) / AW), (1 - (y + h) / AH, 1 - y / AH)


kit._update()


def side_decal(name, box, side, y0, y1, z0, z1, target, nu=10, nv=3, off=0.003):
    """lettering laid on `target`, seen from port (side +1) or starboard (-1), reading from bow to stern on port"""
    vs, fs, us = [], [], []
    (ua, ub), (va, vb) = uvr(box)
    inv = target.matrix_world.inverted()
    for i in range(nu + 1):
        for j in range(nv + 1):
            a = i / nu; b = j / nv
            y = y0 + (y1 - y0) * a; z = z0 + (z1 - z0) * b
            org = Vector((side * 5.0, y, z)); d = Vector((-side, 0, 0))
            ok, loc, nrm, _ = target.ray_cast(inv @ org, inv.to_3x3() @ d)
            if not ok:
                loc = inv @ (org + d * 4.0); nrm = -d
            p = target.matrix_world @ loc
            n = (target.matrix_world.to_3x3() @ nrm).normalized()
            vs.append(tuple(p + n * off))
    for i in range(nu):
        for j in range(nv):
            q = i * (nv + 1) + j
            fs.append((q, q + nv + 1, q + nv + 2, q + 1))
            for (ii, jj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                fa = ii / nu
                if side < 0:
                    fa = 1 - fa
                us.append((ua + (ub - ua) * fa, va + (vb - va) * jj / nv))
    o = kit.mesh_object(name, vs, fs, decal, uvs=us)
    kit.fix_normals(o)
    me = o.data
    if np.mean([p.normal.x for p in me.polygons]) * side < 0:
        for p in me.polygons:
            p.flip()
        me.update()
    return o


decals = []
for side in (1, -1):
    decals.append(side_decal('dec_name_%d' % side, NAME, side, -7.0, -3.3, NAME_Z, NAME_Z + 0.6, sail, nu=14))
    decals.append(side_decal('dec_num_%d' % side, NUM, side, -6.15, -4.25, NAME_Z - 0.6, NAME_Z - 0.2, sail, nu=8))
    decals.append(side_decal('dec_bow_%d' % side, BIGNUM, side, -12.35, -11.15, 2.75, 3.3, casing, nu=6, nv=4, off=0.004))
# NO STEP on the sail planes, the rescue hatch label on the deck beside it
for o in decals:
    pass

# ───────────────────────── the hull's picture: paint, seams, growth, rust, marks ─────────────────────────
HW, HH = 2048, 1024
ii = (np.arange(HW) + 0.5) / HW
jj = (np.arange(HH) + 0.5) / HH
Yp = y_of_s(ii * S_LEN)[None, :].repeat(HH, 0)
TH = (jj * TAU)[:, None].repeat(HW, 1)
Rp = hull_r(Yp)
Zp = -Rp * np.cos(TH)
Xp = Rp * np.sin(TH)
P3 = np.stack([Xp, Yp, Zp], -1).reshape(-1, 3)


def nz(scale, oct_=3, seed=0):
    return kit.noise3(P3, scale, oct_, seed).reshape(HH, HW)


def srgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


img = np.zeros((HH, HW, 3))
c_white, c_boot, c_af = srgb('#e9e7e0'), srgb('#2a2e32'), srgb('#7a3126')
wl_wave = 0.012 * np.sin(Yp * 0.9)
img[:] = c_white
img[Zp < BOOT_TOP + wl_wave] = c_boot
img[Zp < AF_TOP + wl_wave] = c_af
mott = 0.94 + 0.08 * nz(0.9, 3, 1) + 0.03 * nz(0.12, 2, 2)
img *= mott[..., None]
# the anti-fouling: chalky, worn and patchy (rubbed off by the dock, faded where the sun reaches it)
af = Zp < AF_TOP
img[af] = img[af] * (0.85 + 0.25 * nz(0.5, 3, 3)[af, None]) + srgb('#4c2a23') * 0.0
# plate seams: the circumferential welds every 2.4 m, the longitudinal ones staggered course by course
seam_y = np.arange(-15.2, 17.5, 2.4)
dS = S_LEN / HW
for k, ys in enumerate(seam_y):
    d = (s_of_y(Yp[0]) - s_of_y(ys))
    col = np.abs(d) < dS * 1.2
    hi = (d > dS * 1.2) & (d < dS * 2.6)
    img[:, col] *= 0.88
    img[:, hi] *= 1.04
courses = np.searchsorted(seam_y, Yp)
for m in range(8):
    th_s = (m + 0.5 * (courses % 2)) * TAU / 8 + 0.2
    dth = np.angle(np.exp(1j * (TH - th_s))) * Rp
    mask = np.abs(dth) < 0.022
    img[mask] *= 0.9
    img[(dth > 0.022) & (dth < 0.045)] *= 1.03
# frames showing faintly through the plating (hungry-horse look), only on the topsides where the light rakes
fr = 0.5 + 0.5 * np.cos((Yp - 0.0) / 0.6 * math.pi)
img *= (1 - 0.025 * fr ** 8 * (Zp > BOOT_TOP))[..., None]


def place(y, z, side):
    """pixel (column, row) of a point on the hull"""
    th = th_of(y, z, side)
    return s_of_y(y) / S_LEN * HW, th / TAU * HH


def stamp(text_img, y, z, side, h_m):
    """paste a PIL RGBA picture of lettering onto the hull, centred at (y, z) on one side, h_m metres tall"""
    w_m = h_m * text_img.width / text_img.height
    r = float(hull_r(y))
    wpx = max(int(round(w_m / dS)), 1)
    hpx = max(int(round(h_m / (r * TAU / HH))), 1)
    t = np.asarray(text_img.resize((wpx, hpx), Image.LANCZOS)).astype(float) / 255
    if side > 0:
        t = t[::-1]
    else:
        t = t[:, ::-1]
    cx, cy = place(y, z, side)
    x0 = int(round(cx - wpx / 2)); y0 = int(round(cy - hpx / 2))
    a = t[..., 3:4]
    reg = img[y0:y0 + hpx, x0:x0 + wpx]
    reg[:] = reg * (1 - a) + t[..., :3] * a


def text_pic(s, size=120, color=(240, 240, 236, 255), bold=True, pad=6):
    f = font('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf', size)
    bb = f.getbbox(s)
    im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), s, font=f, fill=color)
    return im


# draft marks forward and aft, both sides: metres from the keel in white on the anti-fouling
for side in (1, -1):
    for yd in (-14.3, 13.4):
        for dm in range(2, 6):
            zz = -R + dm
            if zz > BOOT_TOP:
                continue
            stamp(text_pic('%dM' % dm), yd, zz + 0.08, side, 0.16)
            for k in (2, 4, 6, 8):
                if zz + k / 10 < BOOT_TOP - 0.05:
                    stamp(text_pic('%d' % k), yd - 0.05 * side * 0, zz + k / 10 + 0.05, side, 0.1)
# the thrusters: dark tunnels in the hull, a hazard band and a warning above each
for t in THRUSTERS:
    for side in (1, -1):
        cx, cy = place(t['y'], t['z'], side)
        r = float(hull_r(t['y']))
        dy_m = (np.arange(HW)[None, :] + 0.5 - cx) * dS
        dz_m = (np.arange(HH)[:, None] + 0.5 - cy) * (r * TAU / HH)
        dd = np.hypot(dy_m, dz_m)
        inner = np.clip((dd - t['r'] * 0.2) / (t['r'] * 0.85), 0, 1)
        m = dd < t['r']
        img[m] = (srgb('#0b0c0d') * (0.3 + 0.9 * inner[m, None] ** 2))
        band = (dd > t['r'] + 0.04) & (dd < t['r'] + 0.13)
        stripe = (np.floor((dy_m + dz_m) / 0.07) % 2 == 0)
        img[band & stripe] = srgb('#e3b21f')
        img[band & ~stripe] = srgb('#1c1c1c')
        stamp(text_pic('DANGER  THRUSTER', 90, color=(236, 190, 40, 255)), t['y'], t['z'] + t['r'] + 0.3, side, 0.11)
# white boot-top edge line and a thin pinstripe on the topsides
img[(np.abs(Zp - BOOT_TOP - wl_wave) < 0.014)] = srgb('#d4d6d2')
# growth and slime along the waterline: green-brown just below it, salt-white crust just above
g1 = np.clip(1 - np.abs(Zp - (WL - 0.16)) / 0.3, 0, 1) ** 1.2
gn = np.clip((nz(0.35, 4, 7) - 0.35) / 0.35, 0, 1)
gm = g1 * (0.35 + 0.65 * gn)
gcol = srgb('#4e5a34') * (0.7 + 0.5 * nz(0.05, 2, 8))[..., None]
img = img * (1 - gm[..., None] * 0.85) + gcol * (gm[..., None] * 0.85)
salt = np.clip(1 - np.abs(Zp - (WL + 0.08)) / 0.1, 0, 1) * np.clip((nz(0.2, 3, 9) - 0.4) / 0.3, 0, 1)
img = img * (1 - salt[..., None] * 0.35) + srgb('#d9d7cd') * salt[..., None] * 0.35
# barnacle and weed patches on the anti-fouling: thick just under the waterline, thinning out lower down
near = np.clip((Zp - (AF_TOP - 2.4)) / 1.8, 0, 1) ** 1.5
weed = (Zp < AF_TOP - 0.25) * np.clip((nz(0.25, 4, 11) - 0.72 + 0.12 * near) / 0.1, 0, 1) * (0.15 + 0.45 * near) * (0.75 + 0.5 * nz(0.04, 2, 12))
img = img * (1 - weed[..., None]) + srgb('#56573a') * weed[..., None]
# rust weeping from fittings, flood holes and bolts: streaks running down the curve of the hull
streak = np.zeros((HH, HW))
srcs = list(weepers) + [(float(hull_point(y, (th if th > 0 else TAU + th))[0][0]), y, float(hull_point(y, (th if th > 0 else TAU + th))[0][2])) for y, th in ANODES]
srcs += [(s_ * 1.75, y, 2.55) for y in np.arange(-11.0, 8.0, 1.5) for s_ in (1, -1)]
for (x, y, z) in srcs:
    side = 1 if x >= 0 else -1
    zz = min(z, float(hull_r(y)) * 0.84)
    try:
        cx, cy = place(y, zz, side)
    except ValueError:
        continue
    r = float(hull_r(y)); pxr = r * TAU / HH
    ln = rng.uniform(0.4, 1.4) / pxr
    w = rng.uniform(0.02, 0.05) / dS
    c0, c1 = int(cx - 8 * w), int(cx + 8 * w)
    if side > 0:
        r0, r1 = int(cy - ln), int(cy + 3)
    else:
        r0, r1 = int(cy - 3), int(cy + ln)
    r0 = max(r0, 0); r1 = min(r1, HH); c0 = max(c0, 0); c1 = min(c1, HW)
    if r1 <= r0 or c1 <= c0:
        continue
    cc = np.arange(c0, c1)[None, :] + 0.5; rr_ = np.arange(r0, r1)[:, None] + 0.5
    down = (cy - rr_) if side > 0 else (rr_ - cy)
    t = np.clip(down / ln, 0, 1)
    wob = w * (1 + 1.5 * t)
    v = np.exp(-((cc - cx - 2 * np.sin(down * 0.05)) / wob) ** 2) * (1 - t) ** 1.3 * (down > -2)
    streak[r0:r1, c0:c1] = np.maximum(streak[r0:r1, c0:c1], v)
streak *= 0.45 + 0.6 * nz(0.04, 2, 13)
streak = np.clip(streak, 0, 0.8) * (Zp > AF_TOP - 0.2)
img = img * (1 - streak[..., None]) + srgb('#8a5530') * streak[..., None]
img = np.clip(img, 0, 1)
pix = np.flipud(img)                    # row 0 of the picture is v = 1
kit.image('sub_hull', (pix * 255).astype(np.uint8), srgb=True, fmt='WEBP', quality=86, wrap='repeat')
hull_mat = kit.material('hull_paint', '#ffffff', rough=0.5, map='sub_hull')
kit.set_material(hull, hull_mat)

# ───────────────────────── parts ─────────────────────────
p_hatch = kit.part('hatch', lid, pivot=HINGE)
p_sp = kit.part('sail_planes', splanes, pivot=(0, SP_Y, SP_Z))
p_st = kit.part('stern_planes', sterns, pivot=(0, HINGE_Y + 0.07, 0))
p_ru = kit.part('rudder', rudder, pivot=(0, HINGE_Y + 0.07, 0))
p_pr = kit.part('prop', prop, pivot=(0, PROP_Y, 0))

# ───────────────────────── surfaces: UVs, colour, wear ─────────────────────────
every = kit.export_objects()
with_uv = {o.name for o in every if o.data.uv_layers}
kit.uv_box([o for o in every if o.name not in with_uv])

# below the boot-top, the fins, rudders, planes and fittings are anti-fouled
below = [o for o in fins_fixed + rudder + sterns]
for o in below:
    kit.set_material(o, antifoul, where=lambda c, n: (o.matrix_world @ c).z < AF_TOP)
    kit.set_material(o, boot, where=lambda c, n: AF_TOP <= (o.matrix_world @ c).z < BOOT_TOP)
painted = [o for o in every if any(m and m.name in ('sub_white', 'sail_orange', 'walkway', 'boot_top', 'antifoul', 'dome_grp') for m in o.data.materials) and o is not hull]
kit.vary(painted, value=0.025, hue=0.01, noise=0.04, scale=0.8, seed=3)
# rain streaks: grime run down from the top edges of the sail and the casing
def grime(P, N):
    run = np.clip((kit.noise3(P * np.array([1, 1, 0.15]), 0.12, 3, 21) - 0.5) / 0.25, 0, 1)
    return run * 0.45 * (np.abs(N[:, 2]) < 0.6)


kit.coat([sail, casing, mast] + fins_fixed, grime, color='#b7b2a5', rough=0.6)
# rust weeping from flood holes, rungs and fittings onto the white
WP = np.array([w for w in weepers], float)


def rust(P, N):
    m = np.zeros(len(P))
    for f in WP:
        dx = np.hypot(P[:, 0] - f[0], P[:, 1] - f[1]); dz = f[2] - P[:, 2]
        wide = 0.03 + 0.05 * np.clip(dz, 0, 0.6)
        r = np.exp(-(dx / wide) ** 2) * np.clip(dz + 0.02, 0, 1) * np.exp(-np.clip(dz, 0, 9) / 0.35)
        m = np.maximum(m, r)
    return np.clip(m * (0.6 + 0.6 * kit.noise3(P, 0.03, 2, 31)), 0, 0.85)


kit.coat([sail, casing], rust, color='#94603a', rough=0.7)
# foot traffic and salt on the walkway, chipped paint on edges, slime on what lives under water
kit.coat([casing], lambda P, N: (N[:, 2] > 0.9) * np.clip((kit.noise3(P, 0.4, 3, 41) - 0.4) / 0.4, 0, 1) * 0.5, color='#c9c7bd', rough=0.75)
kit.wear([sail, casing] + splanes[:2] + fins_fixed + [o for o in rudder + sterns if o.type == 'MESH'], amount=0.35, color='#6f7276', rough=0.5, breakup=0.7, scale=0.12)
kit.coat(fins_fixed + rudder + sterns + [duct, tail] + [o for o in every if o.name.startswith('stator')], lambda P, N: np.clip((kit.noise3(P, 0.3, 3, 51) - 0.45) / 0.3, 0, 1) * (P[:, 2] < WL) * 0.55, color='#4f5536', rough=0.9)
kit.coat([dome, chin], lambda P, N: np.clip((kit.noise3(P, 0.25, 3, 52) - 0.5) / 0.3, 0, 1) * 0.4, color='#9a9a84', rough=0.7)
metal = [o for o in every if any(m and m.name in ('stainless', 'steel_dark') for m in o.data.materials)]
kit.coat(metal, lambda P, N: np.clip((kit.noise3(P, 0.05, 3, 61) - 0.5) / 0.25, 0, 1) * 0.55, color='#7a4a2c', rough=0.85, metal=0.1)
kit.coat([o for o in every if o.name.startswith(('anode', 'duct_anode'))], lambda P, N: np.clip((kit.noise3(P, 0.03, 2, 62) - 0.3) / 0.4, 0, 1) * 0.6, color='#c9cbc4', rough=0.95, metal=0.0)
kit.coat(prop, lambda P, N: np.clip((kit.noise3(P, 0.08, 3, 63) - 0.45) / 0.3, 0, 1) * 0.5, color='#5d6a4c', rough=0.8, metal=0.2)

kit.detail_only(small, upto=0)
kit.detail_only([o for o in every if o.name.startswith(('rung_', 'vent_bar', 'hatch_spoke', 'thr_bar', 'vp_lip', 'nav_', 'gps', 'vhf_bracket', 'rescue_dog', 'ptz_lens', 'bowcam_port'))], upto=1)
kit.detail_only(decals, upto=1)
if '--tris' in sys.argv:
    import collections
    cnt = collections.Counter()
    for o in kit.export_objects():
        cnt[o.name.rstrip('0123456789_-').split('_')[0] + '_' + (o.name.split('_')[1] if '_' in o.name else '')] += kit.tri_count([o])
    for k, v in cnt.most_common(30):
        print('TRIS %-28s %6d' % (k, v))
    print('TRIS total', kit.tri_count(kit.export_objects()))
    sys.exit(0)

# ───────────────────────── shade ─────────────────────────
if QUICK:
    kit.bake_ao(distance=1.2, samples=8, refine=0.0, spacing=0.12)
else:
    kit.bake_ao(distance=1.2, samples=12, refine=0.03, spacing=0.09)
kit.dirt([sail, casing] + fins_fixed, amount=0.35, color='#6a6458')

# ───────────────────────── what the game reads ─────────────────────────
kit.anchor('hatch', (0, HATCH_Y, SAIL_TOP + 0.15))
kit.anchor('trunk', (0, HATCH_Y, R - 0.3))
kit.anchor('bow_camera', (CAM[0], CAM[1] - 0.06, CAM[2]))
for side, p in zip(('l', 'r'), LIGHTS):
    kit.anchor('light_' + side, p, rot=(-0.1, 0, 0))
kit.anchor('mast_light', (0, MAST_Y + 0.06, MAST_TOP + 0.11))
for i, v in enumerate(VENTS):
    kit.anchor('vent_%d' % i, v)
meta = dict(kind='submarine', radius=R, length=L, waterline=WL, deck=DECK_Z, sail_top=SAIL_TOP, hatch=dict(y=HATCH_Y, r=HATCH_R),
            viewports=[dict(name=v['name'], y=v['y'], z=v['z'], r=v['r']) for v in VIEWPORTS], thrusters=THRUSTERS)

stats = kit.export_bpk('submarine', lods=[(0.4, 34), (0.12, 100)], meta=meta)

if '--no-preview' not in sys.argv:
    if QUICK:
        kit.preview('submarine', views=('hero', 'side'), size=(800, 450), samples=10, ground=-3.2)
    else:
        kit.preview('submarine', views=('hero', 'hero_back', 'side', 'under'), size=(800, 450), samples=12, ground=-3.3,
                    closeups={'sail': ((0, -5.2, 5.0), 3.2, -40, 15), 'stern': ((0, 16.5, 0), 3.6, 130, 10), 'bow': ((0, -15.5, 0), 3.6, -60, 5),
                              'viewports': ((2.8, 2.5, 0.3), 3.0, 80, 5)})
