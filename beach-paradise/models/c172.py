"""The island's plane (src/53-plane.js): a 1970s four-seat high-wing tourer built like a Cessna 172M, at its real size.

Real measures: span 10.97 m, length 8.28 m (spinner tip to rudder), height 2.72 m (to the top of the beacon), wing
area about 16.2 m2, propeller 1.90 m, main gear track 2.53 m, wheelbase 1.65 m, empty about 650 kg, 1,100 kg loaded.
Construction, front to back: a white spinner and a two-blade metal propeller (black backs, polished faces, painted tips);
a nose cap with two cooling inlets either side of the spinner and the landing and taxi lights below it; a two-piece
cowling with fasteners, an oil door and the exhaust under the right side; an oleo nose strut with torque links and a
steering fork; a cabin for four with two doors (windows, handles, hinges), a large wrap-round windscreen, rear side
windows and the wrap-round rear window; a long tailcone with a dorsal fin fillet, a swept fin with a rudder and the
rotating beacon, a fixed stabiliser with elevators and a trim tab; spring-steel main legs with bare wheels, brakes
and steps. A strut-braced wing of NACA 2412 section: constant chord inboard, tapered outboard (straight trailing
edge), 1.7 degrees of dihedral, 3 degrees of washout; Fowler flaps, Frise ailerons, drooped tips with the nav
lights (red left, green right), fuel caps, a pitot tube under the left wing and the stall-warning opening in the
left leading edge, wing root vents, tie-down rings. Paint: white overall with a maroon and orange stripe down the
sides and across the fin, registration N5417K (invented). No maker's name or logo anywhere.
Inside: two control wheels on columns, a panel with the classic six instruments, tachometer, fuel and oil gauges,
a radio stack, throttle and mixture knobs, flap switch, trim wheel, rudder pedals, four seats with belts, door
panels, headliner, glareshield, compass.

In the game (game axes, metres): the origin is on the ground under the firewall (the aircraft standing on its gear,
fuselage level); nose towards -Z, up +Y, right +X. The centre of mass is meta.com.
Each wing side breaks outboard of the strut (|x| = meta.wing.brk): 'wing_l' / 'wing_r' hold the outer panel with
its aileron, tip and light; 'stub_l' / 'stub_r' are the torn remains, hidden until the wing breaks.

Parts (assetPose angles in radians about the part's own axes, game terms):
  prop                          spins about z
  aileron_l, aileron_r          (children of wing_l / wing_r) about x: positive = trailing edge down
  flap_l, flap_r                about x: positive = down; slide [0, -0.13, 0.20] * (angle / 0.52) for the Fowler travel
  elevator                      about x: positive = trailing edge down;  trim_tab (child) likewise
  rudder                        about y: positive = trailing edge to the right
  nose_steer                    about y (the strut axis): positive = wheel turned to the right;  nosewheel (child) rolls about x
  wheel_l, wheel_r              roll about x
  door_l                        about y: negative opens it (the rear edge swings out)
  wing_l, wing_r, stub_l, stub_r   shown / hidden
  yoke_l, yoke_r                about z (positive = turned right) and slide z (positive = pulled back, metres)
  pedal_l, pedal_r              slide z (positive = towards the pilot)
  throttle, mixture             slide z (positive = pulled out, metres)
  flap_lever                    about x
  trim_wheel                    about x
  needle_asi, needle_alt, needle_alt2, needle_vsi, needle_rpm, needle_oilt, needle_oilp, needle_fuel_l,
  needle_fuel_r                 about z (negative = clockwise as the pilot sees it; at rest they point straight up)
  att_roll                      about z (the horizon ball banks the opposite way to the plane)
  att_pitch (child of att_roll)  about x (the horizon ball pitches with the nose)
  hdg_card                      about z
  tc_plane                      about z
Anchors: eye (the pilot's eye), wheel_l, wheel_r, nose (contacts under the tyres), tip_l, tip_r (wing tips),
stubtip_l, stubtip_r (the ends of broken wings), hub (propeller hub), exhaust, door_l (where the pilot climbs out).

A second asset, c172_bits, holds the debris a broken wing turns into: 'panel' (a crumpled piece of wing), 'spar'
(a bent spar section), 'shred' (a torn sheet of skin), 'tip' (a wing tip).

    /opt/bl/venv/bin/python models/c172.py [--quick] [--no-preview]
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix, Vector
import bpy, bmesh

QUICK = '--quick' in sys.argv
rng = np.random.default_rng(1974)
TAU = math.tau
D2R = math.pi / 180


def B(p):
    """game axes (x right, y up, z back) -> Blender (X = model's left, Y = back, Z = up)"""
    return (-p[0], p[2], p[1])


def Bs(pts):
    return [B(p) for p in pts]


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def weld(o, dist=1e-5):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=dist)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return o


def gmesh(name, verts, faces, mat=None, uvs=None, smooth=40):
    """a mesh from game-axis points"""
    o = kit.mesh_object(name, [B(v) for v in verts], faces, mat, uvs)
    if smooth:
        kit.shade_smooth(o, smooth)
    return o


def face_dir(o, g):
    """flip all faces of o if, on average, they face away from the game direction g"""
    me = o.data; me.update()
    n = np.zeros(3)
    for p in me.polygons:
        n += np.array(p.normal) * p.area
    if np.dot(n, np.array(B(g))) < 0:
        for p in me.polygons:
            p.flip()
        me.update()
    return o


def gmove(o, fn):
    """deform an object with a function of GAME coordinates: fn(G) -> G' on (n, 3) arrays"""
    def f(P):
        G = np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1)
        G2 = fn(G)
        return np.stack([-G2[:, 0], G2[:, 2], G2[:, 1]], 1)
    kit.deform(o, f)
    return o


def at(o, p, rx=0.0, ry=0.0, rz=0.0):
    """place a mesh built round the Blender origin at game point p, turned by game Euler angles (applied z, y, x)"""
    M = Matrix.Translation(Vector(B(p))) @ Matrix.Rotation(-rx, 4, 'X') @ Matrix.Rotation(ry, 4, 'Z') @ Matrix.Rotation(rz, 4, 'Y')
    o.data.transform(M)
    return o


def pchip(xs, ys):
    """a smooth monotone curve through the points (Fritsch-Carlson); returns f(x) on arrays"""
    xs = np.asarray(xs, np.float64); ys = np.asarray(ys, np.float64)
    h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for k in range(1, len(xs) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    m[0], m[-1] = d[0], d[-1]
    def f(x):
        x = np.clip(np.asarray(x, np.float64), xs[0], xs[-1])
        k = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
        t = (x - xs[k]) / h[k]
        h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
        return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]
    return f


def text_mesh(name, txt, size, font=None):
    cu = bpy.data.curves.new(name + '_c', 'FONT'); cu.body = txt; cu.size = size; cu.extrude = 0.0; cu.resolution_u = 3
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    if font:
        cu.font = bpy.data.fonts.load(font)
    ob = bpy.data.objects.new(name + '_tmp', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


FONT_REG = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
if not os.path.exists(FONT_REG):
    FONT_REG = None

# ─────────────────────────────── materials ───────────────────────────────
kit.reset()
WHITE = '#eeeeea'
MAROON = '#6a1822'
ORANGE = '#e0661e'
paint = kit.material('paint_white', WHITE, rough=0.34, coat=0.5, coat_rough=0.14)
paint_plain = kit.material('paint_white_plain', WHITE, rough=0.4)                      # small painted parts: no clear coat
stripe_m = kit.material('stripe_maroon', MAROON, rough=0.32, coat=0.5, coat_rough=0.14, cast_shadow=False)
stripe_o = kit.material('stripe_orange', ORANGE, rough=0.32, coat=0.5, coat_rough=0.14, cast_shadow=False)
letters = kit.material('reg_black', '#1d1d20', rough=0.35, coat=0.5, coat_rough=0.14, cast_shadow=False)
alu = kit.lib('aluminium', 'alu', rough=0.38)
alu_dull = kit.lib('aluminium', 'alu_dull', rough=0.55, detail='grunge', detail_strength=0.5)
steel = kit.lib('steel', 'steel', rough=0.4)
steel_dk = kit.lib('steel_dark', 'steel_dk', rough=0.5)
chrome = kit.lib('chrome', 'chrome')
gear_paint = kit.paint('gear_white', '#e9e9e4', gloss=0.55)
rubber = kit.lib('rubber', 'tyre')
black = kit.paint('black_paint', '#151516', gloss=0.25)
black_matte = kit.material('black_matte', '#121213', rough=0.8)
prop_back = kit.material('prop_back', '#141414', rough=0.75, flags={'blade': 1})
prop_face = kit.lib('aluminium', 'prop_alu', rough=0.3, flags={'blade': 1})
lens_red = kit.material('lens_red', '#c41010', rough=0.15, emissive='#ff2010', emissive_strength=0.35)
lens_green = kit.material('lens_green', '#10a040', rough=0.15, emissive='#20ff60', emissive_strength=0.35)
lens_white = kit.material('lens_white', '#e8e8e0', rough=0.1, emissive='#ffffff', emissive_strength=0.25)
lamp = kit.lib('chrome', 'lamp_reflector', rough=0.1)
glass = kit.material('window', '#334049', rough=0.03, alpha=0.56, blend='blend', double_sided=False, cast_shadow=False, coat=0.0, env=1.0)    # one-sided: tinted from outside, clear from the seats
rubber_seal = kit.material('seal', '#1a1a1b', rough=0.7)
nonskid = kit.material('wing_walk', '#2b2b2b', rough=0.92, detail='nonskid', detail_strength=0.8)
inside_paint = kit.material('cabin_paint', '#8f8a80', rough=0.7, env=0.6)

# ─────────────────────────────── the fuselage ───────────────────────────────
# Profiles along the fuselage (z = station from the firewall, game metres): top, bottom, half width, the height of
# the widest line, and the superellipse exponents of the upper and lower halves of each section.
TOP = pchip([-0.875, -0.84, -0.55, -0.25, 0.0, 0.09, 0.36, 0.63, 0.75, 2.20, 2.32, 2.55, 2.85, 3.15, 3.6, 4.5, 5.5, 6.3, 6.78],
            [1.415, 1.44, 1.475, 1.505, 1.53, 1.54, 1.76, 1.932, 1.938, 1.938, 1.93, 1.865, 1.775, 1.70, 1.635, 1.575, 1.535, 1.505, 1.485])
BOT = pchip([-0.875, -0.84, -0.6, -0.3, 0.0, 0.3, 0.7, 1.2, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 6.6, 6.78],
            [0.875, 0.835, 0.775, 0.735, 0.705, 0.655, 0.618, 0.605, 0.607, 0.628, 0.665, 0.75, 0.843, 0.945, 1.02, 1.05])
WID = pchip([-0.875, -0.84, -0.7, -0.5, -0.25, 0.0, 0.4, 0.9, 1.6, 2.1, 2.6, 3.2, 4.0, 5.0, 6.0, 6.6, 6.78],
            [0.375, 0.40, 0.44, 0.47, 0.495, 0.512, 0.54, 0.552, 0.55, 0.535, 0.495, 0.43, 0.355, 0.27, 0.19, 0.14, 0.12])
YC = pchip([-0.875, 0.0, 1.0, 2.2, 3.0, 4.0, 5.5, 6.78], [1.16, 1.13, 1.12, 1.15, 1.18, 1.21, 1.24, 1.27])
NT = pchip([-0.875, -0.2, 0.3, 2.2, 3.0, 4.0, 6.78], [3.3, 3.4, 3.2, 3.2, 3.0, 2.9, 2.7])
NB = pchip([-0.875, -0.2, 0.4, 2.2, 3.2, 6.78], [3.5, 3.5, 3.6, 3.4, 3.2, 3.0])
Z0F, Z1F = -0.875, 6.78


def section(z, a):
    """points of the section at station z for angles a (0 = top centre, increasing towards +x): (x, y)"""
    w, top, bot, yc, nt, nb = WID(z), TOP(z), BOT(z), YC(z), NT(z), NB(z)
    s, c = np.sin(a), np.cos(a)
    up = c >= 0
    n = np.where(up, nt, nb)
    px = w * np.sign(s) * np.abs(s) ** (2 / n)
    py = np.where(up, yc + (top - yc) * np.abs(c) ** (2 / n), yc - (yc - bot) * np.abs(c) ** (2 / n))
    return px, py


def skin_x(z, y):
    """|x| of the outer skin at station z and height y (0 outside the section)"""
    z = np.asarray(z, np.float64); y = np.asarray(y, np.float64)
    w, top, bot, yc, nt, nb = WID(z), TOP(z), BOT(z), YC(z), NT(z), NB(z)
    t = np.where(y >= yc, (y - yc) / np.maximum(top - yc, 1e-6), (yc - y) / np.maximum(yc - bot, 1e-6))
    n = np.where(y >= yc, nt, nb)
    return w * np.clip(1 - np.clip(t, 0, 1) ** n, 0, 1) ** (1 / n)


# stations: dense round the cowl front, the windscreen and the rear window, where the shape turns fastest
ZS = np.unique(np.round(np.concatenate([[Z0F, -0.862], np.linspace(-0.84, -0.6, 6), np.linspace(-0.55, 0.0, 6), np.linspace(0.05, 0.75, 12),
                                        np.linspace(0.85, 2.15, 9), np.linspace(2.25, 3.3, 12), np.linspace(3.45, Z1F, 16)]), 4))
NA = 72


def skin_mesh(name, mat, caps=True):
    A = np.linspace(0, TAU, NA, endpoint=False)
    verts, faces, uvs = [], [], []
    for z in ZS:
        px, py = section(z, A)
        verts += [(float(x), float(y), float(z)) for x, y in zip(px, py)]
    for i in range(len(ZS) - 1):
        for j in range(NA):
            j2 = (j + 1) % NA
            a, b, c, d = i * NA + j, i * NA + j2, (i + 1) * NA + j2, (i + 1) * NA + j
            faces.append((a, d, c, b))
            uvs += [(ZS[i], j * 0.05), (ZS[i + 1], j * 0.05), (ZS[i + 1], (j + 1) * 0.05), (ZS[i], (j + 1) * 0.05)]
    if caps:
        faces.append(tuple(range(NA))); uvs += [(0, 0)] * NA
        last = (len(ZS) - 1) * NA
        faces.append(tuple(range(last + NA - 1, last - 1, -1))); uvs += [(0, 0)] * NA
    o = gmesh(name, verts, faces, mat, uvs, smooth=0)
    kit.fix_normals(o)
    kit.shade_smooth(o, 35)
    return o


def rounded_poly(pts, r=0.05, n=4):
    """round the corners of a 2D polygon [(z, y), ...] with radius r"""
    P = np.asarray(pts, np.float64); out = []
    for i in range(len(P)):
        p0, p1, p2 = P[i - 1], P[i], P[(i + 1) % len(P)]
        d1 = (p0 - p1) / np.linalg.norm(p0 - p1); d2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        ang = math.acos(float(np.clip(np.dot(d1, d2), -1, 1)))
        t = min(r / math.tan(ang / 2), 0.45 * np.linalg.norm(p0 - p1), 0.45 * np.linalg.norm(p2 - p1))
        a, b = p1 + d1 * t, p1 + d2 * t
        for k in range(n + 1):
            u = k / n
            q = (1 - u) ** 2 * a + 2 * (1 - u) * u * p1 + u ** 2 * b       # a quadratic Bezier round the corner
            out.append((float(q[0]), float(q[1])))
    return out


def side_prism(name, poly, x0, x1, grow=0.0):
    """a cutter: the side-view polygon [(z, y)] extruded across game x from x0 to x1 (grow pushes its outline out)"""
    P = np.asarray(poly, np.float64)
    if grow:
        c = P.mean(0)
        # offset each vertex along the bisector of its edges
        Q = []
        for i in range(len(P)):
            p0, p1, p2 = P[i - 1], P[i], P[(i + 1) % len(P)]
            e1 = p1 - p0; e2 = p2 - p1
            n1 = np.array([e1[1], -e1[0]]) / np.linalg.norm(e1); n2 = np.array([e2[1], -e2[0]]) / np.linalg.norm(e2)
            nn = n1 + n2; nn /= max(np.linalg.norm(nn), 1e-9)
            if np.dot(nn, p1 - c) < 0:
                nn = -nn
            Q.append(p1 + nn * grow / max(np.dot(nn, n1) if np.dot(nn, n1) > 0.3 else 1.0, 0.3))
        P = np.array(Q)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0:
        P = P[::-1]
    # extrude: outline in Blender's (Y, Z) plane = game (z, y), depth along Blender X = -game x
    o = kit.extrude(name, [(float(z), float(y)) for z, y in P], 1.0)
    o.data.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))    # (u, v, w) -> X = w, Y = u, Z = v
    # X now runs 0..1: map it to game x0..x1 (Blender X = -game x)
    o.data.transform(Matrix.Translation((-x1, 0, 0)) @ Matrix.Diagonal((x1 - x0, 1, 1, 1)))
    kit.fix_normals(o)
    return o


