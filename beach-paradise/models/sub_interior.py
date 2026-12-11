"""The submarine, inside (src/54-submarine.js): the control room of DSV-07 MERIDIAN (models/submarine.py).

A cramped compartment in the pressure hull between two bulkheads: painted plating on T-section ring frames,
non-skid deck plates over the battery space, the pilot's station forward (a console with the camera, sonar and
radar screens the game draws, a depth readout, analogue depth / pressure / battery / oxygen / trim gauges and a
heading dial whose needles the game moves, switch panels with labels, an overhead panel with the hull alarm),
a pilot seat with a joystick and a throttle, a viewport each side with its bolted frame and thick acrylic,
the ladder up the trunk to the hatch, the ballast valve manifold with hand wheels and gauges, electronics
racks, life support (oxygen, CO2 scrubber), emergency gear (fire extinguisher, first-aid box, oxygen candles),
a fold-down chart desk, pipe runs and cable trays along the curve of the hull with clamps, a ventilation
duct, LED light fittings and the watertight door aft.

Same axes and origin as models/submarine.py: the hull axis, game z forward is -z, y up; in Blender X to port,
-Y forward, Z up. The room runs from z = -9.6 (forward bulkhead) to -1.0 (aft bulkhead); the deck is at
y = -1.15. It is drawn only while somebody is inside (no shadows, its own lighting: see the game module).

Moving parts (all needles turn about their dial's own axis: assetPose(m, part, 0, a, 0), positive = clockwise
as you look at the dial):
  'needle_depth' (0..1500 m over 270 degrees), 'needle_press' (0..160 atm, 270 degrees), 'needle_batt'
  (0..100 %), 'needle_o2' (15..25 %), 'needle_trim' (-30..+30 degrees of pitch, 0 = up), 'compass' (the
  heading card: turn it by -heading), 'joystick' (assetPose(m, 'joystick', fore, 0, side) radians),
  'throttle' (assetPose(m, 'throttle', a): positive = pushed forward).
Materials the game replaces or changes: 'scr_cam', 'scr_sonar', 'scr_radar', 'scr_depth' (screens with UVs
0..1, replaced by the game's own pictures), 'alarm' (the hull alarm lamp), 'int_lamp' (the light fittings).
Anchors: 'pilot_eye' (the seated pilot's eyes, looking forward), 'seat' (front of the seat cushion), 'ladder'
(foot of the ladder), 'trunk_top' (under the hatch). meta: walk (the free floor: x0, x1, z0, z1 in game axes),
obstacles ([x, z, r] circles), lamps ([x, y, z] in game axes: the room's light fittings).

    /opt/bl/venv/bin/python models/sub_interior.py [--quick | --no-preview]  -> models/out/sub_interior.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector, Euler

QUICK = '--quick' in sys.argv
kit.reset()
rng = np.random.default_rng(7)
TAU = 2 * math.pi

# ───────────────────────── materials (indoors: env low, they mirror no sky) ─────────────────────────
ENV = 0.15
paint = kit.paint('int_paint', '#d9d9d1', gloss=0.45, env=ENV)
paint_frame = kit.paint('frame_paint', '#cfd0c8', gloss=0.45, env=ENV)
blue = kit.paint('int_blue', '#3c5a78', gloss=0.5, env=ENV)
console = kit.material('console', '#2c3034', rough=0.5, metal=0.2, detail='grunge', detail_strength=0.3, env=ENV)
console_lt = kit.material('console_lt', '#4a5056', rough=0.45, metal=0.3, detail='brushed', detail_strength=0.4, env=ENV)
deck = kit.material('deck_plate', '#5d6062', rough=0.55, metal=0.6, detail='nonskid', detail_strength=1.0, env=ENV)
steel = kit.lib('stainless', 'int_steel', env=ENV)
steel_dk = kit.lib('steel_dark', 'int_steel_dark', env=ENV)
alu = kit.lib('aluminium', 'int_alu', rough=0.4, env=ENV)
rubber = kit.lib('rubber', 'int_rubber', env=ENV)
blackp = kit.lib('plastic_black', 'int_black', env=ENV)
cushion = kit.material('seat_cushion', '#454b55', rough=0.8, detail='weave', detail_strength=0.7, env=ENV)
red = kit.paint('red_paint', '#b3261e', gloss=0.6, env=ENV)
yellow = kit.paint('yellow_paint', '#d9a821', gloss=0.6, env=ENV)
green = kit.paint('green_paint', '#2f7a46', gloss=0.6, env=ENV)
brass = kit.lib('brass', 'int_brass', env=ENV)
cable = kit.material('cable', '#2a2b2d', rough=0.6, env=ENV)
cable_o = kit.material('cable_orange', '#c8662a', rough=0.6, env=ENV)
glass = kit.material('vp_glass', '#9fc6c8', rough=0.03, alpha=0.18, blend='blend', env=0.6)
lamp = kit.material('int_lamp', '#fff8ec', rough=0.3, emissive='#fff6e6', emissive_strength=2.2, own=True)
alarm = kit.material('alarm', '#5a1410', rough=0.2, emissive='#ff2a1a', emissive_strength=0.0, own=True)
led_g = kit.material('led_green', '#3cff7a', rough=0.3, emissive='#3cff7a', emissive_strength=1.2)
led_a = kit.material('led_amber', '#ffb030', rough=0.3, emissive='#ffb030', emissive_strength=1.2)

# ───────────────────────── measures ─────────────────────────
RI = 2.82                 # inside face of the plating
FW = 0.16                 # depth of a ring frame
FIN = RI - FW             # inner edge of the frames
FLOOR = -1.15
YF, YA = -9.6, -1.0       # forward and aft bulkheads
HATCH_Y, TRUNK_R = -5.2, 0.42
SAIL_TOP = 6.4            # models/submarine.py
VP = dict(y=-6.0, z=0.25, r=0.27)        # the pilot viewports, both sides: same as models/submarine.py
SEAT_Y = -7.35
EYE = (0.0, SEAT_Y - 0.12, 0.2)
LAMPS = [(sx * 0.52, y) for y in (-8.0, -6.6, -3.9, -2.3) for sx in (1, -1)]


def hull_x(z, r=RI):
    return math.sqrt(max(r * r - z * z, 0.0))


def arc_pts(r, y, phis):
    """points on a circle of radius r round the hull axis at station y; phi from the top, port positive"""
    return [(r * math.sin(p), y, r * math.cos(p)) for p in phis]


PHI_FLOOR = math.acos((FLOOR - 0.06) / RI)     # the plating meets the deck here

objs = {k: [] for k in ('paint', 'frame', 'metal', 'small', 'console', 'print')}

# ───────────────────────── the plating and the frames ─────────────────────────
def lining_fn(U, V):
    y = YF + (YA - YF) * U
    p = -PHI_FLOOR + 2 * PHI_FLOOR * V
    return RI * np.sin(p), y, RI * np.cos(p)


lining = kit.surface('lining', lining_fn, 34, 56, mat=paint, smooth=60)
# open where the trunk comes through and where the viewports are: cut exact edges, then drop the faces inside
me = lining.data
bm = bmesh.new(); bm.from_mesh(me)
H = TRUNK_R + 0.01
for co, no in (((0, HATCH_Y - H, 0), (0, 1, 0)), ((0, HATCH_Y + H, 0), (0, 1, 0)), ((-H, 0, 0), (1, 0, 0)), ((H, 0, 0), (1, 0, 0)),
               ((0, VP['y'] - VP['r'], 0), (0, 1, 0)), ((0, VP['y'] + VP['r'], 0), (0, 1, 0)), ((0, 0, VP['z'] - VP['r']), (0, 0, 1)), ((0, 0, VP['z'] + VP['r']), (0, 0, 1))):
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no)
dead = []
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.y - HATCH_Y) < H and abs(c.x) < H and c.z > 2:
        dead.append(f)
    if abs(c.y - VP['y']) < VP['r'] and abs(c.z - VP['z']) < VP['r'] and abs(c.x) > 1.5:
        dead.append(f)
bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES')
bm.to_mesh(me); bm.free(); me.update()
# normals towards the axis: the room sees the inside face
me = lining.data
if np.mean([p.normal.z * p.center.z + p.normal.x * p.center.x for p in me.polygons]) > 0:
    for p in me.polygons:
        p.flip()
    me.update()
objs['paint'].append(lining)


def keep_phi(y, phi):
    """is this angle clear of the viewports at station y?"""
    z = RI * math.cos(phi)
    side = 1 if phi > 0 else -1
    return not (abs(y - VP['y']) < VP['r'] + 0.16 and abs(z - VP['z']) < VP['r'] + 0.14)


def frame(y, k):
    phis = np.linspace(-PHI_FLOOR, PHI_FLOOR, 61)
    runs, cur = [], []
    for p in phis:
        ok = keep_phi(y, p) and not (abs(y - HATCH_Y) < TRUNK_R + 0.1 and abs(p) < 0.2)
        if ok:
            cur.append(p)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    out = []
    for ri, run in enumerate(runs):
        if len(run) < 2:
            continue
        # the web: a flat strip from the plating in to the flange
        V, F = [], []
        for p in run:
            V += [(RI * math.sin(p), y - 0.006, RI * math.cos(p)), (FIN * math.sin(p), y - 0.006, FIN * math.cos(p)),
                  (FIN * math.sin(p), y + 0.006, FIN * math.cos(p)), (RI * math.sin(p), y + 0.006, RI * math.cos(p))]
        n = len(run)
        for i in range(n - 1):
            a, b = i * 4, (i + 1) * 4
            F += [(a, b, b + 1, a + 1), (a + 3, a + 2, b + 2, b + 3)]
        web = kit.mesh_object('frame_web_%d_%d' % (k, ri), V, F, paint_frame)
        # the flange: a band on the inner edge
        fl = kit.surface('frame_flange_%d_%d' % (k, ri), lambda U, Vv, run=run: (
            (FIN - 0.006 * Vv * 0) * np.sin(run[0] + (run[-1] - run[0]) * U), y - 0.045 + 0.09 * Vv, (FIN) * np.cos(run[0] + (run[-1] - run[0]) * U)),
            max(len(run) - 1, 1), 1, mat=paint_frame, thickness=0.012, smooth=60)
        out += [web, fl]
    return out


FRAMES = [y for y in np.arange(-9.3, -1.2, 0.6)]
for k, y in enumerate(FRAMES):
    objs['frame'] += frame(y, k)

# the bulkheads: flat plates filling the hull with stiffeners
for name, y, s in (('fwd', YF, 1), ('aft', YA, -1)):
    ph = np.linspace(-PHI_FLOOR, PHI_FLOOR, 49)
    pts = [(RI * math.sin(p), RI * math.cos(p)) for p in ph]
    V = [(x, y, z) for x, z in pts] + [(0, y, FLOOR - 0.06)]
    F = [(i, i + 1, len(pts)) for i in range(len(pts) - 1)] + [(len(pts) - 1, 0, len(pts))]
    bh = kit.mesh_object('bulkhead_' + name, V, F, paint)
    if (bh.data.polygons[0].normal.y > 0) != (s > 0):
        pass
    me = bh.data
    for p in me.polygons:
        if (p.normal.y > 0) != (s > 0):
            p.flip()
    me.update()
    objs['paint'].append(bh)
    for x in (-1.6, -0.8, 0.8, 1.6):
        top = hull_x(0) if False else math.sqrt(max(RI * RI - x * x, 0)) - 0.05
        objs['frame'].append(kit.box('bh_stiff_%s_%d' % (name, int(x * 10)), (0.012, 0.1, top - FLOOR), (x, y + s * 0.05, (top + FLOOR) / 2), mat=paint_frame, bevel=0.003))

# ───────────────────────── the deck: tread plates over the battery space ─────────────────────────
XW = hull_x(FLOOR) - 0.02
cols = [-XW, -1.25, 0.0, 1.25, XW]
rows = np.linspace(YF + 0.02, YA - 0.02, 11)
for i in range(len(cols) - 1):
    for j in range(len(rows) - 1):
        x0, x1, y0, y1 = cols[i] + 0.003, cols[i + 1] - 0.003, rows[j] + 0.003, rows[j + 1] - 0.003
        objs['metal'].append(kit.box('deck_%d_%d' % (i, j), (x1 - x0, y1 - y0, 0.012), ((x0 + x1) / 2, (y0 + y1) / 2, FLOOR - 0.006), mat=deck, bevel=0.003))
        for cx in (x0 + 0.04, x1 - 0.04):
            for cy in (y0 + 0.04, y1 - 0.04):
                if abs(cx) < XW - 0.1:
                    objs['small'].append(kit.rivet('deck_screw_%d_%d_%d_%d' % (i, j, int(cx * 100), int(cy * 100)), (cx, cy, FLOOR + 0.0005), (0, 0, 1), 0.008, height=0.002, mat=steel_dk, segments=6))
# the battery hatch: a flush lifting ring
objs['metal'].append(kit.lathe('battery_ring', [(0.035, 0.0), (0.045, 0.0), (0.045, 0.004), (0.035, 0.004)], steps=12, mat=steel, loc=(0.6, -3.2, FLOOR + 0.001)))
# kick strips where the deck meets the curve of the hull
for side in (1, -1):
    objs['paint'].append(kit.box('kick_%d' % side, (0.02, YA - YF, 0.12), (side * (XW - 0.01), (YF + YA) / 2, FLOOR + 0.05), mat=console, bevel=0.003))

# ───────────────────────── the pictures: dials, labels, panels ─────────────────────────
from PIL import Image, ImageDraw, ImageFont
FONT = '/usr/share/fonts/truetype/dejavu/'


def font(name, size):
    try:
        return ImageFont.truetype(FONT + name, size)
    except OSError:
        return ImageFont.load_default()


AW = AH = 1024
atlas = Image.new('RGBA', (AW, AH), (40, 42, 44, 255))
dr = ImageDraw.Draw(atlas)
CELL = 256


def dial(cx0, cy0, title, unit, lo, hi, step, big, sweep=270, start=-135, red_from=None, amber_from=None, fmt='%d', dark=False, labels=None):
    """a gauge face in a 256 cell: ticks over `sweep` degrees from `start` (0 = up, clockwise)"""
    bg = (18, 20, 22, 255) if dark else (238, 233, 220, 255)
    ink = (225, 228, 222, 255) if dark else (28, 28, 28, 255)
    dr.rectangle((cx0, cy0, cx0 + CELL - 1, cy0 + CELL - 1), fill=(30, 30, 32, 255))
    dr.ellipse((cx0 + 4, cy0 + 4, cx0 + CELL - 5, cy0 + CELL - 5), fill=bg)
    c = (cx0 + 128, cy0 + 128)
    v = lo
    while v <= hi + 1e-6:
        a = math.radians(start + (v - lo) / (hi - lo) * sweep)
        isbig = abs((v - lo) / big - round((v - lo) / big)) < 1e-6
        col = ink
        if red_from is not None and v >= red_from:
            col = (200, 40, 28, 255)
        elif amber_from is not None and v >= amber_from:
            col = (215, 140, 30, 255)
        r0 = 94 if isbig else 104
        dr.line([(c[0] + math.sin(a) * r0, c[1] - math.cos(a) * r0), (c[0] + math.sin(a) * 116, c[1] - math.cos(a) * 116)], fill=col, width=4 if isbig else 2)
        if isbig:
            txt = labels.get(v, fmt % v) if labels else fmt % v
            dr.text((c[0] + math.sin(a) * 74, c[1] - math.cos(a) * 74), txt, font=font('DejaVuSans-Bold.ttf', 19), fill=ink, anchor='mm')
        v += step
    dr.text((c[0], c[1] + 40), title, font=font('DejaVuSans-Bold.ttf', 17), fill=ink, anchor='mm')
    dr.text((c[0], c[1] + 60), unit, font=font('DejaVuSans.ttf', 15), fill=ink, anchor='mm')
    return (cx0, cy0, CELL, CELL)


D_DEPTH = dial(0, 0, 'DEPTH', 'x100 m', 0, 15, 0.5, 1, red_from=12.5, amber_from=12.0, fmt='%d')
D_PRESS = dial(256, 0, 'PRESSURE', 'atm', 0, 160, 5, 20, red_from=145, amber_from=121)
D_BATT = dial(512, 0, 'BATTERY', '%', 0, 100, 5, 20, sweep=180, start=-90)
D_O2 = dial(768, 0, 'OXYGEN', '% O2', 15, 25, 0.5, 1, sweep=180, start=-90, fmt='%d')
D_TRIM = dial(0, 256, 'TRIM', 'deg', -30, 30, 5, 10, sweep=120, start=-60, labels={-30: '30', -20: '20', -10: '10', 0: '0'})
# the heading card: a rose that turns under a fixed lubber line
cx0, cy0 = 256, 256
dr.rectangle((cx0, cy0, cx0 + CELL - 1, cy0 + CELL - 1), fill=(20, 22, 24, 255))
dr.ellipse((cx0 + 4, cy0 + 4, cx0 + CELL - 5, cy0 + CELL - 5), fill=(16, 18, 20, 255))
c = (cx0 + 128, cy0 + 128)
for d in range(0, 360, 5):
    a = math.radians(d); big = d % 30 == 0
    dr.line([(c[0] + math.sin(a) * (96 if big else 106), c[1] - math.cos(a) * (96 if big else 106)), (c[0] + math.sin(a) * 118, c[1] - math.cos(a) * 118)], fill=(235, 235, 230, 255), width=3 if big else 1)
    if big:
        t = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(d, str(d // 10))
        dr.text((c[0] + math.sin(a) * 78, c[1] - math.cos(a) * 78), t, font=font('DejaVuSans-Bold.ttf', 22 if t.isalpha() else 17), fill=(255, 200, 60, 255) if t == 'N' else (235, 235, 230, 255), anchor='mm')
D_COMP = (cx0, cy0, CELL, CELL)
D_HYD = dial(512, 256, 'HP AIR', 'bar', 0, 250, 10, 50, red_from=230)
D_CLOCK = dial(768, 256, 'CABIN', 'mbar', 900, 1100, 10, 50)
# labels: white engraved plates, 4 per row, 256 x 64
LABELS = ['MAIN BALLAST', 'VENT FWD', 'VENT AFT', 'BLOW FWD', 'BLOW AFT', 'TRIM PUMP', 'HP AIR', 'O2 SUPPLY', 'CO2 SCRUBBER', 'O2 CANDLES', 'FIRST AID', 'FIRE',
          'SALOON', 'HATCH', 'NAV LIGHTS', 'THRUSTERS']
LAB = {}
for i, t in enumerate(LABELS):
    x0, y0 = (i % 4) * 256, 512 + (i // 4) * 64
    bg = {'FIRST AID': (30, 120, 60, 255), 'FIRE': (190, 30, 24, 255), 'O2 CANDLES': (210, 160, 30, 255)}.get(t, (226, 226, 220, 255))
    ink = (255, 255, 255, 255) if t in ('FIRST AID', 'FIRE') else (24, 24, 24, 255)
    dr.rectangle((x0 + 2, y0 + 2, x0 + 253, y0 + 61), fill=bg, outline=(90, 90, 90, 255), width=2)
    dr.text((x0 + 128, y0 + 32), t, font=font('DejaVuSans-Bold.ttf', 28 if len(t) < 12 else 23), fill=ink, anchor='mm')
    LAB[t] = (x0, y0, 256, 64)
# a switch panel: rows of legends under the toggles (512 x 128) and a breaker panel (512 x 256)
SWP = (0, 768, 512, 128)
dr.rectangle((0, 768, 511, 895), fill=(46, 50, 54, 255))
legends = [['PUMP 1', 'PUMP 2', 'HYD', 'SONAR', 'CAM', 'LIGHTS'], ['NAV', 'VHF', 'GPS', 'FANS', 'O2', 'CO2']]
for r_, row in enumerate(legends):
    for k, t in enumerate(row):
        dr.text((42 + k * 85, 768 + 50 + r_ * 64), t, font=font('DejaVuSans-Bold.ttf', 15), fill=(230, 232, 226, 255), anchor='mm')
BRK = (512, 768, 512, 256)
dr.rectangle((512, 768, 1023, 1023), fill=(200, 202, 196, 255))
dr.text((768, 790), '24 V DC DISTRIBUTION', font=font('DejaVuSans-Bold.ttf', 22), fill=(20, 20, 20, 255), anchor='mm')
for r_ in range(3):
    for k in range(8):
        x = 540 + k * 60; y = 820 + r_ * 66
        dr.rectangle((x, y, x + 40, y + 44), fill=(28, 28, 30, 255))
        dr.rectangle((x + 12, y + 8 + (k + r_) % 2 * 14, x + 28, y + 22 + (k + r_) % 2 * 14), fill=(220, 220, 214, 255))
        dr.text((x + 20, y + 54), 'CB%d' % (r_ * 8 + k + 1), font=font('DejaVuSans.ttf', 11), fill=(20, 20, 20, 255), anchor='mm')
# a small first-aid cross and a fire symbol for the boxes
FA = (0, 896, 128, 128)
dr.rectangle((0, 896, 127, 1023), fill=(30, 120, 60, 255))
dr.rectangle((44, 910, 84, 1010), fill=(255, 255, 255, 255)); dr.rectangle((14, 940, 114, 980), fill=(255, 255, 255, 255))
NAV = (128, 896, 384, 128)                      # a static chart picture for the nav rack display
for k in range(40):
    dr.line([(128 + k * 10, 896), (128 + k * 10, 1023)], fill=(20, 60, 90, 255))
dr.rectangle((128, 896, 511, 1023), outline=(60, 160, 200, 255), width=3)
for k in range(6):
    pts = [(128 + i * 16, 960 + 20 * math.sin(i * 0.4 + k) + k * 8 - 20) for i in range(25)]
    dr.line(pts, fill=(60 + k * 25, 140 + k * 15, 200, 255), width=2)
apx = np.asarray(atlas).copy()
kit.image('int_print', apx, srgb=True, fmt='WEBP', quality=90, wrap='clamp')
printm = kit.material('int_print', '#ffffff', rough=0.35, map='int_print', env=ENV)
# the screens: own materials, replaced in the game by its live pictures
off = np.zeros((18, 32, 3), np.uint8); off[:] = (8, 14, 16)
kit.image('scr_off', off, srgb=True, fmt='PNG', wrap='clamp')
SCR = {n: kit.material('scr_' + n, '#ffffff', rough=0.1, map='scr_off', emissive='#0a1214', emissive_strength=0.5, own=True, env=ENV) for n in ('cam', 'sonar', 'radar', 'depth')}


def prot(n, hint=(0, 0, 1)):
    """Euler that turns a flat picture (facing local +Z, its top towards local +Y) to face n, top as near `hint` as it can"""
    n = Vector(n).normalized(); h = Vector(hint)
    up = (h - n * n.dot(h)).normalized()
    right = up.cross(n)
    return Matrix((right, up, n)).transposed().to_euler()


def uvbox(box):
    x, y, w, h = box
    return (x / AW, (x + w) / AW), (1 - (y + h) / AH, 1 - y / AH)


def plate(name, box, w, h, loc, n, mat=printm, hint=(0, 0, 1)):
    """a flat picture w x h facing n, centred on loc; UVs from an atlas box (None: 0..1 for a live screen, whose
    canvas / render-target picture the game uploads bottom row first, so v runs the other way)"""
    rot = prot(n, hint)
    (u0, u1), (v0, v1) = uvbox(box) if box is not None else ((0, 1), (1, 0))
    V = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    o = kit.mesh_object(name, V, [(0, 1, 2, 3)], mat, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    o.rotation_euler = rot; o.location = loc
    kit.apply_transform(o, location=True)
    return o


def disc(name, box, r, loc, nrm, mat=printm, n=28):
    rot = prot(nrm)
    (u0, u1), (v0, v1) = uvbox(box)
    V = [(0, 0, 0)] + [(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, TAU, n + 1)[:-1]]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
    uv = []
    for f in F:
        for vi in f:
            x, y, _ = V[vi]
            uv.append((uc + x / r * (u1 - u0) / 2 * 0.98, vc + y / r * (v1 - v0) / 2 * 0.98))
    o = kit.mesh_object(name, V, F, mat, uvs=uv)
    o.rotation_euler = rot; o.location = loc
    kit.apply_transform(o, location=True)
    return o


def panel_frame(rot):
    return Euler(rot).to_matrix()


# ───────────────────────── the pilot's console ─────────────────────────
DESK_Z = FLOOR + 0.76
DESK_Y0, DESK_Y1 = -8.35, -8.8            # front edge (towards the pilot), back edge
SLOPE_TOP = (-9.12, DESK_Z + 0.5)          # top of the sloping gauge panel (y, z)
SCR_Y = -9.2
cw = 1.5
# the desk: a cabinet with a rounded front edge, kick space, panel doors
objs['console'].append(kit.box('desk_cab', (2 * cw, 9.55 + DESK_Y0 - 0.12, DESK_Z - FLOOR - 0.04), (0, (YF + 0.02 + DESK_Y0 + 0.1) / 2, (DESK_Z + FLOOR) / 2 - 0.02), mat=console, bevel=0.01))
objs['console'].append(kit.box('desk_top', (2 * cw + 0.04, 9.6 + DESK_Y0 - 0.02, 0.04), (0, (YF + DESK_Y0 + 0.02) / 2, DESK_Z), mat=console_lt, bevel=0.012, segments=2))
for k in range(4):
    x = -1.1 + k * 0.735
    objs['console'].append(kit.box('desk_door_%d' % k, (0.68, 0.01, DESK_Z - FLOOR - 0.24), (x, DESK_Y0 + 0.11, (DESK_Z + FLOOR) / 2 + 0.02), mat=console, bevel=0.004))
    objs['metal'].append(kit.box('desk_pull_%d' % k, (0.12, 0.02, 0.018), (x + 0.25, DESK_Y0 + 0.125, DESK_Z - 0.1), mat=steel, bevel=0.004))
# the sloping gauge panel and the screen wall
def slanted(name, y0, z0, y1, z1, w, t, mat):
    L_ = math.hypot(y1 - y0, z1 - z0); ang = math.atan2(z1 - z0, y0 - y1)
    o = kit.box(name, (w, L_, t), (0, (y0 + y1) / 2, (z0 + z1) / 2), rot=(-ang, 0, 0), mat=mat, bevel=0.01)
    return o, ang


slope, SLOPE_ANG = slanted('gauge_panel', DESK_Y1, DESK_Z + 0.01, SLOPE_TOP[0], SLOPE_TOP[1], 2 * cw, 0.05, console_lt)
objs['console'].append(slope)
objs['console'].append(kit.box('screen_wall', (2 * cw + 0.2, 0.08, 1.35), (0, SCR_Y - 0.04, SLOPE_TOP[1] + 0.62), rot=(0.12, 0, 0), mat=console, bevel=0.015))
for side in (1, -1):
    objs['console'].append(kit.box('screen_wing_%d' % side, (0.9, 0.08, 1.2), (side * 1.48, SCR_Y + 0.2, SLOPE_TOP[1] + 0.58), rot=(0.1, 0, side * 0.5), mat=console, bevel=0.015))
# panel normal of the slope (pointing up and back at the pilot)
nS = Vector((0, math.sin(SLOPE_ANG), math.cos(SLOPE_ANG)))
nS = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), 0.5).normalized()
ROT_SLOPE = (math.pi / 2 - SLOPE_ANG, 0, 0)


def on_slope(t, x, lift=0.028):
    """a point on the gauge panel: t from its bottom (0) to its top (1), x across"""
    y = DESK_Y1 + (SLOPE_TOP[0] - DESK_Y1) * t
    z = DESK_Z + 0.01 + (SLOPE_TOP[1] - DESK_Z - 0.01) * t
    n = Vector((0, math.sin(SLOPE_ANG), math.cos(SLOPE_ANG)))
    return Vector((x, y, z)) + n * lift, n


# screens on the screen wall and the wings: bezels with the live pictures
def screen(name, mat_key, w, h, loc, n):
    n = Vector(n).normalized(); rot = prot(n)
    loc = Vector(loc)
    bez = kit.box(name + '_bezel', (w + 0.07, h + 0.07, 0.04), tuple(loc - n * 0.015), rot=rot, mat=blackp, bevel=0.008)
    objs['console'].append(bez)
    s = plate(name, None, w, h, tuple(loc + n * 0.007), n, mat=SCR[mat_key])
    return s


# a plane facing +Y (towards the pilot) is Euler(pi/2, 0, pi) ... compute: plate faces local +Z; turn +Z to +Y
FACE_AFT = (-math.pi / 2, math.pi, 0)
cam_rot = (FACE_AFT[0] + 0.12, FACE_AFT[1], FACE_AFT[2])
def wall_y(z):
    """y of the screen wall's face (it leans 0.12 rad forward) at height z"""
    return SCR_Y - 0.04 + 0.04 * math.cos(0.12) - (z - (SLOPE_TOP[1] + 0.62)) * math.sin(0.12)


