"""The hot tub on the pool deck (src/52b-pool.js): an 84-inch (2.13 m) acrylic spa in a slatted composite
cabinet, set halfway into the deck so its lip stands 0.42 m above the boards.

  - a moulded pearl-white acrylic shell: four reclined corner seats, cool-down benches along the sides, a
    footwell with jets round it; the lip rolls over the cabinet;
  - jets with chrome faces in the seat backs and the footwell, four soft headrest pillows at the corner seats;
  - a stainless waterfall spout in the back wall, LED lights in the shell (a main light in the footwell and a
    ring of small ones under the lip);
  - a topside control panel on the lip by the entry (display and membrane buttons), two air control knobs;
  - a step box and a stainless grab rail at the entry; the insulated cover folded in half and stood up on its
    lifter behind the tub.

In the game: placed at the middle of the tub at deck height and turned half round (rotation.y = PI), so Blender +X
is the cabin's +x and Blender +Y faces the cabin (the entry, steps and controls are on that side). Origin: middle of
the tub, top of the deck boards.
Materials the game changes: 'spa_led' (the shell lights), 'spa_screen' (the panel display: the game's live picture),
'spa_power' (the panel's power LED).
Anchors: 'seat_1'..'seat_4' (the eyes of someone sitting in each corner seat; data: seat = height of the seat),
'panel' (the topside panel face), 'waterfall' (middle of the spout's mouth; data: width), 'lamp' (main light).
meta: half (cabinet half size), inner (half size of the opening), corner (its corner radius), top (lip), floor,
water (full water level), step (top of the step box and its extent).

    /opt/bl/venv/bin/python models/spa.py       -> models/out/spa.bpk, build/preview/spa_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np

kit.reset()
rng = np.random.default_rng(23)
QUICK = '--quick' in sys.argv
TAU = 2 * math.pi

# ── measures ──
HS = 1.065                 # half the cabinet
HI, RC = 0.975, 0.24       # half the opening in the shell, its corner radius
TOP, WATER, FLOOR = 0.42, 0.25, -0.55
FW, FR = 0.47, 0.18        # footwell half size and corner radius
CAB_BOT = -0.06

# ── materials ──
acrylic = kit.material('spa_acrylic', '#ecebe6', rough=0.1, env=1.0)
cabinet = kit.material('spa_cabinet', '#7b6a5a', rough=0.7, detail='wood', detail_strength=0.6)
trim = kit.material('spa_trim', '#4d4540', rough=0.6, detail='wood', detail_strength=0.4)
chrome = kit.lib('chrome', 'spa_chrome')
steel = kit.lib('stainless', 'spa_steel', rough=0.22)
alu = kit.lib('aluminium', 'spa_alu', rough=0.4)
jet_dark = kit.material('spa_jet_dark', '#2a2c2e', rough=0.45)
pillow = kit.material('spa_pillow', '#3a3d40', rough=0.55)
vinyl = kit.material('spa_cover', '#6c655d', rough=0.62, detail='weave', detail_strength=0.35, detail_scale=0.5)
panel_mat = kit.material('spa_panel', '#d9d8d2', rough=0.35)
button = kit.material('spa_button', '#b9bcbf', rough=0.4)
led = kit.material('spa_led', '#d9f2ff', rough=0.1, emissive='#000000', emissive_strength=0.0, own=True)
power_led = kit.material('spa_power', '#3a4a3a', rough=0.2, emissive='#000000', emissive_strength=0.0, own=True)
off = np.zeros((16, 32, 3), np.uint8); off[:] = (6, 20, 18)
kit.image('spa_scr_off', off, srgb=True, fmt='PNG', wrap='clamp')
screen = kit.material('spa_screen', '#ffffff', rough=0.1, map='spa_scr_off', own=True)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def d_in(x, y, h, r):
    """distance inside a rounded square of half size h, corner radius r (negative outside)"""
    qx, qy = np.abs(x) - (h - r), np.abs(y) - (h - r)
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return -out


def seat_level(x, y):
    th = np.arctan2(y, x)
    corner = smooth(0.55, 0.92, np.abs(np.sin(2 * th)))
    return -0.04 - 0.14 * corner


def shell_z(x, y):
    d = d_in(x, y, HI, RC)
    S = seat_level(x, y)
    zb = TOP - 0.05 * smooth(0.0, 0.045, d) - (TOP - 0.05 - S) * smooth(0.045, 0.27, d)
    zb = zb - 0.02 * smooth(0.3, 0.42, d) * (1 - smooth(0.42, 0.5, d))          # a slight dish in the seat pans
    t = smooth(-0.04, 0.075, d_in(x, y, FW, FR))
    z = zb * (1 - t) + FLOOR * t
    return np.where(d < 0, TOP, z)


# ── the shell ──
N = 56
shell = kit.surface('shell', lambda u, v: (-HI + 2 * HI * u, -HI + 2 * HI * v, shell_z(-HI + 2 * HI * u, -HI + 2 * HI * v)), N, N, mat=acrylic, smooth=80)
# the lip: from the edge of the moulding out over the top of the cabinet and rolled down its sides
LIP = [(0.0, TOP), (0.05, TOP), (0.075, TOP - 0.004), (0.088, TOP - 0.016), (0.092, TOP - 0.035), (0.092, TOP - 0.06)]


def rsq_path(h, r, n_side=10, n_corner=6):
    """points round a rounded square (counter-clockwise) and their outward normals"""
    P, Nn = [], []
    for k in range(4):
        a0 = k * math.pi / 2
        cx, cy = (h - r) * math.cos(a0 + math.pi / 4) * math.sqrt(2), (h - r) * math.sin(a0 + math.pi / 4) * math.sqrt(2)
        for j in range(n_corner + 1):
            a = a0 + j / n_corner * math.pi / 2
            P.append((cx + r * math.cos(a), cy + r * math.sin(a))); Nn.append((math.cos(a), math.sin(a)))
        # the straight side to the next corner
        a1 = a0 + math.pi / 2
        nx, ny = math.cos(a1), math.sin(a1)
        sx, sy = P[-1]
        ex, ey = (h - r) * math.cos(a1 + math.pi / 4) * math.sqrt(2) + r * nx, (h - r) * math.sin(a1 + math.pi / 4) * math.sqrt(2) + r * ny
        for j in range(1, n_side):
            t = j / n_side
            P.append((sx + (ex - sx) * t, sy + (ey - sy) * t)); Nn.append((nx, ny))
    return P, Nn


# the lip ring: its inner edge follows the square edge of the moulded surface
def lip_ring():
    V, F = [], []
    path, nrm = rsq_path(HI, 0.06, 14, 5)
    m = len(LIP)
    for (px, py), (nx, ny) in zip(path, nrm):
        # inner point: on the square boundary of the moulding along the same direction
        for e, z in LIP:
            V.append((px + nx * e, py + ny * e, z))
    n = len(path)
    for i in range(n):
        for j in range(m - 1):
            a, b = i * m + j, ((i + 1) % n) * m + j
            F.append((a, b, b + 1, a + 1))
    return kit.mesh_object('lip', V, F, acrylic, smooth=True)


lip = lip_ring()
kit.fix_normals(lip)
shell_parts = [shell, lip]

# ── cabinet: corner posts, vertical slats, a top rail under the lip ──
cab, cab_small = [], []
for sx in (-1, 1):
    for sy in (-1, 1):
        cab.append(kit.box('post_%d_%d' % (sx, sy), (0.1, 0.1, TOP - 0.06 - CAB_BOT), (sx * (HS - 0.05), sy * (HS - 0.05), (TOP - 0.06 + CAB_BOT) / 2), mat=trim, bevel=0.012))
for side in range(4):
    a = side * math.pi / 2
    ux, uy = -math.sin(a), math.cos(a)            # along the side
    nx, ny = math.cos(a), math.sin(a)             # outward
    L = 2 * HS - 0.2
    n = int(L / 0.103)
    w = L / n
    for k in range(n):
        s = -L / 2 + (k + 0.5) * w
        h = TOP - 0.11 - CAB_BOT
        cab.append(kit.box('slat_%d_%d' % (side, k), (0.02, w - 0.008, h + rng.uniform(-0.002, 0.002)), (nx * (HS - 0.012) + ux * s, ny * (HS - 0.012) + uy * s, CAB_BOT + h / 2),
                           rot=(0, 0, a), mat=cabinet, bevel=0.004))
    cab.append(kit.box('rail_%d' % side, (0.03, 2 * HS - 0.18, 0.05), (nx * (HS - 0.008), ny * (HS - 0.008), TOP - 0.085), rot=(0, 0, a), mat=trim, bevel=0.008))

# ── jets: chrome-faced, in the seat backs, the benches and round the footwell ──
jets, jets_small = [], []


def surf_point(th, z_target, r_lo, r_hi):
    """the point on the shell along the ray at angle th where its height is z_target, and the shell's normal"""
    c, s = math.cos(th), math.sin(th)
    lo, hi = r_lo, r_hi
    for _ in range(40):
        mid = (lo + hi) / 2
        if float(shell_z(mid * c, mid * s)) > z_target:
            hi = mid
        else:
            lo = mid
    r = (lo + hi) / 2; x, y = r * c, r * s
    e = 0.004
    fx = (float(shell_z(x + e, y)) - float(shell_z(x - e, y))) / (2 * e)
    fy = (float(shell_z(x, y + e)) - float(shell_z(x, y - e))) / (2 * e)
    n = np.array([-fx, -fy, 1.0]); n /= np.linalg.norm(n)
    return np.array([x, y, z_target]), n