# windows and doors in side view (z, y)
WS_POLY = [(0.055, 1.30), (0.055, 2.30), (0.66, 2.30), (0.66, 1.915), (0.125, 1.36)]          # the windscreen: everything above the pillar line
PILLAR = ((0.125, 1.36), (0.66, 1.915))


def pillar_y(z, off=0.0):
    (z0, y0), (z1, y1) = PILLAR
    return y0 + (z - z0 - off) * (y1 - y0) / (z1 - z0)


DOOR_POLY = rounded_poly([(0.20, 0.755), (0.20, 1.40), (0.655, 1.885), (1.46, 1.885), (1.46, 0.755)], 0.045)
DWIN_POLY = rounded_poly([(0.29, 1.29), (0.29, 1.43), (0.665, 1.84), (1.39, 1.84), (1.39, 1.29)], 0.06)
RSW_POLY = rounded_poly([(1.56, 1.29), (1.56, 1.845), (2.12, 1.845), (2.40, 1.64), (2.50, 1.42), (2.42, 1.29)], 0.06)
RW_POLY = [(2.30, 1.80), (2.30, 2.4), (3.32, 2.4), (3.32, 1.60), (3.10, 1.625)]
STEP_Z = 1.20

outer = skin_mesh('fuselage', paint)
shell = outer
kit.solidify(shell, 0.010)
# the inside of the shell (faces looking in) is the cabin's painted lining
def facing_in(c, n):
    gz, gy = c.y, c.z
    return n.x * c.x + n.z * (gy - float(YC(gz))) < 0
kit.set_material(shell, inside_paint, where=facing_in)

glass_src = skin_mesh('_glass_src', glass, caps=False)

def cut_piece(src, poly, x0, x1, name, grow=0.0):
    """the piece of a copy of src inside the prism"""
    o = kit.duplicate(src, name)
    kit.boolean(o, side_prism('_cut_' + name, poly, x0, x1, grow), op='INTERSECT')
    return o

doors = {}
for s in (-1, 1):
    sd = 'l' if s < 0 else 'r'
    x0, x1 = (0.15, 0.8) if s > 0 else (-0.8, -0.15)
    d = cut_piece(shell, DOOR_POLY, x0, x1, 'door_skin_' + sd, grow=-0.002)
    kit.boolean(d, side_prism('_dwin_' + sd, DWIN_POLY, x0, x1))
    doors[s] = [d]
    kit.boolean(shell, side_prism('_door_' + sd, DOOR_POLY, x0, x1, grow=0.002))
    kit.boolean(shell, side_prism('_rsw_' + sd, RSW_POLY, x0, x1))
kit.boolean(shell, side_prism('_ws', WS_POLY, -0.8, 0.8))
kit.boolean(shell, side_prism('_rw', RW_POLY, -0.8, 0.8))

# glass: the skin itself inside each opening, set 3 mm in
glass_objs = []
def pane(name, poly, x0, x1):
    g = cut_piece(glass_src, poly, x0, x1, name)
    # the boolean also leaves the cutter's own walls across the cabin: keep only the faces on the skin
    bm = bmesh.new(); bm.from_mesh(g.data)
    def on_skin_F(c):
        gx, gy, gz = -c.x, c.z, c.y
        w, top, bot, yc, nt, nb = WID(gz), TOP(gz), BOT(gz), YC(gz), NT(gz), NB(gz)
        up = gy >= yc
        t = (gy - yc) / max(top - yc, 1e-6) if up else (yc - gy) / max(yc - bot, 1e-6)
        n = nt if up else nb
        return (abs(gx) / w) ** n + abs(t) ** n
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if on_skin_F(f.calc_center_median()) < 0.85], context='FACES')
    for f in bm.faces:                       # one-sided glass: every face must look out, or it tints the pilot's view
        c, nrm = f.calc_center_median(), f.normal
        if nrm.x * c.x + nrm.z * (c.z - float(YC(c.y))) < 0:
            f.normal_flip()
    bm.to_mesh(g.data); bm.free(); g.data.update()
    gmove(g, lambda G: G * np.array([1.0 - 0.003 / max(0.3, 1.0), 1.0, 1.0]) - np.array([0.0, 0.0, 0.0]))
    glass_objs.append(g)
    return g
ws_glass = pane('windscreen', WS_POLY, -0.8, 0.8)
rw_glass = pane('rear_window', RW_POLY, -0.8, 0.8)
door_glass = {}
for s in (-1, 1):
    sd = 'l' if s < 0 else 'r'
    x0, x1 = (0.15, 0.8) if s > 0 else (-0.8, -0.15)
    pane('rear_side_window_' + sd, RSW_POLY, x0, x1)
    door_glass[s] = pane('door_window_' + sd, DWIN_POLY, x0, x1)
    glass_objs.remove(door_glass[s])
    doors[s].append(door_glass[s])
kit.delete(glass_src)
fuselage = [shell]


# ─────────────────────────────── aerofoils and lofts ───────────────────────────────
def naca_yc(t, m, p):
    t = np.asarray(t, np.float64)
    if m == 0:
        return np.zeros_like(t)
    return np.where(t < p, m / p ** 2 * (2 * p * t - t ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * t - t ** 2))


def naca_yt(t, th, te=0.003):
    t = np.asarray(t, np.float64)
    return 5 * th * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4) + te / 2 * t


def af_loop(t0, t1, n, m=0.02, p=0.4, th=0.12, up_ext=0.0, nose=False, te=0.003):
    """a closed section loop as (t, h) pairs, t = chord fraction, h = height / chord: the upper surface from the back
    to the front, then the lower surface back. t0 > 0 with nose=True gives a control surface with a round nose;
    t1 < 1 a fixed part cut off at t1 (its upper skin reaching up_ext further back, over the cove).
    Always 2n + (5 if nose else 0) points, so lofts of the same kind join up."""
    b = np.linspace(0, math.pi, n)
    s = 0.5 * (1 - np.cos(b))
    t1u = min(1.0, t1 + up_ext)
    tu = t0 + (t1u - t0) * s; tl = t0 + (t1 - t0) * s
    if t0 > 0:
        tu = t0 + (t1u - t0) * np.sin(b / 2) ** 1.0 ** 2          # even-ish: no leading edge to crowd
        tu = t0 + (t1u - t0) * np.linspace(0, 1, n) ** 1.2; tl = t0 + (t1 - t0) * np.linspace(0, 1, n) ** 1.2
    yu = naca_yc(tu, m, p) + naca_yt(tu, th, te); yl = naca_yc(tl, m, p) - naca_yt(tl, th, te)
    if t0 > 0:                                                      # control surface: shrink a little off the cove
        yu = yu - 0.004; yl = yl + 0.004
    up = list(zip(tu[::-1], yu[::-1]))
    lo = list(zip(tl, yl))
    if t0 > 0 and nose:
        hu, hl = yu[0], yl[0]; r = (hu - hl) / 2; hm = (hu + hl) / 2
        arc = [(t0 - r * 0.9 * math.sin(a), hm + r * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:-1]]
        return up + arc + lo
    if t0 == 0:
        return up + lo[1:] + [lo[-1]]                               # keep 2n points: the leading edge is shared
    return up + lo


def loft(name, stations, mat, close0=False, close1=False, smooth=40, uv_v=0.05):
    """faces between section loops: stations = list of (n, 3) game-point arrays of equal length (closed loops)"""
    nA = len(stations[0])
    verts = [tuple(map(float, p)) for st in stations for p in st]
    faces, uvs = [], []
    span = [0.0]
    for i in range(1, len(stations)):
        span.append(span[-1] + float(np.linalg.norm(np.mean(stations[i], 0) - np.mean(stations[i - 1], 0))))
    for i in range(len(stations) - 1):
        P = np.asarray(stations[i])
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))])
        for j in range(nA):
            j2 = (j + 1) % nA
            a, b, c, d = i * nA + j, i * nA + j2, (i + 1) * nA + j2, (i + 1) * nA + j
            faces.append((a, b, c, d))
            uvs += [(span[i], arc[j]), (span[i], arc[j + 1]), (span[i + 1], arc[j + 1]), (span[i + 1], arc[j])]
    if close0:
        faces.append(tuple(range(nA - 1, -1, -1))); uvs += [(0, 0)] * nA
    if close1:
        b0 = (len(stations) - 1) * nA; faces.append(tuple(range(b0, b0 + nA))); uvs += [(0, 0)] * nA
    o = gmesh(name, verts, faces, mat, uvs, smooth=0)
    weld(o, 1e-6)
    kit.fix_normals(o)
    kit.shade_smooth(o, smooth)
    return o


# ─────────────────────────────── the wing ───────────────────────────────
W_LE0, W_TE = 0.62, 2.256           # leading edge at the root, the straight trailing edge
X_ROOT, X_KINK, X_TIP = 0.56, 2.55, 5.485
TIP_C = 1.12
DIH = 1.73 * D2R
Y_LE0 = 2.005
INC0, INC1 = 1.5 * D2R, -1.5 * D2R
Z_FLAP, Z_AIL = 1.800, 1.858        # hinge lines (absolute, straight in plan)
X_FLAP0, X_FLAP1 = 0.585, 3.005
BRK = 3.03                          # where a wing breaks (outboard of the strut, at the aileron's inner end)
X_AIL0, X_AIL1 = 3.06, 5.235
X_STRUT = 2.62


def w_le(x):
    return W_LE0 if x <= X_KINK else W_LE0 + (x - X_KINK) / (X_TIP - X_KINK) * (W_TE - TIP_C - W_LE0)


def w_c(x):
    return W_TE - w_le(x)


def w_y(x):
    return Y_LE0 + max(0.0, x - X_ROOT) * math.tan(DIH)


def w_inc(x):
    return INC0 + (INC1 - INC0) * max(0.0, x - X_ROOT) / (X_TIP - X_ROOT)


def w_pt(side, x, t, h, droop=0.0, le_shift=0.0, c_scale=1.0):
    """game point of the wing at span |x|, chord fraction t, height h (fractions of the local chord)"""
    le, c, inc = w_le(x) + le_shift, w_c(x) * c_scale, w_inc(x)
    ca, sa = math.cos(inc), math.sin(inc)
    return np.array([side * x, w_y(x) + h * c * ca - t * c * sa - droop, le + t * c * ca + h * c * sa])


def w_station(side, x, loop, **kw):
    return np.array([w_pt(side, x, t, h, **kw) for t, h in loop])


def t_at(x, zabs):
    return (zabs - w_le(x)) / w_c(x)


def w_top(x, t):
    """height of the upper surface at span |x| and chord fraction t"""
    return w_pt(1, x, t, float(naca_yc(t, 0.02, 0.4) + naca_yt(t, 0.12)))[1]


def w_bot(x, t):
    return w_pt(1, x, t, float(naca_yc(t, 0.02, 0.4) - naca_yt(t, 0.12)))[1]


NAF = 17
wing_fixed, wing_out, ail, flaps = [], {1: [], -1: []}, {}, {}
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    full = af_loop(0, 1, NAF)
    inner = loft('wing_root_' + sd, [w_station(s, x, full) for x in (0.0, 0.2, 0.4, X_ROOT)], paint, close1=True)
    xs = list(np.linspace(X_ROOT, BRK, 12))
    bay = loft('wing_in_' + sd, [w_station(s, x, af_loop(0, t_at(x, Z_FLAP), NAF, up_ext=0.07)) for x in xs], paint, close1=True)
    wing_fixed += [inner, bay]
    xs = list(np.linspace(BRK + 0.001, X_AIL1 + 0.012, 10))
    outp = loft('wing_out_' + sd, [w_station(s, x, af_loop(0, t_at(x, Z_AIL), NAF, up_ext=0.06)) for x in xs], paint, close0=True)
    tip0 = X_AIL1 + 0.012
    xs2 = [tip0, 5.30, 5.33]
    outp2 = loft('wing_outer_' + sd, [w_station(s, x, full) for x in xs2], paint)
    # the drooped tip: the leading edge rolls back, the section thins and the underside drops
    tips = []
    for q in (0.0, 0.25, 0.5, 0.7, 0.85, 0.95, 1.0):
        x = 5.33 + q * (X_TIP - 5.33)
        e = 1 - math.sqrt(max(0.0, 1 - q * q))
        loop = [(t, h * (1 - 0.8 * q ** 2)) for t, h in full]
        tips.append(w_station(s, x, loop, droop=0.045 * q ** 1.5, le_shift=0.30 * w_c(x) * e, c_scale=1 - 0.30 * e - 0.08 * e))
    tipo = loft('wing_tip_' + sd, tips, paint, close1=True)
    wing_out[s] += [outp, outp2, tipo]
    # ailerons (Frise: the hinge sits low, under the nose) and Fowler flaps
    ail[s] = loft('aileron_' + sd, [w_station(s, x, af_loop(t_at(x, Z_AIL + 0.008), 1, 9, nose=True)) for x in np.linspace(X_AIL0, X_AIL1, 8)], paint, close0=True, close1=True)
    flaps[s] = loft('flap_' + sd, [w_station(s, x, af_loop(t_at(x, Z_FLAP + 0.012), 1, 9, nose=True, th=0.13)) for x in np.linspace(X_FLAP0, X_FLAP1, 9)], paint, close0=True, close1=True)

# ─────────────────────────────── the tail ───────────────────────────────
ST_Y = 1.085                        # chord plane of the stabiliser
ST_SPAN = 1.725
EL_HINGE = 6.62
def st_le(x):
    return 5.98 + 0.20 * smoothstep(0.2, 1.5, x) + 0.0 * x


def st_te(x):
    return 7.13 - 0.06 * x / ST_SPAN


sym = lambda t0, t1, n, nose=False: af_loop(t0, t1, n, m=0.0, th=0.09, nose=nose)
def st_station(side, x, loop, y=ST_Y, tipq=0.0):
    le, te = st_le(x), st_te(x)
    e = 1 - math.sqrt(max(0.0, 1 - tipq * tipq))
    le2 = le + (te - le) * 0.55 * e; te2 = te - (te - le) * 0.30 * e
    c = te2 - le2
    return np.array([(side * x, y + h * c * (1 - 0.7 * tipq ** 2), le2 + t * c) for t, h in loop])


def st_t(x, zabs, tipq=0.0):
    le, te = st_le(x), st_te(x)
    e = 1 - math.sqrt(max(0.0, 1 - tipq * tipq))
    le2 = le + (te - le) * 0.55 * e; te2 = te - (te - le) * 0.30 * e
    return (zabs - le2) / (te2 - le2)


tail_fixed, elev = [], []
TIPX = 1.50
for s in (1, -1):
    xs = np.linspace(0.0, TIPX, 8)
    tail_fixed.append(loft('stab_' + ('r' if s > 0 else 'l'), [st_station(s, x, sym(0, st_t(x, EL_HINGE), 13)) for x in xs], paint, close1=False))
    # the tip: stabiliser and elevator close together in one rounded cap
    caps = []
    for q in (0.0, 0.3, 0.55, 0.75, 0.9, 1.0):
        x = TIPX + q * (ST_SPAN - TIPX)
        caps.append(st_station(s, x, sym(0, 1, 13), tipq=q))
    tail_fixed.append(loft('stab_tip_' + ('r' if s > 0 else 'l'), caps, paint, close1=True))
    el = loft('elevator_' + ('r' if s > 0 else 'l'), [st_station(s, x, sym(st_t(x, EL_HINGE + 0.01), 1, 8, nose=True)) for x in np.linspace(0.10, TIPX - 0.004, 7)], paint, close0=True, close1=True)
    elev.append(el)
# trim tab on the right elevator's trailing edge
TAB = (0.30, 0.78, 7.0)
tab = loft('trim_tab', [st_station(1, x, sym(st_t(x, TAB[2]), 1, 6, nose=True)) for x in np.linspace(TAB[0], TAB[1], 3)], paint_plain, close0=True, close1=True)
elev.append(kit.tube('elev_torque_tube', Bs([(-0.12, ST_Y, EL_HINGE + 0.03), (0.12, ST_Y, EL_HINGE + 0.03)]), 0.014, mat=steel_dk, verts=8))