screens = [screen('scr_cam', 'cam', 1.15, 0.65, (0, wall_y(SLOPE_TOP[1] + 0.78) + 0.03, SLOPE_TOP[1] + 0.78), (0, math.cos(0.12), math.sin(0.12)))]
for side, key in ((1, 'sonar'), (-1, 'radar')):
    ang = side * 0.5
    screens.append(screen('scr_' + key, key, 0.56, 0.56, (side * 1.43, SCR_Y + 0.24 + 0.05, SLOPE_TOP[1] + 0.68), (-math.sin(ang) * math.cos(0.1), math.cos(ang) * math.cos(0.1), math.sin(0.1))))
screens.append(screen('scr_depth', 'depth', 0.62, 0.155, (0, wall_y(SLOPE_TOP[1] + 0.27) + 0.03, SLOPE_TOP[1] + 0.27), (0, math.cos(0.12), math.sin(0.12))))

# gauges on the slope: dial face (atlas), bezel ring, needle (a part)
needles = {}


def gauge(name, box, t, x, r=0.085, part=None, needle_col=red, static_angle=None):
    p, n = on_slope(t, x, 0.03)
    rot = prot(n)
    face = disc(name + '_face', box, r, tuple(p), n)
    objs['print'].append(face)
    ring = kit.lathe(name + '_bezel', [(r + 0.002, -0.02), (r + 0.016, -0.02), (r + 0.016, 0.008), (r + 0.006, 0.012), (r + 0.002, 0.006)], steps=28, mat=steel, loc=tuple(p), rot=tuple(rot))
    objs['metal'].append(ring)
    pin = []
    V = [(-0.006, -0.012, 0), (0.006, -0.012, 0), (0.0015, r * 0.86, 0), (-0.0015, r * 0.86, 0)]
    nd = kit.mesh_object(name + '_needle', V, [(0, 1, 2, 3)], needle_col)
    kit.solidify(nd, 0.003)
    nd.rotation_euler = rot; nd.location = tuple(p + n * 0.004)
    kit.apply_transform(nd, location=True)
    hub = kit.cylinder(name + '_hub', 0.011, 0.008, tuple(p + n * 0.008), rot=tuple(rot), mat=blackp, verts=10)
    if part:
        needles[part] = (kit.part(part, [nd, hub], pivot=tuple(p), rot=tuple(rot)), p, n)
    else:
        objs['metal'] += [nd, hub]
        if static_angle is not None:
            nd.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(-static_angle, 4, n) @ Matrix.Translation(-p) @ nd.matrix_world
    return p, n, rot