def turned(name, prof, loc, n, mat, steps=16):
    o = kit.lathe(name, prof, steps=steps, mat=mat)
    from mathutils import Vector
    q = Vector((0, 0, 1)).rotation_difference(Vector(tuple(n)))
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
    o.location = tuple(loc)
    kit.apply_transform(o, location=True)
    return o


def jet(name, th, z, r_lo, r_hi, size=1.0):
    p, n = surf_point(th, z, r_lo, r_hi)
    s = size
    jets.append(turned(name + '_face', [(0.0, 0.004 * s), (0.016 * s, 0.006 * s), (0.032 * s, 0.006 * s), (0.036 * s, 0.002 * s), (0.036 * s, -0.004 * s)], p, n, chrome, 16))
    jets_small.append(turned(name + '_eye', [(0.0, 0.0085 * s), (0.008 * s, 0.009 * s), (0.014 * s, 0.0075 * s), (0.015 * s, 0.006 * s)], p, n, jet_dark, 10))


diag = HI * math.sqrt(2)
for k in range(4):
    th = math.pi / 4 + k * math.pi / 2
    S = float(seat_level(math.cos(th), math.sin(th)))
    for j, dz in enumerate((0.14, 0.26, 0.38)):
        for side in (-1, 1):
            jet('jet_c%d_%d_%d' % (k, j, side), th + side * 0.085, S + dz, 0.4, diag + 0.05, 1.0 if j else 1.15)
    # the bench on the side after this corner
    thb = th + math.pi / 4
    for side in (-1, 1):
        jet('jet_b%d_%d' % (k, side), thb + side * 0.22, -0.04 + 0.18, 0.5, HI + 0.05, 0.85)
    # footwell jets
    for side in (-1, 1):
        jet('jet_f%d_%d' % (k, side), thb + side * 0.3, FLOOR + 0.17, 0.2, 0.7, 0.85)

