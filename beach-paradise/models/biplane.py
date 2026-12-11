"""The old biplane of the beach (src/53-plane.js): a 1930s open-cockpit sport biplane in the manner of a Bucker
Jungmann or a small Stearman, single seat, with a seven-cylinder radial engine.

Construction, front to back: a laminated mahogany two-blade propeller with brass leading-edge sheaths and a
steel hub; a seven-cylinder radial (black finned barrels, silver finned heads, rocker boxes, pushrod tubes, intake
pipes, short exhaust stubs) inside a polished Townend ring; louvred aluminium nose panels; a welded-tube fuselage
covered in doped fabric (the rear decking shows its stringers); one open cockpit with a leather coaming roll, a
small windscreen, a walnut instrument panel (airspeed, altimeter, rev counter, oil pressure, oil temperature, a
compass on top), stick, rudder bar, throttle and a bucket seat; a headrest fairing; a tail with a braced
stabiliser, elevator, fin and rudder; a split-axle main undercarriage with oleo legs and disc wheels, and a
steerable tailwheel on a leaf spring. Two fabric wings with spruce ribs (rib tapes and stitching show through
the dope), a fuel tank in the upper centre section, spruce interplane struts, doubled flying and landing wires,
ailerons on all four wings. Registration NC 4107 on the fuselage sides and the rudder.
Wear: oil streaks and exhaust soot behind the engine, the walkway on the left lower wing root scuffed black, the
fabric round the coaming rubbed, sun-faded dope on the tops, chipped paint on the cowl ring.

In the game (all in game axes, metres): the origin is the datum of the drawings (the centre of mass is meta.com, 0.8 m ahead of it, under the wings); nose towards -Z, up +Y, right +X.
The propeller turns about Z at (0, 0.06, -2.62). Main wheels: centre (+-0.85, -1.20, -1.0), radius 0.36.
Tailwheel: centre (0, -0.62, 3.25), radius 0.10. Upper wing span 8.8 m, lower 8.2 m.
Each wing side breaks at the interplane struts (|x| = 2.9): everything outboard is the part 'wing_l' / 'wing_r'
(the outer upper and lower panels with their ailerons); 'stub_l' / 'stub_r' are the splintered remains, hidden
until the wing breaks.

Parts (assetPose angles in radians about the part's own axes, game terms):
  prop                         spins about z
  aileron_lu, aileron_ll, aileron_ru, aileron_rl   (children of wing_l / wing_r) turn about x: positive = trailing edge down
  elevator                     turns about x: positive = trailing edge down
  rudder                       turns about y: positive = trailing edge to the right (nose right)
  tailwheel                    steers about y like the rudder
  wheel_l, wheel_r             roll about x
  wing_l, wing_r, stub_l, stub_r   (no movement: shown / hidden)
  stick                        about x (positive = pulled back) and z (positive = to the right)
  rudder_bar                   about y (positive = right pedal forward)
  throttle                     about x (positive = opened, forward)
  needle_asi, needle_alt, needle_rpm, needle_oilp, needle_oilt   about z (negative = clockwise as the pilot sees it; at rest they point straight up)
  compass                      the card turns about y
Anchors: eye (the pilot's eye), wheel_l, wheel_r, tail (contact points under the tyres), tip_lu, tip_ll, tip_ru,
tip_rl (wing tips), stubtip_l, stubtip_r (the tips of the broken wings), nose (the lowest point of the prop disc),
exhaust_l, exhaust_r. meta: see export below.

A second asset, biplane_bits, holds the debris a broken wing turns into: parts 'panel' (a chunk of wing with its
ribs), 'spar' (a splintered length of spar), 'shred' (a torn sheet of fabric), 'tip' (a wingtip bow).

    /opt/bl/venv/bin/python models/biplane.py [--quick] [--no-preview]
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix, Vector
import bpy, bmesh

QUICK = '--quick' in sys.argv
rng = np.random.default_rng(1937)
TAU = math.tau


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


# ─────────────────────────────── kit.reset, materials ───────────────────────────────
kit.reset()

# the rib tape and lacing of a fabric wing as a detail texture: one rib bay (0.30 m) across, 0.30 m along the chord.
# Rib at u = 0 (the edges of the picture): a pinked tape 25 mm wide, raised and paler, laced through every 50 mm.
RIB = 0.30
def ribtape_tex(n=256):
    u = (np.arange(n) + 0.5) / n * RIB                         # metres across the bay
    v = (np.arange(n) + 0.5) / n * RIB                         # metres along the rib
    V, Uu = np.meshgrid(v, u, indexing='ij')                    # rows = v, cols = u
    du = np.minimum(Uu, RIB - Uu)                              # distance to the rib
    pink = 0.0125 + 0.0016 * np.abs(((V / 0.004) % 2) - 1)      # pinked (zig-zag) tape edge
    tape = 1 - smoothstep(pink - 0.0007, pink + 0.0007, du)
    rnd = np.random.default_rng(7)
    weave = 0.5 + 0.035 * (np.sin(Uu * 2 * math.pi / 0.0012) * np.sin(V * 2 * math.pi / 0.0012)) + rnd.normal(0, 0.018, Uu.shape)
    h = weave + 0.11 * tape
    # lacing: a knot every 50 mm on the rib line, the cord dimpling the fabric each side
    sv = (V % 0.05) - 0.025
    knot = np.exp(-((du / 0.0026) ** 2 + (sv / 0.0042) ** 2))
    holes = np.exp(-(((du - 0.0085) / 0.0016) ** 2 + (sv / 0.0018) ** 2))
    cord = np.exp(-((du / 0.0011) ** 2)) * (np.abs(sv) < 0.0095)
    h = h + 0.16 * knot + 0.05 * cord - 0.12 * holes
    # the tape edges catch a little dirt: slightly darker line
    h -= 0.04 * np.exp(-((du - pink) / 0.0009) ** 2)
    return np.clip(h, 0, 1)

RIBTAPE = ribtape_tex()
def register_ribtape():
    kit.image('detail_ribtape', RIBTAPE, srgb=False, quality=86)
    kit._S['images']['detail_ribtape']['tile'] = (RIB, RIB)
    kit._S['images']['detail_ribtape']['k'] = (0.32, 0.18, 0.0006)
register_ribtape()

YELLOW = '#e9a51c'           # chrome-yellow dope
NAVY = '#1f3150'
dope_y = kit.material('dope_yellow', YELLOW, rough=0.48, detail='ribtape', detail_strength=1.0)
dope_y_plain = kit.material('dope_yellow_plain', YELLOW, rough=0.5, detail='weave', detail_strength=0.35)
dope_n = kit.material('dope_navy', NAVY, rough=0.46, detail='weave', detail_strength=0.4)
cream = kit.paint('paint_cream', '#e9dcbc', gloss=0.45)
alu = kit.lib('aluminium', 'nose_alu', rough=0.38)
alu_pol = kit.lib('aluminium', 'ring_alu', rough=0.2, detail_strength=0.3)
alu_dull = kit.lib('aluminium', 'head_alu', rough=0.62, detail='grunge', detail_strength=0.5)
cyl_black = kit.material('cyl_black', '#202020', rough=0.55, metal=0.6, detail='grunge', detail_strength=0.6)
steel = kit.lib('steel', 'fitting_steel', rough=0.45)
steel_dk = kit.lib('steel_dark', 'gear_steel', rough=0.5)
wire = kit.lib('stainless', 'wire_steel', rough=0.3)
navy_steel = kit.paint('gear_navy', NAVY, gloss=0.5)
spruce = kit.material('spruce', '#c9a06a', rough=0.45, detail='wood', detail_strength=0.8)
boss_wood = kit.material('prop_boss', '#6e3b25', rough=0.4, detail='wood', detail_strength=0.7)
mahog = kit.material('prop_wood', '#7a4128', rough=0.32, detail='wood', detail_strength=0.7, coat=0.6, coat_rough=0.12)
brass = kit.lib('brass', 'brass')
rubber = kit.lib('rubber', 'tyre')
walnut = kit.material('panel_walnut', '#5e3d27', rough=0.4, detail='wood', detail_strength=0.8)
leather = kit.lib('leather', 'leather', color='#4a2c1b')
black = kit.paint('black_paint', '#141414', gloss=0.3)
plywood = kit.lib('plywood', 'floor_ply', color='#7d5d3a', rough=0.7)     # the floor boards: oiled, scuffed by boots
glass = kit.lib('glass', 'screen_glass', alpha=0.22, double_sided=True)
cockpit_grey = kit.paint('cockpit_paint', '#5c6152', gloss=0.2)     # the inside of the tub, interior green-grey
walkway = kit.material('walkway', '#2a2826', rough=0.95, detail='grunge', detail_strength=1.0)
needle_mat = kit.paint('needle', '#f1ead2', gloss=0.3, cast_shadow=False)

# dial faces: one picture, six faces in a row (asi, alt, rpm, oil pressure, oil temp, compass card band)
def dial_atlas(n=128):
    from PIL import Image, ImageDraw
    faces = []
    defs = [('asi', 0, 160, 20, 'MPH'), ('alt', 0, 10, 1, 'ALT'), ('rpm', 0, 25, 5, 'RPM'), ('oilp', 0, 100, 20, 'OIL'), ('oilt', 0, 100, 25, 'TEMP')]
    for key, a, b, step, label in defs:
        im = Image.new('RGB', (n * 2, n * 2), (18, 18, 17)); d = ImageDraw.Draw(im)
        c = n; R = n * 0.92
        sweep = 300 if key != 'alt' else 360
        a0 = -150 if key != 'alt' else 0
        nt = int((b - a) / step)
        for i in range(nt * 5 + 1):
            t = i / (nt * 5); ang = math.radians(a0 + sweep * t - 90)
            r1 = R * (0.80 if i % 5 == 0 else 0.88)
            if key == 'alt' and i == nt * 5:
                continue
            d.line([(c + R * 0.98 * math.cos(ang), c + R * 0.98 * math.sin(ang)), (c + r1 * math.cos(ang), c + r1 * math.sin(ang))], fill=(236, 228, 205), width=5 if i % 5 == 0 else 2)
            if i % 5 == 0:
                v = a + (b - a) * t
                txt = str(int(v)) if key != 'asi' or i % 10 == 0 else ''
                rr = R * 0.62
                tx, ty = c + rr * math.cos(ang), c + rr * math.sin(ang)
                if txt:
                    w = d.textlength(txt, font_size=n * 0.26)
                    d.text((tx - w / 2, ty - n * 0.15), txt, fill=(236, 228, 205), font_size=n * 0.26)
        if key == 'oilt':
            d.arc([c - R * 0.98, c - R * 0.98, c + R * 0.98, c + R * 0.98], -90 - 150 + 200, -90 - 150 + 270, fill=(80, 150, 70), width=8)
        if key == 'oilp':
            d.arc([c - R * 0.98, c - R * 0.98, c + R * 0.98, c + R * 0.98], -90 - 150 + 120, -90 - 150 + 240, fill=(80, 150, 70), width=8)
        w = d.textlength(label, font_size=n * 0.2)
        d.text((c - w / 2, c + n * 0.25), label, fill=(200, 192, 170), font_size=n * 0.2)
        faces.append(np.asarray(im.resize((n, n), Image.LANCZOS)))
    # compass card band: N . 3 . 6 . E ... round 360 degrees, cream on black
    im = Image.new('RGB', (n * 4, n), (20, 20, 19)); d = ImageDraw.Draw(im)
    W = n * 4
    for deg in range(0, 360, 5):
        x = W * deg / 360
        big = deg % 30 == 0
        d.line([(x, n * 0.62 if big else n * 0.75), (x, n * 0.95)], fill=(236, 228, 205), width=4 if big else 2)
        if big:
            txt = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(deg, str(deg // 10))
            fs = n * (0.42 if deg % 90 == 0 else 0.3)
            w = d.textlength(txt, font_size=fs)
            d.text((x - w / 2, n * 0.08), txt, fill=(236, 228, 205) if deg else (230, 90, 60), font_size=fs)
    band = np.asarray(im.resize((n * 4, n), Image.LANCZOS))
    top = np.concatenate(faces[:4], axis=1)
    bot = np.concatenate([faces[4], np.zeros((n, n * 3, 3), np.uint8)], axis=1)
    bot[:, n:, :] = 20
    atlas = np.concatenate([top, bot, band], axis=0)          # (3n, 4n)
    return atlas

ATLAS = dial_atlas()
kit.image('dials_img', ATLAS, quality=90, wrap='clamp')
dial_mat = kit.material('dial_face', '#ffffff', rough=0.3, map='dials_img', cast_shadow=False)
AH, AW = ATLAS.shape[0], ATLAS.shape[1]
def atlas_uv(col, row, u, v, cw=1, ch=1):
    """u, v in 0..1 inside a cell of the 4 x 3 atlas (v up)"""
    n = AW / 4
    return ((col + u * cw) * n / AW, 1 - (row + (1 - v) * ch) * n / AH)


# ─────────────────────────────── the wings ───────────────────────────────
def naca(n_half, m=0.02, p=0.4, th=0.11, te=0.004):
    """an airfoil loop: list of (t, h, upper) from the trailing edge along the upper surface to the leading edge and
    back along the lower; t = chord fraction (0 at the LE), h = height / chord."""
    beta = np.linspace(0, math.pi, n_half)
    t = 0.5 * (1 - np.cos(beta))                                # cosine spacing, dense at LE and TE
    yt = 5 * th * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4)
    yt = yt + te / 2 * t
    yc = np.where(t < p, m / p ** 2 * (2 * p * t - t ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * t - t ** 2))
    up = [(tt, c + y, True) for tt, c, y in zip(t[::-1], yc[::-1], yt[::-1])]      # TE -> LE
    lo = [(tt, c - y, False) for tt, c, y in zip(t[1:], yc[1:], yt[1:])]           # LE -> TE (LE shared)
    return up + lo


def wing_panel(name, side, x0, x1, chord, z_le, y_root, x_root, dihedral, mat, nb, *, inc=0.03, airfoil=None, tip=None,
               sag=0.0035, cut=None, u0=0.0, close_root=False, close_tip=False):
    """One fabric wing panel between |x| = x0 .. x1 on one side (side = +1 right, -1 left), rib bays of equal width.
    tip = R rounds the last R metres of span into a bow. cut = (xa, xb, t) leaves the trailing edge aft of chord
    fraction t out between |x| = xa .. xb (the aileron bay). u0: texture u of the root rib (metres)."""
    af = airfoil or naca(14)
    nA = len(af)
    T = np.array([a[0] for a in af]); Hh = np.array([a[1] for a in af]); UP = np.array([a[2] for a in af])
    xs, fb, tipq = [], [], []                                   # stations: |x|, fraction inside its bay, tip progress
    xt0 = x1 - tip if tip else x1
    bay = (xt0 - x0) / nb
    for i in range(nb):
        for j in range(3):
            xs.append(x0 + bay * (i + j / 3)); fb.append(j / 3); tipq.append(0)
    if tip:
        for q in (0.0, 0.3, 0.55, 0.74, 0.87, 0.95, 0.99):
            xs.append(xt0 + tip * q); fb.append(0); tipq.append(q)
    else:
        xs.append(x1); fb.append(0); tipq.append(0)
    # duplicate stations at the ends of a cut (the aileron bay has a wall each end)
    rows = []
    for k, (ax, f, q) in enumerate(zip(xs, fb, tipq)):
        inside = cut is not None and cut[0] - 1e-6 <= ax <= cut[1] + 1e-6
        if cut is not None and abs(ax - cut[0]) < 1e-6:
            rows.append((ax, f, q, False)); rows.append((ax, f, q, True))
        elif cut is not None and abs(ax - cut[1]) < 1e-6:
            rows.append((ax, f, q, True)); rows.append((ax, f, q, False))
        else:
            rows.append((ax, f, q, inside))
    verts, uvs_v, uvs_u = [], [], []
    for ax, f, q, cutting in rows:
        e = 1 - math.sqrt(max(0.0, 1 - q * q))
        zl = z_le + 0.42 * chord * e
        zt = z_le + chord - 0.58 * chord * e
        c = max(zt - zl, 0.05)
        yb = y_root + (ax - x_root) * math.tan(dihedral)
        sg = sag * math.sin(math.pi * f) * (1 - q)
        for t, h, up in zip(T, Hh, UP):
            tt = t
            hh = h
            if cutting and t > cut[2]:
                tt = cut[2]
                hh = np.interp(cut[2], T[UP][::-1], Hh[UP][::-1]) if up else np.interp(cut[2], T[~UP], Hh[~UP])
                hh = hh - 0.012 if up else hh + 0.012
            w = float(smoothstep(0.10, 0.2, tt) * (1 - smoothstep(0.86, 0.97, tt)))
            y = yb + hh * c - tt * c * math.tan(inc) - (sg * w if up else -sg * w * 0.8)
            z = zl + tt * c
            if tt > 0.995:
                z -= 0.009 * math.sin(math.pi * f) * (1 - q)            # the trailing-edge wire pulls in between ribs
            verts.append((side * ax, y, z))
    # faces: rows x nA, the loop closed
    faces, uvs = [], []
    nr = len(rows)
    P = np.array(verts).reshape(nr, nA, 3)
    arc = np.concatenate([np.zeros((nr, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], axis=1)
    loopc = np.linalg.norm(P[:, 0] - P[:, -1], axis=1)
    U = [u0 + (r[0] - x0) / bay * RIB if r[0] <= xt0 + 1e-9 else u0 + nb * RIB + (r[0] - xt0) for r in rows]
    for i in range(nr - 1):
        for j in range(nA):
            j2 = (j + 1) % nA
            a, b, cc, d = i * nA + j, i * nA + j2, (i + 1) * nA + j2, (i + 1) * nA + j
            f = (a, d, cc, b) if side > 0 else (a, b, cc, d)
            faces.append(f)
            va = arc[i, j]; vb = arc[i, j2] if j2 else arc[i, -1] + loopc[i]
            vc = arc[i + 1, j2] if j2 else arc[i + 1, -1] + loopc[i + 1]; vd = arc[i + 1, j]
            cu = {a: (U[i], va), b: (U[i], vb), cc: (U[i + 1], vc), d: (U[i + 1], vd)}
            uvs += [cu[k] for k in f]
    for end, cond in ((0, close_root), (nr - 1, close_tip)):
        if cond:
            ring = [end * nA + j for j in range(nA)]
            f = ring if (side > 0) == (end == 0) else ring[::-1]
            faces.append(tuple(f))
            uvs += [(P[end, k % nA, 2], P[end, k % nA, 1]) for k in [j - end * nA for j in f]]
    o = kit.mesh_object(name, [B(v) for v in verts], faces, mat, uvs)
    weld(o)
    kit.shade_smooth(o, 50)
    return o


# measures of the cell (game axes)
UP_C, UP_LE, UP_Y, UP_SPAN = 1.45, -1.575, 1.32, 4.40
LO_C, LO_LE, LO_Y, LO_SPAN = 1.35, -0.875, -0.36, 4.10
UP_DIH, LO_DIH = math.radians(1.5), math.radians(3.0)
CS = 0.75                      # half span of the upper centre section
BREAK = 2.9                    # where a wing side breaks: the interplane struts
FUS_W = 0.43
AIL = (2.98, 4.0, 0.74)        # aileron span on the upper outer panel and hinge chord fraction
AIL_LO = (2.98, 3.72, 0.74)

def y_up(ax):
    return UP_Y + max(0.0, ax - CS) * math.tan(UP_DIH)

def y_lo(ax):
    return LO_Y + (ax - 0.36) * math.tan(LO_DIH)

def camber(t, m=0.02, p=0.4):
    return m / p ** 2 * (2 * p * t - t ** 2) if t < p else m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * t - t ** 2)

def hinge_y(yb, c, t, inc=0.03):
    return yb + camber(t) * c - t * c * math.tan(inc)

def top_y(yb, c, t, inc=0.03, th=0.11):
    yt = 5 * th * (0.2969 * math.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4)
    return yb + (camber(t) + yt) * c - t * c * math.tan(inc)

wing_fixed, wing_out, ailerons = [], {1: [], -1: []}, {}
cs = wing_panel('upper_centre', 1, 0.0, CS, UP_C, UP_LE, UP_Y, 0.0, 0.0, dope_y, 3, u0=0.0)
cs2 = wing_panel('upper_centre_l', -1, 0.0, CS, UP_C, UP_LE, UP_Y, 0.0, 0.0, dope_y, 3, u0=0.0)
wing_fixed += [cs, cs2]
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    wing_fixed.append(wing_panel('upper_in_' + sd, s, CS, BREAK, UP_C, UP_LE, UP_Y, CS, UP_DIH, dope_y, 7, u0=CS))
    wing_out[s].append(wing_panel('upper_out_' + sd, s, BREAK, UP_SPAN, UP_C, UP_LE, y_up(BREAK), BREAK, UP_DIH, dope_y, 4,
                                  tip=0.42, cut=(AIL[0], AIL[1], AIL[2]), u0=0.0, close_tip=True))
    wing_fixed.append(wing_panel('lower_in_' + sd, s, 0.36, BREAK, LO_C, LO_LE, LO_Y, 0.36, LO_DIH, dope_y, 8, u0=0.0))
    wing_out[s].append(wing_panel('lower_out_' + sd, s, BREAK, LO_SPAN, LO_C, LO_LE, y_lo(BREAK), BREAK, LO_DIH, dope_y, 3,
                                  tip=0.40, cut=(AIL_LO[0], AIL_LO[1], AIL_LO[2]), u0=0.0, close_tip=True))


def aileron(name, side, xa, xb, chord, z_le, y_at, t0, dih, x_root):
    """a control surface of the wing: the part of the airfoil aft of t0 with a round nose, ends closed"""
    af = naca(14)
    pts = [(t, h, up) for t, h, up in af if t >= t0 + 0.012]
    up = [p for p in pts if p[2]]; lo = [p for p in pts if not p[2]]
    # round nose: a half circle between the first upper and first lower points
    hu = np.interp(t0 + 0.012, [p[0] for p in up][::-1], [p[1] for p in up][::-1]) - 0.004
    hl = np.interp(t0 + 0.012, [p[0] for p in lo], [p[1] for p in lo]) + 0.004
    r = (hu - hl) / 2; hm = (hu + hl) / 2
    nose = [(t0 + 0.012 - r * math.sin(a) * 1.0, hm + r * math.cos(a), a < math.pi / 2) for a in np.linspace(0, math.pi, 7)[1:-1]]
    loop = up + nose + lo
    return wing_panel(name, side, xa, xb, chord, z_le, y_at, x_root, dih, dope_y, 4, airfoil=loop, sag=0.0025,
                      close_root=True, close_tip=True, u0=0.0)

for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    ailerons['aileron_%su' % sd] = aileron('ail_%su' % sd, s, AIL[0] + 0.012, AIL[1] - 0.012, UP_C, UP_LE, y_up(BREAK), AIL[2], UP_DIH, BREAK)
    ailerons['aileron_%sl' % sd] = aileron('ail_%sl' % sd, s, AIL_LO[0] + 0.012, AIL_LO[1] - 0.012, LO_C, LO_LE, y_lo(BREAK), AIL_LO[2], LO_DIH, BREAK)

# fuel tank cap on the centre section, and the cut-out over the cockpit is not needed (the cockpit is aft of it)
tank_cap = kit.cylinder('tank_cap', 0.045, 0.03, B((0.0, UP_Y + 0.105, UP_LE + 0.45)), mat=brass, verts=16, bevel=0.004)
tank_gauge = kit.cylinder('tank_gauge', 0.03, 0.014, B((-0.25, UP_Y - 0.075, UP_LE + 0.75)), mat=glass, verts=14)


# ─────────────────────────────── the fuselage ───────────────────────────────
ZS = np.concatenate([np.linspace(-2.12, -1.55, 7), np.linspace(-1.45, 0.35, 10), np.linspace(0.45, 1.35, 7), np.linspace(1.5, 3.47, 20)])

def prof(z):
    """(half width, top, bottom, shoulder height, roundness 0 = round cowl .. 1 = fuselage) at station z"""
    k = float(smoothstep(-2.12, -1.5, z))
    zz = [-2.12, -1.55, -0.5, 0.45, 1.35, 1.75, 2.4, 3.47]
    ww = [0.42, 0.41, 0.43, 0.43, 0.42, 0.39, 0.29, 0.03]
    tt = [0.48, 0.58, 0.64, 0.665, 0.72, 0.74, 0.55, 0.17]
    bb = [-0.36, -0.42, -0.50, -0.48, -0.45, -0.42, -0.33, -0.19]
    w = float(np.interp(z, zz, ww)); top = float(np.interp(z, zz, tt)); bot = float(np.interp(z, zz, bb))
    return w, top, bot, k


def fus_section(z, n=44):
    w, top, bot, k = prof(z)
    pts = []
    ys = top - min(0.3, 0.75 * w)                      # upper longeron: the rounded decking above it
    yc_round = 0.06
    R = 0.42 if z < -1.7 else w
    for i in range(n):
        a = i / n * TAU                                # 0 = top centre, going towards +x (right)
        sa, ca = math.sin(a), math.cos(a)
        # fuselage: superellipse deck over flat sides over a gently rounded bottom
        if ca >= 0:
            hy = top - ys
            ex = 2.3
            px = w * np.sign(sa) * abs(sa) ** (2 / ex); py = ys + hy * abs(ca) ** (2 / ex)
        else:
            hy = ys - bot
            ex = 5.0
            px = w * np.sign(sa) * abs(sa) ** (2 / ex); py = ys - hy * abs(ca) ** (2 / ex)
        # stringers on the rear decking: the fabric falls flat between them
        if z > 1.45 and ca > 0.15 and i % 2 == 1:
            px *= 0.985; py -= 0.004
        # the round cowl at the front
        rx, ry = R * sa, yc_round + R * ca
        pts.append((px * k + rx * (1 - k), py * k + ry * (1 - k), z))
    return pts

NF = 44
fv = []
for z in ZS:
    fv += fus_section(float(z), NF)
ff, fuv = [], []
FP = np.array(fv).reshape(len(ZS), NF, 3)
for i in range(len(ZS) - 1):
    for j in range(NF):
        j2 = (j + 1) % NF
        a, b, c, d = i * NF + j, i * NF + j2, (i + 1) * NF + j2, (i + 1) * NF + j
        ff.append((a, b, c, d))
        ua, ub = j / NF * 2.8, (j + 1) / NF * 2.8
        fuv += [(ZS[i], ua), (ZS[i], ub), (ZS[i + 1], ub), (ZS[i + 1], ua)]
ff.append(tuple(range(NF - 1, -1, -1))); fuv += [(0, 0)] * NF            # the firewall front, hidden by the engine
last = (len(ZS) - 1) * NF
ff.append(tuple(range(last, last + NF))); fuv += [(0, 0)] * NF
fus = gmesh('fuselage', fv, ff, dope_n, fuv, smooth=50)
kit.fix_normals(fus)
# the cockpit opening
def rounded_rect(hx, hz, r, n=6):
    pts = []
    for cx, cz, a0 in ((hx - r, hz - r, 0), (-hx + r, hz - r, 90), (-hx + r, -hz + r, 180), (hx - r, -hz + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts
CK_Z0, CK_Z1, CK_HX = 0.45, 1.35, 0.30
ck_out = rounded_rect(CK_HX, (CK_Z1 - CK_Z0) / 2, 0.16)
ck_mid = (CK_Z0 + CK_Z1) / 2
cutter = kit.extrude('_ck_cutter', [(-x, z + ck_mid) for x, z in ck_out][::-1], 0.6, loc=(0, 0, 0.35))
kit.boolean(fus, cutter)
# the cut leaves a floor at the bottom of the cutter: take it out (the walls stay, as the lining of the opening)
def in_opening(X, Y, pad=0.002):
    hz, r = (CK_Z1 - CK_Z0) / 2, 0.16
    dx = max(abs(X) - (CK_HX - r), 0.0); dz = max(abs(Y - ck_mid) - (hz - r), 0.0)
    return math.hypot(dx, dz) <= r + pad
bm = bmesh.new(); bm.from_mesh(fus.data)
gone = [f for f in bm.faces if f.normal.z > 0.7 and f.calc_center_median().z < 0.5 and in_opening(f.calc_center_median().x, f.calc_center_median().y)]
bmesh.ops.delete(bm, geom=gone, context='FACES')
bm.to_mesh(fus.data); bm.free(); fus.data.update()
print('cockpit floor faces removed:', len(gone))
kit.set_material(fus, alu, where=lambda c, n: c.y < -0.95)                        # the nose panels are aluminium
fuselage_parts = [fus]

# the cockpit tub: walls, floor, the back of the seat bay, painted interior; a few tubes of the frame show
tub = []
tub.append(kit.box('tub_floor', (0.78, 1.52, 0.012), B((0, -0.36, 0.67)), mat=plywood, bevel=0.003))
tub.append(kit.box('tub_front', (0.8, 0.012, 0.72), B((0, -0.01, -0.08)), mat=cockpit_grey))
for s in (1, -1):
    tub.append(kit.box('tub_wall_%d' % s, (0.006, 1.52, 0.95), B((s * 0.405, 0.12, 0.67)), mat=cockpit_grey))
tub.append(kit.box('tub_back', (0.8, 0.012, 1.0), B((0, 0.16, 1.42)), mat=cockpit_grey))
for s in (1, -1):
    for zz in (0.45, 1.38):
        tub.append(kit.tube('frame_v_%d_%d' % (s, int(zz * 10)), Bs([(s * 0.39, -0.4, zz), (s * 0.39, 0.6, zz)]), 0.012, mat=cockpit_grey, verts=8))
    tub.append(kit.tube('frame_d_%d' % s, Bs([(s * 0.39, -0.38, 0.47), (s * 0.39, 0.55, 1.36)]), 0.011, mat=cockpit_grey, verts=8))
    tub.append(kit.tube('longeron_%d' % s, Bs([(s * 0.392, 0.52, 0.3), (s * 0.392, 0.55, 1.5)]), 0.013, mat=cockpit_grey, verts=8))

# coaming: a leather roll round the opening, following the deck
def deck_y(x, z):
    w, top, bot, k = prof(z)
    ys = top - min(0.3, 0.75 * w)
    hy = top - ys
    sa = min(abs(x) / w, 1.0)
    ca = (1 - sa ** 2.3) ** (1 / 2.3)
    return ys + hy * ca
coam = [(x, deck_y(x, z + ck_mid) + 0.012, z + ck_mid) for x, z in ck_out]
coaming = kit.tube('coaming', Bs(coam), 0.034, mat=leather, verts=10, smooth=2, closed=True)
fuselage_parts.append(coaming)
# headrest pad behind the opening
head = kit.tube('headrest', Bs([(0, deck_y(0, 1.45) + 0.03, 1.40), (0, deck_y(0, 1.62) + 0.04, 1.62)]), 0.08, mat=leather, verts=14, smooth=1, squash=(1.0, 0.45))
fuselage_parts.append(head)

# windscreen: a curved pane in a polished frame
def ws_fn(u, v):
    a = (u - 0.5) * 1.6
    x = 0.22 * np.sin(a) / math.sin(0.8)
    z = 0.36 + 0.05 * (1 - np.cos(a)) + v * 0.12
    y = 0.665 + v * 0.20 + 0.0 * u
    return -x, z, y
screen = kit.surface('windscreen', ws_fn, 10, 1, mat=glass)
frame_pts = [B((0.22 * math.sin((i / 10 - 0.5) * 1.6) / math.sin(0.8), 0.665 + 0.20 + 0.004, 0.36 + 0.05 * (1 - math.cos((i / 10 - 0.5) * 1.6)) + 0.12)) for i in range(11)]
ws_frame = [kit.tube('ws_top', frame_pts, 0.006, mat=brass, verts=6)]
for s in (1, -1):
    x = s * 0.22
    ws_frame.append(kit.tube('ws_side_%d' % s, Bs([(x, 0.66, 0.36 + 0.05 * (1 - math.cos(0.8))), (x, 0.87, 0.36 + 0.05 * (1 - math.cos(0.8)) + 0.12)]), 0.007, mat=brass, verts=6))
fuselage_parts += ws_frame

# a cream cheat-line along each side, and the registration
def side_x(z, y):
    w, top, bot, k = prof(z)
    return w + 0.0025
for s in (1, -1):
    zs = np.linspace(-1.5, 3.3, 30)
    pts = []
    for z in zs:
        w, top, bot, k = prof(z)
        ys = top - min(0.3, 0.75 * w)
        y = ys - 0.05 - 0.05 * (z + 1.5) / 4.8
        pts.append(B((s * (w + 0.002), y, z)))
    fuselage_parts.append(kit.strap('cheatline_%d' % s, pts, 0.032, 0.0015, mat=cream, width_axis=(0, 0, 1), smooth=1))


def text_mesh(name, txt, size, extrude=0.0012):
    cu = bpy.data.curves.new(name + '_c', 'FONT'); cu.body = txt; cu.size = size; cu.extrude = extrude; cu.resolution_u = 3
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name + '_tmp', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

REG = 'NC 4107'
def decal_text(name, txt, size, side, zc, yc, surf_x, mat):
    """painted letters standing on a side of the plane (side +1 = right), reading normally from that side;
    surf_x(gz, gy) -> |x| of the surface under them"""
    t = text_mesh(name, txt, size, extrude=0.0)
    t.data.materials.append(mat)
    if side > 0:
        M = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    else:
        M = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    t.data.transform(M)
    def place(P):
        out = P.copy()
        gz = P[:, 1] + zc; gy = P[:, 2] + yc
        depth = (-P[:, 0] if side > 0 else P[:, 0]) + 0.0006
        out[:, 0] = -side * (surf_x(gz, gy) + 0.0012 + depth)
        out[:, 1] = gz; out[:, 2] = gy
        return out
    kit.deform(t, place)
    return t

for s in (1, -1):
    fuselage_parts.append(decal_text('reg_%d' % s, REG, 0.22, s, 2.2, 0.05, lambda gz, gy: np.array([prof(z)[0] for z in gz]), cream))

# louvres and fasteners on the nose panels
nose_bits = []
for s in (1, -1):
    for i in range(6):
        z = -1.45 + i * 0.07
        w, top, bot, k = prof(z)
        nose_bits.append(kit.box('louvre_%d_%d' % (s, i), (0.012, 0.022, 0.16), B((s * (w + 0.004), 0.12, z)), rot=(0, 0, 0), mat=alu, bevel=0.003))
    for i in range(8):
        z = -1.52 + i * 0.075
        w, top, bot, k = prof(z)
        ys = top - min(0.3, 0.75 * w)
        for j, y in enumerate((ys - 0.03, bot + 0.08)):
            nose_bits.append(kit.rivet('fast_%d_%d_%d' % (s, i, j), B((s * (w + 0.0005), y, z)), (-s, 0, 0), 0.007, mat=steel))
nose_bits_detail = [b for b in nose_bits if b.name.startswith('fast')]
fuselage_parts += nose_bits


# ─────────────────────────────── the tail ───────────────────────────────
sym = naca(10, m=0.0, th=0.07, te=0.003)
TAIL_Y, ST_LE, ST_C, ST_SPAN = 0.20, 2.75, 0.57, 1.5
EL_HINGE, EL_C = ST_LE + ST_C, 0.43
tail_fixed = []
for s in (1, -1):
    tail_fixed.append(wing_panel('stab_%d' % s, s, 0.0, ST_SPAN, ST_C, ST_LE, TAIL_Y, 0.0, 0.0, dope_y, 4, inc=0.0, airfoil=sym, tip=0.25, sag=0.002, close_tip=True))
# elevator: one piece, both halves joined round the rudder
el_af = [(t, h, up) for t, h, up in naca(10, m=0.0, th=0.07, te=0.003)]
elev = []
for s in (1, -1):
    e = wing_panel('elev_%d' % s, s, 0.07, ST_SPAN - 0.02, ST_C + EL_C, ST_LE, TAIL_Y, 0.0, 0.0, dope_y, 4, inc=0.0,
                   airfoil=[(t, h, up) for t, h, up in naca(12, m=0.0, th=0.07, te=0.003) if t >= ST_C / (ST_C + EL_C) + 0.01] +
                   [(ST_C / (ST_C + EL_C) + 0.01 - 0.012 * math.sin(a), 0.012 * math.cos(a), a < math.pi / 2) for a in np.linspace(0, math.pi, 7)[1:-1]],
                   tip=0.22, sag=0.0015, close_root=True, close_tip=True)
    elev.append(e)
elev.append(kit.tube('elev_tube', Bs([(-0.08, TAIL_Y, EL_HINGE + 0.02), (0.08, TAIL_Y, EL_HINGE + 0.02)]), 0.012, mat=steel_dk, verts=8))

# fin and rudder: vertical panels (built like a wing turned on its side)
def vertical_panel(name, y0, y1, chord_fn, le_fn, airfoil, nb, mat=dope_y, close=(False, True), sag=0.002):
    af = airfoil; nA = len(af)
    ys = np.linspace(y0, y1, nb * 3 + 1)
    verts = []
    for y in ys:
        c = chord_fn(y); zl = le_fn(y)
        for t, h, up in af:
            verts.append((h * max(c, 0.05) * 0.9, y, zl + t * c))
    nr = len(ys)
    faces, uvs = [], []
    for i in range(nr - 1):
        for j in range(nA):
            j2 = (j + 1) % nA
            a, b, cc, d = i * nA + j, i * nA + j2, (i + 1) * nA + j2, (i + 1) * nA + j
            faces.append((a, b, cc, d))
            uvs += [((ys[i] - y0) / (y1 - y0) * nb * RIB, j * 0.05), ((ys[i] - y0) / (y1 - y0) * nb * RIB, (j + 1) * 0.05),
                    ((ys[i + 1] - y0) / (y1 - y0) * nb * RIB, (j + 1) * 0.05), ((ys[i + 1] - y0) / (y1 - y0) * nb * RIB, j * 0.05)]
    if close[0]:
        faces.append(tuple(range(nA - 1, -1, -1))); uvs += [(0, 0)] * nA
    if close[1]:
        b0 = (nr - 1) * nA; faces.append(tuple(range(b0, b0 + nA))); uvs += [(0, 0)] * nA
    o = gmesh(name, verts, faces, mat, uvs, smooth=50)
    weld(o); kit.fix_normals(o)
    return o

RUD_HINGE = 3.45
fin = vertical_panel('fin', 0.12, 1.12, lambda y: RUD_HINGE - (2.88 + (y - 0.12) * 0.42) - 0.01, lambda y: 2.88 + (y - 0.12) * 0.42,
                     naca(10, m=0, th=0.08, te=0.003), 3)
tail_fixed.append(fin)
def rud_le(y):
    return RUD_HINGE + 0.012
def rud_c(y):
    # rounded top and a straight trailing edge to the bottom
    top = 1.22
    base = 0.46
    if y > 0.85:
        q = (y - 0.85) / (top - 0.85)
        return max(0.06, base * math.sqrt(max(0.0, 1 - q * q)))
    return base
rud_af = [(t, h, up) for t, h, up in naca(10, m=0, th=0.07, te=0.003)]
rudder_objs = [vertical_panel('rudder_skin', -0.16, 1.22, rud_c, rud_le, rud_af, 4, close=(True, True))]
def rudder_half(gz, gy):
    t = np.clip((gz - RUD_HINGE - 0.012) / 0.46, 0.0, 1.0)
    yt = 5 * 0.07 * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4) + 0.0015 * t
    return yt * 0.46 * 0.9
for s in (1, -1):
    rudder_objs.append(decal_text('rudreg_%d' % s, 'NC4107', 0.07, s, RUD_HINGE + 0.2, 0.55, rudder_half, cream))
# tail bracing: a strut under each side of the stabiliser to the bottom of the fuselage, wires above to the fin
tail_bits = []
for s in (1, -1):
    tail_bits.append(kit.tube('stab_strut_%d' % s, Bs([(s * 0.06, -0.15, 2.98), (s * 0.75, TAIL_Y - 0.02, 3.02)]), 0.012, mat=navy_steel, verts=8, squash=(1.0, 0.45)))
    tail_bits.append(kit.tube('stab_wire_%d' % s, Bs([(s * 0.02, 0.85, 3.05), (s * 0.75, TAIL_Y + 0.02, 3.02)]), 0.0028, mat=wire, verts=5))
# control horns and cables to the rudder and elevator
for s in (1, -1):
    tail_bits.append(kit.tube('rud_cable_%d' % s, Bs([(s * 0.12, 0.02, 3.52), (s * 0.30, 0.05, 1.8)]), 0.0022, mat=wire, verts=4))


# ─────────────────────────────── engine and cowl ───────────────────────────────
ENG_Z, ENG_Y = -2.30, 0.06
eng = []
def finned(r0, r1, br, fr, pitch, th, base_extra=0.0):
    """profile of a finned barrel along z (lathe): barrel radius br, fins of radius fr every `pitch` metres"""
    prof_ = [(br + base_extra, r0)]
    z = r0 + 0.006
    while z + th < r1:                           # a fin: up the front face, across the top, down into the valley
        prof_ += [(br, z), (fr, z + 0.001), (fr, z + th)]
        z += pitch
    prof_ += [(br, z - pitch + th + 0.002)]
    prof_ += [(br, r1)]
    return prof_

def place_radial(o, ang, z_off=0.0):
    """a thing built along Blender +Z from the engine centre: turn it to point along angle ang in the engine plane"""
    kit.apply_transform(o, location=True)
    M = Matrix.Translation(Vector(B((0, ENG_Y, ENG_Z + z_off)))) @ Matrix.Rotation(-ang, 4, 'Y')
    o.data.transform(M)
    return o

NCYL = 7
heads, barrels, rockers = [], [], []
for i in range(NCYL):
    a = i / NCYL * TAU                           # 0 = straight up
    bar = kit.lathe('barrel_%d' % i, finned(0.20, 0.36, 0.058, 0.082, 0.016, 0.005, 0.012), steps=10, mat=cyl_black, smooth=30)
    place_radial(bar, a); barrels.append(bar)
    hp = [(0.07, 0.355)] + finned(0.36, 0.47, 0.062, 0.088, 0.017, 0.0055)[1:-1] + [(0.06, 0.475), (0.04, 0.488), (0.0, 0.492)]
    hd = kit.lathe('head_%d' % i, hp, steps=10, mat=alu_dull, smooth=30)
    place_radial(hd, a); heads.append(hd)
    # rocker boxes front and back of the head, a pushrod tube down the front to the crankcase
    for k, dz in enumerate((-0.055, 0.055)):
        rb = kit.box('rocker_%d_%d' % (i, k), (0.05, 0.045, 0.05), (0, dz, 0.455), mat=alu_dull, bevel=0.008)
        place_radial(rb, a); rockers.append(rb)
    pr = kit.tube('pushrod_%d' % i, [(0.0, -0.075, 0.42), (0.0, -0.09, 0.30), (0.0, -0.095, 0.17)], 0.009, mat=steel, verts=6)
    place_radial(pr, a); rockers.append(pr)
    # intake pipe from the back of the crankcase to the back of the cylinder
    ip = kit.tube('intake_%d' % i, [(0.0, 0.16, 0.12), (0.0, 0.13, 0.26), (0.0, 0.07, 0.38)], 0.016, mat=steel_dk, verts=8, smooth=3)
    place_radial(ip, a); rockers.append(ip)
    # exhaust stub: from the back of the head, out and back, cut short
    ex = kit.tube('exhaust_%d' % i, [(0.0, 0.05, 0.43), (0.0, 0.13, 0.47), (0.0, 0.30, 0.50)], 0.021, mat=steel_dk, verts=10, smooth=3)
    place_radial(ex, a); rockers.append(ex)
crank = kit.lathe('crankcase', [(0.0, -0.33), (0.07, -0.33), (0.10, -0.29), (0.15, -0.24), (0.21, -0.16), (0.235, -0.08), (0.24, 0.02),
                                 (0.235, 0.09), (0.20, 0.14), (0.20, 0.30), (0.0, 0.30)], steps=28, mat=alu_dull, smooth=40)
crank.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))       # lathe axis Z -> Blender -Y? (game +z back)
crank.data.transform(Matrix.Translation(Vector(B((0, ENG_Y, ENG_Z)))))
eng.append(crank)
for i in range(14):
    a = i / 14 * TAU
    eng.append(kit.rivet('case_bolt_%d' % i, B((0.118 * math.cos(a), ENG_Y + 0.118 * math.sin(a), ENG_Z - 0.268)), (0, -1, 0), 0.007, mat=steel))
# the Townend ring: an aerofoil-section ring round the cylinder heads
ring_prof = [(0.555, -0.20), (0.585, -0.19), (0.605, -0.15), (0.613, -0.08), (0.61, 0.02), (0.598, 0.10), (0.578, 0.15),
             (0.565, 0.15), (0.563, 0.08), (0.555, -0.02), (0.545, -0.12), (0.545, -0.17)]
ring = kit.lathe('townend_ring', ring_prof, steps=48, mat=alu_pol, smooth=50)
ring.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
ring.data.transform(Matrix.Translation(Vector(B((0, ENG_Y, ENG_Z - 0.04)))))
eng.append(ring)
# ring brackets to the crankcase
for i in range(NCYL):
    a = (i + 0.5) / NCYL * TAU
    st = kit.tube('ring_stay_%d' % i, [(0, 0.0, 0.23), (0, -0.03, 0.55)], 0.008, mat=steel_dk, verts=6)
    place_radial(st, a); eng.append(st)
# the accessory section behind the engine: a dark drum into the firewall
acc = kit.lathe('accessory', [(0.0, 0.0), (0.30, 0.0), (0.33, 0.06), (0.40, 0.16), (0.42, 0.22), (0.0, 0.22)], steps=28, mat=steel_dk, smooth=40)
acc.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X'))
acc.data.transform(Matrix.Translation(Vector(B((0, ENG_Y, ENG_Z + 0.08)))))
eng.append(acc)
engine_objs = barrels + heads + rockers + eng

# ─────────────────────────────── propeller ───────────────────────────────
PROP_Z, PROP_R = -2.62, 1.20
def blade(name, sign):
    def fn(u, v):
        r = 0.12 + u * (PROP_R - 0.12)
        q = (r - 0.12) / (PROP_R - 0.12)
        chord = 0.09 + 0.10 * np.sin(np.clip(q * 1.6, 0, math.pi * 0.62)) * (1 - 0.35 * q)
        chord = np.where(q > 0.9, chord * np.sqrt(np.clip(1 - ((q - 0.9) / 0.1) ** 2, 0.0004, 1)), chord)
        th = (0.06 - 0.045 * q) * np.where(q < 0.1, 1.0 + (0.1 - q) * 3, 1.0)
        th = np.minimum(th, chord * 0.7)
        pitch = np.radians(40 - 26 * q)
        a = v * TAU
        # flat-bottomed section: x across the chord (-0.5..0.5), y up from the flat face
        cx = 0.5 * np.cos(a)
        cy = np.where(np.sin(a) > 0, np.sin(a) * th * 0.5 * (1 - 0.3 * np.cos(a)), np.sin(a) * th * 0.08)
        # near the root the section is round (the boss)
        rnd = np.clip(1 - q / 0.08, 0, 1)
        X = cx * chord * (1 - rnd) + 0.5 * np.cos(a) * 0.09 * rnd
        Y = cy * (1 - rnd) + 0.5 * np.sin(a) * 0.075 * rnd
        # turn by the pitch: chord along the rotation, thickness along the axis
        ca, sa = np.cos(pitch), np.sin(pitch)
        tang = X * ca - Y * sa
        ax = X * sa + Y * ca
        # game: the blade along +y (sign), rotation direction x, axis z (thrust towards -z)
        gx, gy, gz = tang * sign, r * sign, -ax
        return -gx, gz + PROP_Z, gy + ENG_Y
    o = kit.surface(name, fn, 22, 14, mat=mahog, closed_v=True, grain='u')
    return o
blades = [blade('blade_a', 1), blade('blade_b', -1)]
hub = [kit.cylinder('prop_boss', 0.10, 0.16, B((0, ENG_Y, PROP_Z)), mat=boss_wood, verts=20, axis='y', bevel=0.01)]
for k, dz in enumerate((-0.095, 0.095)):
    hub.append(kit.cylinder('hub_plate_%d' % k, 0.085, 0.014, B((0, ENG_Y, PROP_Z + dz)), mat=steel, verts=20, axis='y', bevel=0.003))
for i in range(6):
    a = i / 6 * TAU
    hub.append(kit.cylinder('hub_bolt_%d' % i, 0.009, 0.23, B((0.06 * math.cos(a), ENG_Y + 0.06 * math.sin(a), PROP_Z)), mat=steel, verts=6, axis='y'))
hub.append(kit.lathe('hub_cap', [(0.0, 0.0), (0.05, 0.0), (0.045, 0.03), (0.025, 0.055), (0.0, 0.06)], steps=16, mat=steel, smooth=50,
                     loc=B((0, ENG_Y, PROP_Z - 0.10)), rot=(math.pi / 2, 0, 0)))
prop_objs = blades + hub

# ─────────────────────────────── undercarriage ───────────────────────────────
WH_X, WH_Y, WH_Z, WH_R = 0.85, -1.20, -1.0, 0.36
TW_Y, TW_Z, TW_R = -0.62, 3.25, 0.10
gear_fixed, wheels = [], {}
def wheel(name, side, r, w, hub_r):
    tyre = kit.lathe(name + '_tyre', [(r - 0.11, -w * 0.42), (r - 0.07, -w * 0.5), (r - 0.03, -w * 0.47), (r - 0.008, -w * 0.33), (r, -w * 0.12),
                                      (r, w * 0.12), (r - 0.008, w * 0.33), (r - 0.03, w * 0.47), (r - 0.07, w * 0.5), (r - 0.11, w * 0.42)],
                     steps=36, mat=rubber, smooth=60)
    disc = kit.lathe(name + '_disc', [(0.0, w * 0.40), (hub_r, w * 0.40), (hub_r + 0.02, w * 0.34), (r - 0.115, w * 0.18), (r - 0.105, w * 0.40),
                                      (r - 0.105, -w * 0.40), (r - 0.115, -w * 0.18), (hub_r + 0.02, -w * 0.34), (hub_r, -w * 0.40), (0.0, -w * 0.40)],
                     steps=36, mat=alu, smooth=40)
    objs = [tyre, disc]
    for o in objs:
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))          # axle along Blender X
    valve = kit.cylinder(name + '_valve', 0.006, 0.03, (0, 0, r - 0.10), mat=brass, verts=6, axis='x')
    objs.append(valve)
    return objs

for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    ob = wheel('wheel_' + sd, s, WH_R, 0.15, 0.06)
    for o in ob:
        o.data.transform(Matrix.Translation(Vector(B((s * WH_X, WH_Y, WH_Z)))))
    wheels['wheel_' + sd] = ob
    # oleo leg from the axle up to the front spar fitting under the lower wing; a rear strut; the split axle to the
    # fuselage centre line
    axle = (s * (WH_X - 0.10), WH_Y, WH_Z)
    top = (s * 0.70, LO_Y - 0.05, -0.52)
    gear_fixed.append(kit.tube('oleo_%s' % sd, Bs([axle, top]), 0.032, mat=navy_steel, verts=12, squash=(1.0, 0.55)))
    gear_fixed.append(kit.tube('oleo_sleeve_%s' % sd, Bs([(axle[0] * 0.8 + top[0] * 0.2, axle[1] * 0.8 + top[1] * 0.2, axle[2] * 0.8 + top[2] * 0.2),
                                                       (axle[0] * 0.45 + top[0] * 0.55, axle[1] * 0.45 + top[1] * 0.55, axle[2] * 0.45 + top[2] * 0.55)]),
                                 0.038, mat=navy_steel, verts=12))
    gear_fixed.append(kit.tube('rear_strut_%s' % sd, Bs([axle, (s * 0.30, -0.50, -0.05)]), 0.022, mat=navy_steel, verts=10, squash=(1.0, 0.5)))
    gear_fixed.append(kit.tube('axle_%s' % sd, Bs([(s * (WH_X - 0.02), WH_Y, WH_Z), (s * 0.06, -0.55, -0.95)]), 0.020, mat=navy_steel, verts=10))
    gear_fixed.append(kit.cylinder('axle_cap_%s' % sd, 0.035, 0.05, B((s * (WH_X - 0.09), WH_Y, WH_Z)), mat=steel, verts=12, axis='x', bevel=0.006))
    gear_fixed.append(kit.tube('brake_cable_%s' % sd, Bs([(s * (WH_X - 0.1), WH_Y + 0.05, WH_Z + 0.04), (s * 0.5, -0.5, -0.6), (s * 0.35, -0.48, 0.3)]), 0.003, mat=black, verts=4, smooth=3))
gear_fixed.append(kit.box('axle_hinge', (0.16, 0.08, 0.06), B((0, -0.56, -0.95)), mat=navy_steel, bevel=0.01))
# tailwheel: a leaf spring under the tail, a fork, a small solid wheel
gear_fixed.append(kit.strap('tail_spring', Bs([(0, -0.27, 2.70), (0, -0.36, 2.95), (0, -0.47, 3.12), (0, -0.50, 3.20)]), 0.05, 0.012, mat=steel_dk, width_axis=(1, 0, 0), smooth=3))
tw = []
tw.append(kit.cylinder('tw_pivot', 0.022, 0.08, B((0, -0.52, 3.20)), mat=steel_dk, verts=10))
for s in (1, -1):
    tw.append(kit.strap('tw_fork_%d' % s, Bs([(s * 0.04, -0.53, 3.20), (s * 0.04, -0.58, 3.23), (s * 0.04, TW_Y, TW_Z)]), 0.022, 0.006, mat=steel_dk, width_axis=(0, 0, 1), smooth=2))
twh = kit.lathe('tw_tyre', [(0.03, -0.022), (0.075, -0.025), (0.095, -0.018), (0.10, 0.0), (0.095, 0.018), (0.075, 0.025), (0.03, 0.022)], steps=24, mat=rubber, smooth=60)
twh.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y')); twh.data.transform(Matrix.Translation(Vector(B((0, TW_Y, TW_Z)))))
twhub = kit.cylinder('tw_hub', 0.032, 0.055, B((0, TW_Y, TW_Z)), mat=alu, verts=12, axis='x', bevel=0.005)
tw += [twh, twhub]

# ─────────────────────────────── struts and wires ───────────────────────────────
cell = []
def spar_z(le, c, f):
    return le + c * f
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    x = s * (BREAK - 0.06)
    for f, nm in ((0.25, 'f'), (0.68, 'r')):
        lo = (x, y_lo(BREAK) + 0.07, spar_z(LO_LE, LO_C, f))
        up = (x, y_up(BREAK) - 0.06, spar_z(UP_LE, UP_C, f))
        cell.append(kit.tube('istrut_%s%s' % (sd, nm), Bs([lo, up]), 0.03, mat=spruce, verts=10, squash=(1.0, 0.36)))
        for e in (lo, up):
            cell.append(kit.box('fitting_%s%s_%d' % (sd, nm, int(e[1] > 0)), (0.05, 0.07, 0.03), B(e), mat=steel, bevel=0.006))
    # cabane struts: from the upper longerons to the centre section
    for f in (0.25, 0.68):
        z = spar_z(UP_LE, UP_C, f)
        cell.append(kit.tube('cabane_%s%d' % (sd, int(f * 100)), Bs([(s * 0.30, 0.58, z + 0.22), (s * 0.42, UP_Y - 0.05, z)]), 0.018, mat=navy_steel, verts=8, squash=(1.0, 0.45)))
    cell.append(kit.tube('cabane_diag_%s' % sd, Bs([(s * 0.30, 0.60, spar_z(UP_LE, UP_C, 0.68) + 0.22), (s * 0.42, UP_Y - 0.05, spar_z(UP_LE, UP_C, 0.25))]), 0.012, mat=navy_steel, verts=6))
    # flying wires (doubled) from the lower wing root to the top of the struts; landing wires the other way
    for f, dd in ((0.25, -0.025), (0.25, 0.025), (0.68, -0.025), (0.68, 0.025)):
        a = (s * 0.45, LO_Y + 0.07, spar_z(LO_LE, LO_C, f) + dd)
        b = (s * (BREAK - 0.12), y_up(BREAK) - 0.07, spar_z(UP_LE, UP_C, f) + dd)
        cell.append(kit.tube('fwire_%s%d%d' % (sd, int(f * 100), int(dd > 0)), Bs([a, b]), 0.0035, mat=wire, verts=5, squash=(1.0, 0.4)))
    for f in (0.25, 0.68):
        a = (s * 0.42, UP_Y - 0.06, spar_z(UP_LE, UP_C, f))
        b = (s * (BREAK - 0.12), y_lo(BREAK) + 0.07, spar_z(LO_LE, LO_C, f))
        cell.append(kit.tube('lwire_%s%d' % (sd, int(f * 100)), Bs([a, b]), 0.0035, mat=wire, verts=5, squash=(1.0, 0.4)))
    # aileron connecting strut between the upper and lower ailerons (rides on the lower one)

# wing walk on the left lower root: black non-slip strip
walk = kit.box('wing_walk', (0.50, 0.55, 0.003), B((-0.70, 0.0, LO_LE + 0.42)), mat=walkway, segments=1)
kit.subdivide(walk, 3, simple=True)
kit.apply_modifiers(walk); kit.apply_transform(walk, location=True)
kit.deform(walk, lambda P: np.stack([P[:, 0], P[:, 1], [top_y(y_lo(abs(x)), LO_C, min(max((y - LO_LE) / LO_C, 0.01), 0.99)) + 0.0025 + z for x, y, z in P]], 1))
cell.append(walk)

# ─────────────────────────────── cockpit fittings ───────────────────────────────
PANEL_Z = 0.47
pnl_out = []
for i in range(17):
    a = (i / 16 - 0.5) * math.pi
    pnl_out.append((0.36 * math.sin(a), 0.30 + 0.0 * a))
panel_shape = [(-0.37, 0.28), (0.37, 0.28)] + [(0.37 * math.cos(t), 0.50 + 0.12 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
panel = kit.extrude('panel', [(-x, y) for x, y in panel_shape][::-1] if False else [(x, y) for x, y in panel_shape], 0.016, mat=walnut)
# extrude builds in XY with depth along +Z: stand it up facing the pilot (game +z = Blender +Y)
panel.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
kit.apply_transform(panel)
kit.deform(panel, lambda P: np.stack([P[:, 0], P[:, 1] + PANEL_Z, P[:, 2]], 1))
kit.fix_normals(panel)
kit.bevel(panel, 0.004, angle=40)
GAUGES = [('asi', -0.17, 0.47, 0.062, 0, 0), ('alt', 0.0, 0.50, 0.062, 1, 0), ('rpm', 0.17, 0.47, 0.062, 2, 0),
          ('oilp', -0.20, 0.34, 0.036, 3, 0), ('oilt', 0.20, 0.34, 0.036, 0, 1)]
gauge_objs, faces_objs, needles = [], [], {}
for key, gx, gy, r, col, row in GAUGES:
    zf = PANEL_Z + 0.004
    bez = kit.lathe('bezel_' + key, [(r * 0.98, 0.0), (r + 0.008, 0.0), (r + 0.010, 0.006), (r + 0.004, 0.011), (r * 0.98, 0.008)], steps=24, mat=brass, smooth=50)
    bez.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X')); bez.data.transform(Matrix.Translation(Vector(B((gx, gy, zf)))))
    gauge_objs.append(bez)
    # the face: a disc with the atlas cell on it
    n = 24
    vv = [(gx, gy, zf + 0.003)] + [(gx + r * math.cos(a), gy + r * math.sin(a), zf + 0.003) for a in np.linspace(0, TAU, n, endpoint=False)]
    fcs, uvs = [], []
    for k in range(n):
        f = (0, 1 + k, 1 + (k + 1) % n)
        fcs.append(f)
        for idx in f:
            if idx == 0:
                uvs.append(atlas_uv(col, row, 0.5, 0.5))
            else:
                a = (idx - 1) / n * TAU
                uvs.append(atlas_uv(col, row, 0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    face = gmesh('face_' + key, vv, fcs, dial_mat, uvs, smooth=0)
    kit.fix_normals(face)
    faces_objs.append(face)
    nd = kit.extrude('needle_' + key, [(-0.0022, -r * 0.18), (0.0022, -r * 0.18), (0.0012, r * 0.82), (0.0, r * 0.88), (-0.0012, r * 0.82)], 0.0015, mat=needle_mat)
    hubn = kit.cylinder('needle_hub_' + key, 0.006, 0.004, (0, 0, 0.002), mat=needle_mat, verts=10)
    for o in (nd, hubn):
        # the needle points up (game +y) at rest, lying on the face
        o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
        o.data.transform(Matrix.Translation(Vector(B((gx, gy, zf + 0.006)))))
    needles[key] = [nd, hubn]
# compass low in the middle of the panel: a drum with the card band and a lubber line
CP = (0.0, 0.335, 0.525)
comp_case = kit.cylinder('compass_case', 0.05, 0.06, B(CP), mat=black, verts=20, bevel=0.006)
n = 28
band_v, band_f, band_uv = [], [], []
for k in range(n + 1):
    a = k / n * TAU
    for yy in (-0.016, 0.016):
        band_v.append((CP[0] + 0.044 * math.sin(a), CP[1] + yy, CP[2] + 0.044 * math.cos(a)))
for k in range(n):
    a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2
    band_f.append((a, d, c, b))
    u0, u1 = k / n, (k + 1) / n
    band_uv += [atlas_uv(0, 2, u0, 0.0, 4, 1), atlas_uv(0, 2, u1, 0.0, 4, 1), atlas_uv(0, 2, u1, 1.0, 4, 1), atlas_uv(0, 2, u0, 1.0, 4, 1)]
card = gmesh('compass_card', band_v, band_f, dial_mat, band_uv, smooth=0)
comp_win = kit.box('compass_window', (0.05, 0.004, 0.04), B((CP[0], CP[1], CP[2] + 0.051)), mat=glass)
lubber = kit.box('lubber', (0.002, 0.002, 0.03), B((CP[0], CP[1], CP[2] + 0.047)), mat=needle_mat)
gauge_objs += [comp_case, lubber]
# stick, rudder bar, throttle, seat
STICK_P = (0.0, -0.34, 0.74)
stick_objs = [kit.tube('stick_shaft', Bs([STICK_P, (0, 0.05, 0.75), (0, 0.24, 0.78)]), 0.012, mat=steel_dk, verts=8, smooth=2),
              kit.tube('stick_grip', Bs([(0, 0.21, 0.775), (0, 0.33, 0.795)]), 0.019, mat=leather, verts=10),
              kit.cylinder('stick_boot', 0.05, 0.08, B((0, -0.31, 0.74)), radius2=0.02, mat=leather, verts=12)]
RB_P = (0.0, -0.30, 0.05)
rb_objs = [kit.tube('rudder_bar', Bs([(-0.22, -0.30, 0.05), (0.22, -0.30, 0.05)]), 0.014, mat=steel_dk, verts=8)]
for s in (1, -1):
    rb_objs.append(kit.box('pedal_%d' % s, (0.09, 0.03, 0.15), B((s * 0.17, -0.24, 0.02)), rot=(0.5, 0, 0), mat=steel_dk, bevel=0.006))
    rb_objs.append(kit.box('pedal_strap_%d' % s, (0.1, 0.012, 0.04), B((s * 0.17, -0.20, 0.06)), rot=(0.5, 0, 0), mat=leather, bevel=0.004))
rb_objs.append(kit.cylinder('rb_pivot', 0.02, 0.06, B(RB_P), mat=steel, verts=10))
THR_P = (-0.385, 0.28, 0.75)
thr_objs = [kit.tube('throttle_lever', Bs([THR_P, (-0.37, 0.43, 0.75)]), 0.007, mat=steel, verts=6),
            kit.sphere('throttle_knob', 0.017, B((-0.37, 0.445, 0.75)), mat=black, segments=12, rings=6)]
thr_quad = kit.box('throttle_quadrant', (0.02, 0.24, 0.10), B((-0.392, 0.28, 0.75)), mat=brass, bevel=0.006)
seat = [kit.lathe('seat_pan', [(0.0, 0.0), (0.21, 0.0), (0.23, 0.02), (0.24, 0.10), (0.22, 0.11), (0.20, 0.03), (0.0, 0.03)], steps=24, mat=alu, smooth=40,
                  loc=B((0, -0.05, 1.12))),
        kit.box('seat_back', (0.44, 0.03, 0.5), B((0, 0.24, 1.33)), rot=(-0.18, 0, 0), mat=alu, bevel=0.02),
        kit.box('cushion', (0.40, 0.36, 0.17), B((0, 0.075, 1.10)), mat=leather, bevel=0.03),
        kit.box('back_pad', (0.36, 0.05, 0.36), B((0, 0.28, 1.30)), rot=(-0.18, 0, 0), mat=leather, bevel=0.02)]
for s in (1, -1):
    seat.append(kit.strap('belt_%d' % s, Bs([(s * 0.13, 0.55, 1.36), (s * 0.12, 0.38, 1.25), (s * 0.09, 0.12, 1.05), (s * 0.05, 0.04, 0.98)]), 0.045, 0.004, mat=kit.lib('canvas', 'belt'), width_axis=(1, 0, 0), smooth=2))
cockpit_static = [panel] + gauge_objs + faces_objs + [thr_quad, comp_win] + seat + tub

# ─────────────────────────────── the broken wing remains (shown when a wing side is lost) ───────────────────────────────
stubs = {1: [], -1: []}
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    for lvl, (le, c, ylev) in enumerate(((UP_LE, UP_C, y_up(BREAK)), (LO_LE, LO_C, y_lo(BREAK)))):
        # torn fabric: a ragged band round the end of the panel
        af = naca(14)
        verts, faces = [], []
        nA = len(af)
        for k, (t, h, up) in enumerate(af):
            z = le + t * c; y = ylev + h * c
            verts.append((s * (BREAK - 0.01), y, z))
            L = 0.05 + 0.16 * rng.random() * (0.3 + 0.7 * math.sin(math.pi * t))
            verts.append((s * (BREAK + L), y + (rng.random() - 0.5) * 0.04 - (0.03 if up else 0.0) * rng.random(), z + (rng.random() - 0.5) * 0.06))
        for k in range(nA):
            k2 = (k + 1) % nA
            faces.append((2 * k, 2 * k2, 2 * k2 + 1, 2 * k + 1) if s > 0 else (2 * k, 2 * k + 1, 2 * k2 + 1, 2 * k2))
        rag = gmesh('rag_%s%d' % (sd, lvl), verts, faces, kit.material('rag_fabric', YELLOW, rough=0.6, detail='weave', detail_strength=0.4, double_sided=True), None, smooth=30)
        kit.uv_box(rag)
        stubs[s].append(rag)
        # splintered spar ends
        for f in (0.25, 0.68):
            L = 0.18 + 0.2 * rng.random()
            sp = kit.box('spar_end_%s%d%d' % (sd, lvl, int(f * 100)), (L, 0.025, 0.09 * c / 1.45), B((s * (BREAK + L / 2 - 0.02), ylev + 0.01, le + c * f)),
                         rot=(0, rng.uniform(-0.15, 0.15), rng.uniform(-0.1, 0.1)), mat=spruce, bevel=0.004)
            kit.apply_transform(sp, location=True)
            kit.deform(sp, lambda P, s=s: P + np.stack([np.zeros(len(P)), (rng.random(len(P)) - 0.5) * 0.01 * (np.abs(P[:, 0]) > BREAK + 0.05), (rng.random(len(P)) - 0.5) * 0.02 * (np.abs(P[:, 0]) > BREAK + 0.05)], 1))
            stubs[s].append(sp)
        # a broken rib sticking out at an angle
        rb = kit.box('rib_end_%s%d' % (sd, lvl), (0.012, 0.6 * c, 0.05), B((s * (BREAK + 0.05), ylev + 0.03, le + c * 0.45)), rot=(0.3 * (rng.random() - 0.5), 0, 0.4 * s), mat=spruce, bevel=0.003)
        stubs[s].append(rb)
    # a slack aileron cable hanging from the stub
    stubs[s].append(kit.tube('slack_cable_%s' % sd, Bs([(s * (BREAK + 0.02), y_lo(BREAK) - 0.02, LO_LE + 1.0), (s * (BREAK + 0.15), y_lo(BREAK) - 0.3, LO_LE + 1.05),
                                                       (s * (BREAK + 0.1), y_lo(BREAK) - 0.45, LO_LE + 1.12)]), 0.003, mat=wire, verts=4, smooth=3))

# ─────────────────────────────── UVs, colour and wear ───────────────────────────────
fabric_wings = wing_fixed + wing_out[1] + wing_out[-1] + list(ailerons.values()) + tail_fixed + elev[:2] + [rudder_objs[0]]
kit.uv_tube([o for o in cell if 'strut' in o.name] + [o for st in stubs.values() for o in st if 'spar' in o.name or 'rib' in o.name] + [panel])
for o in kit.export_objects():
    if not o.data.uv_layers:
        kit.uv_box(o)

# faded dope: the tops bleached by the sun, a little patchy; the leading edges paler where the rain and sand hit
kit.vary(fabric_wings, value=0.05, hue=0.015, noise=0.05, scale=0.8, seed=3)
kit.coat(fabric_wings, lambda P, N: np.clip(N[:, 2], 0, 1) * (0.2 + 0.5 * kit.noise3(P, 0.9, 3, 4)), color='#edbb52', rough=0.6)
kit.coat(fus, lambda P, N: np.clip(N[:, 2], 0, 1) * (0.25 + 0.5 * kit.noise3(P, 0.6, 3, 5)) * (P[:, 1] > -0.95), color='#40506a', rough=0.6)
# oil: streaks from the engine back along the belly and the lower sides, darker near the cowl
def oil(P, N):
    gz = P[:, 1]; gy = P[:, 2]; gx = -P[:, 0]
    along = np.clip(1 - (gz + 1.9) / 3.2, 0, 1)
    low = np.clip((0.15 - gy) / 0.5, 0, 1)
    streak = kit.noise3(np.stack([gx * 14, gy * 14, gz * 0.6], 1), 1.0, 2, 8)
    return np.clip(along * low * (streak - 0.35) * 2.4, 0, 0.9)
kit.coat([fus] + gear_fixed[:2], oil, color='#151006', rough=0.25)
kit.coat(wing_fixed, lambda P, N: np.clip((0.0 - P[:, 2]) * 3, 0, 1) * np.clip(1 - np.abs(P[:, 0]) / 1.5, 0, 1) * np.clip((kit.noise3(np.stack([P[:, 0] * 8, P[:, 1] * 0.8, P[:, 2] * 8], 1), 1.0, 2, 9) - 0.4) * 2, 0, 1) * 0.6, color='#3a2a10', rough=0.3)
# exhaust soot behind the stubs on the cowl and the fuselage sides
kit.coat(fus, lambda P, N: np.clip(1 - (P[:, 1] + 1.7) / 1.6, 0, 1) * np.clip(np.abs(P[:, 0]) / 0.42 - 0.6, 0, 1) * (0.4 + 0.6 * kit.noise3(P, 0.15, 2, 10)), color='#2a2723', rough=0.8)
kit.coat(heads + rockers, lambda P, N: kit.noise3(P, 0.05, 2, 11) * 0.7, color='#6b6257', rough=0.8)
# scuffed fabric round the cockpit and on the left side where the pilot climbs in
def scuff(P, N):
    gx = -P[:, 0]; gz = P[:, 1]; gy = P[:, 2]
    near = np.exp(-((gz - 0.9) / 0.6) ** 2) * np.clip((gy - 0.2) / 0.4, 0, 1)
    left = np.where(gx < 0, 1.0, 0.45)
    return np.clip(near * left * (kit.noise3(P, 0.08, 3, 12) - 0.3) * 2.2, 0, 1)
kit.coat(fus, scuff, color='#5d6678', rough=0.75)
kit.coat(walk, lambda P, N: kit.noise3(P, 0.05, 3, 13), color='#5a5650', rough=0.95)
kit.coat(wing_fixed, lambda P, N: np.clip(1 - np.abs(-P[:, 0] + 0.75) / 0.45, 0, 1) * np.clip(1 - np.abs(P[:, 1] - (LO_LE + 0.45)) / 0.5, 0, 1) * (P[:, 2] < 0) * kit.noise3(P, 0.06, 3, 14), color='#6e5a35', rough=0.8)
# the cowl ring: polished, with chips and a dull band; engine grime
kit.wear(ring, amount=0.6, color='#cfd2d4', rough=0.5)
kit.coat(ring, lambda P, N: kit.noise3(P, 0.2, 3, 15) * 0.5, color='#9a9c9a', rough=0.45)
kit.coat(barrels + eng, lambda P, N: kit.noise3(P, 0.06, 3, 16) * 0.6, color='#3b3226', rough=0.7)
kit.vary(cell, value=0.06, hue=0.02, seed=5)
kit.wear(stick_objs + thr_objs + seat + [panel], amount=0.5, lighten=0.25)
kit.coat(blades, lambda P, N: np.clip((np.abs(P[:, 2] - ENG_Y) - 0.62) / 0.08, 0, 1) * (np.clip((-(P[:, 1] - PROP_Z)) * 30 + 0.2, 0, 1)), color=kit.linear(0.80, 0.62, 0.30), rough=0.3, metal=1.0)
kit.coat(blades, lambda P, N: np.clip((np.abs(P[:, 2] - ENG_Y) - 1.12) / 0.04, 0, 1), color=kit.linear(0.80, 0.62, 0.30), rough=0.32, metal=1.0)
kit.vary(blades, value=0.04, seed=6)
kit.gradient([o for ob in wheels.values() for o in ob] + tw, 'z', -1.56, -1.25, color_lo='#c9b79a', color_hi='#ffffff')
kit.detail_only(nose_bits_detail + [o for ob in needles.values() for o in ob] + [lubber, comp_win] + [o for o in hub if 'bolt' in o.name] +
                [o for o in seat if 'belt' in o.name] + [o for o in tail_bits if 'cable' in o.name], upto=0)

# ─────────────────────────────── parts ───────────────────────────────
def pv(p):
    return Vector(B(p))
p_prop = kit.part('prop', prop_objs, pivot=B((0, ENG_Y, PROP_Z)))
p_wing = {}
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    p_wing[s] = kit.part('wing_' + sd, wing_out[s], pivot=B((s * BREAK, 0.5, -0.8)))
    hu = (s * AIL[0], hinge_y(y_up(AIL[0]), UP_C, AIL[2] + 0.012), UP_LE + UP_C * (AIL[2] + 0.012))
    hl = (s * AIL_LO[0], hinge_y(y_lo(AIL_LO[0]), LO_C, AIL_LO[2] + 0.012), LO_LE + LO_C * (AIL_LO[2] + 0.012))
    # hinge lines follow the dihedral: tilt each part about the fore-and-aft axis
    kit.part('aileron_%su' % sd, [ailerons['aileron_%su' % sd]], pivot=B(hu), rot=(0, s * UP_DIH, 0), parent_part=p_wing[s])
    kit.part('aileron_%sl' % sd, [ailerons['aileron_%sl' % sd]], pivot=B(hl), rot=(0, s * LO_DIH, 0), parent_part=p_wing[s])
    kit.part('stub_' + sd, stubs[s], pivot=B((s * BREAK, 0.5, -0.8)))
kit.part('elevator', elev, pivot=B((0, TAIL_Y, EL_HINGE + 0.01)))
kit.part('rudder', rudder_objs, pivot=B((0, 0.5, RUD_HINGE + 0.01)))
kit.part('tailwheel', tw, pivot=B((0, -0.52, 3.20)))
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    kit.part('wheel_' + sd, wheels['wheel_' + sd], pivot=B((s * WH_X, WH_Y, WH_Z)))
kit.part('stick', stick_objs, pivot=B(STICK_P))
kit.part('rudder_bar', rb_objs, pivot=B(RB_P))
kit.part('throttle', thr_objs, pivot=B(THR_P))
for key, gx, gy, r, col, row in GAUGES:
    kit.part('needle_' + key, needles[key], pivot=B((gx, gy, PANEL_Z + 0.01)))
kit.part('compass', [card], pivot=B(CP))

# ─────────────────────────────── shade ───────────────────────────────
stub_objs = [o for st in stubs.values() for o in st]
if os.environ.get('BP_TRIS'):
    import re, collections
    agg = collections.Counter()
    for o in kit.export_objects():
        agg[re.sub(r'[._]?\d+$', '', o.name)] += kit.tri_count([o])
    for k, v in agg.most_common(40):
        print('TRIS %6d %s' % (v, k))
    print('TRIS total', sum(agg.values()))
    for o in kit.export_objects():
        if any(k in o.name for k in ('panel', 'face_asi', 'bezel_asi', 'needle_asi', 'cushion', 'tub_floor', 'compass_case', 'stick_grip')):
            P = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            lo, hi = P.min(0), P.max(0)
            print('BBOX %-14s game x %.3f..%.3f  y %.3f..%.3f  z %.3f..%.3f' % (o.name, -hi[0], -lo[0], lo[2], hi[2], lo[1], hi[1]))
    if os.environ.get('BP_TRIS') == 'only':
        sys.exit(0)
# the cockpit is open to the sky: its fittings are baked among themselves (the fuselage skin would make a cave of it)
ck_objs = cockpit_static + [o for ob in needles.values() for o in ob] + [card] + stick_objs + rb_objs + thr_objs
main_objs = [o for o in kit.export_objects() if o not in stub_objs and o not in ck_objs]
kit.bake_ao(ck_objs, distance=0.25, samples=10 if QUICK else 24, refine=0.0, strength=0.75)
kit.bake_ao(main_objs, distance=0.6, ground=-1.56, samples=10 if QUICK else 24, refine=0.0 if QUICK else 0.1)
kit.bake_ao(stub_objs, distance=0.3, samples=8)
kit.dirt([fus] + engine_objs + gear_fixed, amount=0.35)

# ─────────────────────────────── anchors and export ───────────────────────────────
kit.anchor('eye', B((0, 0.98, 1.04)))
for s in (1, -1):
    sd = 'r' if s > 0 else 'l'
    kit.anchor('wheel_' + sd, B((s * WH_X, WH_Y - WH_R, WH_Z)))
    kit.anchor('tip_%su' % sd, B((s * UP_SPAN, y_up(UP_SPAN) + 0.02, UP_LE + UP_C * 0.45)))
    kit.anchor('tip_%sl' % sd, B((s * LO_SPAN, y_lo(LO_SPAN) - 0.03, LO_LE + LO_C * 0.45)))
    kit.anchor('stubtip_' + sd, B((s * (BREAK + 0.1), y_lo(BREAK) - 0.03, LO_LE + LO_C * 0.45)))
    kit.anchor('exhaust_' + sd, B((s * 0.5, ENG_Y - 0.1, ENG_Z + 0.32)))
kit.anchor('tail', B((0, TW_Y - TW_R, TW_Z)))
kit.anchor('nose', B((0, ENG_Y - PROP_R, PROP_Z)))

meta = dict(kind='vehicle', com=[0.0, 0.0, -0.8],
            gear=dict(wheel=[WH_X, WH_Y, WH_Z], wheel_r=WH_R, tail=[0, TW_Y, TW_Z], tail_r=TW_R),
            wing=dict(upper=[UP_SPAN, UP_Y, UP_LE, UP_C], lower=[LO_SPAN, LO_Y, LO_LE, LO_C], brk=BREAK),
            prop=dict(z=PROP_Z, y=ENG_Y, r=PROP_R), cockpit=dict(z0=CK_Z0, z1=CK_Z1, hx=CK_HX),
            body=dict(nose=-2.62, tail=3.92, top=0.74, bottom=-0.50, half_width=FUS_W),
            registration=REG)
stats = kit.export_bpk('biplane', lods=[(0.4, 22), (0.13, 60)], meta=meta, ao=False)

if os.environ.get('BP_CK'):
    kit.preview('biplane', views=(), size=(640, 420), samples=12, ground=-1.56,
                closeups={'ck1': (B((0, 0.45, 0.55)), 0.45, 180, 35), 'ck2': (B((0, 0.45, 0.55)), 0.5, 160, 65)})
    sys.exit(0)
if '--no-preview' not in sys.argv:
    views = ('hero', 'hero_back') if QUICK else ('hero', 'hero_back', 'side', 'top', 'front', 'low')
    kit.preview('biplane', views=views, size=(640, 420) if QUICK else (800, 560), samples=12 if QUICK else 20, ground=-1.56,
                extra=() if QUICK else ('ao', 'wire'),
                closeups=None if QUICK else {'engine': (B((0, 0.06, -2.3)), 0.75, 30, 10), 'cockpit': (B((0, 0.6, 0.6)), 0.6, 180, 45),
                                             'wingrib': (B((2.0, 1.35, -0.9)), 0.8, 60, 50), 'tail': (B((0, 0.4, 3.3)), 0.9, 120, 15),
                                             'gear': (B((0.85, -1.1, -1.0)), 0.6, 70, 5)})


# ─────────────────────────────── the debris of a broken wing: biplane_bits ───────────────────────────────
kit.reset()
register_ribtape()
fab_ds = kit.material('bits_fabric', YELLOW, rough=0.5, detail='ribtape', detail_strength=0.8, double_sided=True)
spr_ds = kit.material('bits_spruce', '#c9a06a', rough=0.5, detail='wood', detail_strength=0.8, double_sided=True)
rnd = np.random.default_rng(11)

def ragged(o, amount, axis_fn):
    """push the boundary vertices of an open sheet about: a torn edge"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts:
        if v.is_boundary:
            v.co += Vector(axis_fn(v.co)) * float(rnd.uniform(-amount, amount))
    bm.to_mesh(o.data); bm.free(); o.data.update()