# fin with the dorsal fillet, and the rudder
RUD_H0, RUD_H1 = 6.765, 6.845      # hinge line z at the bottom and the top
FIN_TOP = 2.625
DORSAL_Y = 1.80                     # where the dorsal fillet meets the fin's swept leading edge
def rud_hinge(y):
    return RUD_H0 + (RUD_H1 - RUD_H0) * (y - 1.15) / (FIN_TOP - 1.15)


def fin_le(y):
    if y < DORSAL_Y:
        return 3.40 + (5.50 - 3.40) * max(0.0, (y - 1.645) / (DORSAL_Y - 1.645)) ** 1.25
    return 5.50 + (6.40 - 5.50) * (y - DORSAL_Y) / (FIN_TOP - DORSAL_Y)


def fin_station(y, loop, le=None, te=None, th_k=1.0):
    le = fin_le(y) if le is None else le; te = rud_hinge(y) if te is None else te
    c = te - le
    k = min(1.0, 0.45 / max(c, 0.05)) if y < DORSAL_Y else 1.0          # the dorsal is a thin fairing, not a thick aerofoil
    return np.array([(h * c * k * th_k, y, le + t * c) for t, h in loop])


fin_ys = [1.38, 1.60, 1.645, 1.67, 1.70, 1.74, DORSAL_Y, 1.95, 2.15, 2.35, 2.55, FIN_TOP]
fin = loft('fin', [fin_station(y, af_loop(0, 1, 13, m=0, th=0.10)) for y in fin_ys], paint, close1=True)
tail_fixed.append(fin)
def rud_te(y):
    return 7.26 - 0.05 * (y - 1.18) / 1.3


rud_ys = [1.18, 1.4, 1.7, 2.0, 2.3, 2.45, 2.55, 2.62, 2.66]
rst = []
for y in rud_ys:
    h0 = rud_hinge(min(y, FIN_TOP)) + 0.012
    q = max(0.0, (y - 2.40) / (2.665 - 2.40))
    te = rud_te(y) - (rud_te(y) - h0 - 0.04) * (1 - math.sqrt(max(0.0, 1 - q * q)))
    loop = af_loop(0.0, 1, 10, m=0, th=0.08)
    # the rudder's nose: a round leading edge on the hinge line
    rst.append(np.array([(hh * (te - h0) * 0.85 * (1 - 0.6 * q ** 2), y, h0 + t * (te - h0)) for t, hh in loop]))
rudder = loft('rudder_skin', rst, paint, close0=True, close1=True)
rudder_objs = [rudder]


# ─────────────────────────────── the nose: cap, inlets, lights, spinner, propeller ───────────────────────────────
HUB = (0.0, 1.205, -0.93)          # propeller hub (the blades' plane)
PROP_R = 0.952                       # 75 inch propeller
nose_bits = []
# the two cooling inlets either side of the spinner: a dark duct with a rolled lip
for s in (1, -1):
    cx, cy = s * 0.245, 1.225
    ring = [(cx + 0.088 * math.cos(a) * (1 + 0.15 * math.cos(a) * s), cy + 0.085 * math.sin(a)) for a in np.linspace(0, TAU, 20, endpoint=False)]
    pts = [(x, y, float(Z0F) - 0.007) for x, y in ring]
    lip = kit.tube('inlet_lip_%d' % s, Bs(pts), 0.012, mat=paint, verts=8, closed=True)
    duct = kit.extrude('inlet_duct_%d' % s, [(x, y) for x, y in ring][::-1] if s > 0 else [(x, y) for x, y in ring], 0.10, mat=black_matte)
    duct.data.transform(Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))    # outline (x, y) -> Blender (-x, z), depth -> +Y (back)
    duct.data.transform(Matrix.Translation((0, float(Z0F) - 0.003, 0)))
    kit.fix_normals(duct)
    nose_bits += [lip, duct]
# landing and taxi lights in the lower nose cap, under the spinner
for k, x in enumerate((-0.075, 0.075)):
    nose_bits.append(kit.lathe('lamp_refl_%d' % k, [(0.0, -0.035), (0.02, -0.03), (0.042, -0.012), (0.05, 0.0)], steps=16, mat=lamp, smooth=50))
    at(nose_bits[-1], (x, 0.95, float(Z0F) - 0.004), rx=math.pi / 2)
    nose_bits.append(kit.cylinder('lamp_lens_%d' % k, 0.05, 0.004, B((x, 0.95, float(Z0F) - 0.009)), mat=glass, verts=16, axis='y'))
nose_bits.append(kit.box('lamp_bezel', (0.27, 0.012, 0.11), B((0.0, 0.95, float(Z0F) - 0.002)), mat=black_matte, bevel=0.02))
# the carburettor air intake under the nose cap: a grille
CARB_Y = float(BOT(-0.62)) + 0.012
nose_bits.append(kit.box('carb_inlet', (0.16, 0.08, 0.05), B((0.0, CARB_Y, -0.62)), mat=black_matte, bevel=0.012))
for i in range(6):
    nose_bits.append(kit.box('carb_bar_%d' % i, (0.004, 0.07, 0.045), B((-0.06 + i * 0.024, CARB_Y - 0.005, -0.66)), mat=alu_dull))

spin = kit.lathe('spinner', [(0.0, 0.0), (0.045, 0.012), (0.095, 0.05), (0.14, 0.105), (0.172, 0.165), (0.188, 0.225), (0.192, 0.262), (0.175, 0.27), (0.0, 0.27)],
                 steps=36, mat=paint, smooth=50)
# lathe axis Z -> the game's -z (forwards): the tip leads
spin.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
at(spin, (0, HUB[1], float(Z0F) - 0.012 - 0.27))
spin_plate = kit.cylinder('spinner_plate', 0.19, 0.012, B((0, HUB[1], float(Z0F) - 0.012)), mat=alu, verts=36, axis='y', bevel=0.004)


def blade(name, sign):
    def fn(u, v):
        r = 0.12 + u * (PROP_R - 0.12)
        q = (r - 0.12) / (PROP_R - 0.12)
        chord = 0.075 + 0.07 * np.sin(np.clip(q * 1.9, 0, math.pi * 0.62)) * (1 - 0.25 * q)
        chord = np.where(q > 0.86, chord * np.sqrt(np.clip(1 - ((q - 0.86) / 0.14) ** 2, 0.0004, 1)), chord)
        th = (0.045 - 0.036 * q)
        th = np.minimum(th, chord * 0.5)
        pitch = np.radians(52 - 36 * q)
        a = v * TAU
        cx = 0.5 * np.cos(a)
        cy = np.where(np.sin(a) > 0, np.sin(a) * th * 0.5 * (1 - 0.3 * np.cos(a)), np.sin(a) * th * 0.06)
        rnd = np.clip(1 - q / 0.07, 0, 1)
        X = cx * chord * (1 - rnd) + 0.5 * np.cos(a) * 0.05 * rnd
        Y = cy * (1 - rnd) + 0.5 * np.sin(a) * 0.05 * rnd
        ca, sa = np.cos(pitch), np.sin(pitch)
        tang = X * ca - Y * sa
        ax = X * sa + Y * ca
        gx, gy, gz = tang * sign, r * sign, -ax
        return -gx, gz + HUB[2], gy + HUB[1]
    return kit.surface(name, fn, 24, 14, mat=prop_back, closed_v=True, grain='u')


blades = [blade('blade_a', 1), blade('blade_b', -1)]
for b in blades:
    kit.set_material(b, prop_face, where=lambda c, n: n.y < -0.2)            # the faces looking forward are polished
prop_objs = blades + [spin, spin_plate]

# the exhaust under the right side of the cowl, the oil door and the cowl fasteners
exh = kit.tube('exhaust_pipe', Bs([(0.17, 0.80, -0.38), (0.19, 0.74, -0.30), (0.20, 0.70, -0.22)]), 0.032, mat=steel_dk, verts=12, smooth=2)
nose_bits.append(exh)
# the cowling's seams: the joint with the firewall, the split between the upper and lower halves, and the oil door
def on_skin(z, a, out=0.0015):
    px, py = section(z, np.array([a])); yc = float(YC(z))
    return (float(px[0]) * (1 + out / max(abs(float(px[0])), 0.05)), yc + (float(py[0]) - yc) * (1 + out / max(abs(float(py[0]) - yc), 0.05)), z)
seam_mat = black_matte
nose_bits.append(kit.tube('cowl_seam_aft', Bs([on_skin(-0.045, a) for a in np.linspace(-math.pi * 0.62, math.pi * 0.62, 31)]), 0.0028, mat=seam_mat, verts=5))
for s_ in (1, -1):
    nose_bits.append(kit.tube('cowl_split_%d' % s_, Bs([on_skin(z, s_ * math.pi / 2) for z in np.linspace(-0.80, -0.05, 12)]), 0.0028, mat=seam_mat, verts=5))
    for k, z in enumerate(np.linspace(-0.72, -0.12, 6)):
        p_ = on_skin(float(z), s_ * math.pi / 2, 0.003)
        nose_bits.append(kit.cylinder('cowl_fastener_%d%d' % (s_ > 0, k), 0.009, 0.004, B((p_[0], p_[1] + 0.015, p_[2])), mat=alu_dull, verts=8, axis='x'))
_od = [(0.07, -0.47), (0.21, -0.47), (0.21, -0.27), (0.07, -0.27)]
def _top_y(x, z):
    ys = np.linspace(float(YC(z)), float(TOP(z)), 200)
    return float(ys[np.nonzero(skin_x(z, ys) >= x)[0][-1]]) + 0.0015
_pts = []
for i in range(4):
    (x0, z0), (x1, z1) = _od[i], _od[(i + 1) % 4]
    for t in np.linspace(0, 1, 6)[:-1]:
        x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        _pts.append((x, _top_y(x, z), z))
nose_bits.append(kit.tube('oil_door', Bs(_pts), 0.0014, mat=seam_mat, verts=5, closed=True))
nose_bits.append(kit.tube('exhaust_lip', Bs([(0.2, 0.703, -0.226), (0.2015, 0.699, -0.218)]), 0.034, mat=steel_dk, verts=12))

# ─────────────────────────────── undercarriage ───────────────────────────────
WH_X, WH_Y, WH_Z, WH_R = 1.265, 0.222, 1.46, 0.222      # main wheels: 6.00-6
NW_Y, NW_Z, NW_R = 0.188, -0.19, 0.188                  # nose wheel: 5.00-5
NOSE_AX = ((0.0, 0.98, -0.30), (0.0, 0.33, -0.22))      # the nose strut's steering axis, top to bottom (the fork end)
gear_fixed, wheels = [], {}


def wheel(name, r, w, hub_r, brake_side=0):
    tyre = kit.lathe(name + '_tyre', [(r - 0.085, -w * 0.40), (r - 0.06, -w * 0.5), (r - 0.025, -w * 0.48), (r - 0.006, -w * 0.33), (r, -w * 0.12),
                                      (r, w * 0.12), (r - 0.006, w * 0.33), (r - 0.025, w * 0.48), (r - 0.06, w * 0.5), (r - 0.085, w * 0.40)],
                     steps=36, mat=rubber, smooth=60)
    rim = r - 0.083
    hubm = kit.lathe(name + '_hub', [(0.0, w * 0.36), (0.035, w * 0.36), (0.05, w * 0.30), (hub_r, w * 0.26), (rim - 0.01, w * 0.32), (rim, w * 0.42),
                                    (rim, -w * 0.42), (rim - 0.01, -w * 0.32), (hub_r, -w * 0.26), (0.05, -w * 0.30), (0.035, -w * 0.36), (0.0, -w * 0.36)],
                     steps=24, mat=alu, smooth=40)
    objs = [tyre, hubm]
    for k in range(6):
        a = k / 6 * TAU
        for sgn in (1, -1):
            objs.append(kit.cylinder(name + '_bolt_%d%d' % (k, sgn > 0), 0.006, 0.012, (hub_r * 0.8 * math.cos(a), hub_r * 0.8 * math.sin(a), sgn * w * 0.29), mat=steel, verts=6))
    for o in objs:
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))          # axle along Blender X
    return objs


for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    ob = wheel('wheel_' + sd, WH_R, 0.152, 0.07)
    for o in ob:
        o.data.transform(Matrix.Translation(Vector(B((s * WH_X, WH_Y, WH_Z)))))
    wheels['wheel_' + sd] = ob
    # the spring-steel leg: a tapered flat bar from under the cabin out and down to the axle
    root, axle = (s * 0.40, 0.63, WH_Z - 0.02), (s * (WH_X - 0.105), WH_Y + 0.015, WH_Z)
    mid = tuple(root[i] * 0.45 + axle[i] * 0.55 + (0, 0.025, 0)[i] for i in range(3))
    leg = kit.strap('gear_leg_' + sd, Bs([root, mid, axle]), [0.085, 0.072, 0.058], 0.03, mat=gear_paint, width_axis=(0, 1, 0), smooth=3)
    kit.bevel(leg, 0.006, angle=40)
    gear_fixed.append(leg)
    # axle fitting, brake disc and caliper (inboard), brake line down the back of the leg
    gear_fixed.append(kit.box('axle_fitting_' + sd, (0.06, 0.08, 0.09), B((s * (WH_X - 0.115), WH_Y + 0.01, WH_Z)), mat=gear_paint, bevel=0.01))
    gear_fixed.append(kit.cylinder('brake_disc_' + sd, 0.10, 0.008, B((s * (WH_X - 0.088), WH_Y, WH_Z)), mat=steel_dk, verts=24, axis='x', bevel=0.002))
    gear_fixed.append(kit.box('caliper_' + sd, (0.045, 0.07, 0.06), B((s * (WH_X - 0.09), WH_Y - 0.02, WH_Z + 0.085)), mat=steel_dk, bevel=0.008))
    gear_fixed.append(kit.tube('brake_line_' + sd, Bs([(s * (WH_X - 0.10), WH_Y + 0.05, WH_Z + 0.075), (mid[0], mid[1] + 0.02, mid[2] + 0.04), (root[0], root[1] + 0.03, root[2] + 0.04)]), 0.0045, mat=black, verts=5, smooth=3))
    gear_fixed.append(kit.cylinder('axle_cap_' + sd, 0.03, 0.03, B((s * (WH_X + 0.08), WH_Y, WH_Z)), mat=alu, verts=12, axis='x', bevel=0.006))
    # the step on the leg: a bracket and a ribbed pad
    sp = tuple(root[i] * 0.62 + axle[i] * 0.38 for i in range(3))
    gear_fixed.append(kit.tube('step_arm_' + sd, Bs([(sp[0], sp[1] + 0.01, sp[2] - 0.03), (sp[0], sp[1] - 0.06, sp[2] - 0.17)]), 0.011, mat=gear_paint, verts=8))
    gear_fixed.append(kit.box('step_pad_' + sd, (0.10, 0.018, 0.07), B((sp[0], sp[1] - 0.07, sp[2] - 0.20)), mat=gear_paint, bevel=0.006))
    for k in range(4):
        gear_fixed.append(kit.box('step_rib_%s%d' % (sd, k), (0.09, 0.004, 0.006), B((sp[0], sp[1] - 0.058, sp[2] - 0.225 + k * 0.016)), mat=nonskid))
    # the root fairing where the leg leaves the belly
    gear_fixed.append(kit.sphere('leg_fairing_' + sd, 0.09, B((s * 0.42, 0.635, WH_Z - 0.02)), mat=paint, segments=14, rings=8, scale=(0.9, 1.6, 0.45)))

# nose gear: the oleo strut on the steering axis, torque links, the fork and the wheel
ax0, ax1 = np.array(NOSE_AX[0]), np.array(NOSE_AX[1])
nax = (ax1 - ax0) / np.linalg.norm(ax1 - ax0)
def on_axis(f):
    return tuple(ax0 + (ax1 - ax0) * f)
nose_fixed = [kit.tube('nose_oleo', Bs([on_axis(0.0), on_axis(0.62)]), 0.040, mat=gear_paint, verts=14),
              kit.cylinder('nose_boot', 0.06, 0.06, B(on_axis(0.24)), mat=black_matte, verts=14, radius2=0.045),
              kit.tube('shimmy_damper', Bs([(0.07, 0.72, -0.25), (0.07, 0.66, -0.36)]), 0.017, mat=chrome, verts=8)]
nose_steer = [kit.tube('nose_piston', Bs([on_axis(0.55), on_axis(0.92)]), 0.026, mat=chrome, verts=12),
              kit.tube('torque_link_u', Bs([on_axis(0.58), tuple(np.array(on_axis(0.72)) + np.array([0, 0, -0.09]))]), 0.012, mat=gear_paint, verts=6, squash=(1.0, 0.4)),
              kit.tube('torque_link_l', Bs([tuple(np.array(on_axis(0.72)) + np.array([0, 0, -0.09])), on_axis(0.88)]), 0.012, mat=gear_paint, verts=6, squash=(1.0, 0.4)),
              kit.box('fork_crown', (0.17, 0.06, 0.07), B(on_axis(0.97)), mat=gear_paint, bevel=0.01)]