# ── lights: the main light in the footwell wall facing the entry, small LEDs under the lip ──
lights = []
p, n = surf_point(-math.pi / 2, FLOOR + 0.22, 0.2, 0.7)
LAMP = (p, n)
lights.append(turned('lamp_ring', [(0.0, 0.003), (0.05, 0.004), (0.056, 0.0), (0.056, -0.004)], p, n, chrome, 20))
lights.append(turned('lamp_lens', [(0.0, 0.009), (0.03, 0.008), (0.046, 0.005)], p, n, led, 16))
for k in range(8):
    th = k / 8 * TAU + math.pi / 8
    p2, n2 = surf_point(th, TOP - 0.085, 0.4, diag + 0.05)
    lights.append(turned('led_%d' % k, [(0.0, 0.006), (0.006, 0.0045), (0.009, 0.0), (0.009, -0.003)], p2, n2, led, 8))

# ── waterfall: a stainless spout in the back wall ──
spout = []
wp, wn = surf_point(-math.pi / 2, TOP - 0.04, 0.5, HI + 0.02)
SPOUT_Y = wp[1]
spout.append(kit.box('spout_body', (0.34, 0.06, 0.035), (0, SPOUT_Y + 0.012, TOP - 0.045), mat=steel, bevel=0.008))
spout.append(kit.box('spout_lip', (0.30, 0.035, 0.006), (0, SPOUT_Y + 0.05, TOP - 0.062), mat=steel, bevel=0.002))
spout.append(kit.box('spout_mouth', (0.27, 0.01, 0.008), (0, SPOUT_Y + 0.066, TOP - 0.058), mat=jet_dark, bevel=0.002))
spout.append(kit.box('spout_led', (0.20, 0.006, 0.006), (0, SPOUT_Y + 0.044, TOP - 0.066), mat=led, bevel=0.002))