def chunk(name, span, t0, t1, c=1.4, th=0.11):
    """a piece of wing: upper and lower fabric over a rib and a stub of spar, torn round the edges"""
    af = [(t, h, up) for t, h, up in naca(12) if t0 <= t <= t1]
    up = [p for p in af if p[2]][::-1]; lo = [p for p in af if not p[2]]
    objs = []
    for nm, pts in (('u', up), ('l', lo)):
        def fn(u, v, pts=pts):
            T = np.interp(v, np.linspace(0, 1, len(pts)), [p[0] for p in pts]); Hh = np.interp(v, np.linspace(0, 1, len(pts)), [p[1] for p in pts])
            return (u - 0.5) * span, (T - (t0 + t1) / 2) * c, Hh * c - 0.03 + 0.004 * np.sin(np.pi * u * span / RIB) ** 2 * (1 if nm == 'u' else -1)
        sh = kit.surface(name + '_' + nm, fn, 8, 8, mat=fab_ds)
        ragged(sh, 0.05, lambda co: (1.0, 0.6, 0.0))
        objs.append(sh)
    rib = kit.box(name + '_rib', (0.012, (t1 - t0) * c * 0.95, 0.09), (rnd.uniform(-0.2, 0.2) * span, 0, 0.0), mat=spr_ds, bevel=0.002)
    spar = kit.box(name + '_spar', (span * 0.9, 0.025, 0.08), (0.05, 0, -0.005), rot=(0, rnd.uniform(-0.2, 0.2), 0), mat=spr_ds, bevel=0.003)
    return objs + [rib, spar]