gauge('g_depth', D_DEPTH, 0.6, -0.62, r=0.1, part='needle_depth')
gauge('g_press', D_PRESS, 0.6, -0.35, r=0.1, part='needle_press')
gauge('g_batt', D_BATT, 0.6, 0.35, r=0.085, part='needle_batt', needle_col=blackp)
gauge('g_o2', D_O2, 0.6, 0.6, r=0.085, part='needle_o2', needle_col=blackp)
gauge('g_trim', D_TRIM, 0.6, 0.86, r=0.075, part='needle_trim', needle_col=blackp)
gauge('g_hyd', D_HYD, 0.6, -0.88, r=0.075, static_angle=math.radians(-135 + 180 / 250 * 270))
# the heading card in the middle: the rose turns (a part), the lubber line stays
cp, cn = on_slope(0.6, 0.0, 0.03)
crot = prot(cn)
card = disc('compass_card', D_COMP, 0.1, tuple(cp + cn * 0.002), cn)
needles['compass'] = (kit.part('compass', [card], pivot=tuple(cp), rot=tuple(crot)), cp, cn)
objs['metal'].append(kit.lathe('compass_bezel', [(0.102, -0.02), (0.12, -0.02), (0.12, 0.012), (0.106, 0.016), (0.102, 0.008)], steps=32, mat=steel, loc=tuple(cp), rot=tuple(crot)))
lub = kit.box('compass_lubber', (0.006, 0.03, 0.004), tuple(cp + cn * 0.012 + Euler(crot).to_matrix() @ Vector((0, 0.09, 0))), rot=tuple(crot), mat=yellow)
objs['metal'].append(lub)
# rows of toggle switches with their legends on the slope below the gauges, LEDs above each
for r_ in range(2):
    t = 0.18 - r_ * 0.0 + r_ * 0.0
    for k in range(6):
        x = -0.75 + k * 0.3 / 1.0
        p, n = on_slope(0.12 + r_ * 0.2, -0.85 + k * 0.34, 0.03)
        rot = prot(n)
        objs['metal'].append(kit.box('tg_base_%d_%d' % (r_, k), (0.03, 0.04, 0.012), tuple(p), rot=tuple(rot), mat=steel, bevel=0.003))
        lev = kit.cylinder('tg_lever_%d_%d' % (r_, k), 0.004, 0.035, tuple(p + n * 0.02), rot=tuple(rot), mat=steel, verts=6)
        lev.rotation_euler.x += 0.4 if (k + r_) % 3 else -0.4
        objs['small'].append(lev)
        objs['small'].append(kit.cylinder('tg_led_%d_%d' % (r_, k), 0.005, 0.006, tuple(p + n * 0.006 + Vector((0, -0.03, 0.02))), rot=tuple(rot), mat=led_g if (k + r_) % 4 else led_a, verts=8))
    pp, nn = on_slope(0.06 + r_ * 0.2, 0.0, 0.031)
    objs['print'].append(plate('sw_legend_%d' % r_, (0, 768 + r_ * 64, 512, 64), 2.04, 0.1, tuple(pp), nn))