# ── pillows on the corner seats ──
pillows = []
for k in range(4):
    th = math.pi / 4 + k * math.pi / 2
    c, s = math.cos(th), math.sin(th)
    rr = diag - RC * (math.sqrt(2) - 1) - 0.06
    o = kit.box('pillow_%d' % k, (0.30, 0.10, 0.13), (rr * c, rr * s, TOP - 0.02), rot=(0, 0, th + math.pi / 2), mat=pillow, bevel=0.04, segments=3)
    kit.deform(o, lambda P, c=c, s=s: P + np.stack([np.zeros(len(P)), np.zeros(len(P)), -0.02 * ((P[:, 0] * -s + P[:, 1] * c) / 0.15) ** 2], 1))
    pillows.append(o)
    # the moulded pocket the pillow clips into is part of the shell; two dark clips show under it
    pillows.append(kit.box('pillow_clip_%d' % k, (0.06, 0.02, 0.03), ((rr + 0.045) * c, (rr + 0.045) * s, TOP - 0.065), rot=(0, 0, th + math.pi / 2), mat=jet_dark, bevel=0.005))

# ── topside panel on the lip by the entry, facing the bathers ──
panel, panel_small = [], []
PX, PY = 0.52, HI + 0.035
tilt = math.radians(50)
from mathutils import Euler, Vector, Matrix
R = Euler((tilt, 0, math.pi), 'XYZ').to_matrix()           # its face (+Z) turned to look along -Y and up
fwd = R @ Vector((0, 0, 1))


def on_panel(u, v, lift):
    return Vector((PX, PY, TOP + 0.03)) + R @ Vector((u, v, lift))


