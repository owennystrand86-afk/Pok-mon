"""The drain pump of the cabin (src/52c-pump.js): a portable electric submersible drainage pump, the kind
contractors drop into a flooded trench or a pool to empty it.

From the ground up: a black slotted strainer it stands on, a dark grey cast volute, a brushed stainless motor
sleeve with two swaged beads and a rating label, a yellow cast top cover with a steel carry handle (rubber grip)
and the cable gland; the discharge riser climbs the front and turns out horizontally into an aluminium cam-lock
male adapter, with the female coupling of the lay-flat hose locked on to it (two cam levers, a band clamp). A
tethered float switch hangs from the handle on the left side; a coil of rubber cable lies on the cover, strapped
to the handle. When the pump is put away the blue lay-flat hose lies rolled up flat beside it.

Lived-in: paint chipped on the cover's edges, a tide line and tannin stains on the sleeve, dried sand and silt in
the strainer slots, the grip rubbed shiny.

In the game: origin on the ground under the middle of the motor, the front (the outlet) faces -Z.
Parts: 'float' (the float switch; turns about its own z: negative angles lift it out and up, -1.7 rad floats
level), 'coil' (the rolled-up hose beside the pump: hide it when the hose is laid out).
Anchors: 'outlet' (the hose end of the coupling: the dynamic hose starts here, forward = the way the hose
leaves), 'grip' (the middle of the handle). meta: hose (radius of the hose round and flat, metres).

    /opt/bl/venv/bin/python models/pump.py        -> models/out/pump.bpk, build/preview/pump_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix, Vector

HOSE_R = 0.026                       # 2" lay-flat, round when it is full
HOSE_FLAT = (0.040, 0.0045)          # and when it is empty: half width, half thickness
HOSE_BLUE = '#2a5f9e'


def coupling(name, M, mats, lever_seed=0):
    """A female cam-lock coupling on the end of a lay-flat hose, built along local +Z from its mouth (z = 0)
    to the end of its hose shank (z = 0.105), placed by the matrix M. Returns the list of objects."""
    alu, steel, hose = mats
    out = []
    body = kit.lathe(name + '_body', [(0.0255, 0.0), (0.0365, 0.0), (0.0385, 0.003), (0.0385, 0.040), (0.0365, 0.044), (0.031, 0.047),
                                      (0.0295, 0.052), (0.0295, 0.058), (0.0312, 0.061), (0.0285, 0.066), (0.0312, 0.071), (0.0285, 0.076),
                                      (0.0312, 0.081), (0.0285, 0.086), (0.0275, 0.105), (0.022, 0.105), (0.022, 0.006), (0.0255, 0.006)],
                       steps=16, mat=alu, smooth=50)
    out.append(body)
    # the hose pulled over the barbed shank, held by a stainless band clamp
    sleeve = kit.lathe(name + '_sleeve', [(0.0300, 0.060), (0.0322, 0.064), (0.0325, 0.105), (0.0300, 0.112)], steps=20, mat=hose, smooth=60)
    out.append(sleeve)
    clamp = kit.lathe(name + '_clamp', [(0.0330, 0.073), (0.0338, 0.074), (0.0338, 0.086), (0.0330, 0.087)], steps=20, mat=steel, smooth=30)
    housing = kit.box(name + '_clamp_screw', (0.012, 0.010, 0.014), (0, 0.0365, 0.080), mat=steel, bevel=0.0015)
    out += [clamp, housing]
    # two ears and the cam levers folded back along the body, each with a pull ring
    for k, sd in enumerate((1, -1)):
        ear = kit.box('%s_ear%d' % (name, k), (0.010, 0.012, 0.016), (sd * 0.0405, 0, 0.010), mat=alu, bevel=0.002)
        lev = kit.strap('%s_lever%d' % (name, k), [(sd * 0.044, 0, 0.004), (sd * 0.047, 0, 0.022), (sd * 0.046, 0, 0.050), (sd * 0.0435, 0, 0.068)],
                        [0.011, 0.010, 0.009, 0.008], 0.0035, mat=alu, width_axis=(0, 1, 0), smooth=3)
        pin = kit.cylinder('%s_pin%d' % (name, k), 0.0022, 0.016, (sd * 0.0435, 0, 0.007), mat=steel, verts=8, axis='y')
        ring = kit.tube('%s_ring%d' % (name, k), [(sd * (0.0435 + 0.012 * math.sin(a)), 0.012 * math.cos(a) * 0.0, 0.074 + 0.012 * (1 - math.cos(a))) for a in np.linspace(0, math.tau, 13)],
                        0.0016, mat=steel, verts=5, smooth=1, closed=True)
        kit.bevel(lev, 0.0008, angle=40)
        out += [ear, lev, pin, ring]
    for o in out:
        kit.apply_transform(o, location=True)
        kit.transform(o, M)
    return out


if __name__ == '__main__':
    kit.reset()
    rng = np.random.default_rng(7)

    # ── materials ──
    yellow = kit.paint('pump_yellow', '#e3a21b', gloss=0.55)
    cast = kit.paint('pump_cast', '#3b3e41', gloss=0.25)
    stain = kit.lib('stainless', 'pump_sleeve', rough=0.34)
    blackp = kit.lib('plastic_black', 'pump_strainer', rough=0.6, detail='grunge', detail_strength=0.5)
    dark = kit.material('pump_intake', '#101112', rough=0.8)
    rubber = kit.lib('rubber', 'pump_rubber')
    cable_m = kit.material('pump_cable', '#1c1c1d', rough=0.55, detail='grunge', detail_strength=0.3)
    steel = kit.lib('steel', 'pump_steel', rough=0.45)
    alu = kit.lib('aluminium', 'pump_alu', rough=0.45)
    hose = kit.material('layflat', HOSE_BLUE, rough=0.55, detail='weave', detail_strength=0.8, detail_scale=0.45)
    floatm = kit.plastic('pump_float', '#2b2c2e', rough=0.5)

    # label: a printed rating sticker (no maker's name: a bar, a warning triangle, lines of small print)
    lw, lh = 160, 96
    img = np.ones((lh, lw, 3)) * np.array([0.93, 0.93, 0.90])
    img[4:22, 4:lw - 4] = [0.12, 0.12, 0.13]
    img[8:18, 10:70] = [0.95, 0.72, 0.12]                    # a yellow block in the black bar
    for r in range(28, 86, 8):                               # lines of print
        x = 8
        while x < lw - 46:
            w = int(rng.integers(6, 22))
            img[r:r + 3, x:min(x + w, lw - 46)] = [0.35, 0.35, 0.36]
            x += w + int(rng.integers(3, 6))
    cy, cx = 50, lw - 24                                     # the warning triangle
    for y in range(lh):
        for x in range(lw - 44, lw - 4):
            yy, xx = (y - (cy - 16)) / 32.0, abs(x - cx) / 20.0
            if 0 <= yy <= 1 and xx <= yy:
                img[y, x] = [0.1, 0.1, 0.1] if (xx > yy - 0.16 or yy > 0.86) else [0.97, 0.78, 0.1]
    img[44:56, cx - 1:cx + 2] = [0.1, 0.1, 0.1]; img[59:62, cx - 1:cx + 2] = [0.1, 0.1, 0.1]
    kit.image('pump_label_img', img)
    labelm = kit.material('pump_label', '#ffffff', rough=0.45, map='pump_label_img')

    body_parts, metal_parts = [], []

    # ── strainer base: foot ring, slotted cage, the dark intake inside ──
    foot = kit.lathe('foot', [(0.0, 0.0), (0.104, 0.0), (0.109, 0.003), (0.110, 0.015), (0.100, 0.017), (0.094, 0.017)], steps=24, mat=blackp, smooth=40)
    top_ring = kit.lathe('strainer_top', [(0.094, 0.064), (0.107, 0.064), (0.109, 0.067), (0.109, 0.076), (0.104, 0.079), (0.096, 0.079)], steps=24, mat=blackp, smooth=40)
    intake = kit.cylinder('intake', 0.094, 0.050, (0, 0, 0.041), mat=dark, verts=24, caps=False)
    bars = []
    for k in range(16):
        a = k / 16 * math.tau
        bars.append(kit.box('bar%d' % k, (0.008, 0.014, 0.050), (0.103 * math.cos(a), 0.103 * math.sin(a), 0.0405), rot=(0, 0, a), mat=blackp, bevel=0.0015))
    strainer = [foot, top_ring] + bars

    # ── volute: cast, with four bolts round its top ──
    volute = kit.lathe('volute', [(0.096, 0.077), (0.103, 0.080), (0.107, 0.086), (0.107, 0.116), (0.101, 0.126), (0.090, 0.134), (0.083, 0.137)], steps=24, mat=cast, smooth=40)
    bolts = [kit.rivet('vbolt%d' % k, (0.097 * math.cos(a), 0.097 * math.sin(a), 0.1295), (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.83), 0.0065, height=0.004, mat=steel, segments=6)
             for k, a in enumerate(np.arange(4) * math.tau / 4 + math.pi / 4)]
    # ── motor sleeve: brushed stainless, two swaged beads ──
    prof = [(0.083, 0.134)]
    for z in [0.138, 0.150, 0.164, 0.168, 0.172, 0.176, 0.180, 0.200, 0.225, 0.240, 0.254, 0.258, 0.262, 0.266, 0.270, 0.285, 0.300]:
        bead = 0.0022 * (math.exp(-((z - 0.172) / 0.004) ** 2) + math.exp(-((z - 0.262) / 0.004) ** 2))
        prof.append((0.0840 + bead, z))
    prof += [(0.0845, 0.302)]
    sleeve = kit.lathe('sleeve', prof, steps=24, mat=stain, smooth=50)
    kit.uv_tube(sleeve, 'z')
    # ── top cover: yellow cast with two lugs for the handle and the cable gland ──
    cover = kit.lathe('cover', [(0.0836, 0.296), (0.0880, 0.300), (0.0890, 0.306), (0.0880, 0.322), (0.0820, 0.334), (0.0650, 0.343), (0.040, 0.349), (0.0, 0.351)],
                      steps=24, mat=yellow, smooth=40)
    kit.bevel(cover, 0.0015, angle=35)
    lugs = [kit.box('lug%d' % k, (0.014, 0.026, 0.040), (sd * 0.071, 0, 0.330), mat=yellow, bevel=0.004) for k, sd in enumerate((1, -1))]
    kit.bevel(lugs, 0.002, angle=30)
    gland = kit.lathe('gland', [(0.0, 0.358), (0.010, 0.358), (0.012, 0.354), (0.013, 0.342), (0.016, 0.338), (0.016, 0.334)], steps=12, mat=rubber, loc=(0.035, 0.040, 0.0), smooth=40)
    kit.apply_transform(gland, location=True)

    # ── discharge: riser up the front, a bend out, the male cam-lock adapter ──
    OUT_Z = 0.318
    riser = kit.tube('riser', [(0, -0.088, 0.112), (0, -0.099, 0.150), (0, -0.101, 0.240), (0, -0.105, 0.290), (0, -0.122, 0.313), (0, -0.150, OUT_Z), (0, -0.175, OUT_Z)],
                     0.0225, mat=cast, verts=12, smooth=3)
    boss = kit.lathe('riser_boss', [(0.0, 0.0), (0.030, 0.0), (0.032, 0.006), (0.030, 0.022), (0.024, 0.030)], steps=16, mat=cast, rot=(math.radians(-80), 0, 0), loc=(0, -0.090, 0.112), smooth=40)
    kit.apply_transform(boss, location=True)
    flange = kit.lathe('riser_flange', [(0.022, 0.0), (0.034, 0.0), (0.035, 0.002), (0.035, 0.009), (0.034, 0.011), (0.022, 0.011)], steps=6, mat=cast, rot=(math.radians(90), 0, 0), loc=(0, -0.172, OUT_Z), smooth=20)
    kit.apply_transform(flange, location=True)
    male = kit.lathe('male_adapter', [(0.020, 0.0), (0.0255, 0.0), (0.0258, 0.012), (0.0240, 0.016), (0.0240, 0.022), (0.0258, 0.026), (0.0258, 0.040), (0.022, 0.042), (0.020, 0.042)],
                     steps=20, mat=alu, rot=(math.radians(90), 0, 0), loc=(0, -0.183, OUT_Z), smooth=40)
    kit.apply_transform(male, location=True)
    fbolts = [kit.rivet('fbolt%d' % k, (0.029 * math.cos(a), -0.1835, OUT_Z + 0.029 * math.sin(a)), (0, -1, 0), 0.004, height=0.003, mat=steel, segments=6) for k, a in enumerate((0.5, 2.6, 4.7))]
    # the hose's own coupling locked on to the adapter, its mouth against the pump
    C0 = -0.198                                              # y of the coupling's mouth
    cpl = coupling('cpl', Matrix.Translation((0, C0, OUT_Z)) @ Matrix.Rotation(math.radians(90), 4, 'X'), (alu, steel, hose))
    OUTLET = (0, C0 - 0.112, OUT_Z)

    # ── handle: a bent steel bar between the lugs, a rubber grip on top ──
    hp = [(-0.071, 0, 0.330), (-0.072, 0, 0.360), (-0.066, 0, 0.392), (-0.046, 0, 0.410), (0, 0, 0.414), (0.046, 0, 0.410), (0.066, 0, 0.392), (0.072, 0, 0.360), (0.071, 0, 0.330)]
    bar = kit.tube('handle', hp, 0.0062, mat=steel, verts=8, smooth=2)
    grip = kit.tube('grip', [(x, 0, 0.4128 - 0.0045 * (x / 0.04) ** 2) for x in np.linspace(-0.040, 0.040, 7)], 0.0115, mat=rubber, verts=12, smooth=2)
    for k, sd in enumerate((1, -1)):
        metal_parts.append(kit.rivet('hbolt%d' % k, (sd * 0.0785, 0, 0.333), (sd, 0, 0), 0.0068, height=0.004, mat=steel, segments=6, washer=0.002))

    # ── the cable: out of the gland, a loose coil on the cover, strapped to the handle ──
    cpts = [(0.035, 0.040, 0.358), (0.040, 0.046, 0.372), (0.030, 0.058, 0.378)]
    loops = 4
    for i in range(loops * 14 + 1):
        t = i / 14.0
        a = t * math.tau + 1.2
        r = 0.060 + 0.004 * math.sin(3.1 * t) + 0.0025 * rng.standard_normal()
        cpts.append((0.004 + r * math.cos(a) * 1.05, 0.028 + r * math.sin(a) * 0.82, 0.366 + 0.0085 * (t / loops) + 0.004 * math.sin(a * 2 + t)))
    cpts += [(-0.03, -0.02, 0.385), (-0.010, -0.012, 0.418), (0.010, 0.010, 0.430)]
    cable = kit.tube('cable', cpts, 0.0045, mat=cable_m, verts=5, smooth=1)
    strap = kit.tube('strap', [(0.0 + 0.016 * math.cos(a), 0.0 + 0.016 * math.sin(a) * 0.9, 0.405 + 0.010 * math.sin(a)) for a in np.linspace(0, math.tau, 11)][:-1],
                     0.0048, mat=kit.fabric('pump_strap', '#1d2a3a', rough=0.85), verts=5, smooth=2, closed=True, squash=(1.0, 0.35))

    # ── label on the left of the sleeve ──
    def label_fn(u, v):
        a = math.pi + (0.5 - u) * 0.95                       # round the -X side; u runs front to back
        z = 0.188 + v * 0.060
        r = 0.0849 + 0.0003 * np.sin(v * math.pi)
        return r * np.cos(a), r * np.sin(a), z
    label = kit.surface('label', label_fn, 8, 1, mat=labelm, uv_scale=(1, 1), smooth=60)

    # ── float switch: a cable from a clamp on the handle, the float hanging at its end ──
    PIV = (0.073, 0.012, 0.372)
    fc = kit.tube('float_cable', [PIV, (0.090, 0.012, 0.345), (0.112, 0.012, 0.300), (0.122, 0.012, 0.268)], 0.0035, mat=cable_m, verts=6, smooth=3)
    fl = kit.lathe('float', [(0.0, 0.0), (0.012, 0.002), (0.022, 0.012), (0.027, 0.030), (0.028, 0.050), (0.024, 0.070), (0.015, 0.084), (0.007, 0.090), (0.0055, 0.098), (0.0, 0.099)],
                   steps=14, mat=floatm, rot=(0, math.radians(180 - 4), 0), loc=(0.122, 0.012, 0.268), smooth=60)
    kit.apply_transform(fl, location=True)
    fclamp = kit.box('float_clamp', (0.012, 0.018, 0.020), (0.072, 0.012, 0.370), mat=kit.lib('plastic_black', 'pump_clip'), bevel=0.003)
    p_float = kit.part('float', [fc, fl], pivot=PIV)

    # ── the hose rolled up flat beside the pump (put away) ──
    RX, RY = 0.335, 0.05
    rprof = [(0.045, 0.0), (0.045, 0.078)]
    n_l = 14
    for k in range(n_l + 1):
        r = 0.048 + k * (0.190 - 0.048) / n_l
        rprof.append((r, 0.0795 + (0.0012 if k % 2 else -0.0004)))
    rprof += [(0.193, 0.074), (0.195, 0.040), (0.193, 0.004), (0.188, 0.0)]
    roll = kit.lathe('roll', rprof, steps=20, mat=hose, loc=(RX, RY, 0), smooth=70)
    kit.apply_transform(roll, location=True)
    tail = kit.tube('roll_tail', [(0, C0 - 0.105, OUT_Z), (0, C0 - 0.145, OUT_Z - 0.006), (0.03, -0.37, 0.25), (0.10, -0.33, 0.10), (0.18, -0.20, 0.045), (0.23, -0.13, 0.04)],
                    [HOSE_R, HOSE_R, 0.025, 0.024, 0.02, 0.012], mat=hose, verts=12, smooth=4, squash=(1.0, 1.0))
    p_coil = kit.part('coil', [roll, tail], pivot=(RX, RY, 0))

    yellow_parts = [cover] + lugs
    cast_parts = [volute, riser, boss, flange]
    metal_parts += bolts + fbolts + [bar, male] + [o for o in cpl if 'clamp' in o.name or 'pin' in o.name or 'ring' in o.name]
    kit.uv_box(strainer + [intake] + yellow_parts + cast_parts + [gland, fclamp] + bolts + fbolts + metal_parts)
    kit.uv_tube([male] + [o for o in cpl if o.name.endswith('_body') or o.name.endswith('_sleeve')], 'auto')
    kit.uv_tube(roll, 'z')
    kit.uv_box([o for o in cpl if 'ear' in o.name or 'screw' in o.name or o.name.endswith('_clamp')])

    # ── colour and wear ──
    kit.vary(yellow_parts, value=0.05, noise=0.06, scale=0.05, seed=1)
    kit.wear(yellow_parts, amount=0.75, color='#5b5c5c', rough=0.6, breakup=0.55, scale=0.015)          # chipped to the grey primer
    kit.coat(yellow_parts, lambda P, N: np.clip((kit.noise3(P, 0.008, 3, 3) - 0.74) / 0.06, 0, 1), color='#6a6b6a', rough=0.6)   # knocks on the flat
    kit.coat(yellow_parts, lambda P, N: np.clip(N[:, 2], 0, 1) * np.clip((kit.noise3(P, 0.03, 2, 4) - 0.35) / 0.4, 0, 1) * 0.45, color='#b39a70', rough=0.8)  # dust on top
    kit.coat(sleeve, lambda P, N: np.clip((0.185 - P[:, 2]) / 0.05, 0, 1) * (0.35 + 0.3 * kit.noise3(P, 0.02, 2, 5)), color='#8a7a62', rough=0.6, metal=0.4)   # silt line low down
    kit.coat(sleeve, lambda P, N: np.clip((kit.noise3(P * np.array([1, 1, 0.15]), 0.012, 3, 6) - 0.62) / 0.12, 0, 1) * 0.5, color='#7d6a4f', rough=0.55, metal=0.5)  # tannin runs
    kit.coat(sleeve, lambda P, N: np.exp(-((P[:, 2] - 0.226) / 0.004) ** 2) * 0.35, color='#c8c2b2', rough=0.6, metal=0.3)    # a tide line
    kit.vary(cast_parts, value=0.06, noise=0.08, scale=0.03, seed=2)
    kit.wear(cast_parts, amount=0.6, lighten=0.5, breakup=0.6, scale=0.01)
    kit.coat(strainer + [intake, volute], lambda P, N: np.clip((0.09 - P[:, 2]) / 0.07, 0, 1) * np.clip((kit.noise3(P, 0.01, 3, 8) - 0.3) / 0.35, 0, 1) * 0.85,
             color='#8e7b5c', rough=0.95, metal=0.0)                                                    # dried silt and sand in the strainer
    kit.coat(strainer, lambda P, N: np.clip((kit.noise3(P, 0.02, 2, 9) - 0.6) / 0.2, 0, 1) * 0.5, color='#4e5a3a', rough=0.9)   # a little algae
    kit.wear(metal_parts, amount=0.5, lighten=0.4, breakup=0.6, scale=0.01)
    kit.coat(metal_parts, lambda P, N: np.clip((kit.noise3(P, 0.008, 2, 10) - 0.7) / 0.1, 0, 1) * 0.6, color='#7a4a2a', rough=0.85, metal=0.1)   # rust spots on the bolts
    kit.coat(grip, lambda P, N: np.clip(N[:, 2], 0, 1) * 0.6, rough=0.4)                                 # rubbed shiny by hands
    kit.vary([cable], value=0.05, noise=0.1, scale=0.05, seed=11)
    kit.coat([cable, fc], lambda P, N: np.clip((kit.noise3(P, 0.02, 2, 12) - 0.5) / 0.3, 0, 1) * 0.35, color='#6d6455', rough=0.85)   # dried mud on the cable
    kit.vary([fl], value=0.04, noise=0.06, scale=0.02, seed=13)
    kit.coat([fl], lambda P, N: np.clip((0.21 - P[:, 2]) / 0.03, 0, 1) * 0.4, color='#6d6455', rough=0.85)
    kit.coat(label, lambda P, N: np.clip((kit.noise3(P, 0.006, 2, 14) - 0.62) / 0.15, 0, 1) * 0.5, color='#b8ad94', rough=0.7)  # grubby, scuffed sticker
    alu_bits = [o for o in cpl if o.name.endswith('_body') or 'lever' in o.name or 'ear' in o.name] + [male]
    kit.vary(alu_bits, value=0.05, noise=0.08, scale=0.02, seed=15)
    kit.coat(alu_bits, lambda P, N: np.clip((kit.noise3(P, 0.01, 3, 16) - 0.45) / 0.3, 0, 1) * 0.45, color='#8b8b86', rough=0.7, metal=0.6)   # oxidised dull
    hose_bits = [o for o in cpl if o.name.endswith('_sleeve')] + [roll, tail]
    kit.coat(hose_bits, lambda P, N: np.clip((kit.noise3(P, 0.03, 3, 17) - 0.4) / 0.4, 0, 1) * 0.4, color='#5f7590', rough=0.7)    # faded, dusty
    kit.coat(roll, lambda P, N: np.clip((P[:, 2] - 0.078) / 0.002, 0, 1) * np.clip(np.cos(np.hypot(P[:, 0] - RX, P[:, 1] - RY) * math.tau / ((0.190 - 0.048) / n_l * 2)) * 0.5 + 0.5, 0, 1) * 0.55,
             color='#1c3d66', rough=0.6)                                                                 # the layers of the roll
    kit.coat(roll, lambda P, N: np.clip((0.02 - P[:, 2]) / 0.02, 0, 1) * 0.5, color='#7e7059', rough=0.9)  # dirt where it sits

    kit.detail_only(bolts + fbolts + [o for o in cpl if 'pin' in o.name or 'ring' in o.name or 'screw' in o.name], upto=0)

    kit.bake_ao(distance=0.08, ground=0.0, refine=0.12)
    allp = kit.export_objects()
    kit.dirt([o for o in allp if o not in (label,)], amount=0.6, color='#4a3e30', rough=0.2)
    pump_objs = [o for o in allp if o not in (roll, tail)]
    kit.ground_shadow(pump_objs, z=0.0, reach=0.3)
    kit.parent(kit.ground_shadow([roll, tail], z=0.0, reach=0.15, name='coil_shadow'), p_coil)     # goes when the hose is laid out

    kit.anchor('outlet', OUTLET, rot=(0, 0, 0))
    kit.anchor('grip', (0, 0, 0.414))

    kit.export_bpk('pump', lods=[(0.4, 9), (0.15, 26)],
                   meta=dict(kind='prop', hose=dict(r=HOSE_R, flat=list(HOSE_FLAT)), collider=dict(r=0.11, top=0.43)))

    if '--no-preview' not in sys.argv:
        quick = '--quick' in sys.argv
        kit.preview('pump', views=('hero',) if quick else ('hero', 'hero_back', 'side', 'top'), extra=() if quick else ('ao', 'wire'),
                    closeups={'outlet': ((0, -0.24, 0.32), 0.12, -40, 20), 'top': ((0.0, 0.0, 0.38), 0.11, 30, 40), 'base': ((0, 0, 0.06), 0.14, -20, 12),
                              'label': ((-0.09, 0, 0.22), 0.07, -90, 10)})