# the overhead panel above the screens: breakers, the alarm lamp
OH = Vector((0, -8.75, 1.95))
ohn = Vector((0, 0.64, -0.77)).normalized()
oh_rot = prot(ohn)
ohm = oh_rot.to_matrix()
objs['console'].append(kit.box('overhead_panel', (1.2, 0.5, 0.12), tuple(OH - ohn * 0.07), rot=oh_rot, mat=console, bevel=0.012))
objs['print'].append(plate('overhead_breakers', BRK, 0.9, 0.42, tuple(OH), ohn))
for side in (1, -1):
    objs['metal'].append(kit.tube('overhead_hanger_%d' % side, [tuple(OH - ohn * 0.1 + Vector((side * 0.5, 0.1, 0.12))), (side * 0.5, -8.6, math.sqrt(RI * RI - 0.25) - 0.18)], 0.02, mat=steel_dk, verts=8))
ALARM = OH + ohm @ Vector((0.52, 0.0, 0.0)) + ohn * 0.02
al = kit.sphere('alarm_lamp', 0.05, tuple(ALARM + Vector((0, 0.1, -0.05))), mat=alarm, segments=14, rings=7, scale=(1, 1, 0.8))
objs['metal'].append(kit.cylinder('alarm_base', 0.06, 0.03, tuple(ALARM + Vector((0, 0.1, -0.02))), mat=blackp, verts=14))

# ───────────────────────── the pilot's seat, joystick and throttle ─────────────────────────
SEAT_Z = FLOOR + 0.5
objs['metal'].append(kit.cylinder('seat_post', 0.06, 0.42, (0, SEAT_Y, FLOOR + 0.23), mat=steel_dk, verts=14))
objs['metal'].append(kit.lathe('seat_foot', [(0, 0), (0.3, 0), (0.28, 0.025), (0.08, 0.06), (0, 0.06)], steps=24, mat=steel_dk, loc=(0, SEAT_Y, FLOOR)))
objs['console'].append(kit.box('seat_frame', (0.52, 0.52, 0.05), (0, SEAT_Y, SEAT_Z - 0.03), mat=steel_dk, bevel=0.01))
# a bucket seat: the cushions are sculpted sheets with raised side bolsters and a lumbar roll, stitched down the middle
def _seat_sheet(name, w, d, bol, lift, t, n, base, thick):
    """u across (port to starboard), v along t (pan: aft from the front edge; back: up from the pan); the sheet faces n
    (u, t, n right-handed); the side bolsters rise towards n, a lumbar / thigh roll in the middle"""
    def f(U, V):
        e = np.abs(2 * U - 1)
        rise = bol * np.clip((e - 0.55) / 0.45, 0, 1) ** 1.6 + lift * np.sin(np.pi * V) * (1 - e) + 0.012 * np.sin(np.pi * U)
        a = V * d
        return ((U - 0.5) * w, base[1] + a * t[1] + rise * n[1], base[2] + a * t[2] + rise * n[2])
    return kit.surface(name, f, 18, 12, mat=cushion, thickness=thick)