body = kit.box('panel_body', (0.30, 0.13, 0.04), tuple(on_panel(0, 0, -0.012)), rot=tuple(Euler((tilt, 0, math.pi), 'XYZ')), mat=panel_mat, bevel=0.012, segments=2)
panel.append(body)
panel.append(kit.box('panel_bezel', (0.12, 0.06, 0.006), tuple(on_panel(-0.07, 0.012, 0.009)), rot=tuple(Euler((tilt, 0, math.pi), 'XYZ')), mat=jet_dark, bevel=0.003))
sv = [on_panel(-0.07 + du * 0.05, 0.012 + dv * 0.022, 0.0125) for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
panel.append(kit.mesh_object('panel_screen', [tuple(v) for v in sv], [(0, 1, 2, 3)], screen, uvs=[(0, 1), (1, 1), (1, 0), (0, 0)]))
for k, (u, v) in enumerate(((0.035, 0.03), (0.08, 0.03), (0.125, 0.03), (0.035, -0.025), (0.08, -0.025), (0.125, -0.025))):
    b = kit.cylinder('panel_btn_%d' % k, 0.014, 0.006, (0, 0, 0), mat=button, verts=14, bevel=0.003)
    b.rotation_euler = Euler((tilt, 0, math.pi), 'XYZ'); b.location = tuple(on_panel(u - 0.03, v, 0.009))
    kit.apply_transform(b, location=True); panel_small.append(b)
pl = kit.cylinder('panel_power_led', 0.004, 0.003, (0, 0, 0), mat=power_led, verts=8)
pl.rotation_euler = Euler((tilt, 0, math.pi), 'XYZ'); pl.location = tuple(on_panel(-0.125, -0.04, 0.009)); kit.apply_transform(pl, location=True)
panel_small.append(pl)
PANEL = on_panel(0, 0, 0.01)
# two air control knobs on the lip
for k, x in enumerate((-0.42, -0.28)):
    panel.append(kit.cylinder('air_ring_%d' % k, 0.032, 0.008, (x, HI + 0.04, TOP + 0.004), mat=chrome, verts=20, bevel=0.003))
    panel.append(kit.lathe('air_knob_%d' % k, [(0.0, 0.03), (0.018, 0.029), (0.024, 0.02), (0.025, 0.0)], steps=16, mat=jet_dark, loc=(x, HI + 0.04, TOP + 0.006)))
    panel_small.append(kit.box('air_tick_%d' % k, (0.004, 0.018, 0.003), (x, HI + 0.04 - 0.01, TOP + 0.036), mat=panel_mat))

# ── entry: a step box and a grab rail ──
entry = []
ST_W, ST_D, ST_H = 0.9, 0.4, 0.21
entry.append(kit.box('step_tread', (ST_W, ST_D, 0.03), (0, HS + ST_D / 2, ST_H - 0.015), mat=trim, bevel=0.01))
for k in range(int(ST_W / 0.1)):
    entry.append(kit.box('step_slat_%d' % k, (0.092, 0.02, ST_H - 0.03), (-ST_W / 2 + 0.05 + k * 0.1, HS + ST_D - 0.012, (ST_H - 0.03) / 2), mat=cabinet, bevel=0.004))
for sx in (-1, 1):
    entry.append(kit.box('step_side_%d' % sx, (0.02, ST_D - 0.03, ST_H - 0.03), (sx * (ST_W / 2 - 0.01), HS + ST_D / 2 - 0.01, (ST_H - 0.03) / 2), mat=cabinet, bevel=0.004))
RX = -0.62
rail = kit.tube('grab_rail', [(RX, HS + 0.30, 0.0), (RX, HS + 0.30, 0.62), (RX, HS + 0.25, 0.86), (RX, HS + 0.06, 0.95), (RX, HS - 0.12, 0.86), (RX, HS - 0.16, 0.66)], 0.019, mat=steel, verts=12, smooth=5)
entry.append(rail)
entry.append(kit.cylinder('grab_rail_base', 0.06, 0.01, (RX, HS + 0.30, 0.005), mat=steel, verts=20, bevel=0.003))
entry.append(kit.sphere('grab_rail_cap', 0.021, (RX, HS - 0.16, 0.66), mat=steel, segments=12, rings=6))

# ── the cover, folded and standing on its lifter behind the tub ──
cover, lifter = [], []
CY = -(HS + 0.2)
CZ0, CZ1 = 0.16, 0.16 + 1.07
for k, dy in enumerate((0.047, -0.047)):
    # two halves, 8-9 cm of foam in vinyl each, standing on the edge that seals on the lip; the fold on top
    o = kit.box('cover_half_%d' % k, (2 * HS, 0.088, CZ1 - CZ0), (0, CY + dy, (CZ0 + CZ1) / 2), mat=vinyl, bevel=0.028, segments=2)
    cover.append(o)
cover.append(kit.tube('cover_fold', [(-HS + 0.02, CY, CZ1 - 0.02), (HS - 0.02, CY, CZ1 - 0.02)], 0.045, mat=vinyl, verts=12))
for sx in (-1, 1):
    for side in (-1, 1):
        cover.append(kit.strap('cover_strap_%d_%d' % (sx, side), [(sx * 0.75, CY + side * 0.1, CZ0 + 0.35), (sx * 0.75, CY + side * 0.105, CZ0 + 0.12), (sx * 0.75, CY + side * 0.085, CZ0 - 0.02)],
                               0.04, 0.004, mat=vinyl, width_axis=(1, 0, 0), smooth=3))
    cover.append(kit.box('cover_clip_%d' % sx, (0.05, 0.02, 0.04), (sx * 0.75, CY + 0.09, CZ0 - 0.03), mat=jet_dark, bevel=0.006))
    cover.append(kit.box('cover_handle_%d' % sx, (0.16, 0.02, 0.03), (sx * 0.4, CY + 0.098, CZ1 - 0.14), mat=jet_dark, bevel=0.008))
for sx in (-1, 1):
    x = sx * (HS + 0.07)
    lifter.append(kit.box('lifter_plate_%d' % sx, (0.10, 0.16, 0.012), (x, -HS - 0.06, 0.006), mat=alu, bevel=0.004))
    lifter.append(kit.tube('lifter_arm_%d' % sx, [(x, -HS - 0.06, 0.012), (x, -HS - 0.12, 0.5), (x, CY, 1.0), (x, CY, CZ1 - 0.02)], 0.017, mat=alu, verts=10, smooth=4))
    lifter.append(kit.box('lifter_pivot_%d' % sx, (0.05, 0.05, 0.08), (x, -HS - 0.06, 0.05), mat=alu, bevel=0.006))
    lifter.append(kit.cylinder('lifter_ram_%d' % sx, 0.012, 0.5, (x - sx * 0.035, -HS - 0.09, 0.3), mat=jet_dark, verts=8, rot=(0.12, 0, 0)))
lifter.append(kit.tube('lifter_bar', [(-HS - 0.07, CY, CZ1 - 0.02), (HS + 0.07, CY, CZ1 - 0.02)], 0.017, mat=alu, verts=10))
lifter.append(kit.tube('lifter_tray', [(-HS - 0.07, CY, CZ0 - 0.03), (HS + 0.07, CY, CZ0 - 0.03)], 0.015, mat=alu, verts=10))
for sx in (-1, 1):
    lifter.append(kit.tube('lifter_tray_arm_%d' % sx, [(sx * (HS + 0.07), CY, CZ0 - 0.03), (sx * (HS + 0.07), -HS - 0.1, 0.35)], 0.013, mat=alu, verts=8))

# ── surfaces ──
kit.uv_box([o for o in kit.export_objects() if o.name != 'panel_screen'])
kit.uv_tube([o for o in cab if o.name.startswith('slat')], axis='z')
kit.uv_tube([o for o in lifter if 'arm' in o.name or 'bar' in o.name or 'tray' in o.name or 'ram' in o.name])
kit.vary([o for o in cab if o.name.startswith('slat')] + [o for o in entry if 'slat' in o.name or 'side' in o.name], value=0.08, hue=0.03, noise=0.05, scale=0.2, seed=5)
kit.gradient(cab, 'z', CAB_BOT, 0.15, color_lo='#8d8478', color_hi='#ffffff')
kit.coat(cab + entry, lambda P, N: np.clip(N[:, 2], 0, 1) * 0.5 * kit.noise3(P, 0.3, 2, 4), color='#9c9184', rough=0.85)    # sun-faded tops
kit.wear(cab + entry, amount=0.5, lighten=0.2, breakup=0.6)
kit.vary(shell_parts, value=0.02, noise=0.03, scale=0.4, seed=9)
# 'sterling marble' acrylic: soft pearl-grey veils through the white
kit.tint(shell_parts, fn=lambda P, N: (0.9 + 0.1 * np.clip(np.abs(kit.noise3(P * np.array([1, 1, 2.5]), 0.18, 3, 21) - 0.5) * 6, 0, 1))[:, None] * np.array([[1.0, 1.0, 1.01]]))
# the acrylic: a faint scum line at the water, a little wear on the seat edges
kit.coat(shell_parts, lambda P, N: np.clip(1 - np.abs(P[:, 2] - (WATER + 0.005)) / 0.012, 0, 1) * 0.45, color='#c9c4b6', rough=0.4)
kit.vary(cover, value=0.04, noise=0.06, scale=0.5, seed=2)
kit.coat(cover, lambda P, N: np.clip(N[:, 2] + 0.2, 0, 1) * 0.5 * kit.noise3(P, 0.4, 2, 7), color='#8f877c', rough=0.75)    # sun-bleached
kit.wear(cover, amount=0.4, lighten=0.15, breakup=0.7)
kit.wear(jets + spout + lifter + [rail], amount=0.5, lighten=0.15, breakup=0.6, scale=0.03)
kit.detail_only(jets_small + panel_small + [o for o in cover if 'strap' in o.name or 'clip' in o.name], upto=0)
kit.detail_only([o for o in lights if o.name.startswith('led_')] + [o for o in pillows if 'clip' in o.name], upto=1)

kit.bake_ao(distance=0.3, samples=16, refine=0.08, spacing=0.05)
kit.dirt(cab + entry + lifter, amount=0.4)
kit.ground_shadow(z=0.0, reach=0.6)

# ── anchors ──
for k in range(4):
    th = math.pi / 4 + k * math.pi / 2
    c, s = math.cos(th), math.sin(th)
    S = float(seat_level(c, s))
    kit.anchor('seat_%d' % (k + 1), (0.6 * c, 0.6 * s, S + 0.75), rot=(0, 0, th - math.pi / 2), seat=S)
kit.anchor('panel', tuple(PANEL), rot=(0, 0, 0))
kit.anchor('waterfall', (0, SPOUT_Y + 0.066, TOP - 0.062), rot=(0, 0, math.pi), width=0.27)
kit.anchor('lamp', tuple(LAMP[0]), rot=(0, 0, 0))

meta = dict(kind='spa', half=HS, inner=HI, corner=RC, top=TOP, floor=FLOOR, water=WATER,
            step=dict(top=ST_H, x0=-ST_W / 2, x1=ST_W / 2, y0=HS, y1=HS + ST_D), rail=[RX, HS + 0.30], cover=dict(y=CY, half=0.12, top=CZ1))
kit.export_bpk('spa', lods=[(0.4, 12), (0.14, 35)], meta=meta)

if '--no-preview' not in sys.argv:
    views = ('hero', 'top') if QUICK else ('hero', 'hero_back', 'side', 'top')
    kit.preview('spa', views=views, size=(640, 480), samples=14, ground=-0.6, extra=() if QUICK else ('ao',),
                closeups=None if QUICK else {'panel': (tuple(PANEL), 0.25, 200, 45), 'seat': ((0.5, 0.5, -0.1), 0.6, 225, 40)})