for s in (1, -1):
    nose_steer.append(kit.strap('fork_%d' % s, Bs([(s * 0.075, ax1[1] - 0.02, ax1[2]), (s * 0.08, NW_Y + 0.06, NW_Z - 0.01), (s * 0.08, NW_Y, NW_Z)]), 0.05, 0.012, mat=gear_paint, width_axis=(0, 1, 0), smooth=2))
nosewheel = wheel('nosewheel', NW_R, 0.128, 0.055)
for o in nosewheel:
    o.data.transform(Matrix.Translation(Vector(B((0, NW_Y, NW_Z)))))
nose_steer.append(kit.cylinder('nose_axle', 0.014, 0.20, B((0, NW_Y, NW_Z)), mat=steel, verts=8, axis='x'))

# ─────────────────────────────── the wing struts ───────────────────────────────
struts = []
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    lo = np.array((s * 0.545, 0.80, 1.20))
    zs = W_LE0 + 0.26 * w_c(X_STRUT)
    hi = np.array((s * X_STRUT, w_bot(X_STRUT, 0.26) - 0.01, zs))
    d = hi - lo; L = float(np.linalg.norm(d))
    def sfn(u, v, lo=lo, d=d, L=L):
        a = v * TAU
        c = 0.155 - 0.02 * u
        t = 0.5 - 0.5 * np.cos(a)
        th = 5 * 0.26 * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4) * np.sign(np.sin(a) + 1e-9)
        # cross-section: chord along game z, thickness across (in the plane perpendicular to the strut)
        P = lo[None, None, :] + d[None, None, :] * u[..., None]
        n1 = np.array([0, 0, 1.0]); n2 = np.cross(d / L, n1); n2 /= np.linalg.norm(n2)
        G = P + n1 * ((t - 0.3) * c)[..., None] + n2 * (th * c * 0.9)[..., None]
        return -G[..., 0], G[..., 2], G[..., 1]
    st = kit.surface('strut_' + sd, sfn, 10, 16, mat=paint, closed_v=True)
    struts.append(st)
    struts.append(kit.sphere('strut_fair_lo_' + sd, 0.08, B(tuple(lo + np.array([0, 0.01, 0.0]))), mat=paint, segments=12, rings=8, scale=(1.4, 0.6, 0.6)))
    struts.append(kit.sphere('strut_fair_hi_' + sd, 0.075, B(tuple(hi + np.array([0, 0.02, 0.0]))), mat=paint, segments=12, rings=8, scale=(1.5, 0.6, 0.45)))


# ─────────────────────────────── small things on the airframe ───────────────────────────────
details = []                         # static bolt-ons
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    # fuel caps on top of each wing, near the root (a flush ring and a cap with a tab)
    fx = 1.08; ft = 0.36
    fp = w_pt(s, fx, ft, float(naca_yc(ft, 0.02, 0.4) + naca_yt(ft, 0.12)))
    details.append(kit.cylinder('fuel_ring_' + sd, 0.05, 0.006, B(tuple(fp)), mat=alu, verts=20, bevel=0.002))
    details.append(kit.cylinder('fuel_cap_' + sd, 0.036, 0.016, B(tuple(fp + np.array([0, 0.008, 0]))), mat=alu_dull, verts=18, bevel=0.004))
    details.append(kit.box('fuel_tab_' + sd, (0.05, 0.012, 0.012), B(tuple(fp + np.array([0, 0.02, 0]))), mat=alu_dull, bevel=0.003))
    # the fuel vent tube under the left wing, tie-down rings under both wings, at the strut
    tp = np.array((s * (X_STRUT + 0.15), w_bot(X_STRUT + 0.15, 0.30) - 0.005, w_le(X_STRUT + 0.15) + 0.30 * w_c(X_STRUT + 0.15)))
    details.append(kit.tube('tiedown_' + sd, Bs([tuple(tp + np.array([0, 0, -0.03])), tuple(tp + np.array([0, -0.045, -0.02])), tuple(tp + np.array([0, -0.055, 0.0])), tuple(tp + np.array([0, -0.045, 0.02])), tuple(tp + np.array([0, 0, 0.03]))]), 0.006, mat=steel, verts=6, smooth=2))
    # wing root air vents on the leading edge
    vx = 0.78
    vp = w_pt(s, vx, 0.004, 0.0)
    details.append(kit.sphere('root_vent_' + sd, 0.032, B(tuple(vp + np.array([0, -0.01, 0.006]))), mat=black_matte, segments=12, rings=6, scale=(1.4, 0.5, 0.8)))
# the stall-warning opening in the left leading edge, and the left fuel vent
sx = 1.75
sp_ = w_pt(-1, sx, 0.002, 0.0)
details.append(kit.box('stall_warn', (0.06, 0.006, 0.02), B(tuple(sp_ + np.array([0, -0.005, 0.0]))), mat=black_matte, bevel=0.002))
details.append(kit.tube('fuel_vent', Bs([(-2.40, w_bot(2.4, 0.3) + 0.005, w_le(2.4) + 0.48), (-2.40, w_bot(2.4, 0.3) - 0.07, w_le(2.4) + 0.42), (-2.40, w_bot(2.4, 0.3) - 0.09, w_le(2.4) + 0.30)]), 0.007, mat=alu, verts=6, smooth=2))
# tie-down ring and the tail light on the stinger under the rudder
stinger = kit.lathe('stinger', [(0.0, 0.0), (0.045, 0.0), (0.04, 0.09), (0.028, 0.17), (0.0, 0.19)], steps=14, mat=paint, smooth=40)
stinger.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
at(stinger, (0, 1.10, Z1F - 0.02))
details.append(stinger)
tail_light = kit.sphere('tail_light', 0.022, B((0, 1.10, Z1F + 0.17)), mat=lens_white, segments=10, rings=6)
details.append(tail_light)
details.append(kit.tube('tail_tiedown', Bs([(0, BOT(6.45) + 0.005, 6.40), (0, BOT(6.45) - 0.05, 6.43), (0, BOT(6.45) - 0.055, 6.48), (0, BOT(6.45) + 0.005, 6.51)]), 0.007, mat=steel, verts=6, smooth=2))
# antennas: two VHF whips on the cabin top, the V of the nav antenna on the fin, a transponder blade and the ELT
roof = float(Y_LE0 + 0.12 * 1.636 * 0.5)
for k, z in enumerate((1.00, 1.72)):
    yb = w_top(0.0, (z - W_LE0) / 1.636)
    details.append(kit.cylinder('ant_base_%d' % k, 0.022, 0.02, B((0, yb + 0.006, z)), mat=black, verts=10, bevel=0.004))
    details.append(kit.tube('ant_whip_%d' % k, Bs([(0, yb, z), (0, yb + 0.32, z + 0.10), (0, yb + 0.55, z + 0.26)]), [0.006, 0.0045, 0.003], mat=black, verts=6, smooth=2))
fz = 6.30
for s in (1, -1):
    details.append(kit.tube('nav_ant_%d' % s, Bs([(0, 2.30, fz), (s * 0.18, 2.36, fz + 0.12), (s * 0.40, 2.40, fz + 0.30)]), [0.007, 0.005, 0.004], mat=black, verts=6, smooth=2))
details.append(kit.box('xpdr_blade', (0.008, 0.06, 0.07), B((0, 0.60, 2.4)), rot=(0.25, 0, 0), mat=black, bevel=0.003))
_ey = max(y for y in np.linspace(1.2, 1.7, 101) if skin_x(4.0, y) >= 0.10)
details.append(kit.tube('elt_whip', Bs([(-0.10, _ey - 0.004, 4.0), (-0.16, _ey + 0.25, 4.12)]), [0.004, 0.003], mat=black, verts=5))
# the rotating beacon on top of the fin
bz = 6.62
beacon = [kit.cylinder('beacon_base', 0.032, 0.03, B((0, FIN_TOP + 0.005, bz)), mat=black, verts=14, bevel=0.006),
          kit.sphere('beacon_dome', 0.033, B((0, FIN_TOP + 0.03, bz)), mat=lens_red, segments=14, rings=7, scale=(1, 1, 1.1))]
details += beacon
# the pitot tube under the left wing (outboard: it goes with the wing if that breaks)
PIT_X = 3.35
pt0 = np.array((-PIT_X, w_bot(PIT_X, 0.25), w_le(PIT_X) + 0.25 * w_c(PIT_X)))
pitot = [kit.tube('pitot_mast', Bs([tuple(pt0), tuple(pt0 + np.array([0, -0.10, -0.06]))]), 0.010, mat=alu, verts=8, squash=(1.0, 0.5)),
         kit.tube('pitot_tube', Bs([tuple(pt0 + np.array([0, -0.10, -0.07])), tuple(pt0 + np.array([0, -0.10, -0.30]))]), 0.0065, mat=alu, verts=8)]
# nav lights on the drooped tips (red left, green right) with a clear lens over a small white rear light
nav = {}
for s in (1, -1):
    xt = X_TIP - 0.05
    tp = np.array((s * xt, w_y(xt) - 0.045, w_le(xt) + 0.30 * w_c(xt) * 0.6))
    nav[s] = [kit.sphere('nav_light_' + ('r' if s > 0 else 'l'), 0.028, B(tuple(tp)), mat=lens_green if s > 0 else lens_red, segments=10, rings=6, scale=(0.7, 1.4, 0.8)),
              kit.box('nav_rear_' + ('r' if s > 0 else 'l'), (0.02, 0.03, 0.015), B((s * (X_TIP - 0.07), w_y(X_TIP - 0.07) - 0.035, W_TE - 0.03)), mat=lens_white, bevel=0.005)]

# door hardware: two hinges at the front edge, an outside handle, a lock
door_bits = {1: [], -1: []}
for s in (1, -1):
    for k, y in enumerate((0.95, 1.30)):
        x = float(skin_x(0.205, y))
        door_bits[s].append(kit.cylinder('hinge_%d_%d' % (s, k), 0.011, 0.07, B((s * (x + 0.006), y, 0.205)), mat=alu_dull, verts=8, bevel=0.003))
    hx = float(skin_x(1.30, 1.20))
    door_bits[s].append(kit.box('door_handle_%d' % s, (0.012, 0.13, 0.026), B((s * (hx + 0.012), 1.20, 1.28)), mat=chrome, bevel=0.006))
    door_bits[s].append(kit.box('handle_recess_%d' % s, (0.004, 0.16, 0.05), B((s * (hx + 0.001), 1.20, 1.28)), mat=black_matte, bevel=0.004))
    door_bits[s].append(kit.cylinder('door_lock_%d' % s, 0.009, 0.006, B((s * (hx + 0.003), 1.20, 1.375)), mat=chrome, verts=10, axis='x'))

# ─────────────────────────────── the broken wing remains ───────────────────────────────
stubs = {1: [], -1: []}
torn = kit.material('torn_alu', '#c8cac9', rough=0.45, metal=0.85, double_sided=True)
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    loop = af_loop(0, t_at(BRK, Z_AIL), NAF)
    verts, faces = [], []
    for k, (t, h) in enumerate(loop):
        p0 = w_pt(s, BRK - 0.005, t, h)
        L = 0.04 + 0.22 * rng.random() * (0.3 + 0.7 * math.sin(math.pi * t))
        p1 = w_pt(s, BRK + L, t, h * (0.6 + 0.6 * rng.random())) + np.array([0, (rng.random() - 0.5) * 0.05, (rng.random() - 0.5) * 0.05])
        verts += [tuple(p0), tuple(p1)]
    nA = len(loop)
    for k in range(nA):
        k2 = (k + 1) % nA
        faces.append((2 * k, 2 * k2, 2 * k2 + 1, 2 * k + 1) if s > 0 else (2 * k, 2 * k + 1, 2 * k2 + 1, 2 * k2))
    rag = gmesh('torn_skin_' + sd, verts, faces, torn, None, smooth=30)
    kit.uv_box(rag)
    stubs[s].append(rag)
    for f, ln in ((0.25, 0.30), (0.62, 0.22)):
        x0 = BRK + ln / 2 - 0.02
        sp = kit.box('spar_end_%s%d' % (sd, int(f * 100)), (ln, 0.004, 0.14 * w_c(BRK) / 1.5), B((s * x0, w_y(BRK) + 0.02 - f * 0.03, w_le(BRK) + f * w_c(BRK))), rot=(0, rng.uniform(-0.2, 0.2), rng.uniform(-0.1, 0.1)), mat=torn)
        stubs[s].append(sp)
    stubs[s].append(kit.tube('slack_cable_' + sd, Bs([(s * (BRK + 0.02), w_y(BRK) - 0.02, Z_AIL - 0.1), (s * (BRK + 0.18), w_y(BRK) - 0.35, Z_AIL - 0.05), (s * (BRK + 0.1), w_y(BRK) - 0.5, Z_AIL + 0.02)]), 0.003, mat=steel, verts=4, smooth=3))
    stubs[s].append(kit.tube('wire_bundle_' + sd, Bs([(s * (BRK + 0.01), w_y(BRK), w_le(BRK) + 0.2), (s * (BRK + 0.12), w_y(BRK) - 0.12, w_le(BRK) + 0.25)]), 0.006, mat=black, verts=5, smooth=2))

# ─────────────────────────────── the cabin ───────────────────────────────
FLOOR = 0.70
EYE = (-0.27, 1.72, 1.17)
PNL_Z = 0.455                       # the instrument panel's face
uph = kit.material('upholstery', '#6f6455', rough=0.9, detail='weave', detail_strength=0.8, env=0.6)
uph_dk = kit.material('upholstery_dark', '#4a4038', rough=0.9, detail='weave', detail_strength=0.7, env=0.6)
vinyl = kit.material('vinyl', '#8a7d6a', rough=0.6, detail='grunge', detail_strength=0.35, env=0.6)
carpet = kit.material('carpet', '#4f463d', rough=0.97, detail='weave', detail_strength=1.0, detail_scale=0.6, env=0.6)
headliner = kit.material('headliner', '#cbc3b3', rough=0.9, detail='weave', detail_strength=0.4, env=0.6)
trim_beige = kit.material('trim_plastic', '#a99d88', rough=0.55, detail='grunge', detail_strength=0.25, env=0.6)
panel_paint = kit.material('panel_paint', '#2c2d2f', rough=0.6, detail='grunge', detail_strength=0.3, env=0.6)
glare = kit.material('glareshield', '#18181a', rough=0.85, detail='grunge', detail_strength=0.5, env=0.6)
belt = kit.material('belt', '#57534b', rough=0.8, detail='weave', detail_strength=0.7, double_sided=True, env=0.6)
knob_red = kit.plastic('knob_red', '#a01818', rough=0.35)
knob_blk = kit.plastic('knob_black', '#151515', rough=0.4)
knob_wht = kit.plastic('knob_white', '#dcdcd4', rough=0.4)
yoke_mat = kit.plastic('yoke', '#2a2a2b', rough=0.45)
cab_paint = inside_paint

kit.set_material(shell, headliner, where=lambda c, n: facing_in(c, n) and c.z > 1.66 and 0.05 < c.y < 2.9)
kit.set_material(shell, trim_beige, where=lambda c, n: facing_in(c, n) and 0.78 < c.z <= 1.66 and 0.05 < c.y < 2.9)

cabin = []
# floor, firewall, the baggage bulkhead
cabin.append(kit.box('floor', (1.02, 2.30, 0.02), B((0, FLOOR, 1.36)), mat=carpet, bevel=0.006))
cabin.append(kit.box('toe_board', (1.0, 0.02, 0.36), B((0, FLOOR + 0.12, 0.12)), rot=(-0.75, 0, 0), mat=carpet, bevel=0.006))


def section_plate(name, z, mat, inset=0.02, t=0.012):
    """a thin plate the shape of the fuselage section at station z, set in from the skin so it never shows outside"""
    A = np.linspace(0, TAU, 48, endpoint=False)
    px, py = section(z, A)
    w, top, bot, yc = float(WID(z)), float(TOP(z)), float(BOT(z)), float(YC(z))
    ku, kd = (top - yc - inset) / (top - yc), (yc - bot - inset) / (yc - bot)
    pts = [(float(-x * (w - inset) / w), float(yc + (y - yc) * (ku if y >= yc else kd))) for x, y in zip(px, py)]
    P = np.asarray(pts)
    if 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        pts = pts[::-1]
    o = kit.extrude(name, pts, t, mat=mat)
    o.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))      # (x, y, w) -> Blender (x, -w, y)
    o.data.transform(Matrix.Translation((0, z + t / 2, 0)))
    kit.fix_normals(o)
    return o