# the pan: from the front edge (towards the console, -Y) aft to the backrest; the back: from the pan up, leaning aft
cush = _seat_sheet('seat_pan', 0.52, 0.5, 0.06, 0.0, (0, 1, 0), (0, 0, 1), (0, SEAT_Y - 0.27, SEAT_Z + 0.03), 0.07)
LEAN = 0.2
back = _seat_sheet('seat_back', 0.5, 0.64, 0.08, 0.025, (0, math.sin(LEAN), math.cos(LEAN)), (0, -math.cos(LEAN), math.sin(LEAN)), (0, SEAT_Y + 0.25, SEAT_Z + 0.08), 0.07)
head = kit.box('seat_head', (0.28, 0.1, 0.17), (0, SEAT_Y + 0.43, SEAT_Z + 0.84), rot=(-0.12, 0, 0), mat=cushion, bevel=0.04, segments=3)
shell = kit.box('seat_shell', (0.52, 0.035, 0.66), (0, SEAT_Y + 0.41, SEAT_Z + 0.37), rot=(-0.2, 0, 0), mat=console_lt, bevel=0.015, segments=2)
for x in (-0.09, 0.09):
    pts = []
    for a in np.linspace(0.05, 0.6, 6):
        V = a / 0.64; rise = 0.025 * math.sin(math.pi * V) * 0.64 + 0.012 * math.sin(math.pi * (0.5 + x / 0.5)) + 0.003
        pts.append((x, SEAT_Y + 0.25 + a * math.sin(LEAN) - rise * math.cos(LEAN), SEAT_Z + 0.08 + a * math.cos(LEAN) + rise * math.sin(LEAN)))
    objs['small'].append(kit.tube('seat_seam_%d' % (x > 0), pts, 0.004, mat=blackp, verts=4))
# the harness: two shoulder straps and a lap belt with its buckle
belt = kit.material('belt', '#1d2a3c', rough=0.75, detail='weave', detail_strength=0.6, env=ENV)
def _on_back(x, a, r=0.045):
    return (x, SEAT_Y + 0.25 + a * math.sin(LEAN) - r * math.cos(LEAN), SEAT_Z + 0.08 + a * math.cos(LEAN) + r * math.sin(LEAN))
for sx in (-1, 1):
    objs['small'].append(kit.tube('seat_strap_%d' % sx, [_on_back(sx * 0.1, 0.66, 0.02), _on_back(sx * 0.1, 0.35), _on_back(sx * 0.08, 0.05, 0.05),
                                                       (sx * 0.05, SEAT_Y + 0.05, SEAT_Z + 0.07), (sx * 0.02, SEAT_Y - 0.06, SEAT_Z + 0.065)], 0.012, mat=belt, verts=4, smooth=2))
    objs['small'].append(kit.tube('seat_lap_%d' % sx, [(sx * 0.28, SEAT_Y + 0.2, SEAT_Z + 0.06), (sx * 0.2, SEAT_Y + 0.1, SEAT_Z + 0.09), (sx * 0.1, SEAT_Y - 0.02, SEAT_Z + 0.07), (sx * 0.03, SEAT_Y - 0.06, SEAT_Z + 0.065)], 0.012, mat=belt, verts=4, smooth=2))
objs['small'].append(kit.box('seat_buckle', (0.07, 0.05, 0.02), (0, SEAT_Y - 0.06, SEAT_Z + 0.07), mat=steel, bevel=0.006))
objs['console'] += [cush, back, head, shell]
ARM_Z = SEAT_Z + 0.24
CTRL = {}
for side in (1, -1):
    objs['console'].append(kit.box('arm_%d' % side, (0.09, 0.5, 0.06), (side * 0.31, SEAT_Y - 0.04, ARM_Z), mat=cushion, bevel=0.02, segments=2))
    objs['metal'].append(kit.box('arm_post_%d' % side, (0.03, 0.04, 0.24), (side * 0.31, SEAT_Y + 0.1, SEAT_Z + 0.1), mat=steel_dk, bevel=0.005))
    objs['console'].append(kit.box('arm_pod_%d' % side, (0.12, 0.2, 0.06), (side * 0.31, SEAT_Y - 0.3, ARM_Z + 0.01), mat=console_lt, bevel=0.012))
    CTRL[side] = Vector((side * 0.31, SEAT_Y - 0.32, ARM_Z + 0.045))
# the joystick on the right arm (the pilot's right is -X), the throttle on the left
jp = CTRL[-1]
objs['metal'].append(kit.lathe('joy_boot', [(0.0, 0.0), (0.04, 0.0), (0.035, 0.015), (0.022, 0.035), (0.0, 0.04)], steps=14, mat=rubber, loc=tuple(jp)))
stick = [kit.tube('joy_stick', [tuple(jp), tuple(jp + Vector((0, 0.0, 0.1)))], 0.009, mat=steel_dk, verts=8)]
stick.append(kit.lathe('joy_grip', [(0.0, 0.0), (0.02, 0.0), (0.024, 0.03), (0.022, 0.08), (0.026, 0.11), (0.018, 0.13), (0.0, 0.135)], steps=14, mat=blackp, loc=tuple(jp + Vector((0, 0, 0.09)))))
stick.append(kit.cylinder('joy_button', 0.008, 0.01, tuple(jp + Vector((0, -0.005, 0.226))), mat=red, verts=8))
stick.append(kit.box('joy_trigger', (0.014, 0.012, 0.03), tuple(jp + Vector((0, -0.028, 0.18))), mat=red, bevel=0.003))
p_joy = kit.part('joystick', stick, pivot=tuple(jp))
tp = CTRL[1]
objs['metal'].append(kit.box('thr_slot', (0.03, 0.14, 0.004), tuple(tp + Vector((0, 0, -0.004))), mat=blackp))
lev = [kit.tube('thr_lever', [tuple(tp), tuple(tp + Vector((0, 0, 0.09)))], 0.007, mat=steel, verts=8),
       kit.box('thr_knob', (0.06, 0.035, 0.03), tuple(tp + Vector((0, 0, 0.1))), mat=blackp, bevel=0.01, segments=2)]
p_thr = kit.part('throttle', lev, pivot=tuple(tp))

# ───────────────────────── the viewports from inside ─────────────────────────
for side in (1, -1):
    vz, vy, vr = VP['z'], VP['y'], VP['r']
    xin = hull_x(vz)
    n = Vector((side, 0, 0))
    # the tunnel through the hull, the bolted retaining ring, the thick acrylic at the outside
    tun = kit.cylinder('vp_tunnel_%d' % side, vr, 0.32, (side * (xin + 0.14), vy, vz), mat=paint, axis='x', verts=24, caps=False)
    me = tun.data
    for p in me.polygons:
        p.flip()
    me.update()
    objs['paint'].append(tun)
    ring = kit.lathe('vp_ring_%d' % side, [(vr - 0.01, 0.0), (vr + 0.12, 0.0), (vr + 0.12, 0.03), (vr + 0.11, 0.04), (vr - 0.01, 0.04)], steps=32, mat=steel_dk,
                     loc=(side * (xin - 0.0), vy, vz), rot=(0, -side * math.pi / 2, 0))
    objs['metal'].append(ring)
    for k in range(12):
        a = (k + 0.5) / 12 * TAU
        objs['small'].append(kit.rivet('vp_bolt_%d_%d' % (side, k), (side * (xin - 0.04), vy + (vr + 0.065) * math.cos(a), vz + (vr + 0.065) * math.sin(a)), (-side, 0, 0), 0.013, height=0.012, mat=steel, segments=6, washer=0.006))
    acr = kit.cylinder('vp_acrylic_%d' % side, vr - 0.005, 0.12, (side * (xin + 0.2), vy, vz), mat=glass, axis='x', verts=24)
    objs['metal'].append(acr)

# ───────────────────────── the ladder and the trunk ─────────────────────────
TRUNK_BOT = math.sqrt(RI * RI - TRUNK_R ** 2) - 0.02
trunk = kit.cylinder('trunk', TRUNK_R, SAIL_TOP - 0.03 - TRUNK_BOT, (0, HATCH_Y, (SAIL_TOP - 0.03 + TRUNK_BOT) / 2), mat=paint, verts=28, caps=False)
me = trunk.data
for p in me.polygons:
    p.flip()
me.update()
objs['paint'].append(trunk)
# the collar where the trunk goes through the plating, and the lower hatch ring
objs['frame'].append(kit.extrude('trunk_collar', [(-0.62, -0.62), (0.62, -0.62), (0.62, 0.62), (-0.62, 0.62)], 0.03, mat=paint_frame, loc=(0, HATCH_Y, TRUNK_BOT - 0.15),
                                 holes=[[(TRUNK_R * math.cos(a), TRUNK_R * math.sin(a)) for a in np.linspace(TAU, 0, 33)[:-1]]]))
objs['metal'].append(kit.lathe('lower_coaming', [(TRUNK_R - 0.03, 0.0), (TRUNK_R + 0.06, 0.0), (TRUNK_R + 0.06, 0.05), (TRUNK_R - 0.03, 0.05)], steps=32, mat=steel_dk, loc=(0, HATCH_Y, TRUNK_BOT - 0.2)))
# the lower hatch, swung open and latched against the forward side of the trunk
lh = kit.lathe('lower_hatch', [(0.0, 0.0), (TRUNK_R + 0.02, 0.0), (TRUNK_R + 0.02, 0.05), (0.0, 0.06)], steps=28, mat=paint_frame, loc=(0, HATCH_Y - TRUNK_R - 0.08, TRUNK_BOT - 0.65), rot=(math.pi / 2, 0, 0))
objs['metal'].append(lh)
objs['metal'].append(kit.cylinder('lower_hatch_wheel', 0.12, 0.02, (0, HATCH_Y - TRUNK_R - 0.02, TRUNK_BOT - 0.65), mat=steel, axis='y', verts=16))
LADDER_X = 0.23
for side in (1, -1):
    objs['metal'].append(kit.tube('ladder_rail_%d' % side, [(side * LADDER_X, HATCH_Y + 0.2, FLOOR), (side * LADDER_X, HATCH_Y + 0.2, TRUNK_BOT - 0.3), (side * LADDER_X, HATCH_Y + TRUNK_R - 0.12, TRUNK_BOT + 0.1),
                                                              (side * LADDER_X, HATCH_Y + TRUNK_R - 0.12, SAIL_TOP - 0.1)], 0.022, mat=steel, verts=8, smooth=3))