panel = chunk('panel', 0.85, 0.12, 0.62)
tip_objs = []
def tipfn(u, v):
    a = v * math.tau
    q = u
    e = 1 - np.sqrt(np.clip(1 - q * q, 0, 1))
    c = 1.4 * (1 - e) + 0.06
    zl = 0.42 * 1.4 * e
    x = q * 0.45
    t = 0.5 - 0.5 * np.cos(a)
    yt = 5 * 0.11 * (0.2969 * np.sqrt(t) - 0.1260 * t - 0.3516 * t ** 2 + 0.2843 * t ** 3 - 0.1036 * t ** 4) * np.sign(np.sin(a) + 1e-9)
    return x, zl + t * c - 0.7, yt * c
tipo = kit.surface('tip_skin', tipfn, 6, 20, mat=fab_ds, closed_v=True)
ragged(tipo, 0.06, lambda co: (1.0, 0.3, 0.2))
tip_objs = [tipo, kit.tube('tip_bow', [(0.45 * math.sin(a), -0.7 + 0.7 * (1 - math.cos(a)) * 0.95 + 0.01, 0) for a in np.linspace(0, math.pi, 9)], 0.006, mat=spr_ds, verts=6)]
spar_o = kit.box('spar_bit', (0.03, 0.9, 0.075), (0, 0, 0), mat=spr_ds, bevel=0.003)
kit.subdivide(spar_o, 2, simple=True); kit.apply_modifiers(spar_o)
kit.deform(spar_o, lambda P: P + np.stack([rnd.normal(0, 0.006, len(P)) * (np.abs(P[:, 1]) > 0.38), np.where(np.abs(P[:, 1]) > 0.38, rnd.uniform(-0.08, 0.06, len(P)) * np.sign(P[:, 1]), 0), rnd.normal(0, 0.004, len(P)) * (np.abs(P[:, 1]) > 0.38)], 1))
def shredfn(u, v):
    return (u - 0.5) * 0.5, (v - 0.5) * 0.36 + 0.03 * np.sin(u * 7), 0.06 * np.sin(u * 3.0) * np.cos(v * 2.5) + 0.04 * (u - 0.5) ** 2
shred = kit.surface('shred_skin', shredfn, 6, 5, mat=fab_ds)
ragged(shred, 0.06, lambda co: (0.7, 0.7, 0.1))
for o in kit.export_objects():
    if not o.data.uv_layers:
        kit.uv_box(o)
bits_fab = [o for o in kit.export_objects() if o.data.materials[0] == fab_ds]
kit.vary(bits_fab, value=0.06, hue=0.02, seed=2)
kit.coat(bits_fab, lambda P, N: kit.noise3(P, 0.2, 3, 3) * 0.5, color='#a37a2a', rough=0.7)       # dirt and torn dope
kit.part('panel', panel, pivot=(0, 0, 0))
kit.part('tip', tip_objs, pivot=(0.2, 0, 0))
kit.part('spar', [spar_o], pivot=(0, 0, 0))
kit.part('shred', [shred], pivot=(0, 0, 0))
kit.export_bpk('biplane_bits', ao=dict(distance=0.15, samples=8), meta=dict(kind='debris'))