cabin.append(section_plate('firewall', 0.03, cab_paint))
cabin.append(section_plate('bulkhead', 2.92, trim_beige))
cabin.append(kit.box('baggage_floor', (0.95, 0.62, 0.02), B((0, 0.80, 2.60)), mat=carpet, bevel=0.005))

# the instrument panel: a plate with a dropped centre section down to the pedestal
pnl = [(-0.53, 1.02), (-0.08, 1.02), (-0.05, 0.86), (0.13, 0.86), (0.16, 1.02), (0.53, 1.02), (0.53, 1.40), (0.49, 1.455), (-0.49, 1.455), (-0.53, 1.40)]
panel = kit.extrude('panel', [(-x, y) for x, y in pnl][::-1], 0.012, mat=panel_paint)
panel.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))      # (x, y, w) -> Blender (x, -w, y): faces the pilot
panel.data.transform(Matrix.Translation((0, PNL_Z, 0)))
kit.fix_normals(panel)
kit.bevel(panel, 0.003, angle=40)
cabin.append(panel)
# glareshield: a padded hood from the windscreen base back over the panel
def gs_fn(u, v):
    x = (u - 0.5) * 1.02
    z = 0.10 + v * (PNL_Z + 0.045 - 0.10)
    y = 1.50 - 0.03 * v - 0.045 * (2 * np.abs(u - 0.5)) ** 3 + np.where(v > 0.88, -0.06 * ((v - 0.88) / 0.12) ** 2, 0)
    return -x, z, y
cabin.append(kit.surface('glareshield', gs_fn, 16, 8, mat=glare, thickness=0.02))
# pedestal under the centre of the panel with the trim wheel and the fuel selector on the floor
cabin.append(kit.box('pedestal', (0.16, 0.30, 0.20), B((0.04, FLOOR + 0.10, PNL_Z + 0.12)), mat=panel_paint, bevel=0.015))
cabin.append(kit.box('fuel_selector_plate', (0.14, 0.14, 0.012), B((0.04, FLOOR + 0.012, 0.85)), mat=panel_paint, bevel=0.004))
cabin.append(kit.box('fuel_selector', (0.03, 0.12, 0.03), B((0.04, FLOOR + 0.03, 0.85)), mat=knob_red, bevel=0.01))