rung_z = np.arange(FLOOR + 0.3, SAIL_TOP - 0.2, 0.3)
for k, z in enumerate(rung_z):
    yy = HATCH_Y + 0.2 if z < TRUNK_BOT - 0.3 else HATCH_Y + TRUNK_R - 0.12
    objs['metal'].append(kit.cylinder('ladder_rung_%d' % k, 0.016, 2 * LADDER_X, (0, yy, z), mat=steel, axis='x', verts=8))
objs['metal'].append(kit.box('ladder_foot', (0.6, 0.12, 0.02), (0, HATCH_Y + 0.2, FLOOR + 0.01), mat=steel_dk, bevel=0.004))

# ───────────────────────── the valve manifold (port, beside the ladder) ─────────────────────────
MX = hull_x(0.3) - 0.42
objs['console'].append(kit.box('manifold_panel', (0.05, 1.3, 1.0), (MX + 0.12, -5.05, 0.4), mat=blue, bevel=0.01))
valves = [('BLOW FWD', red, -5.45, 0.65), ('BLOW AFT', red, -5.05, 0.65), ('MAIN BALLAST', yellow, -4.65, 0.65), ('VENT FWD', yellow, -5.45, 0.2), ('VENT AFT', yellow, -5.05, 0.2), ('TRIM PUMP', green, -4.65, 0.2)]
for i, (lab, col, y, z) in enumerate(valves):
    x = MX + 0.09
    objs['metal'].append(kit.cylinder('valve_body_%d' % i, 0.05, 0.1, (x - 0.05, y, z), mat=brass, axis='x', verts=12))
    objs['metal'].append(kit.cylinder('valve_stem_%d' % i, 0.012, 0.12, (x - 0.14, y, z), mat=steel, axis='x', verts=8))
    wpts = [(x - 0.2, y + 0.11 * math.cos(a), z + 0.11 * math.sin(a)) for a in np.linspace(0, TAU, 21)[:-1]]
    objs['metal'].append(kit.tube('valve_wheel_%d' % i, wpts, 0.012, mat=col, verts=6, closed=True))
    for s in range(4):
        a = s * math.pi / 2 + i * 0.3
        objs['metal'].append(kit.tube('valve_spoke_%d_%d' % (i, s), [(x - 0.2, y, z), (x - 0.2, y + 0.1 * math.cos(a), z + 0.1 * math.sin(a))], 0.008, mat=col, verts=5))
    objs['print'].append(plate('valve_tag_%d' % i, LAB[lab], 0.2, 0.05, (x + 0.003, y, z - 0.17), (-1, 0, 0)))
    # the pipe from each valve up to the overhead runs
    objs['metal'].append(kit.tube('valve_pipe_%d' % i, [(x + 0.0, y, z), (x + 0.04, y, z + 0.05), (x + 0.04, y, 1.0), (hull_x(1.6) - 0.24, y, 1.6), (hull_x(2.1) - 0.2, y, 2.1)], 0.022, mat=steel, verts=8, smooth=2))
gauge_pts = [(-5.35, 0.92), (-4.85, 0.92)]
for i, (y, z) in enumerate(gauge_pts):
    rot = prot((-1, 0, 0))
    objs['print'].append(disc('mf_gauge_%d' % i, D_HYD if i == 0 else D_CLOCK, 0.06, (MX + 0.09, y, z), (-1, 0, 0)))
    objs['metal'].append(kit.lathe('mf_gauge_ring_%d' % i, [(0.061, -0.02), (0.072, -0.02), (0.072, 0.008), (0.061, 0.006)], steps=20, mat=steel, loc=(MX + 0.09, y, z), rot=rot))
objs['print'].append(plate('mf_title', LAB['HP AIR'], 0.3, 0.075, (MX + 0.094, -5.05, 1.06), (-1, 0, 0)))

# ───────────────────────── racks and cabinets along both sides ─────────────────────────
def rack(name, side, y0, y1, h, face_x=1.6, pic=None, pic_size=None, leds=0, sw=0):
    """an equipment cabinet against the hull: front face at |x| = face_x, from the deck up h"""
    top = FLOOR + h
    back = hull_x(top) - 0.03
    depth = max(back - face_x, 0.25)
    cx = side * (face_x + depth / 2)
    o = kit.box(name, (depth, y1 - y0 - 0.02, h), (cx, (y0 + y1) / 2, FLOOR + h / 2), mat=console, bevel=0.012)
    objs['console'].append(o)
    nrm = (-side, 0, 0)
    fx = side * (face_x - 0.003)
    # panel seams and screws: three inset panels
    for k in range(3):
        z0 = FLOOR + 0.08 + k * (h - 0.12) / 3
        objs['console'].append(kit.box(name + '_door_%d' % k, (0.008, y1 - y0 - 0.1, (h - 0.12) / 3 - 0.02), (fx, (y0 + y1) / 2, z0 + (h - 0.12) / 6), mat=console_lt, bevel=0.003))
        for yy in (y0 + 0.08, y1 - 0.08):
            for zz in (z0 + 0.04, z0 + (h - 0.12) / 3 - 0.06):
                objs['small'].append(kit.rivet(name + '_scr_%d_%d_%d' % (k, int(yy * 100), int(zz * 100)), (fx - side * 0.004, yy, zz), (-side, 0, 0), 0.006, mat=steel, segments=6))
    if pic is not None:
        objs['print'].append(plate(name + '_pic', pic, pic_size[0], pic_size[1], (fx - side * 0.006, (y0 + y1) / 2, FLOOR + h - 0.3), nrm))
    for k in range(leds):
        objs['small'].append(kit.cylinder(name + '_led_%d' % k, 0.006, 0.01, (fx - side * 0.006, y0 + 0.12 + k * 0.06, FLOOR + h - 0.08), mat=led_g if k % 3 else led_a, axis='x', verts=8))
    for k in range(sw):
        y = y0 + 0.15 + k * 0.12
        objs['metal'].append(kit.box(name + '_sw_%d' % k, (0.02, 0.03, 0.05), (fx - side * 0.01, y, FLOOR + h - 0.55), mat=steel, bevel=0.004))
        objs['small'].append(kit.cylinder(name + '_swl_%d' % k, 0.004, 0.04, (fx - side * 0.035, y, FLOOR + h - 0.54), rot=(0.4 * (1 if k % 2 else -1), math.pi / 2, 0), mat=steel, verts=6))
    return o


rack('rack_fp', 1, -8.3, -6.6, 1.55, pic=NAV, pic_size=(0.56, 0.19), leds=8, sw=6)
rack('rack_fs', -1, -8.3, -6.6, 1.55, pic=SWP, pic_size=(0.5, 0.125), leds=6, sw=8)
rack('rack_ap', 1, -4.25, -2.6, 1.6, pic=BRK, pic_size=(0.56, 0.28), leds=10, sw=0)
rack('rack_ap2', 1, -2.55, -1.1, 1.3, pic=LAB['CO2 SCRUBBER'], pic_size=(0.28, 0.07), leds=4)
rack('rack_as', -1, -2.35, -1.1, 1.8, pic=LAB['O2 SUPPLY'], pic_size=(0.28, 0.07), leds=3, sw=4)
# the CO2 scrubber: a canister with a fan on the aft port rack; oxygen bottles strapped beside the starboard one
objs['metal'].append(kit.cylinder('scrubber', 0.17, 0.5, (1.85, -1.85, FLOOR + 1.3 + 0.25), mat=alu, verts=20, bevel=0.01))
objs['metal'].append(kit.cylinder('scrubber_fan', 0.12, 0.08, (1.85, -1.85, FLOOR + 1.3 + 0.54), mat=blackp, verts=16, bevel=0.01))
for k in range(2):
    y = -2.62 + k * 0.24
    objs['metal'].append(kit.lathe('o2_bottle_%d' % k, [(0, 0), (0.1, 0), (0.11, 0.02), (0.11, 0.95), (0.08, 1.05), (0.03, 1.1), (0.03, 1.16), (0, 1.16)], steps=18, mat=green, loc=(-1.75, y, FLOOR)))
    objs['metal'].append(kit.cylinder('o2_valve_%d' % k, 0.025, 0.08, (-1.75, y, FLOOR + 1.2), mat=brass, verts=10))
    for zz in (0.3, 0.8):
        objs['metal'].append(kit.tube('o2_strap_%d_%d' % (k, int(zz * 10)), [(-1.75 + 0.112 * math.cos(a), y + 0.112 * math.sin(a), FLOOR + zz) for a in np.linspace(0, TAU, 17)[:-1]], 0.008, mat=steel_dk, verts=4, closed=True))

