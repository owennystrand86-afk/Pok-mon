"""The bucket the player scoops and pours water with (the first-person tool of src/88-activities.js).

A 10-litre galvanised steel pail, the hardware-store kind: a tapered body pressed from one sheet with a lapped,
soldered side seam, two swaged beads round it for stiffness, a top edge rolled over a wire, the bottom set in a
crimped chime. Two pressed ears riveted on at the sides take the hooked ends of a heavy wire bail with a turned
wooden grip.

Lived-in, not new: the zinc spangle gone dull, white rust (zinc oxide) blooming low down and along the seam, the
rim and beads rubbed bright, two dents from being dropped, wet sand caught in the chime and a damp sandy film
on the floor inside, a tannin line where water has stood. The grip greyed by the sun and darkened where hands go.

In the game: origin on the axis at mid height; the bottom is 0.125 m below, the rim 0.125 m above; the front is
-Z (the seam is at the back). Part 'handle' (the bail): turns about its own x, the axis through the two ears;
0 stands it straight up, positive angles swing it back towards +Z. Anchors: 'lip' (the front of the rim, where a
pour leaves), 'grip' (the middle of the wooden grip). meta: water (radius of the inside at the floor and at the
brim, their heights), to size the water surface.

    /opt/bl/venv/bin/python models/bucket.py        -> models/out/bucket.bpk, build/preview/bucket_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix

ZB, ZT = -0.125, 0.118            # bottom of the chime, top of the straight wall (the rolled rim sits above it)
RB, RT = 0.106, 0.134             # outer radius at the bottom and at the top of the wall
WALL = 0.0009
Z_FLOOR = -0.1155                 # inside of the floor
Z_PIV = 0.094                     # height of the ear holes: the bail turns about the x axis here
BEADS = (-0.072, 0.022)           # the two swaged stiffening beads


def r_out(z):
    return RB + (z - ZB) / (ZT - ZB) * (RT - RB)


def bead(z):
    """How far the swaged beads push the wall out at height z."""
    return sum(0.0021 * np.exp(-((z - b) / 0.0034) ** 2) for b in BEADS)


def profile():
    """One closed section of the pail, from the middle of the floor underneath, out over the chime, up the
    outside, over the rolled rim, down the inside and back across the floor."""
    P = [(0.0, Z_FLOOR - WALL), (0.050, Z_FLOOR - WALL), (0.053, Z_FLOOR - WALL + 0.0016), (0.058, Z_FLOOR - WALL + 0.0016), (0.061, Z_FLOOR - WALL), (RB - 0.010, Z_FLOOR - WALL), (RB - 0.0045, Z_FLOOR - 0.0035),
         (RB - 0.0030, ZB + 0.0012), (RB - 0.0012, ZB), (RB + 0.0020, ZB + 0.0006), (RB + 0.0034, ZB + 0.0040),
         (RB + 0.0030, ZB + 0.0085), (RB + 0.0008, ZB + 0.0110)]
    zs = np.concatenate([np.linspace(ZB + 0.014, ZT - 0.002, 16)])
    zs = np.unique(np.concatenate([zs, [b + d for b in BEADS for d in (-0.0065, -0.0032, 0, 0.0032, 0.0065)]]))
    for z in zs:
        P.append((r_out(z) + bead(z), z))
    # the top edge rolled out and down over a wire (a 5.5 mm bead), then back inside
    cx, cz, rr = RT + 0.0042, ZT + 0.0015, 0.0050
    for a in np.linspace(math.radians(-150), math.radians(180), 15):
        P.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    P.append((RT - WALL, ZT - 0.002))
    for z in zs[::-1]:
        P.append((r_out(z) + bead(z) - WALL, z))
    P += [(RB - WALL + 0.0002, ZB + 0.013), (RB - 0.003, Z_FLOOR + 0.0015), (RB - 0.0085, Z_FLOOR), (0.061, Z_FLOOR), (0.058, Z_FLOOR + 0.0016), (0.053, Z_FLOOR + 0.0016), (0.050, Z_FLOOR), (0.0, Z_FLOOR)]   # a pressed ring in the floor
    return P


if __name__ == '__main__':
    kit.reset()
    zinc = kit.lib('galvanised', 'bucket_zinc', color='#a9adb0', rough=0.5, detail_strength=0.35)
    wire_m = kit.lib('galvanised', 'bucket_wire', rough=0.42, detail='brushed', detail_strength=0.5)
    wood = kit.lib('ash', 'bucket_grip', rough=0.7)

    body = kit.lathe('body', profile(), steps=40, mat=zinc, smooth=50)

    # two dents from being dropped, and the rim knocked a little out of round
    def dents(P):
        P = P.copy()
        ang = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); z = P[:, 2]
        k = np.zeros(len(P))
        for a0, z0, s, d in ((math.radians(-118), -0.030, 0.028, 0.0035), (math.radians(160), -0.095, 0.018, 0.0020)):
            da = np.angle(np.exp(1j * (ang - a0))) * r
            k += d * np.exp(-(da ** 2 + (z - z0) ** 2) / s ** 2) * (z > ZB + 0.012)
        oor = 0.0012 * np.cos(2 * ang + 0.7) * np.clip((z - 0.0) / 0.12, 0, 1)
        f = (r - k + oor) / np.maximum(r, 1e-9)
        P[:, 0] *= f; P[:, 1] *= f
        return P
    kit.deform(body, dents)
    kit.uv_tube(body, 'z')

    # the lapped side seam up the back: the overlapping edge of the sheet, soldered
    SA = math.radians(90)
    seam_pts = [(math.cos(SA) * (r_out(z) + bead(z) + 0.0005), math.sin(SA) * (r_out(z) + bead(z) + 0.0005), z) for z in np.linspace(ZB + 0.010, ZT - 0.001, 16)]
    seam = kit.strap('seam', seam_pts, 0.011, 0.0009, mat=zinc, width_axis=(1, 0, 0), smooth=1)
    solder = kit.strap('solder', [(p[0] - 0.0057, p[1] - 0.0002, p[2]) for p in seam_pts], 0.0022, 0.0012, mat=zinc, width_axis=(1, 0, 0), smooth=1)
    kit.uv_box([seam, solder])

    # the ears: pressed plates riveted to the wall, each with a rolled eye the bail hooks through
    ears, rivets = [], []
    taper = math.atan2(RT - RB, ZT - ZB)
    for k, sd in enumerate((1, -1)):
        plate = kit.extrude('ear%d' % k, [(-0.014, -0.028), (0.014, -0.028), (0.015, -0.004), (0.010, 0.010), (0.0, 0.014), (-0.010, 0.010), (-0.015, -0.004)],
                            0.0015, mat=zinc)
        # extruded in XY along Z: stand it up on the wall, facing out
        B = Matrix(((0, 0, sd, 0), (sd, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # outline across and up, thickness out
        kit.transform(plate, Matrix.Translation((sd * (r_out(Z_PIV) + 0.0006), 0, Z_PIV)) @ Matrix.Rotation(sd * taper, 4, 'Y') @ B @ Matrix.Translation((0, 0, -0.0007)))
        kit.fix_normals(plate)
        kit.bevel(plate, 0.0005, angle=30)
        eye = kit.lathe('ear_eye%d' % k, [(0.0024, -0.0018), (0.0046, -0.0018), (0.0052, 0.0), (0.0046, 0.0018), (0.0024, 0.0018), (0.0024, -0.0018)], steps=12,
                        mat=zinc, rot=(0, math.radians(90), 0), loc=(sd * (r_out(Z_PIV) + 0.0028), 0, Z_PIV), smooth=50)
        ears += [plate, eye]
        for ry in (-0.0075, 0.0075):
            z = Z_PIV - 0.021
            rivets.append(kit.rivet('ear_rivet%d_%d' % (k, len(rivets)), (sd * (r_out(z) + 0.0024), ry, z), normal=(sd * math.cos(taper), 0, -math.sin(taper)), radius=0.0028, mat=zinc, segments=8))
        # and the peened tails inside
        for ry in (-0.0075, 0.0075):
            z = Z_PIV - 0.021
            rivets.append(kit.rivet('ear_peen%d_%d' % (k, len(rivets)), (sd * (r_out(z) - WALL - 0.0001), ry, z), normal=(-sd, 0, 0), radius=0.0022, height=0.0008, mat=zinc, segments=8))
    kit.uv_box(ears + rivets)

    # the bail: 4 mm wire, hooked through the eyes, a wide arch with a straight top for the grip
    RE = r_out(Z_PIV) + 0.0028
    side = [(RE - 0.0035, -0.0085), (RE - 0.0040, -0.0020), (RE + 0.0000, 0.0012), (RE + 0.0050, 0.0010), (RE + 0.0105, 0.010),
            (RE + 0.0140, 0.040), (RE + 0.0100, 0.075), (0.112, 0.108), (0.088, 0.133), (0.060, 0.146)]
    pts = [(x, 0.0, Z_PIV + z) for x, z in side] + [(0.0, 0.0, Z_PIV + 0.148)] + [(-x, 0.0, Z_PIV + z) for x, z in side[::-1]]
    bail = kit.tube('bail', pts, 0.0021, mat=wire_m, verts=7, smooth=4)
    kit.uv_tube(bail, 'x')
    grip = kit.lathe('grip', [(0.0, -0.051), (0.0060, -0.051), (0.0085, -0.049), (0.0098, -0.044), (0.0112, -0.030), (0.0118, 0.0),
                              (0.0112, 0.030), (0.0098, 0.044), (0.0085, 0.049), (0.0060, 0.051), (0.0, 0.051)],
                     steps=14, mat=wood, rot=(0, math.radians(90), 0), loc=(0, 0, Z_PIV + 0.1475), smooth=60)
    kit.uv_tube(grip, 'x')
    handle = kit.part('handle', [bail, grip], pivot=(0, 0, Z_PIV))

    # ── finish ──
    tin = [body, seam, solder] + ears + rivets
    inside = lambda P, N: np.clip(-(N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-6) * 3, 0, 1)
    kit.vary(tin, value=0.07, hue=0.01, noise=0.10, scale=0.012, seed=3)                       # the spangle
    kit.coat(tin, lambda P, N: np.clip((kit.noise3(P, 0.035, 3, 5) - 0.30) / 0.35, 0, 1) * 0.7, color='#7f8385', rough=0.66, metal=0.6)     # gone dull and grey
    kit.coat(tin, lambda P, N: np.clip((kit.noise3(P * np.array([1, 1, 0.2]), 0.01, 3, 25) - 0.6) / 0.15, 0, 1) * 0.35, color='#5f6366', rough=0.7, metal=0.5)   # dark runs
    kit.coat(tin, lambda P, N: (np.clip((-0.02 - P[:, 2]) / 0.06, 0, 1) * 0.9 + np.exp(-((np.arctan2(P[:, 1], P[:, 0]) - SA) / 0.06) ** 2) * 0.6)
             * np.clip((kit.noise3(P, 0.010, 3, 6) - 0.40) / 0.2, 0, 1), color='#d8d8cf', rough=0.92, metal=0.1)                      # white rust
    kit.coat(tin, lambda P, N: inside(P, N) * 0.35, color='#6f7275', rough=0.6, metal=0.7)                                             # duller inside
    kit.coat(tin, lambda P, N: inside(P, N) * np.exp(-((P[:, 2] + 0.020 + 0.004 * kit.noise3(P, 0.03, 1, 7)) / 0.004) ** 2) * 0.45, color='#8a7356', rough=0.7, metal=0.2)   # where water stood
    kit.coat(tin, lambda P, N: inside(P, N) * np.clip((-0.020 - P[:, 2]) / 0.09, 0, 1) * 0.25, color='#7d6b52', rough=0.7, metal=0.3)  # tea-coloured below it
    kit.wear(tin, amount=0.7, color='#dfe2e3', lighten=0.4, rough=0.25, metal=1.0, breakup=0.55, scale=0.008)                         # rim and beads rubbed bright
    kit.coat([body], lambda P, N: np.clip((Z_FLOOR + 0.012 - P[:, 2]) / 0.012, 0, 1) * np.clip(N[:, 2] * 2, 0, 1) * np.clip(inside(P, N) + (np.hypot(P[:, 0], P[:, 1]) < RB - 0.012), 0, 1)
             * np.clip((kit.noise3(P, 0.015, 3, 8) - 0.25) / 0.35, 0, 1) * 0.95, color='#c2aa82', rough=0.95, metal=0.0)          # damp sand on the floor
    kit.coat([body], lambda P, N: np.clip((ZB + 0.030 - P[:, 2]) / 0.02, 0, 1) * (1 - inside(P, N)) * np.clip((kit.noise3(P, 0.01, 3, 9) - 0.25) / 0.3, 0, 1) * 0.9,
             color='#b7a07a', rough=0.95, metal=0.0)                                                                                    # wet sand in the chime
    kit.coat(tin, lambda P, N: np.clip(N[:, 2], 0, 1) * (1 - inside(P, N)) * np.clip((kit.noise3(P, 0.02, 2, 10) - 0.45) / 0.3, 0, 1) * 0.4, color='#bba886', rough=0.9, metal=0.0)   # dust
    kit.vary([bail], value=0.05, noise=0.08, scale=0.02, seed=11)
    kit.coat([bail], lambda P, N: np.clip((Z_PIV + 0.02 - P[:, 2]) / 0.02, 0, 1) * np.clip((kit.noise3(P, 0.004, 2, 12) - 0.35) / 0.3, 0, 1) * 0.8, color='#7a4a2a', rough=0.85, metal=0.1)   # rust at the hooks
    kit.coat([bail], lambda P, N: np.clip((kit.noise3(P, 0.01, 2, 13) - 0.5) / 0.2, 0, 1) * 0.4, color='#5f6264', rough=0.6, metal=0.8)
    kit.vary([grip], value=0.06, noise=0.08, scale=0.02, seed=14)
    kit.coat([grip], lambda P, N: np.clip(N[:, 2] + 0.3, 0, 1) * 0.65, color='#a9a397', rough=0.85)                                    # sun-greyed
    kit.coat([grip], lambda P, N: np.clip(-N[:, 2] + 0.2, 0, 1) * np.clip(1 - np.abs(P[:, 0]) / 0.04, 0, 1) * 0.55, color='#6e5236', rough=0.5)   # darkened where fingers wrap
    kit.detail_only([o for o in rivets if 'peen' in o.name] + [solder], upto=0)

    kit.bake_ao(distance=0.06, refine=0.15)                 # no ground: it is mostly seen in the hand, tipped, bottom and all
    allp = kit.export_objects()
    kit.dirt([o for o in allp if o is not grip], amount=0.5, color='#5c4a34', rough=0.3)
    kit.ground_shadow(allp, z=ZB, reach=0.12)

    kit.anchor('lip', (0, -(RT + 0.006), ZT + 0.004))
    kit.anchor('grip', (0, 0, Z_PIV + 0.1475), parent_part=handle)
    kit.export_bpk('bucket', lods=[(0.4, 4), (0.15, 14)],
                   meta=dict(kind='tool', water=dict(r0=round(RB - WALL - 0.002, 4), z0=Z_FLOOR, r1=round(RT - WALL, 4), z1=ZT),
                             hold='origin on the axis at mid height; the front (pouring side) faces -Z; the bail turns about x'))

    if '--no-preview' not in sys.argv:
        quick = '--quick' in sys.argv
        lift = Matrix.Translation((0, 0, -ZB))
        kit.preview('bucket', views=('hero',) if quick else ('hero', 'hero_back', 'side', 'high'), rest=lift, extra=() if quick else ('ao', 'wire'),
                    closeups={'ear': ((RT, 0, Z_PIV), 0.05, 60, 12), 'rim': ((0, -RT, ZT), 0.07, -20, 30), 'inside': ((0, 0, -0.05), 0.15, -30, 70),
                              'base': ((0, -RB, ZB + 0.01), 0.06, -15, 5)})
