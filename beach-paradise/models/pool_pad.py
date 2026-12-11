"""The pool equipment pad at the back of the deck (src/52b-pool.js): what really runs the pool and the hot tub.

On a grey composite equipment pad: a sand filter with a top-mounted multiport valve (handle, pressure gauge,
waste port), a pump (strainer pot with a smoked lid, motor with cooling fins), a heater with a small display,
white PVC plumbing with unions and three ball valves (POOL and SPA returns, SPA DRAIN), and on a post the
weatherproof electrical box: a mechanical timer behind a window, a GFCI sticker, the disconnect lever on its side,
grey conduit down the post and along the pad to the pump and the heater.

In the game: placed at the middle of the pad on the deck and turned half round (rotation.y = PI), so Blender +Y faces
the cabin (the side you stand at) and Blender +X is the cabin's +x. Origin: middle of the pad, top of the deck boards.
Moving parts (assetPose angles from the rest pose shown here):
  'power_lever'  the disconnect lever; at rest it points up (ON); turn about its x by +1.4 to switch it OFF
  'mpv_handle'   the multiport valve handle; at rest on FILTER; turn about its z by +PI/2 for WASTE (drain)
  'gauge_needle' the pressure gauge needle; at rest on 0; turn about its z by -angle (clockwise) to read pressure
  'valve_pool', 'valve_spa', 'valve_drain'   ball valve levers; at rest closed (across the pipe); turn about
                 their z by +PI/2 to open (along the pipe)
Materials the game changes: 'pad_screen' (heater display: the game's live picture), 'pad_led' (heater power LED).
Anchors: 'controls' (where to stand to use the box), 'screen' (heater display), 'gauge' (gauge face).

    /opt/bl/venv/bin/python models/pool_pad.py       -> models/out/pool_pad.bpk, build/preview/pool_pad_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mathutils import Vector, Euler

kit.reset()
rng = np.random.default_rng(31)
QUICK = '--quick' in sys.argv
TAU = 2 * math.pi
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except OSError:
        return ImageFont.load_default()


# ── the label atlas: timer dial, valve tags, gauge face, stickers (256 x 256) ──
AT = Image.new('RGB', (256, 256), (230, 228, 220))
dr = ImageDraw.Draw(AT)
# timer dial (0,0)-(128,128): 24 hour ring, black on cream, pins
dr.ellipse((4, 4, 124, 124), fill=(236, 232, 214), outline=(40, 40, 40), width=3)
for h in range(24):
    a = h / 24 * TAU - math.pi / 2
    r0, r1 = 44, 58 if h % 6 == 0 else 52
    dr.line([(64 + r0 * math.cos(a), 64 + r0 * math.sin(a)), (64 + r1 * math.cos(a), 64 + r1 * math.sin(a))], fill=(30, 30, 30), width=2)
for h, t in ((0, '12'), (6, '6'), (12, '12'), (18, '6')):
    a = h / 24 * TAU - math.pi / 2
    dr.text((64 + 32 * math.cos(a), 64 + 32 * math.sin(a)), t, font=font(12), fill=(30, 30, 30), anchor='mm')
for h in (8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21):      # the 'on' tripper pins, 8 till 22
    a = h / 24 * TAU - math.pi / 2
    dr.rectangle((64 + 57 * math.cos(a) - 3, 64 + 57 * math.sin(a) - 3, 64 + 57 * math.cos(a) + 3, 64 + 57 * math.sin(a) + 3), fill=(200, 60, 30))
# valve tags (128,0)..(256,96): three 128x32 engraved tags
for k, t in enumerate(('POOL', 'SPA', 'SPA DRAIN')):
    y0 = k * 32
    dr.rectangle((128, y0, 255, y0 + 31), fill=(28, 70, 130) if k < 2 else (170, 40, 30))
    dr.text((192, y0 + 16), t, font=font(17), fill=(240, 240, 240), anchor='mm')
# gauge face (128,96)-(192,160)
cx, cy = 160, 128
dr.rectangle((128, 96, 191, 159), fill=(30, 30, 30))
dr.ellipse((130, 98, 189, 157), fill=(240, 240, 236))
for k in range(13):
    a = math.radians(-225 + k * 22.5)
    r1 = 22 if k % 2 == 0 else 25
    dr.line([(cx + 27 * math.cos(a), cy + 27 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=(20, 20, 20), width=1)
dr.arc((cx - 26, cy - 26, cx + 26, cy + 26), -225 + 22.5 * 4, -225 + 22.5 * 7, fill=(40, 160, 60), width=3)
dr.text((cx, cy + 14), 'PSI', font=font(8), fill=(20, 20, 20), anchor='mm')
# GFCI / warning sticker (0,128)-(128,192): yellow
dr.rectangle((0, 128, 127, 191), fill=(236, 196, 40))
dr.polygon([(20, 176), (40, 140), (60, 176)], outline=(20, 20, 20), fill=(236, 196, 40))
dr.text((40, 166), '!', font=font(20), fill=(20, 20, 20), anchor='mm')
dr.text((95, 150), 'GFCI', font=font(16), fill=(20, 20, 20), anchor='mm')
dr.text((95, 172), 'TEST', font=font(11), fill=(20, 20, 20), anchor='mm')
# heater badge (0,192)-(128,224)
dr.rectangle((0, 192, 127, 223), fill=(60, 64, 68))
dr.text((64, 208), 'HEAT PUMP', font=font(13), fill=(220, 222, 224), anchor='mm')
# multiport valve markings (192,96)-(256,160): white text on black cover, shown as a disc
dr.rectangle((192, 96, 255, 159), fill=(28, 28, 30))
for k, t in enumerate(('FILTER', 'WASTE', 'RINSE', 'CLOSED', 'RECIRC', 'BACKW')):
    a = k / 6 * TAU - math.pi / 2
    dr.text((224 + 22 * math.cos(a), 128 + 22 * math.sin(a)), t[:5], font=font(6), fill=(230, 230, 230), anchor='mm')
atlas = np.asarray(AT)
kit.image('pad_labels', atlas, srgb=True, fmt='WEBP', quality=90, wrap='clamp')


def uvb(x, y, w, h):
    return (x / 256, (x + w) / 256), (1 - (y + h) / 256, 1 - y / 256)


# ── materials ──
pad_m = kit.material('pad_slab', '#64676a', rough=0.86, detail='grunge', detail_strength=0.6)
tank = kit.plastic('filter_tank', '#3b3e42', rough=0.38)
blackp = kit.plastic('pad_black', '#1d1e20', rough=0.42)
pvc = kit.plastic('pvc', '#eceae4', rough=0.38)
conduit = kit.plastic('conduit', '#8d9093', rough=0.5)
motor_m = kit.material('motor_paint', '#2c2f33', rough=0.48, metal=0.2)
heater_m = kit.material('heater_case', '#c9c6bc', rough=0.45)
box_m = kit.material('elec_box', '#a7a9a7', rough=0.5, metal=0.4, detail='brushed', detail_strength=0.4)
post_m = kit.lib('pine', 'pad_post')
steel = kit.lib('stainless', 'pad_steel')
red = kit.plastic('valve_red', '#b8301f', rough=0.4)
blue = kit.plastic('valve_blue', '#1f4f9a', rough=0.4)
smoke = kit.material('pump_lid', '#3c484b', rough=0.1)
labels = kit.material('pad_label', '#ffffff', rough=0.4, map='pad_labels')
glass = kit.material('pad_window', '#9fb3b8', rough=0.05)
off = np.zeros((16, 32, 3), np.uint8); off[:] = (6, 14, 18)
kit.image('pad_scr_off', off, srgb=True, fmt='PNG', wrap='clamp')
screen = kit.material('pad_screen', '#ffffff', rough=0.1, map='pad_scr_off', own=True)
led = kit.material('pad_led', '#2d3a2d', rough=0.2, emissive='#000000', emissive_strength=0.0, own=True)

PW, PD, PT = 2.4, 1.2, 0.05        # the pad
Z0 = PT                            # top of the pad
S, small, pipes, labels_o = [], [], [], []


def plate(name, box, w, h, loc, normal, up=(0, 0, 1), mat=labels):
    n = Vector(normal).normalized(); u = Vector(up); u = (u - n * n.dot(u)).normalized(); r = u.cross(n)
    (u0, u1), (v0, v1) = box
    c = Vector(loc)
    V = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    o = kit.mesh_object(name, [tuple(v) for v in V], [(0, 1, 2, 3)], mat, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    labels_o.append(o)
    return o


def pipe(name, pts, r=0.03, mat=pvc, into=None):
    o = kit.tube(name, pts, r, mat=mat, verts=12, smooth=1)
    (into if into is not None else pipes).append(o)
    # fittings at every bend: a slightly fatter collar
    for k, p in enumerate(pts[1:-1]):
        pipes.append(kit.sphere('%s_elbow_%d' % (name, k), r * 1.28, p, mat=mat, segments=12, rings=8))
    return o


def collar(name, p, axis, r=0.03, length=0.05, mat=pvc):
    o = kit.cylinder(name, r * 1.3, length, p, mat=mat, verts=14, axis=axis, bevel=0.004)
    pipes.append(o)
    return o


def union(name, p, axis, r=0.03):
    """a threaded union: two collars and a ribbed nut between"""
    ax = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    for s in (-1, 1):
        pipes.append(kit.cylinder('%s_c%d' % (name, s), r * 1.3, 0.025, tuple(np.array(p) + np.array(ax) * s * 0.03), mat=pvc, verts=14, axis=axis, bevel=0.003))
    pipes.append(kit.cylinder(name + '_nut', r * 1.55, 0.035, p, mat=pvc, verts=10, axis=axis, bevel=0.004))


# ── the pad ──
S.append(kit.box('pad', (PW, PD, PT), (0, 0, PT / 2), mat=pad_m, bevel=0.012))

# ── sand filter ──
FX, FY = -0.75, -0.05
S.append(kit.lathe('filter_base', [(0.0, Z0), (0.22, Z0), (0.25, Z0 + 0.01), (0.22, Z0 + 0.08), (0.0, Z0 + 0.08)], steps=28, mat=blackp, loc=(FX, FY, 0)))
tank_prof = [(0.0, Z0 + 0.07), (0.2, Z0 + 0.07), (0.255, Z0 + 0.12), (0.27, Z0 + 0.2), (0.27, Z0 + 0.62), (0.262, Z0 + 0.66), (0.24, Z0 + 0.7), (0.2, Z0 + 0.74), (0.13, Z0 + 0.765), (0.0, Z0 + 0.77)]
S.append(kit.lathe('filter_tank', tank_prof, steps=32, mat=tank, loc=(FX, FY, 0)))
for k, z in enumerate((Z0 + 0.3, Z0 + 0.5)):
    S.append(kit.lathe('filter_band_%d' % k, [(0.268, z - 0.012), (0.276, z - 0.008), (0.276, z + 0.008), (0.268, z + 0.012)], steps=32, mat=tank, loc=(FX, FY, 0)))
S.append(kit.cylinder('filter_drain', 0.03, 0.04, (FX, FY + 0.27, Z0 + 0.13), mat=blackp, verts=12, axis='y', bevel=0.005))
VZ = Z0 + 0.77
S.append(kit.lathe('mpv_body', [(0.0, VZ - 0.01), (0.13, VZ - 0.01), (0.135, VZ + 0.0), (0.125, VZ + 0.1), (0.13, VZ + 0.12), (0.0, VZ + 0.125)], steps=28, mat=blackp, loc=(FX, FY, 0)))
# the position markings on the valve cover (a printed disc)
(u0, u1), (v0, v1) = uvb(192, 96, 64, 64)
nseg = 24
DV = [(FX, FY, VZ + 0.127)] + [(FX + 0.115 * math.cos(a), FY + 0.115 * math.sin(a), VZ + 0.127) for a in np.linspace(0, TAU, nseg + 1)[:-1]]
DF = [(0, 1 + i, 1 + (i + 1) % nseg) for i in range(nseg)]
DUV = []
for f in DF:
    for vi in f:
        x, y, _ = DV[vi]
        DUV.append(((u0 + u1) / 2 + (x - FX) / 0.115 * (u1 - u0) / 2 * 0.98, (v0 + v1) / 2 + (y - FY) / 0.115 * (v1 - v0) / 2 * 0.98))
labels_o.append(kit.mesh_object('mpv_cover_print', DV, DF, labels, uvs=DUV))
# the handle: a T on a stem, pivoting on the valve's axis
h1 = kit.cylinder('mpv_stem', 0.02, 0.05, (FX, FY, VZ + 0.15), mat=blackp, verts=12, bevel=0.004)
h2 = kit.box('mpv_grip', (0.03, 0.2, 0.035), (FX, FY + 0.03, VZ + 0.19), mat=blackp, bevel=0.012, segments=2)
h3 = kit.box('mpv_pointer', (0.012, 0.03, 0.006), (FX, FY + 0.125, VZ + 0.21), mat=pvc, bevel=0.002)
p_mpv = kit.part('mpv_handle', [h1, h2, h3], pivot=(FX, FY, VZ + 0.125))
# ports: pump (+X), return (+Y), waste (-X); the gauge on its own stem
for nm, d in (('pump', (1, 0)), ('ret', (0, 1)), ('waste', (-1, 0))):
    p = (FX + d[0] * 0.15, FY + d[1] * 0.15, VZ + 0.05)
    collar('mpv_port_' + nm, p, 'x' if d[0] else 'y', r=0.03, length=0.06, mat=blackp)
GX, GY, GZ = FX - 0.09, FY + 0.09, VZ + 0.16
small.append(kit.cylinder('gauge_stem', 0.008, 0.05, (GX, GY, VZ + 0.135), mat=steel, verts=8))
gn = Vector((-0.5, 0.75, 0.43)).normalized()
gq = Vector((0, 0, 1)).rotation_difference(gn)
gb = kit.lathe('gauge_body', [(0.0, -0.012), (0.033, -0.012), (0.036, -0.006), (0.036, 0.004), (0.031, 0.006)], steps=20, mat=steel)
gb.rotation_mode = 'QUATERNION'; gb.rotation_quaternion = gq; gb.location = (GX, GY, GZ); kit.apply_transform(gb, location=True); S.append(gb)
(u0, u1), (v0, v1) = uvb(130, 98, 60, 60)
gface = plate('gauge_face', ((u0, u1), (v0, v1)), 0.06, 0.06, tuple(Vector((GX, GY, GZ)) + gn * 0.0065), tuple(gn), up=(0, 0, 1))
small.append(turned_ring := kit.lathe('gauge_bezel', [(0.029, 0.0105), (0.036, 0.009), (0.036, 0.004)], steps=20, mat=steel))
turned_ring.rotation_mode = 'QUATERNION'; turned_ring.rotation_quaternion = gq; turned_ring.location = (GX, GY, GZ); kit.apply_transform(turned_ring, location=True)
# the needle lies on the face; its part's z axis is the face normal, its rest points at 0 psi (lower left)
gup = (Vector((0, 0, 1)) - gn * gn.dot(Vector((0, 0, 1)))).normalized(); gright = gup.cross(gn)
a0 = math.radians(-225)               # 0 psi on the dial, measured like the picture (x right, y down)
ndir = (gright * math.cos(a0) - gup * math.sin(a0)).normalized()
c0 = Vector((GX, GY, GZ)) + gn * 0.0085
needle = kit.mesh_object('gauge_needle_m', [tuple(c0 - ndir * 0.005 + gright.cross(ndir) * 0.0), tuple(c0 + ndir * 0.026), tuple(c0 - ndir * 0.005 + ndir.cross(gn) * 0.0025), tuple(c0 - ndir * 0.005 - ndir.cross(gn) * 0.0025)],
                         [(2, 1, 0), (0, 1, 3)], red)
needle_hub = kit.cylinder('gauge_hub', 0.003, 0.002, (0, 0, 0), mat=blackp, verts=8)
needle_hub.rotation_mode = 'QUATERNION'; needle_hub.rotation_quaternion = gq; needle_hub.location = tuple(c0); kit.apply_transform(needle_hub, location=True)
p_needle = kit.part('gauge_needle', [needle, needle_hub], pivot=tuple(c0), rot=tuple(gq.to_euler()))

# ── pump: strainer pot with a smoked lid, volute, motor with fins ──
PX0, PY0 = -0.12, 0.05
S.append(kit.box('pump_foot', (0.5, 0.22, 0.05), (PX0 + 0.25, PY0, Z0 + 0.025), mat=blackp, bevel=0.01))
S.append(kit.lathe('pump_pot', [(0.0, Z0 + 0.05), (0.1, Z0 + 0.05), (0.11, Z0 + 0.07), (0.11, Z0 + 0.27), (0.125, Z0 + 0.28), (0.125, Z0 + 0.3), (0.0, Z0 + 0.3)], steps=24, mat=blackp, loc=(PX0, PY0, 0)))
small.append(kit.lathe('pump_lid', [(0.0, Z0 + 0.345), (0.07, Z0 + 0.342), (0.105, Z0 + 0.33), (0.11, Z0 + 0.3)], steps=24, mat=smoke, loc=(PX0, PY0, 0)))
S.append(kit.lathe('pump_lid_ring', [(0.108, Z0 + 0.3), (0.135, Z0 + 0.3), (0.135, Z0 + 0.33), (0.105, Z0 + 0.335)], steps=24, mat=blackp, loc=(PX0, PY0, 0)))
for k in range(2):
    a = k * math.pi
    small.append(kit.box('pump_lid_lug_%d' % k, (0.04, 0.02, 0.03), (PX0 + 0.14 * math.cos(a), PY0 + 0.14 * math.sin(a), Z0 + 0.315), rot=(0, 0, a), mat=blackp, bevel=0.005))
S.append(kit.cylinder('pump_volute', 0.13, 0.08, (PX0 + 0.16, PY0, Z0 + 0.2), mat=blackp, verts=24, axis='x', bevel=0.01))
S.append(kit.cylinder('pump_motor', 0.11, 0.3, (PX0 + 0.37, PY0, Z0 + 0.2), mat=motor_m, verts=24, axis='x', bevel=0.012))
for k in range(10):
    a = k / 10 * TAU
    S.append(kit.box('pump_fin_%d' % k, (0.26, 0.012, 0.016), (PX0 + 0.37, PY0 + 0.112 * math.cos(a), Z0 + 0.2 + 0.112 * math.sin(a)), rot=(a, 0, 0), mat=motor_m, bevel=0.003))
S.append(kit.cylinder('pump_endbell', 0.1, 0.05, (PX0 + 0.54, PY0, Z0 + 0.2), mat=motor_m, verts=20, axis='x', bevel=0.015))
S.append(kit.box('pump_jbox', (0.09, 0.08, 0.06), (PX0 + 0.42, PY0 - 0.06, Z0 + 0.32), mat=motor_m, bevel=0.008))

# ── heater ──
HX0, HX1, HY0, HY1, HZ1 = 0.32, 0.95, -0.32, 0.26, Z0 + 0.78
S.append(kit.box('heater_case', (HX1 - HX0, HY1 - HY0, HZ1 - Z0 - 0.02), ((HX0 + HX1) / 2, (HY0 + HY1) / 2, (Z0 + 0.02 + HZ1) / 2), mat=heater_m, bevel=0.02, segments=2))
S.append(kit.box('heater_feet', (HX1 - HX0 - 0.06, HY1 - HY0 - 0.06, 0.03), ((HX0 + HX1) / 2, (HY0 + HY1) / 2, Z0 + 0.015), mat=blackp, bevel=0.005))
S.append(kit.box('heater_top', (HX1 - HX0 + 0.02, HY1 - HY0 + 0.02, 0.03), ((HX0 + HX1) / 2, (HY0 + HY1) / 2, HZ1 + 0.005), mat=blackp, bevel=0.01))
for k in range(9):
    S.append(kit.box('heater_vent_%d' % k, (HX1 - HX0 - 0.14, 0.018, 0.006), ((HX0 + HX1) / 2, HY0 + 0.07 + k * 0.05, HZ1 + 0.021), mat=motor_m, bevel=0.002))
# louvres on the side facing the cabin, lower half
for k in range(7):
    S.append(kit.box('heater_louvre_%d' % k, (HX1 - HX0 - 0.1, 0.012, 0.022), ((HX0 + HX1) / 2, HY1 + 0.004, Z0 + 0.1 + k * 0.04), rot=(0.5, 0, 0), mat=motor_m, bevel=0.003))
# the control panel on its front: display, two buttons, an LED, a badge
SCR = ((HX0 + HX1) / 2 - 0.06, HY1 + 0.003, Z0 + 0.6)
S.append(kit.box('heater_panel', (0.26, 0.012, 0.12), (SCR[0] + 0.06, HY1 + 0.002, SCR[2]), mat=blackp, bevel=0.006))
labels_o.append(kit.mesh_object('heater_screen', [(SCR[0] - 0.045, SCR[1] + 0.006, SCR[2] - 0.022), (SCR[0] + 0.045, SCR[1] + 0.006, SCR[2] - 0.022), (SCR[0] + 0.045, SCR[1] + 0.006, SCR[2] + 0.022), (SCR[0] - 0.045, SCR[1] + 0.006, SCR[2] + 0.022)],
                                [(0, 3, 2, 1)], screen, uvs=[(1, 1), (1, 0), (0, 0), (0, 1)]))
for k in range(2):
    small.append(kit.cylinder('heater_btn_%d' % k, 0.011, 0.008, (SCR[0] + 0.09 + k * 0.035, HY1 + 0.008, SCR[2] + 0.01), mat=heater_m, verts=12, axis='y', bevel=0.002))
small.append(kit.cylinder('heater_led', 0.004, 0.006, (SCR[0] + 0.107, HY1 + 0.008, SCR[2] - 0.03), mat=led, verts=8, axis='y'))
(u0, u1), (v0, v1) = uvb(0, 192, 128, 32)
plate('heater_badge', ((u0, u1), (v0, v1)), 0.16, 0.04, ((HX0 + HX1) / 2, HY1 + 0.0105, Z0 + 0.43), (0, 1, 0))

# ── plumbing ──
PR = 0.03
# suction from the pool comes up through the deck into the pot
pipe('suction', [(PX0, PY0 + 0.3, -0.05), (PX0, PY0 + 0.3, Z0 + 0.18), (PX0, PY0 + 0.1, Z0 + 0.18)])
union('suction_union', (PX0, PY0 + 0.3, Z0 + 0.09), 'z')
# pump discharge up and over to the valve's pump port
pipe('discharge', [(PX0 + 0.16, PY0, Z0 + 0.3), (PX0 + 0.16, PY0, VZ + 0.05), (FX + 0.18, FY, VZ + 0.05)])
union('discharge_union', (PX0 + 0.16, PY0, Z0 + 0.46), 'z')
# filter return to the heater
RY = 0.4
pipe('ret1', [(FX, FY + 0.18, VZ + 0.05), (FX, RY, VZ + 0.05), (HX0 - 0.12, RY, VZ + 0.05), (HX0 - 0.12, RY, Z0 + 0.5), (HX0 - 0.12, 0.12, Z0 + 0.5), (HX0, 0.12, Z0 + 0.5)])
union('ret1_union', (-0.3, RY, VZ + 0.05), 'x')
# out of the heater, a tee, and the two returns down into the deck through their valves
OX = HX0 - 0.07
pipe('heat_out', [(HX0, -0.2, Z0 + 0.25), (OX, -0.2, Z0 + 0.25), (OX, -0.2, Z0 + 0.36), (OX, -0.42, Z0 + 0.36)])
pipe('ret_pool', [(OX, -0.42, Z0 + 0.36), (OX - 0.25, -0.42, Z0 + 0.36), (OX - 0.25, -0.42, -0.05)])
pipe('ret_spa', [(OX, -0.42, Z0 + 0.36), (OX + 0.26, -0.42, Z0 + 0.36), (OX + 0.26, -0.42, -0.05)])
pipes.append(kit.sphere('tee', PR * 1.35, (OX, -0.42, Z0 + 0.36), mat=pvc, segments=12, rings=8))
# the waste line from the valve down into the deck
pipe('waste', [(FX - 0.18, FY, VZ + 0.05), (FX - 0.4, FY, VZ + 0.05), (FX - 0.4, FY, -0.05)])
union('waste_union', (FX - 0.4, FY, Z0 + 0.35), 'z')
# the spa drain: a stand pipe by the heater with its own valve
DX, DY = HX1 + 0.12, -0.12
pipe('spa_drain', [(DX, DY, -0.05), (DX, DY, Z0 + 0.42), (DX, DY - 0.18, Z0 + 0.42), (DX, DY - 0.18, -0.05)])


def ball_valve(name, p, axis, mat, tag):
    """a true-union ball valve on a horizontal pipe running along `axis`; the lever turns about z"""
    x, y, z = p
    pipes.append(kit.cylinder(name + '_body', PR * 1.7, 0.12, p, mat=pvc, verts=16, axis=axis, bevel=0.008))
    for s in (-1, 1):
        off = np.array((1, 0, 0) if axis == 'x' else (0, 1, 0)) * s * 0.075
        pipes.append(kit.cylinder(name + '_nut_%d' % s, PR * 1.9, 0.035, tuple(np.array(p) + off), mat=pvc, verts=10, axis=axis, bevel=0.005))
    stem = kit.cylinder(name + '_stem', 0.012, 0.03, (x, y, z + PR * 1.7 + 0.012), mat=pvc, verts=10)
    across = (0, 1, 0) if axis == 'x' else (1, 0, 0)          # closed: the lever lies across the pipe
    L = 0.14
    lev = kit.box(name + '_lever', (L if across[0] else 0.028, L if across[1] else 0.028, 0.016), (x + across[0] * L * 0.4, y + across[1] * L * 0.4, z + PR * 1.7 + 0.03), mat=mat, bevel=0.006)
    part = kit.part(name, [stem, lev], pivot=(x, y, z + PR * 1.7))
    (u0, u1), (v0, v1) = tag
    plate(name + '_tag', ((u0, u1), (v0, v1)), 0.09, 0.0225, (x, y + 0.001 + (PR * 1.7 + 0.004 if axis == 'x' else 0), z - 0.0) if axis == 'x' else (x + PR * 1.7 + 0.004, y, z), (0, 1, 0) if axis == 'x' else (1, 0, 0))
    return part


p_vpool = ball_valve('valve_pool', (OX - 0.14, -0.42, Z0 + 0.36), 'x', blue, uvb(128, 0, 128, 32))
p_vspa = ball_valve('valve_spa', (OX + 0.15, -0.42, Z0 + 0.36), 'x', blue, uvb(128, 32, 128, 32))
p_vdrain = ball_valve('valve_drain', (DX, DY - 0.09, Z0 + 0.42), 'y', red, uvb(128, 64, 128, 32))

# ── the electrical box on its post, with the disconnect lever and the conduit ──
BX, BY = 1.1, 0.42
S.append(kit.box('post', (0.09, 0.09, 1.55), (BX, BY - 0.1, Z0 + 0.775), mat=post_m, bevel=0.008))
S.append(kit.box('post_cap', (0.11, 0.11, 0.02), (BX, BY - 0.1, Z0 + 1.56), mat=steel, bevel=0.005))
S.append(kit.box('post_foot', (0.13, 0.13, 0.06), (BX, BY - 0.1, Z0 + 0.03), mat=steel, bevel=0.004))
EZ = Z0 + 1.15
S.append(kit.box('elec_box', (0.28, 0.12, 0.38), (BX, BY + 0.005, EZ), mat=box_m, bevel=0.01))
S.append(kit.box('elec_door', (0.27, 0.012, 0.36), (BX, BY + 0.07, EZ), mat=box_m, bevel=0.006))
S.append(kit.box('elec_hood', (0.3, 0.06, 0.012), (BX, BY + 0.05, EZ + 0.196), rot=(-0.2, 0, 0), mat=box_m, bevel=0.004))
for s in (-1, 1):
    S.append(kit.cylinder('elec_hinge_%d' % s, 0.007, 0.05, (BX - 0.137, BY + 0.075, EZ + s * 0.12), mat=steel, verts=8, bevel=0.002))
small.append(kit.box('elec_latch', (0.02, 0.012, 0.05), (BX + 0.12, BY + 0.08, EZ), mat=blackp, bevel=0.004))
# the timer dial behind a window in the door, a GFCI sticker under it
S.append(kit.box('timer_window_frame', (0.17, 0.006, 0.17), (BX - 0.02, BY + 0.078, EZ + 0.06), mat=blackp, bevel=0.003))
(u0, u1), (v0, v1) = uvb(0, 0, 128, 128)
plate('timer_dial', ((u0, u1), (v0, v1)), 0.14, 0.14, (BX - 0.02, BY + 0.0815, EZ + 0.06), (0, 1, 0))
(u0, u1), (v0, v1) = uvb(0, 128, 128, 64)
plate('gfci_sticker', ((u0, u1), (v0, v1)), 0.12, 0.06, (BX - 0.02, BY + 0.0765, EZ - 0.11), (0, 1, 0))
# the disconnect lever on the right side: points up when ON
LX = BX + 0.14
S.append(kit.box('lever_boss', (0.02, 0.07, 0.07), (LX + 0.008, BY, EZ + 0.02), mat=blackp, bevel=0.008))
lv1 = kit.box('lever_arm', (0.016, 0.03, 0.13), (LX + 0.026, BY, EZ + 0.02 + 0.06), mat=red, bevel=0.006)
lv2 = kit.cylinder('lever_hub', 0.022, 0.02, (LX + 0.026, BY, EZ + 0.02), mat=red, verts=14, axis='x', bevel=0.004)
lv3 = kit.box('lever_grip', (0.03, 0.04, 0.03), (LX + 0.03, BY, EZ + 0.02 + 0.13), mat=red, bevel=0.01)
p_lever = kit.part('power_lever', [lv1, lv2, lv3], pivot=(LX + 0.026, BY, EZ + 0.02))
small.append(kit.box('lever_on_tag', (0.004, 0.03, 0.012), (LX + 0.001, BY, EZ + 0.1), mat=pvc))
# conduit: out of the bottom of the box, down the post, along the pad to the pump and the heater
CR = 0.012
pipe('conduit_main', [(BX, BY - 0.035, EZ - 0.19), (BX, BY - 0.035, Z0 + CR + 0.05), (BX - 0.05, BY - 0.035, Z0 + CR), (HX1 + 0.03, BY - 0.035, Z0 + CR), (HX1 + 0.03, 0.05, Z0 + CR), (HX1 + 0.03, 0.05, Z0 + 0.3), (HX1, 0.05, Z0 + 0.3)], r=CR, mat=conduit)
pipe('conduit_pump', [(BX - 0.07, BY - 0.035, Z0 + CR), (BX - 0.07, -0.5, Z0 + CR), (PX0 + 0.42, -0.5, Z0 + CR), (PX0 + 0.42, -0.5, Z0 + 0.32), (PX0 + 0.42, PY0 - 0.1, Z0 + 0.32)], r=CR, mat=conduit)
for k, p in enumerate(((BX, BY - 0.035, Z0 + 0.6), (BX, BY - 0.035, Z0 + 0.3), (0.6, -0.5, Z0 + CR))):
    small.append(kit.box('conduit_strap_%d' % k, (0.035, 0.03, 0.01) if k == 2 else (0.035, 0.012, 0.03), p, mat=steel, bevel=0.002))

# ── surfaces ──
kit.uv_box([o for o in kit.export_objects() if o not in labels_o])
kit.uv_tube([o for o in pipes if o.name.split('_')[0] in ('suction', 'discharge', 'ret1', 'heat', 'ret', 'waste', 'spa', 'conduit')])
kit.uv_tube(kit.export_objects()[0:0] + [o for o in S if o.name == 'post'], axis='z')
everything = [o for o in kit.export_objects() if o not in labels_o]
kit.vary(everything, value=0.04, hue=0.02, noise=0.05, scale=0.3, seed=3)
kit.coat([o for o in S if o.name.startswith('pad')], lambda P, N: np.clip((kit.noise3(P, 0.25, 3, 2) - 0.45) / 0.2, 0, 1) * 0.6, color='#4f5254', rough=0.6)   # water stains
kit.coat(pipes, lambda P, N: np.clip(N[:, 2], 0, 1) * 0.35 * kit.noise3(P, 0.2, 2, 6), color='#d8d2c2', rough=0.6)       # sun-yellowed tops
kit.wear(everything, amount=0.5, lighten=0.2, breakup=0.6, scale=0.03)
kit.gradient([o for o in everything if o.name != 'pad'], 'z', Z0, Z0 + 0.15, color_lo='#9d978c', color_hi='#ffffff')
kit.detail_only(small, upto=0)
kit.detail_only([o for o in labels_o if 'tag' in o.name or 'sticker' in o.name or 'badge' in o.name], upto=1)

kit.bake_ao(distance=0.25, samples=16, refine=0.08, ground=0.0, spacing=0.02)
kit.dirt([o for o in everything if o.name != 'pad'], amount=0.45)
kit.ground_shadow(z=PT, reach=0.6, upto=1)

kit.anchor('controls', (BX - 0.15, BY + 0.6, 0.0), rot=(0, 0, math.pi))
kit.anchor('screen', SCR, rot=(0, 0, math.pi))
kit.anchor('gauge', (GX, GY, GZ))
kit.export_bpk('pool_pad', lods=[(0.4, 10), (0.14, 30)], meta=dict(kind='prop', collider=dict(hx=PW / 2, hz=PD / 2, top=Z0 + 0.9), pad=dict(w=PW, d=PD, t=PT),
               post=[BX, BY - 0.1], box=[BX, BY, EZ]))

if '--no-preview' not in sys.argv:
    views = ('hero',) if QUICK else ('hero', 'hero_back', 'top')
    kit.preview('pool_pad', views=views, size=(640, 480), samples=14,
                closeups=None if QUICK else {'valve': ((FX, FY, VZ + 0.1), 0.25, 210, 35), 'box': ((BX, BY, EZ), 0.3, 200, 10), 'heater': ((SCR[0], SCR[1], SCR[2]), 0.2, 180, 10)})