# ───────────────────────── emergency gear (starboard, by the ladder) ─────────────────────────
SX = -(hull_x(0.2) - 0.25)
# fire extinguisher on its bracket
fe = (SX + 0.05, -5.75, FLOOR + 0.35)
objs['metal'].append(kit.lathe('extinguisher', [(0, 0), (0.08, 0), (0.085, 0.02), (0.085, 0.48), (0.06, 0.55), (0.025, 0.58), (0, 0.58)], steps=18, mat=red, loc=fe))
objs['metal'].append(kit.box('ext_head', (0.05, 0.1, 0.06), (fe[0], fe[1], fe[2] + 0.61), mat=blackp, bevel=0.01))
objs['metal'].append(kit.tube('ext_hose', [(fe[0], fe[1] + 0.04, fe[2] + 0.6), (fe[0] + 0.02, fe[1] + 0.1, fe[2] + 0.5), (fe[0] + 0.03, fe[1] + 0.1, fe[2] + 0.2)], 0.012, mat=rubber, verts=6, smooth=3))
objs['metal'].append(kit.tube('ext_band', [(fe[0] + 0.088 * math.cos(a), fe[1] + 0.088 * math.sin(a), fe[2] + 0.35) for a in np.linspace(0, TAU, 17)[:-1]], 0.01, mat=steel_dk, verts=4, closed=True))
objs['print'].append(plate('ext_sign', LAB['FIRE'], 0.2, 0.05, (SX - 0.07, -5.75, FLOOR + 1.12), (1, 0, 0)))
# the first-aid box
fa = (SX - 0.02, -5.25, FLOOR + 1.35)
objs['console'].append(kit.box('firstaid_box', (0.14, 0.42, 0.3), fa, mat=green, bevel=0.015, segments=2))
objs['print'].append(plate('firstaid_cross', FA, 0.14, 0.14, (fa[0] + 0.073, fa[1], fa[2] + 0.02), (1, 0, 0)))
objs['print'].append(plate('firstaid_label', LAB['FIRST AID'], 0.2, 0.05, (fa[0] + 0.073, fa[1], fa[2] - 0.11), (1, 0, 0)))
# the oxygen candle locker and a candle furnace on a bracket
oc = (SX - 0.02, -4.7, FLOOR + 0.55)
objs['console'].append(kit.box('o2_locker', (0.2, 0.5, 0.42), oc, mat=yellow, bevel=0.012, segments=2))
objs['print'].append(plate('o2_locker_label', LAB['O2 CANDLES'], 0.26, 0.065, (oc[0] + 0.103, oc[1], oc[2] + 0.12), (1, 0, 0)))
objs['metal'].append(kit.box('o2_locker_latch', (0.02, 0.06, 0.03), (oc[0] + 0.11, oc[1], oc[2] - 0.08), mat=steel, bevel=0.004))
objs['metal'].append(kit.lathe('o2_furnace', [(0, 0), (0.09, 0), (0.09, 0.36), (0.07, 0.4), (0.03, 0.42), (0, 0.42)], steps=16, mat=steel_dk, loc=(SX + 0.02, -4.7, FLOOR + 0.82)))
for k in range(3):
    objs['metal'].append(kit.cylinder('o2_candle_%d' % k, 0.04, 0.26, (SX - 0.0, -4.95 + k * 0.1 + (0.5 if k == 2 else 0) * 0, FLOOR + 0.9), mat=alu, verts=10))
# the chart desk (fold-down) with a rugged laptop
desk_x = -1.62
objs['console'].append(kit.box('chart_desk', (0.5, 1.3, 0.03), (desk_x - 0.2, -3.35, FLOOR + 0.78), mat=console_lt, bevel=0.008))
for yy in (-3.9, -2.8):
    objs['metal'].append(kit.tube('chart_desk_strut_%d' % int(yy * 10), [(desk_x - 0.42, yy, FLOOR + 0.77), (hull_x(0.2) * -1 + 0.08, yy, FLOOR + 0.35)], 0.012, mat=steel, verts=6))
objs['console'].append(kit.box('laptop_base', (0.32, 0.24, 0.025), (desk_x - 0.18, -3.4, FLOOR + 0.81), rot=(0, 0, 0.1), mat=console, bevel=0.006))
objs['print'].append(plate('laptop_screen', NAV, 0.28, 0.17, (desk_x - 0.325, -3.4, FLOOR + 0.93), (math.cos(0.25), 0, math.sin(0.25))))
objs['console'].append(kit.box('laptop_lid', (0.012, 0.32, 0.22), (desk_x - 0.34, -3.4, FLOOR + 0.93), rot=(0, -0.25, 0.1), mat=console, bevel=0.004))
objs['console'].append(kit.box('clipboard', (0.22, 0.31, 0.012), (desk_x - 0.2, -2.95, FLOOR + 0.8), rot=(0, 0, -0.2), mat=console_lt, bevel=0.003))
objs['print'].append(plate('clipboard_sheet', (512, 768, 512, 256), 0.28, 0.2, (desk_x - 0.2, -2.95, FLOOR + 0.808), (0, 0, 1), hint=(-1, 0, 0)))

# ───────────────────────── pipes, cable trays and the duct along the hull ─────────────────────────
RUNS = [(0.62, 0.045, steel, 'air'), (0.72, 0.035, steel, 'hyd'), (0.82, 0.05, green, 'sw'), (-0.78, 0.045, steel, 'air2'), (-0.88, 0.03, steel, 'o2'), (-0.98, 0.05, red, 'fire')]
RR = FIN - 0.1
for k, (phi, pr, m, tag) in enumerate(RUNS):
    x, z = RR * math.sin(phi), RR * math.cos(phi)
    objs['metal'].append(kit.tube('pipe_%s' % tag, [(x, YF, z), (x, YA, z)], pr, mat=m, verts=10))
    for fy in FRAMES:
        if abs(fy - HATCH_Y) < 0.3:
            continue
        # a clamp: a strap round the pipe and a bracket to the frame
        objs['metal'].append(kit.tube('clamp_%s_%d' % (tag, int(fy * 10)), [(x + (pr + 0.006) * math.cos(a), fy + 0.06, z + (pr + 0.006) * math.sin(a)) for a in np.linspace(0, TAU, 11)[:-1]], 0.006, mat=steel_dk, verts=4, closed=True))
        objs['metal'].append(kit.box('clamp_br_%s_%d' % (tag, int(fy * 10)), (0.03, 0.03, 0.12), (x * (1 + 0.04), fy + 0.06, z * (1 + 0.04)), rot=(0, phi, 0), mat=steel_dk))
    # identification bands every few metres
    for by in (-8.4, -5.9, -3.6, -1.6):
        objs['metal'].append(kit.cylinder('band_%s_%d' % (tag, int(by * 10)), pr + 0.003, 0.08, (x, by, z), mat={'air': blue, 'air2': blue, 'hyd': yellow, 'sw': green, 'o2': green, 'fire': red}[tag], axis='y', verts=10))
# cable trays near the top with cable bundles in them
for side in (1, -1):
    phi = side * 0.4
    x, z = (RR - 0.02) * math.sin(phi), (RR - 0.02) * math.cos(phi)
    tray = kit.extrude('tray_%d' % side, [(-0.13, 0), (0.13, 0), (0.13, 0.06), (0.12, 0.06), (0.12, 0.01), (-0.12, 0.01), (-0.12, 0.06), (-0.13, 0.06)], YA - YF - 0.1,
                       mat=alu, loc=(x, YF + 0.05, z - 0.03), rot=(-math.pi / 2, 0, 0))
    tray.rotation_euler = (math.pi / 2, -phi * 0 , 0)
    tray.location = (x, YA - 0.05, z - 0.03)
    objs['metal'].append(tray)
    for c in range(5):
        cx = x - 0.09 + c * 0.045
        objs['metal'].append(kit.tube('cable_%d_%d' % (side, c), [(cx, YF + 0.05, z - 0.0), (cx + 0.005 * math.sin(c), (YF + YA) / 2, z - 0.005), (cx, YA - 0.05, z)], 0.014 + 0.004 * (c % 2),
                                      mat=cable_o if c == 2 else cable, verts=6, smooth=2))
    for fy in FRAMES[::2]:
        objs['metal'].append(kit.box('tray_hanger_%d_%d' % (side, int(fy * 10)), (0.3, 0.025, 0.012), (x, fy + 0.07, z - 0.035), mat=steel_dk))
# the ventilation duct along the top, port of the trunk, with grilles
DX = -1.36
dz = math.sqrt(FIN * FIN - DX * DX) - 0.25
objs['paint'].append(kit.box('vent_duct', (0.32, YA - YF - 0.1, 0.18), (DX, (YF + YA) / 2, dz), mat=paint_frame, bevel=0.015))
for gy in (-8.6, -7.0, -3.4, -1.8):
    objs['metal'].append(kit.box('vent_grille_%d' % int(gy * 10), (0.24, 0.3, 0.01), (DX, gy, dz - 0.092), mat=steel_dk, bevel=0.003))
    for b in range(6):
        objs['small'].append(kit.box('vent_slat_%d_%d' % (int(gy * 10), b), (0.22, 0.012, 0.012), (DX, gy - 0.12 + b * 0.048, dz - 0.1), mat=blackp))

# ───────────────────────── light fittings ─────────────────────────
LAMP_OBJ = []
for k, (lx, ly) in enumerate(LAMPS):
    lz = math.sqrt(FIN * FIN - lx * lx) - 0.18
    ang = math.atan2(lx, lz)
    objs['console'].append(kit.box('lamp_body_%d' % k, (0.16, 0.6, 0.05), (lx, ly, lz + 0.02), rot=(0, ang, 0), mat=paint_frame, bevel=0.012))
    LAMP_OBJ.append(kit.box('lamp_diffuser_%d' % k, (0.12, 0.56, 0.01), (lx - math.sin(ang) * 0.006, ly, lz - 0.006), rot=(0, ang, 0), mat=lamp, bevel=0.003))
    objs['metal'].append(kit.box('lamp_bracket_%d' % k, (0.03, 0.03, 0.15), (lx * 1.04, ly, lz + 0.1), rot=(0, ang, 0), mat=steel_dk))