# instruments: an atlas of dial faces drawn with PIL
from PIL import Image, ImageDraw, ImageFont
CN = 128
def _font(sz, bold=True):
    for f in ('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, int(sz))
    return ImageFont.load_default()


def dial(scale, label, arcs=(), sweep=(-150, 150), numfmt=str, n=CN * 2, minor=5, start=0):
    """a round dial: scale = list of (value, angle_deg, big, text)"""
    im = Image.new('RGB', (n, n), (14, 14, 15)); d = ImageDraw.Draw(im)
    c = n / 2; R = n * 0.47
    for a0, a1, col, w in arcs:
        d.arc([c - R * 0.93, c - R * 0.93, c + R * 0.93, c + R * 0.93], a0 - 90, a1 - 90, fill=col, width=int(w))
    for ang, big, txt in scale:
        a = math.radians(ang - 90)
        r1 = R * (0.78 if big else 0.86)
        d.line([(c + R * 0.97 * math.cos(a), c + R * 0.97 * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=(236, 236, 228), width=5 if big else 2)
        if txt:
            f = _font(n * 0.12); w = d.textlength(txt, font=f)
            tx, ty = c + R * 0.60 * math.cos(a), c + R * 0.60 * math.sin(a)
            d.text((tx - w / 2, ty - n * 0.07), txt, fill=(236, 236, 228), font=f)
    if label:
        f = _font(n * 0.075); w = d.textlength(label, font=f)
        d.text((c - w / 2, c + n * 0.13), label, fill=(200, 200, 190), font=f)
    return im


def ticks(v0, v1, step, big_every, a0, a1, fmt=lambda v: str(int(v)), skip_last=False):
    out = []
    nst = int(round((v1 - v0) / step))
    for i in range(nst + (0 if skip_last else 1)):
        v = v0 + i * step
        big = (i % big_every) == 0
        out.append((a0 + (a1 - a0) * (v - v0) / (v1 - v0), big, fmt(v) if big else ''))
    return out


def asi_ang(kt):
    return -160 + 320 * (kt - 30) / (180 - 30) if kt >= 30 else -170


def vsi_ang(fpm):
    return -90 + 170 * max(-2000, min(2000, fpm)) / 2000 if True else 0


faces_img = {}
im = dial([(asi_ang(v), v % 20 == 0, str(v) if v % 20 == 0 and v >= 40 else '') for v in range(30, 181, 10)], 'KNOTS',
          arcs=[(asi_ang(33), asi_ang(85), (236, 236, 228), 6), (asi_ang(44), asi_ang(127), (40, 170, 70), 9), (asi_ang(127), asi_ang(158), (230, 200, 40), 9), (asi_ang(158), asi_ang(160), (220, 40, 30), 12)])
faces_img['asi'] = im
faces_img['alt'] = dial(ticks(0, 10, 0.5, 2, 0, 360, skip_last=True), 'ALT  x100 FT')
faces_img['vsi'] = dial([(vsi_ang(v), v % 1000 == 0, str(abs(v) // 100) if v % 1000 == 0 else '') for v in range(-2000, 2001, 500)], 'VERT SPEED')
faces_img['rpm'] = dial(ticks(0, 35, 1, 5, -140, 140, fmt=lambda v: str(int(v))), 'RPM x100', arcs=[(-140 + 280 * 22 / 35, -140 + 280 * 27 / 35, (40, 170, 70), 9)])
im = Image.new('RGB', (CN * 2, CN * 2), (14, 14, 15)); d = ImageDraw.Draw(im); c = CN; R = CN * 0.94
for ang in (-90, -70, 70, 90):
    a = math.radians(ang)
    d.line([(c + R * math.sin(a) * 0.95, c - R * math.cos(a) * 0.95 + 30), (c + R * math.sin(a) * 0.78, c - R * math.cos(a) * 0.78 + 30)], fill=(236, 236, 228), width=6)
f = _font(CN * 0.22); d.text((c - R * 0.85, c + 40), 'L', fill=(236, 236, 228), font=f); d.text((c + R * 0.70, c + 40), 'R', fill=(236, 236, 228), font=f)
f = _font(CN * 0.14); d.text((c - 50, c + 80), 'TURN COORD', fill=(200, 200, 190), font=f)
d.rounded_rectangle([c - 70, c + 40, c + 70, c + 70], radius=14, outline=(200, 200, 190), width=3)
faces_img['tc'] = im
# heading card: a compass rose
im = Image.new('RGB', (CN * 2, CN * 2), (14, 14, 15)); d = ImageDraw.Draw(im); c = CN; R = CN * 0.97
for deg in range(0, 360, 5):
    a = math.radians(deg - 90)
    big = deg % 30 == 0
    r1 = R * (0.80 if big else (0.86 if deg % 10 == 0 else 0.90))
    d.line([(c + R * math.cos(a), c + R * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=(236, 236, 228), width=4 if big else 2)
for deg in range(0, 360, 30):
    txt = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(deg, str(deg // 10))
    tim = Image.new('RGBA', (90, 70), (0, 0, 0, 0)); td = ImageDraw.Draw(tim); f = _font(52 if deg % 90 == 0 else 40)
    w = td.textlength(txt, font=f); td.text((45 - w / 2, 4), txt, fill=(236, 236, 228, 255), font=f)
    tim = tim.rotate(-deg, resample=Image.BICUBIC, expand=True)
    a = math.radians(deg - 90); px, py = c + R * 0.62 * math.cos(a), c + R * 0.62 * math.sin(a)
    im.paste(tim, (int(px - tim.width / 2), int(py - tim.height / 2)), tim)
faces_img['hdg'] = im
# attitude ball: an equirectangular sky over ground with a horizon and pitch lines (u = longitude, v = latitude)
im = Image.new('RGB', (CN * 2, CN * 2), (0, 0, 0)); d = ImageDraw.Draw(im)
H2 = CN * 2
d.rectangle([0, 0, H2, H2 // 2], fill=(40, 110, 190)); d.rectangle([0, H2 // 2, H2, H2], fill=(105, 70, 40))
d.line([(0, H2 // 2), (H2, H2 // 2)], fill=(245, 245, 240), width=4)
for p in (-20, -10, 10, 20):
    y = H2 / 2 - p / 180 * H2
    ww = 9 if abs(p) == 10 else 13
    d.line([(H2 / 2 - ww, y), (H2 / 2 + ww, y)], fill=(245, 245, 240), width=2)
for p in (-15, -5, 5, 15):
    y = H2 / 2 - p / 180 * H2
    d.line([(H2 / 2 - 4, y), (H2 / 2 + 4, y)], fill=(245, 245, 240), width=2)
faces_img['att'] = im
# attitude mask: a black ring with the bank marks, the window round the ball and the little aeroplane are geometry
im = Image.new('RGB', (CN * 2, CN * 2), (14, 14, 15)); d = ImageDraw.Draw(im); c = CN; R = CN * 0.95
for ang in (-60, -30, -20, -10, 10, 20, 30, 60):
    a = math.radians(ang - 90); r1 = R * (0.80 if abs(ang) in (30, 60) else 0.86)
    d.line([(c + R * math.cos(a), c + R * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=(236, 236, 228), width=5)
d.polygon([(c, c - R * 0.80), (c - 9, c - R * 0.96), (c + 9, c - R * 0.96)], fill=(236, 236, 228))
faces_img['attm'] = im
faces_img['fuel'] = dial([(a, True, t) for a, t in ((-120, 'E'), (-90, ''), (-60, 'F'))] + [(a, True, t) for a, t in ((60, 'E'), (90, ''), (120, 'F'))], 'L  FUEL  R',
                         arcs=[(-125, -112, (220, 40, 30), 8), (112, 125, (220, 40, 30), 8)])
faces_img['oil'] = dial([(a, True, t) for a, t in ((-120, ''), (-90, ''), (-60, ''))] + [(a, True, t) for a, t in ((60, ''), (90, ''), (120, ''))], 'TEMP  OIL  PRESS',
                        arcs=[(-110, -70, (40, 170, 70), 8), (70, 110, (40, 170, 70), 8)])
faces_img['vor'] = dial(ticks(0, 360, 10, 3, 0, 360, fmt=lambda v: str(int(v / 10)), skip_last=True), 'NAV 1')
faces_img['clock'] = dial(ticks(0, 60, 5, 3, 0, 360, fmt=lambda v: str(int(v / 5) or 12), skip_last=True), '')
# radio faces: dark glass with lit digits
im = Image.new('RGB', (CN * 4, CN), (12, 12, 13)); d = ImageDraw.Draw(im)
rows = [('COM 1   122.80   121.50', (255, 140, 40)), ('NAV 1   114.30   110.90', (255, 140, 40)), ('XPDR  1200   ALT', (255, 140, 40)), ('ADF   0362', (255, 140, 40))]
for k, (txt, col) in enumerate(rows):
    d.text((14, 6 + k * 30), txt, fill=col, font=_font(24))
faces_img['radio'] = im
cells = ['asi', 'att', 'alt', 'tc', 'hdg', 'vsi', 'rpm', 'fuel', 'oil', 'attm', 'vor', 'clock']
AT_C, AT_R = 4, 4
atlas = Image.new('RGB', (CN * AT_C, CN * AT_R), (14, 14, 15))
CELL = {}
for i, k in enumerate(cells):
    col, row = i % AT_C, i // AT_C
    atlas.paste(faces_img[k].resize((CN, CN), Image.LANCZOS), (col * CN, row * CN)); CELL[k] = (col, row)
atlas.paste(faces_img['radio'], (0, 3 * CN)); CELL['radio'] = (0, 3)
ATLAS = np.asarray(atlas)
kit.image('c172_dials', ATLAS, quality=90, wrap='clamp')
dial_mat = kit.material('dial_face', '#ffffff', rough=0.35, map='c172_dials', cast_shadow=False, env=0.6)
needle_mat = kit.paint('needle', '#f1efe6', gloss=0.3, cast_shadow=False)


def auv(key, u, v, cw=1, ch=1):
    col, row = CELL[key]
    return ((col + u * cw) / AT_C, 1 - (row + (1 - v) * ch) / AT_R)


def disc_face(name, key, c, r, nseg=28, zoff=0.0):
    """a round dial face at game point c, facing the pilot (+z)"""
    vv = [tuple(c)] + [(c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2]) for a in np.linspace(0, TAU, nseg, endpoint=False)]
    fcs, uvs = [], []
    for k in range(nseg):
        f = (0, 1 + k, 1 + (k + 1) % nseg)
        fcs.append(f)
        for idx in f:
            if idx == 0:
                uvs.append(auv(key, 0.5, 0.5))
            else:
                a = (idx - 1) / nseg * TAU
                uvs.append(auv(key, 0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    o = gmesh(name, vv, fcs, dial_mat, uvs, smooth=0)
    kit.fix_normals(o)
    # face the pilot: the normal must point to +z (Blender +Y)
    if o.data.polygons[0].normal.y < 0:
        for p in o.data.polygons:
            p.flip()
    return o


def bezel(name, c, r, depth=0.022):
    b = kit.lathe(name, [(r * 0.96, 0.0), (r + 0.006, 0.0), (r + 0.007, depth * 0.7), (r + 0.003, depth), (r * 0.97, depth * 0.85)], steps=28, mat=black, smooth=50)
    b.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
    at(b, (c[0], c[1], PNL_Z + 0.001))
    return b


def needle(name, c, r, w=0.0025, back=0.18, mat=None):
    nd = kit.extrude(name, [(-w, -r * back), (w, -r * back), (w * 0.5, r * 0.84), (0.0, r * 0.9), (-w * 0.5, r * 0.84)], 0.0012, mat=mat or needle_mat)
    hub = kit.cylinder(name + '_hub', 0.0045, 0.003, (0, 0, 0.0015), mat=mat or needle_mat, verts=10)
    for o in (nd, hub):
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        o.data.transform(Matrix.Translation(Vector(B(c))))
    return [nd, hub]


INSTR_R = 0.040
SP = 0.104
SIX = {'asi': (-0.27 - SP, 1.345), 'att': (-0.27, 1.345), 'alt': (-0.27 + SP, 1.345),
       'tc': (-0.27 - SP, 1.237), 'hdg': (-0.27, 1.237), 'vsi': (-0.27 + SP, 1.237)}
SMALL = {'rpm': (-0.27 + SP, 1.13, 0.034), 'fuel': (-0.475, 1.36, 0.028), 'oil': (-0.475, 1.25, 0.028), 'vor': (0.29, 1.34, 0.036), 'clock': (0.40, 1.34, 0.028)}
instr, needles, ck_parts = [], {}, {}
FZ = PNL_Z + 0.012                   # dial faces sit just in front of the panel
for key, (x, y) in SIX.items():
    instr.append(bezel('bezel_' + key, (x, y), INSTR_R))
    if key not in ('att', 'hdg'):
        instr.append(disc_face('face_' + key, key, (x, y, FZ), INSTR_R * 0.97))
for key, (x, y, r) in SMALL.items():
    instr.append(bezel('bezel_' + key, (x, y), r, 0.016))
    instr.append(disc_face('face_' + key, key, (x, y, FZ), r * 0.97))
# heading: the rose turns behind a fixed lubber line and aeroplane; the face is the card itself
hx, hy = SIX['hdg']
hdg_card = disc_face('hdg_card', 'hdg', (hx, hy, FZ + 0.002), INSTR_R * 0.92)
hdg_over = [kit.extrude('hdg_plane', [(-0.012, -0.004), (0.012, -0.004), (0.012, 0.0), (0.002, 0.002), (0.002, 0.014), (0.0, 0.017), (-0.002, 0.014), (-0.002, 0.002), (-0.012, 0.0)], 0.001, mat=kit.paint('symbol_orange', '#e8791d', gloss=0.4, cast_shadow=False)),
            kit.extrude('hdg_lubber', [(-0.003, INSTR_R * 0.80), (0.003, INSTR_R * 0.80), (0.0, INSTR_R * 0.70)], 0.001, mat=kit.paint('symbol_orange', '#e8791d', gloss=0.4))]
for o in hdg_over:
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.transform(Matrix.Translation(Vector(B((hx, hy, FZ + 0.006)))))
instr += hdg_over
# attitude: a ball (equirectangular map) inside a mask ring with a fixed orange aeroplane
ax_, ay_ = SIX['att']
ATT_R = 0.033
def ball_fn(u, v):
    lon = (u - 0.5) * math.pi * 1.4                  # the front of the ball only: 252 degrees of longitude
    lat = (v - 0.5) * math.pi * 0.98
    x = ATT_R * np.cos(lat) * np.sin(lon); y = ATT_R * np.sin(lat); z = ATT_R * np.cos(lat) * np.cos(lon)
    return -(x + ax_), (z * 0.6 + FZ - 0.02), (y + ay_)
ball = kit.surface('att_ball', ball_fn, 16, 12, mat=dial_mat, uv_scale=(1, 1))
face_dir(ball, (0, 0, 1))
uvl = ball.data.uv_layers.active.data
for li in range(len(uvl)):
    u, v = uvl[li].uv
    uvl[li].uv = auv('att', 0.5 + (u - 0.5) * 0.7 * 1.4 / 1.0 * 0.714, v)
mask_v, mask_f, mask_uv = [], [], []
nseg = 28
for k in range(nseg):
    a = k / nseg * TAU
    for rr in (ATT_R * 0.80, INSTR_R * 0.97):
        mask_v.append((ax_ + rr * math.cos(a), ay_ + rr * math.sin(a), FZ + 0.004))
for k in range(nseg):
    k2 = (k + 1) % nseg
    f = (2 * k, 2 * k + 1, 2 * k2 + 1, 2 * k2)
    mask_f.append(f)
    for idx in f:
        a = (idx // 2) / nseg * TAU; rr = (ATT_R * 0.80 if idx % 2 == 0 else INSTR_R * 0.97) / INSTR_R
        mask_uv.append(auv('attm', 0.5 + 0.5 * rr * math.cos(a), 0.5 + 0.5 * rr * math.sin(a)))
att_mask = gmesh('att_mask', mask_v, mask_f, dial_mat, mask_uv, smooth=0)
if att_mask.data.polygons[0].normal.y < 0:
    for p in att_mask.data.polygons:
        p.flip()
orange = kit.paint('symbol_orange2', '#e8791d', gloss=0.4, cast_shadow=False)
att_plane = [kit.box('att_wing_l', (0.016, 0.003, 0.003), B((ax_ - 0.012, ay_, FZ + 0.012)), mat=orange), kit.box('att_wing_r', (0.016, 0.003, 0.003), B((ax_ + 0.012, ay_, FZ + 0.012)), mat=orange),
             kit.sphere('att_dot', 0.0025, B((ax_, ay_, FZ + 0.012)), mat=orange, segments=8, rings=4),
             kit.box('att_stem', (0.003, 0.003, 0.014), B((ax_, ay_ - 0.008, FZ + 0.01)), mat=orange)]
instr += [att_mask] + att_plane
# turn coordinator: a small aeroplane that banks; the ball in its glass tube
tx_, ty_ = SIX['tc']
tc_plane = [kit.box('tc_wings', (0.050, 0.003, 0.0035), B((tx_, ty_ + 0.004, FZ + 0.008)), mat=knob_wht, bevel=0.0012),
            kit.sphere('tc_body', 0.005, B((tx_, ty_ + 0.004, FZ + 0.008)), mat=knob_wht, segments=8, rings=5),
            kit.box('tc_fin', (0.0025, 0.009, 0.003), B((tx_, ty_ + 0.010, FZ + 0.008)), mat=knob_wht)]
instr.append(kit.sphere('tc_ball', 0.0045, B((tx_, ty_ - 0.022, FZ + 0.006)), mat=black, segments=8, rings=5))
# needles
NEEDLES = {'asi': (SIX['asi'], INSTR_R), 'alt': (SIX['alt'], INSTR_R), 'vsi': (SIX['vsi'], INSTR_R), 'rpm': (SMALL['rpm'][:2], SMALL['rpm'][2]),
           'oilt': ((SMALL['oil'][0] - 0.009, SMALL['oil'][1]), SMALL['oil'][2] * 0.85), 'oilp': ((SMALL['oil'][0] + 0.009, SMALL['oil'][1]), SMALL['oil'][2] * 0.85),
           'fuel_l': ((SMALL['fuel'][0] - 0.009, SMALL['fuel'][1]), SMALL['fuel'][2] * 0.85), 'fuel_r': ((SMALL['fuel'][0] + 0.009, SMALL['fuel'][1]), SMALL['fuel'][2] * 0.85)}
for key, ((x, y), r) in NEEDLES.items():
    needles[key] = needle('needle_' + key, (x, y, FZ + 0.004), r)
needles['alt2'] = needle('needle_alt2', (SIX['alt'][0], SIX['alt'][1], FZ + 0.003), INSTR_R * 0.62, w=0.0038, back=0.1)
instr += needle('vor_needle', (SMALL['vor'][0], SMALL['vor'][1], FZ + 0.004), SMALL['vor'][2] * 0.9)
instr += needle('clock_hand', (SMALL['clock'][0], SMALL['clock'][1], FZ + 0.004), SMALL['clock'][2] * 0.9)
# magnetic compass at the top of the windscreen
instr.append(kit.box('compass_body', (0.07, 0.06, 0.06), B((0.0, 1.875, 0.685)), mat=black, bevel=0.012))
instr.append(kit.box('compass_window', (0.045, 0.004, 0.03), B((0.0, 1.87, 0.716)), mat=dial_mat))
# radio stack in the middle of the panel
RX = 0.07
for k, y in enumerate((1.405, 1.335, 1.265, 1.195)):
    instr.append(kit.box('radio_%d' % k, (0.165, 0.012, 0.058), B((RX, y, PNL_Z + 0.006)), mat=black, bevel=0.003))
    rv = [(RX - 0.05, y - 0.012, PNL_Z + 0.0125), (RX + 0.05, y - 0.012, PNL_Z + 0.0125), (RX + 0.05, y + 0.012, PNL_Z + 0.0125), (RX - 0.05, y + 0.012, PNL_Z + 0.0125)]
    v0 = 1 - (3 + (k + 0.1) / 4) / AT_R; v1 = 1 - (3 + (k + 0.9) / 4) / AT_R
    disp = gmesh('radio_disp_%d' % k, rv, [(0, 1, 2, 3)], dial_mat, [(0.0, v1), (0.75, v1), (0.75, v0), (0.0, v0)], smooth=0)
    if disp.data.polygons[0].normal.y < 0:
        disp.data.polygons[0].flip()
    instr.append(disp)
    for sx in (-0.068, 0.068):
        instr.append(kit.cylinder('radio_knob_%d_%d' % (k, sx > 0), 0.010, 0.012, B((RX + sx, y - 0.004, PNL_Z + 0.018)), mat=knob_blk, verts=12, axis='y', bevel=0.002))
        instr.append(kit.cylinder('radio_knob2_%d_%d' % (k, sx > 0), 0.006, 0.010, B((RX + sx, y - 0.004, PNL_Z + 0.027)), mat=knob_blk, verts=10, axis='y', bevel=0.002))
# switches, the key, the circuit breakers, the glovebox, placards
for k in range(5):
    instr.append(kit.box('rocker_%d' % k, (0.014, 0.024, 0.012), B((-0.50 + k * 0.03, 1.075, PNL_Z + 0.012)), mat=knob_red if k < 2 else knob_blk, bevel=0.003))
instr.append(kit.cylinder('mag_switch', 0.018, 0.012, B((-0.36, 1.075, PNL_Z + 0.012)), mat=chrome, verts=14, axis='y', bevel=0.003))
for k in range(8):
    instr.append(kit.cylinder('breaker_%d' % k, 0.005, 0.01, B((0.22 + k * 0.026, 1.06, PNL_Z + 0.012)), mat=knob_blk, verts=8, axis='y'))
instr.append(kit.box('glovebox', (0.22, 0.012, 0.10), B((0.38, 1.15, PNL_Z + 0.007)), mat=panel_paint, bevel=0.006))
instr.append(kit.box('glovebox_latch', (0.03, 0.01, 0.012), B((0.38, 1.19, PNL_Z + 0.015)), mat=chrome, bevel=0.003))
# engine controls: throttle and mixture are push-pull knobs on shafts; carb heat; the flap switch and its indicator
THR_P = (-0.03, 1.035, PNL_Z + 0.012)
MIX_P = (0.07, 1.035, PNL_Z + 0.012)
thr_objs = [kit.cylinder('throttle_shaft', 0.0045, 0.11, B((THR_P[0], THR_P[1], THR_P[2] + 0.045)), mat=chrome, verts=8, axis='y'),
            kit.cylinder('throttle_knob', 0.017, 0.028, B((THR_P[0], THR_P[1], THR_P[2] + 0.095)), mat=knob_blk, verts=16, axis='y', bevel=0.007)]
mix_objs = [kit.cylinder('mixture_shaft', 0.0040, 0.10, B((MIX_P[0], MIX_P[1], MIX_P[2] + 0.04)), mat=chrome, verts=8, axis='y'),
            kit.cylinder('mixture_knob', 0.014, 0.022, B((MIX_P[0], MIX_P[1], MIX_P[2] + 0.085)), mat=knob_red, verts=14, axis='y', bevel=0.005)]
instr.append(kit.cylinder('carb_heat', 0.012, 0.02, B((-0.11, 1.035, PNL_Z + 0.03)), mat=knob_blk, verts=12, axis='y', bevel=0.004))
FLAP_P = (0.20, 1.105, PNL_Z + 0.012)
flap_lever = [kit.box('flap_slot', (0.012, 0.006, 0.08), B((FLAP_P[0], FLAP_P[1], PNL_Z + 0.004)), mat=black_matte),
              kit.tube('flap_arm', Bs([FLAP_P, (FLAP_P[0], FLAP_P[1], FLAP_P[2] + 0.035)]), 0.003, mat=chrome, verts=6),
              kit.box('flap_handle', (0.034, 0.012, 0.014), B((FLAP_P[0], FLAP_P[1], FLAP_P[2] + 0.04)), mat=knob_wht, bevel=0.004)]
for k in range(4):
    instr.append(kit.box('flap_mark_%d' % k, (0.012, 0.001, 0.002), B((FLAP_P[0] + 0.016, FLAP_P[1] + 0.03 - k * 0.02, PNL_Z + 0.008)), mat=knob_wht))
TRIM_P = (0.04, FLOOR + 0.20, PNL_Z + 0.18)
trim_objs = [kit.cylinder('trim_wheel', 0.065, 0.018, B(TRIM_P), mat=knob_blk, verts=24, axis='x', bevel=0.004)]
for k in range(12):
    a = k / 12 * TAU
    trim_objs.append(kit.box('trim_rib_%d' % k, (0.02, 0.006, 0.006), B((TRIM_P[0], TRIM_P[1] + 0.066 * math.sin(a), TRIM_P[2] + 0.066 * math.cos(a))), rot=(-a, 0, 0), mat=knob_blk))
instr.append(kit.box('trim_slot', (0.03, 0.18, 0.10), B((TRIM_P[0], TRIM_P[1] - 0.02, TRIM_P[2] - 0.02)), mat=panel_paint, bevel=0.01))

# the control wheels on their columns
yokes = {}
for s in (1, -1):
    x = s * 0.27
    col = (x, 1.16, PNL_Z)
    hubp = (x, 1.16, PNL_Z + 0.30)
    yk = [kit.tube('yoke_column_%d' % s, Bs([(x, 1.16, PNL_Z - 0.05), hubp]), 0.016, mat=chrome, verts=10),
          kit.box('yoke_hub_%d' % s, (0.12, 0.06, 0.07), B((x, 1.16, PNL_Z + 0.31)), mat=yoke_mat, bevel=0.02)]
    for k in (1, -1):
        yk.append(kit.tube('yoke_arm_%d_%d' % (s, k), Bs([(x + k * 0.05, 1.16, PNL_Z + 0.315), (x + k * 0.12, 1.13, PNL_Z + 0.33), (x + k * 0.17, 1.12, PNL_Z + 0.33), (x + k * 0.185, 1.16, PNL_Z + 0.33), (x + k * 0.18, 1.24, PNL_Z + 0.33)]), 0.016, mat=yoke_mat, verts=10, smooth=3))
        yk.append(kit.tube('yoke_grip_%d_%d' % (s, k), Bs([(x + k * 0.183, 1.17, PNL_Z + 0.33), (x + k * 0.178, 1.245, PNL_Z + 0.33)]), 0.021, mat=yoke_mat, verts=12))
        yk.append(kit.box('yoke_ptt_%d_%d' % (s, k), (0.012, 0.012, 0.012), B((x + k * 0.176, 1.252, PNL_Z + 0.318)), mat=knob_red if k < 0 else knob_blk, bevel=0.003))
    yk.append(kit.cylinder('yoke_boot_%d' % s, 0.026, 0.03, B((x, 1.16, PNL_Z + 0.01)), mat=black_matte, verts=12, axis='y', bevel=0.005))
    yokes[s] = yk

# rudder pedals with toe brakes: the left pedals of both seats move together, so do the right ones
pedals = {1: [], -1: []}
for seat in (-0.27, 0.27):
    for k in (1, -1):
        px = seat + k * 0.085
        pedals[k].append(kit.tube('pedal_arm_%d_%d' % (int(seat * 100), k), Bs([(px, FLOOR + 0.40, 0.14), (px, FLOOR + 0.18, 0.25)]), 0.008, mat=steel_dk, verts=6))
        pedals[k].append(kit.box('pedal_%d_%d' % (int(seat * 100), k), (0.075, 0.016, 0.14), B((px, FLOOR + 0.17, 0.26)), rot=(-0.95, 0, 0), mat=alu_dull, bevel=0.006))
        for r in range(4):
            pedals[k].append(kit.box('pedal_rib_%d_%d_%d' % (int(seat * 100), k, r), (0.065, 0.004, 0.004), B((px, FLOOR + 0.13 + r * 0.03, 0.24 + r * 0.022)), rot=(-0.95, 0, 0), mat=black))

# seats: the front ones on rails, the bench behind; pleated cloth with vinyl sides, belts
seats = []
def seat(name, x, z0, w, depth, h_cush, back_h, tilt, bench=False):
    out = []
    cz = z0 + depth / 2
    out.append(kit.box(name + '_base', (w - 0.06, depth - 0.08, 0.16), B((x, FLOOR + 0.10, cz)), mat=panel_paint, bevel=0.01))
    out.append(kit.box(name + '_cush', (w, depth, h_cush), B((x, FLOOR + 0.20 + h_cush / 2, cz)), mat=vinyl, bevel=0.035, segments=2))
    for k in range(4 if not bench else 6):
        out.append(kit.box(name + '_pleat_%d' % k, (w * 0.62 if not bench else w * 0.36, depth * 0.17, 0.028), B((x if not bench else x + (-1 if k % 2 else 1) * w * 0.22, FLOOR + 0.20 + h_cush + 0.008, z0 + depth * (0.17 + 0.22 * (k // (1 if not bench else 2))))), mat=uph, bevel=0.012))
    bz = z0 + depth + 0.03
    by = FLOOR + 0.20 + h_cush + back_h / 2 - 0.02
    o = kit.box(name + '_back', (w, 0.11, back_h), B((0, 0, 0)), mat=vinyl, bevel=0.035, segments=2)
    o.data.transform(Matrix.Rotation(-tilt, 4, 'X')); o.data.transform(Matrix.Translation(Vector(B((x, by, bz)))))
    out.append(o)
    for k in range(5):
        p = kit.box(name + '_bpleat_%d' % k, (w * 0.62 if not bench else w * 0.80, 0.03, back_h * 0.15), B((0, 0, 0)), mat=uph, bevel=0.012)
        p.data.transform(Matrix.Translation((0, -0.055, -back_h * 0.36 + k * back_h * 0.17)))
        p.data.transform(Matrix.Rotation(-tilt, 4, 'X')); p.data.transform(Matrix.Translation(Vector(B((x, by, bz)))))
        out.append(p)
    return out


for s in (1, -1):
    seats += seat('seat_%d' % s, s * 0.27, 0.98, 0.44, 0.46, 0.10, 0.62, 0.20)
    for k in (1, -1):
        seats.append(kit.box('rail_%d_%d' % (s, k), (0.025, 0.9, 0.02), B((s * 0.27 + k * 0.16, FLOOR + 0.02, 1.20)), mat=alu_dull, bevel=0.004))
seats += seat('bench', 0.0, 1.88, 0.98, 0.46, 0.11, 0.60, 0.22, bench=True)
# belts: lap belts on the seats, shoulder belts from the cabin side above the window line
for s in (1, -1):
    x = s * 0.27
    for k in (1, -1):
        seats.append(kit.strap('lapbelt_%d_%d' % (s, k), Bs([(x + k * 0.23, FLOOR + 0.27, 1.40), (x + k * 0.21, FLOOR + 0.33, 1.32), (x + k * 0.05, FLOOR + 0.335, 1.22)]), 0.045, 0.003, mat=belt, width_axis=(0, 0, 1), smooth=2))
    seats.append(kit.box('buckle_%d' % s, (0.06, 0.04, 0.012), B((x, FLOOR + 0.34, 1.215)), mat=chrome, bevel=0.004))
    seats.append(kit.strap('shoulder_%d' % s, Bs([(s * 0.53, 1.78, 1.58), (x + s * 0.15, 1.66, 1.53), (x, 1.40, 1.48), (x - s * 0.06, FLOOR + 0.36, 1.34)]), 0.045, 0.003, mat=belt, width_axis=(0, 0, 1), smooth=2))
    seats.append(kit.box('belt_reel_%d' % s, (0.03, 0.08, 0.06), B((s * 0.525, 1.80, 1.60)), mat=trim_beige, bevel=0.01))

# door linings: a moulded panel with an armrest and a handle on the inside of each door; the cabin sidewalls behind
for s in (1, -1):
    def lining(gz, gy, s=s):
        return s * (skin_x(gz, gy) - 0.018)
    zs, ys = np.linspace(0.24, 1.42, 10), np.linspace(0.80, 1.27, 5)
    verts = [(float(lining(z, y)), float(y), float(z)) for z in zs for y in ys]
    faces = [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(9) for j in range(4)]
    lp = gmesh('door_lining_%d' % s, verts, faces, trim_beige, [(v[2], v[1]) for f in faces for v in [verts[k] for k in f]], smooth=30)
    face_dir(lp, (-s, 0, 0))
    face_dir(lp, (-s, 0, 0))
    doors[s].append(lp)
    doors[s].append(kit.box('armrest_%d' % s, (0.07, 0.42, 0.06), B((s * (float(skin_x(0.9, 1.10)) - 0.06), 1.10, 0.92)), mat=vinyl, bevel=0.02))
    doors[s].append(kit.box('inner_handle_%d' % s, (0.02, 0.10, 0.02), B((s * (float(skin_x(1.3, 1.18)) - 0.035), 1.18, 1.30)), mat=chrome, bevel=0.006))
    doors[s].append(kit.box('window_crank_%d' % s, (0.03, 0.05, 0.02), B((s * (float(skin_x(0.6, 1.26)) - 0.03), 1.26, 0.6)), mat=chrome, bevel=0.006))
    # rear sidewall panel and a pocket
    zs, ys = np.linspace(1.50, 2.40, 6), np.linspace(0.78, 1.27, 4)
    verts = [(float(s * (skin_x(z, y) - 0.02)), float(y), float(z)) for z in zs for y in ys]
    faces = [(i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j) for i in range(5) for j in range(3)]
    cabin.append(face_dir(gmesh('sidewall_%d' % s, verts, faces, trim_beige, [(v[2], v[1]) for f in faces for v in [verts[k] for k in f]], smooth=30), (-s, 0, 0)))
    # air vent in the upper corner at the wing root, and a sun visor
    cabin.append(kit.cylinder('cabin_vent_%d' % s, 0.03, 0.03, B((s * 0.44, 1.865, 0.78)), mat=trim_beige, verts=14, bevel=0.006))
    cabin.append(kit.cylinder('cabin_vent_tube_%d' % s, 0.018, 0.05, B((s * 0.44, 1.835, 0.78)), mat=black, verts=10, bevel=0.004))
    cabin.append(kit.box('visor_%d' % s, (0.32, 0.012, 0.15), B((s * 0.25, 1.905, 0.86)), rot=(1.50, 0, 0), mat=kit.plastic('visor', '#2e2d26', rough=0.3)))
# the door sill trims
for s in (1, -1):
    cabin.append(kit.box('sill_%d' % s, (0.05, 1.25, 0.012), B((s * 0.50, FLOOR + 0.05, 0.83)), mat=alu_dull, bevel=0.003))

ck_static = [panel] + instr + cabin + seats

# ─────────────────────────────── paint: stripes and registration as thin decals on the skin ───────────────────────────────
DOOR_Z0, DOOR_Z1, DOOR_Y0, DOOR_Y1 = 0.20, 1.46, 0.755, 1.885
def in_door(z, y):
    return DOOR_Z0 + 0.002 < z < DOOR_Z1 - 0.002 and DOOR_Y0 < y < DOOR_Y1


def band_mesh(yfn, lo, hi, z0, z1, n_across=3, step=0.025, extra=()):
    """a band in side view along the curve y = yfn(z): from offset lo(z) to hi(z) (metres, up = +) between z0 and z1"""
    zs = np.unique(np.concatenate([np.arange(z0, z1, step), [z1], [z for z in extra if z0 < z < z1]]))
    verts, faces = [], []
    for z in zs:
        dz = 0.002; sl = (float(yfn(z + dz)) - float(yfn(z - dz))) / (2 * dz)
        n = np.array([-sl, 1.0]) / math.hypot(sl, 1.0)               # the normal in the (z, y) plane, pointing up
        a, b = float(lo(z)), float(hi(z))
        for j in range(n_across + 1):
            o = a + (b - a) * j / n_across
            verts.append((float(z) + n[0] * o, float(yfn(z)) + n[1] * o))
    m = n_across + 1
    for i in range(len(zs) - 1):
        for j in range(n_across):
            faces.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1))
    return verts, faces


def lift(name, verts2d, faces, side, surf, mat, off=0.0018, split_door=False):
    """lift a side-view mesh onto a surface (|x| = surf(z, y)); with split_door the part on the door comes back apart"""
    out = []
    groups = {'body': [], 'door': []}
    for f in faces:
        cz = np.mean([verts2d[k][0] for k in f]); cy = np.mean([verts2d[k][1] for k in f])
        if split_door and (abs(cz - DOOR_Z0) < 0.0021 or abs(cz - DOOR_Z1) < 0.0021) and DOOR_Y0 < cy < DOOR_Y1:
            continue                                                  # the gap round the door
        groups['door' if split_door and in_door(cz, cy) else 'body'].append(f)
    for g, fl in groups.items():
        if not fl:
            out.append(None); continue
        used = sorted({k for f in fl for k in f}); remap = {k: i for i, k in enumerate(used)}
        V = [(side * (float(surf(verts2d[k][0], verts2d[k][1])) + off), verts2d[k][1], verts2d[k][0]) for k in used]
        F = [tuple(remap[k] for k in f) for f in fl]
        o = gmesh(name + ('_door' if g == 'door' else ''), V, F, mat, [(verts2d[k][0], verts2d[k][1]) for f in fl for k in f], smooth=40)
        face_dir(o, (side, 0, 0))
        out.append(o)
    return out


decals, door_decals = [], {1: [], -1: []}
YM = pchip([-0.86, -0.3, 0.4, 1.2, 2.0, 2.6, 3.1, 3.7, 4.3, 4.9], [1.10, 1.06, 1.02, 1.00, 1.00, 1.03, 1.10, 1.21, 1.30, 1.37])
ss = lambda a, b, z: float(smoothstep(a, b, z))
m_lo = lambda z: -(0.012 + 0.075 * ss(-0.8, 1.2, z)) * (1 - ss(3.1, 4.9, z))
m_hi = lambda z: (0.008 + 0.030 * ss(-0.8, 1.2, z)) * (1 - ss(3.9, 4.9, z) ** 0.7)
o_lo = lambda z: m_hi(z) + 0.012
o_hi = lambda z: o_lo(z) + (0.005 + 0.030 * ss(-0.6, 0.8, z)) * (1 - ss(3.3, 4.65, z))
p_lo = lambda z: m_lo(z) - 0.026
p_hi = lambda z: m_lo(z) - 0.016
edges = (DOOR_Z0 - 0.002, DOOR_Z0 + 0.002, DOOR_Z1 - 0.002, DOOR_Z1 + 0.002)
skin = lambda z, y: skin_x(z, y)
for s in (1, -1):
    for nm, lo, hi, z0, z1, mat in (('stripe_m', m_lo, m_hi, -0.86, 4.9, stripe_m), ('stripe_o', o_lo, o_hi, -0.62, 4.65, stripe_o), ('stripe_p', p_lo, p_hi, 0.0, 3.45, stripe_m)):
        V, F = band_mesh(YM, lo, hi, z0, z1, extra=edges)
        body, door = lift('%s_%d' % (nm, s), V, F, s, skin, mat, split_door=True)
        decals.append(body)
        if door is not None:
            door_decals[s].append(door)

# registration: on the rear fuselage below the stripe, and small on the fin
REG = 'N5417K'
def letters_on(name, txt, size, side, zc, yc, surf, mat, off=0.0018, skew=0.0):
    t = text_mesh(name, txt, size, FONT_REG)
    t.data.materials.append(mat)
    P = np.array([v.co[:] for v in t.data.vertices])
    tx, ty = P[:, 0], P[:, 1]
    z = (zc - tx) if side > 0 else (zc + tx)                  # read nose-first on each side: the right side reads towards the nose
    y = yc + ty
    z = z + skew * ty * (-1 if side > 0 else 1)
    x = side * (np.array([float(surf(a, b)) for a, b in zip(z, y)]) + off)
    for v, xx, yy, zz in zip(t.data.vertices, x, y, z):
        v.co = Vector(B((xx, yy, zz)))
    t.data.update()
    face_dir(t, (side, 0, 0))
    return t


def fin_x(z, y):
    le, te = fin_le(y), rud_hinge(y)
    c = te - le; t = min(max((z - le) / c, 0.0), 1.0)
    k = min(1.0, 0.45 / max(c, 0.05)) if y < DORSAL_Y else 1.0
    return float(naca_yt(t, 0.10)) * c * k


for s in (1, -1):
    decals.append(letters_on('reg_%d' % s, REG, 0.20, s, 4.55, 1.10, skin, letters))
    decals.append(letters_on('fin_reg_%d' % s, REG, 0.075, s, 6.33, 2.02, fin_x, letters))
# the fin stripe: a maroon and an orange line rising across the fin, carried on over the rudder
FIN_SY = lambda z: 2.30 + (z - 6.0) * 0.18
fin_stripes, rud_stripes = [], []
def rud_x(z, y):
    h0 = rud_hinge(min(y, FIN_TOP)) + 0.012
    q = max(0.0, (y - 2.40) / (2.665 - 2.40))
    te = rud_te(y) - (rud_te(y) - h0 - 0.04) * (1 - math.sqrt(max(0.0, 1 - q * q)))
    t = min(max((z - h0) / (te - h0), 0.0), 1.0)
    return float(naca_yt(t, 0.08)) * (te - h0) * 0.85 * (1 - 0.6 * q ** 2)


for s in (1, -1):
    for nm, lo, hi, mat in (('fs_m', -0.022, 0.012, stripe_m), ('fs_o', 0.022, 0.036, stripe_o)):
        z0 = fin_le(FIN_SY(5.9)) + 0.03
        hz = rud_hinge(FIN_SY(6.8))
        V, F = band_mesh(FIN_SY, lambda z, lo=lo: lo, lambda z, hi=hi: hi, z0, hz - 0.004, step=0.03)
        fin_stripes.append(lift('%s_fin_%d' % (nm, s), V, F, s, fin_x, mat, off=0.0012)[0])
        V, F = band_mesh(FIN_SY, lambda z, lo=lo: lo, lambda z, hi=hi: hi, hz + 0.016, rud_te(FIN_SY(7.2)) - 0.015, step=0.03)
        rud_stripes.append(lift('%s_rud_%d' % (nm, s), V, F, s, rud_x, mat, off=0.0012)[0])
decals += fin_stripes
rudder_objs += rud_stripes


# ─────────────────────────────── UVs, colour and wear ───────────────────────────────
for o in kit.export_objects():
    if not o.data.uv_layers:
        kit.uv_box(o)
G = lambda P: (-P[:, 0], P[:, 2], P[:, 1])        # Blender corner positions -> game x, y, z
skin_objs = [shell] + [o for o in doors[1] + doors[-1] if o.name.startswith('door_skin')]
airframe = skin_objs + wing_fixed + wing_out[1] + wing_out[-1] + list(ail.values()) + list(flaps.values()) + tail_fixed + elev + [tab, rudder] + struts
kit.vary(airframe, value=0.025, hue=0.006, noise=0.03, scale=0.9, seed=3)
# panel seams: the cowl joint, the fuselage frames behind the cabin and the wing skins get a faint line of grime
SEAMS_Z = (0.0, 3.25, 4.05, 4.85, 5.65)
def seams(P, N):
    gx, gy, gz = G(P)
    m = np.zeros(len(P))
    for zs in SEAMS_Z:
        m = np.maximum(m, np.exp(-((gz - zs) / 0.006) ** 2))
    return m * 0.55
kit.coat(skin_objs, seams, color='#9b968a', rough=0.5)
def wing_seams(P, N):
    gx, gy, gz = G(P)
    ax = np.abs(gx)
    m = np.zeros(len(P))
    for xs in (0.56, 1.30, 2.05, 2.80, 3.55, 4.30, 5.05):
        m = np.maximum(m, np.exp(-((ax - xs) / 0.008) ** 2))
    return m * 0.4
kit.coat(wing_fixed + wing_out[1] + wing_out[-1], wing_seams, color='#a6a196', rough=0.5)
# exhaust soot from the tailpipe under the right side, swept back along the belly
def soot(P, N):
    gx, gy, gz = G(P)
    along = np.clip(1 - (gz + 0.2) / 2.4, 0, 1) * (gz > -0.35)
    low = np.clip((0.95 - gy) / 0.25, 0, 1)
    side = np.clip(0.5 + gx * 2.2, 0, 1)
    streak = kit.noise3(np.stack([gx * 9, gy * 9, gz * 0.5], 1), 1.0, 2, 8)
    return np.clip(along * low * side * (0.35 + 0.9 * streak), 0, 0.85)
kit.coat(skin_objs, soot, color='#3d3832', rough=0.55)
# an oil streak down the middle of the belly from the cowl
def oil(P, N):
    gx, gy, gz = G(P)
    along = np.clip(1 - (gz + 0.6) / 3.6, 0, 1) * (gz > -0.75)
    mid = np.exp(-(gx / 0.12) ** 2) * np.clip((0.78 - gy) / 0.1, 0, 1)
    streak = kit.noise3(np.stack([gx * 20, gy * 10, gz * 0.4], 1), 1.0, 2, 9)
    return np.clip(along * mid * (0.2 + 0.9 * streak), 0, 0.8)
kit.coat(skin_objs, oil, color='#2d261c', rough=0.2)
# scuffs: round the door handles and along the bottom of the doors, the step pads, the wing tops by the fuel caps
def scuff(P, N):
    gx, gy, gz = G(P)
    near_handle = np.exp(-(((gz - 1.28) / 0.12) ** 2 + ((gy - 1.20) / 0.08) ** 2))
    sill = np.exp(-((gy - 0.80) / 0.06) ** 2) * (gz > 0.2) * (gz < 1.46)
    return np.clip((near_handle + 0.6 * sill) * (kit.noise3(P, 0.05, 3, 12) - 0.25) * 1.8, 0, 0.8)
kit.coat(skin_objs, scuff, color='#b5b0a5', rough=0.55)
def fuel_scuff(P, N):
    gx, gy, gz = G(P)
    m = np.exp(-(((np.abs(gx) - 1.05) / 0.35) ** 2 + ((gz - 1.25) / 0.45) ** 2)) * (N[:, 2] > 0.5)
    return np.clip(m * (kit.noise3(P, 0.06, 3, 13) - 0.2) * 1.6, 0, 0.7)
kit.coat(wing_fixed, fuel_scuff, color='#a9a59b', rough=0.6)
kit.coat([o for o in gear_fixed if 'step' in o.name], lambda P, N: (N[:, 2] > 0.4) * kit.noise3(P, 0.03, 3, 14), color='#6e6e6a', rough=0.7, metal=0.3)
# the leading edges: a faint film of salt and insects; the undersides a little grimy
kit.coat(wing_fixed + wing_out[1] + wing_out[-1] + tail_fixed, lambda P, N: np.clip(-N[:, 1] - 0.6, 0, 1) * 0.6 * kit.noise3(P, 0.15, 3, 15), color='#cdc6b3', rough=0.6)
kit.coat(skin_objs + wing_fixed + gear_fixed, lambda P, N: np.clip(-N[:, 2] - 0.3, 0, 1) * 0.5 * kit.noise3(P, 0.4, 3, 16), color='#c9c2b2', rough=0.5)
# tyres dusty at the bottom, brake dust on the hubs, chipped paint on the gear legs
all_wheels = [o for ob in wheels.values() for o in ob] + nosewheel
kit.gradient(all_wheels, 'z', 0.0, 0.25, color_lo='#c8b9a0', color_hi='#ffffff')
kit.coat([o for o in all_wheels if 'hub' in o.name], lambda P, N: kit.noise3(P, 0.03, 2, 17) * 0.6, color='#4a4540', rough=0.7, metal=0.3)
kit.wear([o for o in gear_fixed if 'leg' in o.name], amount=0.45, color=kit.linear(0.5, 0.5, 0.5), rough=0.4, metal=1.0)
# the propeller: painted tips (white with a red band) and wear on the leading edges
def tips(P, N, a, b):
    gx, gy, gz = G(P)
    r = np.hypot(gx - HUB[0], gy - HUB[1])
    return ((r > a) & (r <= b)).astype(np.float64)
kit.coat(blades, lambda P, N: tips(P, N, PROP_R - 0.10, PROP_R + 0.1), color='#e9e7e0', rough=0.4, metal=0.0)
kit.coat(blades, lambda P, N: tips(P, N, PROP_R - 0.14, PROP_R - 0.10), color='#b81c1c', rough=0.4, metal=0.0)
# the cabin: well used. Seat cushions sat shiny on the front edges, carpet scuffed under the pedals, the yoke grips polished
kit.vary(seats + cabin, value=0.05, hue=0.01, seed=6)
kit.coat([o for o in cabin if o.name == 'floor'], lambda P, N: np.exp(-((P[:, 1] - 0.55) / 0.25) ** 2) * kit.noise3(P, 0.08, 3, 18) * 0.8, color='#6b6156', rough=0.95)
kit.wear([o for ob in yokes.values() for o in ob if 'grip' in o.name] + [o for ob in pedals.values() for o in ob if o.name.startswith('pedal_')], amount=0.6, lighten=0.3)
# letters and stripes: a touch of weathering so they sit in the paint
kit.vary(decals + rud_stripes + [o for d in door_decals.values() for o in d], value=0.03, noise=0.04, scale=0.6, seed=7)
small = ([o for o in instr if any(k in o.name for k in ('needle', 'knob', 'rocker', 'breaker', 'rib', 'mark', 'hand', 'latch', 'att_', 'tc_', 'hdg_', 'lubber', 'mag'))] +
         [o for ob in needles.values() for o in ob] + [o for ob in wheels.values() for o in ob if 'bolt' in o.name] + [o for o in nosewheel if 'bolt' in o.name] +
         [o for o in gear_fixed if 'rib' in o.name] + [o for ob in pedals.values() for o in ob if 'rib' in o.name] + [o for o in trim_objs if 'rib' in o.name] +
         [o for o in seats if 'buckle' in o.name] + flap_lever[1:] + thr_objs[:1] + mix_objs[:1])
kit.detail_only(small, upto=0)
kit.detail_only([o for o in ck_static if o not in small and (o.name.startswith(('bezel', 'face_', 'radio', 'compass', 'glove', 'trim_slot', 'flap_slot', 'carb_heat', 'pleat')) or '_pleat' in o.name or '_bpleat' in o.name or 'belt' in o.name)], upto=1)

# the cabin's insides exist only at full detail: beyond 24 m nobody sees them through the tinted glass (fewer draw calls)
kit.detail_only([o for o in ck_static if o.data.polygons], upto=0)

# ─────────────────────────────── moving parts ───────────────────────────────
def hinge_rot(side, x0, x1, y0, y1):
    """rotation (Blender Euler) that lines a part's x axis up with a hinge running from (x0, y0) to (x1, y1) along |x|"""
    return (0.0, side * math.atan2(y1 - y0, x1 - x0), 0.0)


p_prop = kit.part('prop', prop_objs, pivot=B(HUB))
p_wing, p_stub = {}, {}
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    outer_objs = wing_out[s] + nav[s] + (pitot if s < 0 else [])
    p_wing[s] = kit.part('wing_' + sd, outer_objs, pivot=B((s * BRK, w_y(BRK), w_le(BRK) + 0.5 * w_c(BRK))))
    ta0, ta1 = t_at(X_AIL0, Z_AIL + 0.008), t_at(X_AIL1, Z_AIL + 0.008)
    h0 = w_pt(s, X_AIL0, ta0, float(naca_yc(ta0, 0.02, 0.4)) - 0.25 * float(naca_yt(ta0, 0.12)))
    h1 = w_pt(s, X_AIL1, ta1, float(naca_yc(ta1, 0.02, 0.4)) - 0.25 * float(naca_yt(ta1, 0.12)))
    kit.part('aileron_' + sd, [ail[s]], pivot=B(tuple(h0)), rot=hinge_rot(s, X_AIL0, X_AIL1, h0[1], h1[1]), parent_part=p_wing[s])
    tf0, tf1 = t_at(X_FLAP0, Z_FLAP + 0.012), t_at(X_FLAP1, Z_FLAP + 0.012)
    f0 = w_pt(s, X_FLAP0, tf0, float(naca_yc(tf0, 0.02, 0.4))); f1 = w_pt(s, X_FLAP1, tf1, float(naca_yc(tf1, 0.02, 0.4)))
    kit.part('flap_' + sd, [flaps[s]], pivot=B(tuple(f0)), rot=hinge_rot(s, X_FLAP0, X_FLAP1, f0[1], f1[1]))
    p_stub[s] = kit.part('stub_' + sd, stubs[s], pivot=B((s * BRK, w_y(BRK), w_le(BRK) + 0.5 * w_c(BRK))))
p_elev = kit.part('elevator', elev[:2] + elev[2:], pivot=B((0, ST_Y, EL_HINGE + 0.018)))
kit.part('trim_tab', [tab], pivot=B((TAB[0], ST_Y, TAB[2] + 0.006)), parent_part=p_elev)
kit.part('rudder', rudder_objs, pivot=B((0, 1.15, RUD_H0 + 0.012)), rot=(-math.atan2(RUD_H1 - RUD_H0, FIN_TOP - 1.15), 0, 0))
tilt = math.atan2(ax1[2] - ax0[2], ax0[1] - ax1[1])
p_ns = kit.part('nose_steer', nose_steer, pivot=B(tuple(ax0)), rot=(tilt, 0, 0))
kit.part('nosewheel', nosewheel, pivot=B((0, NW_Y, NW_Z)), parent_part=p_ns)
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    kit.part('wheel_' + sd, wheels['wheel_' + sd], pivot=B((s * WH_X, WH_Y, WH_Z)))
door_l = doors[-1] + door_bits[-1] + door_decals[-1]
DOOR_HINGE = (-(float(skin_x(0.205, 1.1)) + 0.012), 1.10, 0.205)
kit.part('door_l', door_l, pivot=B(DOOR_HINGE))
for s in (1, -1):
    kit.part('yoke_' + ('r' if s > 0 else 'l'), yokes[s], pivot=B((s * 0.27, 1.16, PNL_Z)))
kit.part('pedal_l', pedals[-1], pivot=B((-0.27, FLOOR + 0.2, 0.25)))
kit.part('pedal_r', pedals[1], pivot=B((0.27, FLOOR + 0.2, 0.25)))
kit.part('throttle', thr_objs, pivot=B(THR_P))
kit.part('mixture', mix_objs, pivot=B(MIX_P))
kit.part('flap_lever', flap_lever[1:], pivot=B((FLAP_P[0], FLAP_P[1], PNL_Z - 0.03)))
kit.part('trim_wheel', trim_objs, pivot=B(TRIM_P))
for key, ((x, y), r) in NEEDLES.items():
    kit.part('needle_' + key, needles[key], pivot=B((x, y, FZ + 0.004)))
kit.part('needle_alt2', needles['alt2'], pivot=B((SIX['alt'][0], SIX['alt'][1], FZ + 0.003)))
p_att = kit.part('att_roll', [], pivot=B((ax_, ay_, FZ - 0.02)))
kit.part('att_pitch', [ball], pivot=B((ax_, ay_, FZ - 0.02)), parent_part=p_att)
kit.part('hdg_card', [hdg_card], pivot=B((hx, hy, FZ + 0.002)))
kit.part('tc_plane', tc_plane, pivot=B((tx_, ty_ + 0.004, FZ + 0.008)))

# ─────────────────────────────── shade ───────────────────────────────
stub_objs = [o for st in stubs.values() for o in st]
if os.environ.get('BP_TRIS'):
    import re, collections
    agg = collections.Counter()
    for o in kit.export_objects():
        agg[re.sub(r'[._]?\d+$', '', o.name)] += kit.tri_count([o])
    for k, v in agg.most_common(45):
        print('TRIS %6d %s' % (v, k))
    print('TRIS total', sum(agg.values()))
    if os.environ.get('BP_TRIS') == 'only':
        sys.exit(0)
see_through = set(glass_objs + [door_glass[1], door_glass[-1]])
bake = [o for o in kit.export_objects() if o not in see_through and o not in stub_objs]
kit.bake_ao(bake, distance=0.55, ground=0.0, samples=10 if QUICK else 22, refine=0.0 if QUICK else 0.08, strength=0.85)
kit.bake_ao(stub_objs, distance=0.3, samples=8)
kit.bake_ao(list(see_through), distance=0.2, samples=4, strength=0.0)
kit.dirt([o for o in gear_fixed + nose_fixed + nose_steer if o.data.polygons], amount=0.35)
kit.ground_shadow([o for o in kit.export_objects() if o not in see_through], z=0.0, reach=2.4, strength=0.8)

# ─────────────────────────────── anchors and export ───────────────────────────────
kit.anchor('eye', B(EYE))
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    kit.anchor('wheel_' + sd, B((s * WH_X, 0.0, WH_Z)))
    kit.anchor('tip_' + sd, B((s * X_TIP, w_y(X_TIP) - 0.05, w_le(X_TIP) + 0.4 * TIP_C)))
    kit.anchor('stubtip_' + sd, B((s * (BRK + 0.12), w_y(BRK) - 0.04, w_le(BRK) + 0.4 * w_c(BRK))))
kit.anchor('nose', B((0.0, 0.0, NW_Z)))
kit.anchor('hub', B(HUB))
kit.anchor('exhaust', B((0.2, 0.70, -0.20)))
kit.anchor('door_l', B((-1.0, 0.0, 0.85)))

AREA = 2 * (X_KINK * 1.636 + (X_TIP - X_KINK) * (1.636 + TIP_C) / 2)
meta = dict(kind='vehicle', com=[0.0, 1.12, 1.00],
            gear=dict(main=[WH_X, WH_Y, WH_Z], main_r=WH_R, nose=[0.0, NW_Y, NW_Z], nose_r=NW_R),
            wing=dict(span=X_TIP, y=Y_LE0, le=W_LE0, chord=1.636, tip_chord=TIP_C, te=W_TE, kink=X_KINK, dihedral=round(DIH, 4), brk=BRK, area=round(AREA, 2),
                      flap=[X_FLAP0, X_FLAP1], aileron=[X_AIL0, X_AIL1], strut=X_STRUT),
            tail=dict(stab_y=ST_Y, stab_span=ST_SPAN, fin_top=FIN_TOP, z=6.6),
            prop=dict(y=HUB[1], z=HUB[2], r=PROP_R), flaps=dict(deg=[0, 10, 20, 30], slide=[0, -0.13, 0.20]),
            body=dict(nose=-1.157, tail=7.26, top=1.94, bottom=0.605, half_width=0.555, floor=FLOOR),
            registration=REG)
stats = kit.export_bpk('c172', lods=[(0.4, 24), (0.13, 70)], meta=meta, ao=False)
print('wing area %.2f m2' % AREA)

if '--no-preview' not in sys.argv:
    views = ('hero', 'side') if QUICK else ('hero', 'hero_back', 'side', 'top', 'front', 'low')
    kit.preview('c172', views=views, size=(640, 420) if QUICK else (800, 560), samples=10 if QUICK else 20, ground=0.0,
                extra=() if QUICK else ('ao', 'wire'),
                closeups=None if QUICK else {'nose': (B((0, 1.0, -0.6)), 0.8, 35, 8), 'gear': (B((-1.2, 0.35, 1.4)), 0.6, 60, 5),
                                             'tail': (B((0, 1.8, 6.4)), 1.1, 110, 10), 'tip': (B((-5.2, 2.0, 1.6)), 0.8, 30, 15)})

# ─────────────────────────────── the debris of a broken wing: c172_bits ───────────────────────────────
kit.reset()
skin_ds = kit.material('bits_skin', WHITE, rough=0.4, double_sided=True)
alu_ds = kit.material('bits_alu', '#c2c4c4', rough=0.45, metal=0.85, double_sided=True)
rnd = np.random.default_rng(11)


def ragged(o, amount, axis_fn):
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        if v.is_boundary:
            v.co += Vector(axis_fn(v.co)) * float(rnd.uniform(-amount, amount))
    bm.to_mesh(o.data); bm.free(); o.data.update()


def crumple(o, amount, scale=0.15):
    P = np.array([v.co[:] for v in o.data.vertices])
    n = np.stack([kit.noise3(P, scale, 2, 21 + k) - 0.5 for k in range(3)], 1)
    for v, d in zip(o.data.vertices, n):
        v.co += Vector(d * amount)
    o.data.update()


def chunk(name, span=0.9, t0=0.08, t1=0.62, c=1.5, th=0.12):
    loop = af_loop(0, 1, 12)
    up = [(t, h) for t, h in loop[:12] if t0 <= t <= t1][::-1]
    lo = [(t, h) for t, h in loop[12:] if t0 <= t <= t1]
    objs = []
    for nm, pts in (('u', up), ('l', lo)):
        def fn(u, v, pts=pts):
            T = np.interp(v, np.linspace(0, 1, len(pts)), [p[0] for p in pts]); Hh = np.interp(v, np.linspace(0, 1, len(pts)), [p[1] for p in pts])
            return (u - 0.5) * span, (T - (t0 + t1) / 2) * c, Hh * c
        sh = kit.surface(name + '_' + nm, fn, 10, 8, mat=skin_ds)
        ragged(sh, 0.05, lambda co: (1.0, 0.5, 0.0))
        crumple(sh, 0.05)
        objs.append(sh)
    rib = kit.box(name + '_rib', (0.002, (t1 - t0) * c * 0.9, 0.12), (rnd.uniform(-0.2, 0.2) * span, 0, 0.0), mat=alu_ds)
    objs.append(rib)
    return objs


panel = chunk('panel')
spar_o = kit.surface('spar_bit', lambda u, v: ((u - 0.5) * 0.9, 0.025 * np.cos(v * math.pi) * (v > 0.2) * (v < 0.8) + 0.03 * ((v <= 0.2) * 1 - (v >= 0.8) * 1), (v - 0.5) * 0.12), 12, 6, mat=alu_ds)
crumple(spar_o, 0.04, 0.2)
def shredfn(u, v):
    return (u - 0.5) * 0.45, (v - 0.5) * 0.35 + 0.03 * np.sin(u * 7), 0.07 * np.sin(u * 3.0) * np.cos(v * 2.5) + 0.05 * (u - 0.5) ** 2
shred = kit.surface('shred_skin', shredfn, 7, 6, mat=skin_ds)
ragged(shred, 0.05, lambda co: (0.7, 0.7, 0.1)); crumple(shred, 0.03)
def tipfn(u, v):
    a = v * TAU
    q = u
    e = 1 - np.sqrt(np.clip(1 - q * q, 0, 1))
    c = 1.12 * (1 - e * 0.6) + 0.05
    t = 0.5 - 0.5 * np.cos(a)
    yt = 5 * 0.12 * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4) * np.sign(np.sin(a) + 1e-9) * (1 - 0.8 * q ** 2)
    return q * 0.18, 0.3 * 1.12 * e + t * c - 0.6, yt * c - 0.04 * q
tipo = kit.surface('tip_skin', tipfn, 5, 20, mat=skin_ds, closed_v=True)
ragged(tipo, 0.04, lambda co: (1.0, 0.2, 0.2))
for o in kit.export_objects():
    if not o.data.uv_layers:
        kit.uv_box(o)
skins = [o for o in kit.export_objects() if o.data.materials[0] == skin_ds]
kit.vary(skins, value=0.04, seed=2)
kit.coat(skins, lambda P, N: kit.noise3(P, 0.1, 3, 3) * 0.6, color='#9a978e', rough=0.6)       # scrapes and dirt
kit.part('panel', panel, pivot=(0, 0, 0))
kit.part('tip', [tipo], pivot=(0.1, 0, 0))
kit.part('spar', [spar_o], pivot=(0, 0, 0))
kit.part('shred', [shred], pivot=(0, 0, 0))
kit.export_bpk('c172_bits', ao=dict(distance=0.15, samples=8), meta=dict(kind='debris'))