# ───────────────────────── the watertight door aft ─────────────────────────
DOOR = (0, YA - 0.03, FLOOR + 1.0)


def oval(a, b, n=36):
    return [(a * math.cos(t), b * math.sin(t)) for t in np.linspace(0, TAU, n + 1)[:-1]]


dframe = kit.extrude('door_frame', oval(0.52, 0.92), 0.06, mat=paint_frame, loc=DOOR, rot=(math.pi / 2, 0, 0), holes=[list(reversed(oval(0.4, 0.8)))])
objs['frame'].append(dframe)
dleaf = kit.extrude('door_leaf', oval(0.44, 0.84), 0.05, mat=paint, loc=(DOOR[0], DOOR[1] - 0.05, DOOR[2]), rot=(math.pi / 2, 0, 0))
objs['paint'].append(dleaf)
dw = [(0.2 * math.cos(a), DOOR[1] - 0.16, DOOR[2] + 0.2 * math.sin(a)) for a in np.linspace(0, TAU, 21)[:-1]]
objs['metal'].append(kit.tube('door_wheel', dw, 0.014, mat=steel, verts=6, closed=True))
for s in range(4):
    a = s * math.pi / 2 + 0.4
    objs['metal'].append(kit.tube('door_spoke_%d' % s, [(0, DOOR[1] - 0.16, DOOR[2]), (0.19 * math.cos(a), DOOR[1] - 0.16, DOOR[2] + 0.19 * math.sin(a))], 0.01, mat=steel, verts=5))
objs['metal'].append(kit.cylinder('door_hub', 0.04, 0.12, (0, DOOR[1] - 0.1, DOOR[2]), mat=steel, axis='y', verts=12))
for k in range(6):
    a = k / 6 * TAU + 0.5
    objs['metal'].append(kit.box('door_dog_%d' % k, (0.05, 0.06, 0.12), (0.47 * math.cos(a), DOOR[1] - 0.09, DOOR[2] + 0.87 * math.sin(a)), rot=(0, -a, 0), mat=steel_dk, bevel=0.008))
for side in (1, -1):
    objs['metal'].append(kit.box('door_hinge_%d' % side, (0.08, 0.08, 0.14), (0.47, DOOR[1] - 0.06, DOOR[2] + side * 0.5), mat=steel_dk, bevel=0.01))
objs['print'].append(plate('door_sign', LAB['SALOON'], 0.24, 0.06, (0, YA - 0.004, DOOR[2] + 1.02), (0, -1, 0)))

# ───────────────────────── surfaces ─────────────────────────
every = kit.export_objects()
with_uv = {o.name for o in every if o.data.uv_layers}
kit.uv_box([o for o in every if o.name not in with_uv])
paints = [o for o in every if any(m and m.name in ('int_paint', 'frame_paint', 'int_blue') for m in o.data.materials)]
kit.vary(paints, value=0.03, hue=0.01, noise=0.04, scale=0.6, seed=2)
kit.vary([o for o in every if any(m and m.name in ('console', 'console_lt') for m in o.data.materials)], value=0.04, noise=0.03, scale=0.3, seed=3)
# condensation streaks and grime low on the plating, scuffs on the deck where feet go
kit.coat(paints, lambda P, N: np.clip((kit.noise3(P * np.array([1, 1, 0.2]), 0.1, 3, 4) - 0.55) / 0.25, 0, 1) * 0.35 * (P[:, 2] < 1.2), color='#b9b4a2', rough=0.6)
kit.coat(paints, lambda P, N: np.clip((0.0 - P[:, 2]) / 0.9, 0, 1) * np.clip((kit.noise3(P, 0.3, 3, 5) - 0.3) / 0.5, 0, 1) * 0.5, color='#a8a291', rough=0.65)
kit.coat([o for o in every if o.name.startswith('deck_')], lambda P, N: np.exp(-(P[:, 0] / 0.7) ** 2) * np.clip((kit.noise3(P, 0.25, 3, 6) - 0.3) / 0.5, 0, 1) * 0.6, color='#8b8d8c', rough=0.4, metal=0.8)
kit.wear([o for o in every if o.name.startswith(('desk_', 'arm_', 'rack_', 'seat_', 'gauge_panel', 'chart', 'firstaid', 'o2_locker'))], amount=0.45, lighten=0.25, breakup=0.6, scale=0.05)
kit.wear([o for o in every if o.name.startswith(('valve_wheel', 'valve_spoke', 'extinguisher', 'door_wheel'))], amount=0.6, color=kit.linear(0.6, 0.6, 0.6), rough=0.35, metal=1.0, breakup=0.5)
kit.coat([o for o in every if o.name.startswith(('clamp', 'tray_hanger', 'door_dog', 'pipe_sw'))], lambda P, N: np.clip((kit.noise3(P, 0.04, 2, 8) - 0.5) / 0.25, 0, 1) * 0.5, color='#7d4a2a', rough=0.85, metal=0.1)
kit.detail_only(objs['small'], upto=0)

# ───────────────────────── shade ─────────────────────────
if '--noao' in sys.argv:
    pass                                    # layout drafts: no occlusion (minutes saved)
elif QUICK:
    kit.bake_ao(distance=0.6, samples=8, refine=0.0, spacing=0.08)
else:
    kit.bake_ao(distance=0.6, samples=12, refine=0.0, spacing=0.06)
if '--noao' not in sys.argv:
    kit.dirt(paints + [o for o in every if o.name.startswith(('deck_', 'rack_', 'desk_'))], amount=0.4, color='#6c675a')

# ───────────────────────── what the game reads (game axes in meta: x = -Blender X, y = Z, z = Y) ─────────────────────────
kit.anchor('pilot_eye', EYE)
kit.anchor('seat', (0, SEAT_Y - 0.25, SEAT_Z + 0.1))
kit.anchor('ladder', (0, HATCH_Y + 0.5, FLOOR))
kit.anchor('trunk_top', (0, HATCH_Y, SAIL_TOP - 0.4))
meta = dict(kind='sub_interior', floor=FLOOR, walk=dict(x0=-1.45, x1=1.45, z0=DESK_Y0 + 0.25, z1=YA - 0.35),
            obstacles=[[0, SEAT_Y + 0.05, 0.42], [0, HATCH_Y + 0.15, 0.3]], seat=[0, SEAT_Y], ladder=[0, HATCH_Y + 0.5],
            lamps=[[-x, math.sqrt(FIN * FIN - x * x) - 0.25, y] for x, y in LAMPS], screens=dict(cam=[384, 216]))

stats = kit.export_bpk('sub_interior', lods=[(0.45, 9)], meta=meta, ao='--noao' not in sys.argv)



def inside_views(views, size=(640, 360), samples=16):
    """Cycles pictures from inside the room, lit only by its own lamps (kit.preview frames things from outside)."""
    sc = bpy.context.scene
    world = bpy.data.worlds.new('_inside'); world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.02, 0.03, 0.04, 1); bg.inputs[1].default_value = 1.0
    sc.world = world
    for i, (x, y) in enumerate(LAMPS):
        ld = bpy.data.lights.new('_lamp%d' % i, 'POINT'); ld.energy = 22; ld.color = (1.0, 0.93, 0.82); ld.shadow_soft_size = 0.12
        ob = bpy.data.objects.new('_lamp%d' % i, ld); sc.collection.objects.link(ob)
        ob.location = (x, y, math.sqrt(FIN * FIN - x * x) - 0.33)
    cd = bpy.data.cameras.new('_in_cam'); cd.lens = 15; cd.sensor_width = 36; cd.clip_start = 0.02
    cam = bpy.data.objects.new('_in_cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    r.resolution_x, r.resolution_y = size; r.resolution_percentage = 100
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        sc.cycles.use_denoising = False
    for vt in ('AgX', 'Filmic', 'Standard'):
        try:
            sc.view_settings.view_transform = vt; break
        except TypeError:
            pass
    sc.view_settings.exposure = 0.3
    made = []
    for tag, eye, yaw, pitch in views:
        cam.location = eye; cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(yaw))
        r.filepath = os.path.join(kit.PREVIEW_DIR, 'sub_interior_%s.png' % tag); made.append(r.filepath)
        bpy.ops.render.render(write_still=True)
    print('[sub_interior] inside views:', ' '.join(made))


if '--no-preview' not in sys.argv:
    # yaw: 180 looks forward (-Y), 0 aft (+Y), -90 to port (+X), 90 to starboard (-X); pitch up positive
    inside_views([('seat', EYE, 180, -8), ('aft', (0.4, -8.0, 0.45), 0, -6), ('chair', (-0.7, -6.3, 0.3), 150, -20), ('port', (-0.9, -5.6, 0.35), -90, 0),
                  ('stbd', (0.9, -4.0, 0.35), 90, 0), ('trunk', (0.05, -5.0, 0.3), 180, 80), ('console', (0.0, -7.6, 0.1), 180, -25)])

if '--where' in sys.argv:                   # debugging: which objects have their middle inside a box (Blender axes)
    x0, x1, y0, y1, z0, z1 = map(float, sys.argv[sys.argv.index('--where') + 1].split(','))
    for o in kit.export_objects():
        lo, hi = kit.bounds([o]); c = (lo + hi) / 2
        if x0 < c[0] < x1 and y0 < c[1] < y1 and z0 < c[2] < z1:
            print('WHERE %-28s centre %s size %s' % (o.name, np.round(c, 2), np.round(hi - lo, 2)))
