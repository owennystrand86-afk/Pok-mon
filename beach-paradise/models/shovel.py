"""The shovel the player digs with (the first-person tool of src/88-activities.js).

A long-handled round-point shovel as builders and beach crews use: a forged steel blade dished across and
pressed with a ridge down the middle, the top edge on each side rolled over backwards into a step for the boot,
a solid socket drawn from the blade and held to a straight ash handle by one rivet, a plain rounded end.
Red enamel when new; years of sand have scraped the hollow bright, the cutting edge is ground silver, rust
has started where paint meets steel, sand is packed into the mouth of the socket and the handle is bleached
grey by the sun except where hands polish it.

In the game: +Y runs up the handle to its end, the hollow of the blade faces -Z, the blade is cranked 26 degrees
towards the hollow (lift), and the origin is on the handle axis where the socket meets the top of the blade.
1.50 m long. Anchors: 'grip' (the top hand, near the end), 'hand' (the lower hand on the handle), 'blade'
(middle of the hollow), 'tip' (the point). meta: length, lift (degrees).

    /opt/bl/venv/bin/python models/shovel.py        -> models/out/shovel.bpk, build/preview/shovel_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix

kit.reset()
steel = kit.lib('steel', 'shovel_steel', rough=0.40)
ash = kit.lib('ash', 'handle_ash', rough=0.62)
sandm = kit.material('socket_sand', '#ab946e', rough=0.95, detail='grunge', detail_strength=0.8, detail_scale=0.4)
PAINT = '#7b3027'                    # the maker's red enamel, a little faded
BARE = kit.linear(0.46, 0.47, 0.48)

W, L, T = 0.118, 0.300, 0.0024       # blade: half width at the shoulders, length (top edge to point), sheet thickness
Y0 = -0.0080                         # the sheet lies a little in front of the handle axis (the socket is drawn from it)
DISH, CURL = 0.021, 0.010            # hollow across the blade, forward curl towards the point
RIB_H, RIB_W, RIB_S = 0.0060, 0.016, 0.58     # the pressed ridge: height, half width, how far down it runs (0..1)
LIFT = math.radians(26)              # the blade is cranked towards its hollow: flat on the ground when the handle slopes
R_SOCKET, R_SOCKET_TOP = 0.0168, 0.0198       # outside radius of the socket at the bottom and at its mouth
Z_MOUTH = 0.205                      # the mouth of the socket
END = 1.205                          # the end of the handle
R_HANDLE = 0.0176                    # radius of the handle where it leaves the socket


def half_width(s):
    """Outline: shoulders square to the top edge, sides drawing in a little, then round into the point.
    s = 0 top edge .. 1 point."""
    t = np.clip((s - 0.28) / 0.72, 0, 0.997)
    return W * (1 - 0.06 * s) * (1 - t ** 2.1) ** 0.78


def sheet(x, s):
    """Front face of the blade before it is cranked: (y, z) at lateral x, distance s down the blade."""
    z = -L * s
    y = Y0 - DISH * (x / W) ** 2 * (1 - 0.45 * s) - CURL * s ** 2
    t = np.clip(s / RIB_S, 0, 1)
    rw = RIB_W * (1 - 0.6 * t)
    return y - RIB_H * (1 - t) ** 0.8 * np.exp(-np.abs(x / rw) ** 2.2), z


def crank(P):
    """Bend everything below the socket towards the hollow by LIFT (a smooth neck, not a kink)."""
    t = np.clip((0.030 - P[:, 2]) / 0.070, 0, 1); a = LIFT * t * t * (3 - 2 * t)
    c, sn = np.cos(a), np.sin(a)
    out = P.copy()
    out[:, 1] = P[:, 1] * c + P[:, 2] * sn
    out[:, 2] = -P[:, 1] * sn + P[:, 2] * c
    return out


# outline of the blade (flat, pre-crank) for the wear masks: distance of a point to the cutting edge
_os = np.linspace(0, 1, 160)
_ow = half_width(_os)
OUTLINE = np.concatenate([np.stack([_ow, -L * _os], 1), np.stack([-_ow[::-1], -L * _os[::-1]], 1)])


def edge_dist(P):
    """Distance (m) from each point to the cutting edge (sides and point; not the top edge)."""
    d = np.hypot(P[:, None, 0] - OUTLINE[None, :, 0], P[:, None, 2] - OUTLINE[None, :, 1])
    near_top = OUTLINE[None, :, 1] > -0.07 * L
    return np.where(near_top, 1.0, d).min(1)


def streaks(P, seed, scale=0.012):
    """Noise drawn out along the blade: the marks of sand dragged over it."""
    return kit.noise3(P * np.array([1.0, 1.0, 0.12]), scale, 3, seed)


# ── blade ──
def blade_fn(u, v):
    s = 1 - (1 - v) ** 1.35                                  # rows crowd towards the point
    g = np.sign(0.5 - u) * np.abs(2 * u - 1) ** 1.4          # columns crowd towards the ridge; +x first, so the front faces -Y
    x = half_width(s) * g
    y, z = sheet(x, s)
    return x, y, z

blade = kit.surface('blade', blade_fn, 28, 24, mat=steel, thickness=T, grain='v', smooth=35)
kit.bevel(blade, 0.0008, angle=50, smooth=False)
kit.shade_smooth(blade, 40)

# the steps: the top edge of each shoulder rolled over backwards into a round bead for the boot
def step_fn(side):
    def fn(u, v):
        ax = 0.024 + u * (W - 0.0245)                        # |x| from beside the socket to the corner
        x = side * (ax if side > 0 else (W + 0.0235 - ax))   # u always runs towards +x, so the outside of the roll faces out
        y, z = sheet(x, 0.0)
        r = 0.0058
        a = v * math.radians(225)                            # up, over, and back down behind the blade
        return x, y + r - r * np.cos(a), z - 0.0012 + r * np.sin(a)
    return fn

steps = [kit.surface('step_%s' % n, step_fn(sd), 10, 9, mat=steel, thickness=T, grain='u', smooth=60) for n, sd in (('l', 1), ('r', -1))]
kit.bevel(steps, 0.0006, angle=50, smooth=False)
kit.shade_smooth(steps, 60)

# ── socket: a tube round the handle whose bottom flattens out over both faces of the blade (the 'frog') ──
def frog_fn(u, v):
    th = u * math.tau
    z = -0.075 + v * 0.140                                   # bottom to top
    s = np.clip(-z / L, 0, 1)
    k = np.clip((0.062 - z) / 0.090, 0, 1); k = k * k * (3 - 2 * k)       # 0 = round tube, 1 = lying on the sheet
    sink = np.clip((-0.025 - z) / 0.050, 0, 1)               # at the bottom it runs out into the blade
    xt = 0.0215 * np.cos(th) * (1 - 0.55 * sink)
    yf, _ = sheet(xt, s)
    front = np.sin(th) < 0
    proud = 0.0008 - 0.0018 * sink
    yt = np.where(front, yf - proud, yf + T + proud + 0.0042 * (1 - (xt / 0.0215) ** 2) * (1 - sink))
    return R_SOCKET * np.cos(th) * (1 - k) + xt * k, R_SOCKET * np.sin(th) * (1 - k) + yt * k, z

frog = kit.surface('frog', frog_fn, 20, 16, mat=steel, closed_u=True, grain='v', smooth=60)
socket = kit.lathe('socket', [(R_SOCKET + (R_SOCKET_TOP - 0.0005 - R_SOCKET) * ((z - 0.064) / (Z_MOUTH - 0.076)) ** 1.6, z) for z in np.linspace(0.064, Z_MOUTH - 0.012, 11)] + [(R_SOCKET_TOP + 0.0010, Z_MOUTH - 0.008),
                              (R_SOCKET_TOP + 0.0012, Z_MOUTH - 0.003), (R_SOCKET_TOP + 0.0004, Z_MOUTH), (R_HANDLE + 0.0002, Z_MOUTH),
                              (R_HANDLE + 0.0002, Z_MOUTH - 0.010)], steps=20, mat=steel, smooth=50)
kit.uv_tube(socket, 'z')

# ── handle: straight-grained ash, a touch fuller above the socket, a plain domed end ──
hz = [0.07, 0.14, Z_MOUTH - 0.002] + list(np.arange(Z_MOUTH + 0.01, END - 0.03, 0.035)) + [END - 0.030, END - 0.016, END - 0.007, END - 0.002]
def hr(z):
    if z > END - 0.035:
        q = (z - (END - 0.035)) / 0.035
        return 0.0166 * math.sqrt(max(0.0, 1 - q ** 4)) if q < 1 else 0.0
    if z < Z_MOUTH:                                          # inside the socket: tapered to fit it
        return R_SOCKET - 0.0022 + (R_HANDLE - 0.0003 - R_SOCKET + 0.0022) * (z - 0.07) / (Z_MOUTH - 0.07)
    return R_HANDLE - 0.0010 * min(1, max(0, (z - 0.25) / 0.8)) + 0.0004 * math.exp(-((z - 0.28) / 0.06) ** 2)
prof = [(hr(z), z) for z in hz] + [(0.0045, END - 0.0003), (0.0, END)]
handle = kit.lathe('handle', prof, steps=20, mat=ash, smooth=60)
kit.uv_tube(handle, 'z')

# sand packed into the mouth of the socket round the handle (a crumbly, uneven collar)
def sand_fn(u, v):
    th = u * math.tau
    r = R_HANDLE + 0.0002 + v * (R_SOCKET_TOP - R_HANDLE + 0.0006)
    ring = np.stack([np.cos(th), np.sin(th), np.zeros_like(th)], -1).reshape(-1, 3)
    z = Z_MOUTH - 0.0012 + 0.0034 * np.sin(v * math.pi) ** 0.7 * np.clip(kit.noise3(ring * 0.03, 0.012, 2, 5).reshape(th.shape) * 1.6 - 0.35, 0, 1)
    return r * np.cos(th), r * np.sin(th), z
sand = kit.surface('socket_sand', sand_fn, 24, 3, mat=sandm, closed_u=True, smooth=80)
kit.uv_box(sand)

# ── rivet through the socket and handle ──
rivets = []
RZ = 0.168
rr = R_SOCKET + (R_SOCKET_TOP - 0.0005 - R_SOCKET) * ((RZ - 0.064) / (Z_MOUTH - 0.076)) ** 1.6 - 0.0003
rivets.append(kit.rivet('rivet_f', (0, -rr, RZ), (0, -1, 0), 0.0050, mat=steel))
rivets.append(kit.rivet('rivet_b', (0, rr, RZ), (0, 1, 0), 0.0042, height=0.0012, mat=steel))   # peened flat at the back
kit.uv_box(rivets)
kit.detail_only(rivets, upto=0)

# ── finish: the blade is coloured flat (its own coordinates), then cranked ──
flat_blade = [blade] + steps

def s_of(P):
    return np.clip(-P[:, 2] / L, -0.3, 1.2)

def painted(P, N):
    """Where the enamel survives: all of it high on the blade; on the hollow (front) it was scraped off in
    streaks below about a third of the way down, on the back a good deal further down."""
    s = s_of(P)
    front = np.clip(-N[:, 1] * 3 + 0.5, 0, 1)                # 1 on the hollow, 0 on the back
    line = (0.44 + 0.26 * (1 - front)) + 0.20 * (streaks(P, 7) - 0.5) + 0.10 * (kit.noise3(P, 0.05, 2, 9) - 0.5)
    m = np.clip((line - s) / 0.10, 0, 1)
    return m * np.clip(edge_dist(P) / 0.012 - 0.3, 0, 1)    # never right at the cutting edge

kit.coat(flat_blade + [frog, socket], painted, color=PAINT, rough=0.5, metal=0.0, weight=0.15)
kit.tint(flat_blade + [frog, socket], fn=lambda P, N: (0.84 + 0.30 * kit.noise3(P, 0.03, 3, 31))[:, None] * np.ones(3)[None, :])
# the enamel on the back has faded in the sun to a chalky brick
kit.coat(flat_blade + [frog, socket], lambda P, N: painted(P, N) * (0.35 + 0.3 * np.clip(N[:, 1] * 2, 0, 1)) * (0.4 + 0.5 * kit.noise3(P, 0.05, 2, 12)), color='#94503f', rough=0.74)
# bare steel scratched bright along the line sand runs; duller and dark where it is older
kit.coat(flat_blade, lambda P, N: (1 - painted(P, N)) * (0.75 + 0.25 * streaks(P, 3)), color=kit.linear(0.27, 0.255, 0.24), rough=0.6, metal=0.5)
kit.coat(flat_blade, lambda P, N: (1 - painted(P, N)) * np.clip((streaks(P, 5, 0.004) - 0.55) / 0.2, 0, 1) * 0.6, color=kit.linear(0.42, 0.42, 0.42), rough=0.4, metal=0.75)
kit.coat(flat_blade, lambda P, N: (1 - painted(P, N)) * np.clip((streaks(P, 17, 0.02) - 0.62) / 0.2, 0, 1) * 0.7, color='#5e5a55', rough=0.55, metal=0.7)
# the cutting edge: ground bright and smooth all round
kit.coat(flat_blade, lambda P, N: np.clip(1 - edge_dist(P) / (0.009 + 0.006 * kit.noise3(P, 0.03, 2, 21)), 0, 1),
         color=kit.linear(0.66, 0.67, 0.68), rough=0.24, metal=1.0, weight=0.3)
# rust blooms where the paint lifts, and salt pits on the bare steel
def paint_border(P, N):
    p = painted(P, N)
    return np.clip(1 - np.abs(p - 0.5) * 2.4, 0, 1)
kit.coat(flat_blade, lambda P, N: paint_border(P, N) * np.clip((kit.noise3(P, 0.012, 3, 41) - 0.42) / 0.2, 0, 1) * 0.85, color='#7a3a1c', rough=0.9, metal=0.0, weight=0.0)
kit.coat(flat_blade, lambda P, N: (1 - painted(P, N)) * np.clip((kit.noise3(P, 0.006, 2, 43) - 0.72) / 0.1, 0, 1) * 0.6, color='#4a3a2e', rough=0.85, metal=0.2)
# the tops of the steps rubbed bare by boots
kit.coat(steps, lambda P, N: np.clip((N[:, 2] - 0.3) / 0.5, 0, 1) * np.clip((kit.noise3(P, 0.02, 3, 51) - 0.25) / 0.3, 0, 1), color=BARE, rough=0.3, metal=1.0)
kit.wear(flat_blade, amount=0.7, color=BARE, rough=0.3, metal=1.0, breakup=0.55, scale=0.015, spread=0.6)
# the socket: knocks and scuffs through the enamel, most on the front and round the mouth
kit.coat([socket, frog], lambda P, N: np.clip((kit.noise3(P, 0.006, 3, 71) - 0.80 + 0.18 * np.clip(-N[:, 1], 0, 1) + 0.25 * np.clip((P[:, 2] - (Z_MOUTH - 0.02)) / 0.02, 0, 1)) / 0.08, 0, 1),
         color=BARE, rough=0.32, metal=1.0)
# a film of dried sand on the back, low down, and caught along the ridge in the hollow
kit.coat([blade], lambda P, N: np.clip((s_of(P) - 0.30) / 0.4, 0, 1) * np.clip(N[:, 1] * 2, 0, 1) * np.clip((kit.noise3(P, 0.035, 3, 13) - 0.40) / 0.35, 0, 1) * 0.6,
         color='#c2ad88', rough=0.95, metal=0.0, weight=0.0)
kit.coat([blade], lambda P, N: np.clip(-N[:, 1] * 2, 0, 1) * np.exp(-((s_of(P) - 0.06) / 0.07) ** 2) * np.exp(-(P[:, 0] / 0.05) ** 2) * np.clip((kit.noise3(P, 0.015, 2, 14) - 0.3) / 0.4, 0, 1) * 0.8,
         color='#c4ae86', rough=0.95, metal=0.0, weight=0.0)
kit.coat([frog], lambda P, N: np.clip((-P[:, 2] - 0.005) / 0.04, 0, 1) * np.clip((kit.noise3(P, 0.015, 2, 15) - 0.3) / 0.4, 0, 1) * 0.75,
         color='#a8916c', rough=0.95, metal=0.0, weight=0.0)
# fine sand dust over everything, thicker in the hollow low down
kit.coat(flat_blade + [frog], lambda P, N: (0.15 + 0.25 * np.clip(s_of(P), 0, 1)) * np.clip((kit.noise3(P, 0.02, 3, 81) - 0.3) / 0.5, 0, 1), color='#b9a684', rough=0.9, metal=0.0, weight=0.1)
for o in [blade, frog] + steps:
    kit.deform(o, crank)

# the handle: ash grain in long streaks, bleached grey by the sun, honey-dark and smooth where the hands go
def grain(P, N):
    g = kit.noise3(P * np.array([1.0, 1.0, 0.04]), 0.006, 3, 61)
    g2 = kit.noise3(P * np.array([1.0, 1.0, 0.10]), 0.010, 2, 62)
    k = 0.90 + 0.22 * g - 0.16 * np.clip((g2 - 0.62) / 0.15, 0, 1)
    return k[:, None] * np.array([1.0, 0.97, 0.93])[None, :]
kit.tint(handle, fn=grain)

def hands(P, N):
    z = P[:, 2]
    return np.clip(np.exp(-((z - (END - 0.13)) / 0.10) ** 2) + 0.85 * np.exp(-((z - 0.62) / 0.13) ** 2), 0, 1) * (0.75 + 0.25 * kit.noise3(P, 0.04, 2, 63))

kit.coat(handle, lambda P, N: np.clip(0.75 - hands(P, N), 0, 1) * (0.55 + 0.45 * kit.noise3(P * np.array([1, 1, 0.3]), 0.08, 3, 64)), color='#b3aa9a', rough=0.82, weight=0.9)
kit.coat(handle, lambda P, N: hands(P, N) * 0.75, color='#a9875a', rough=0.42, weight=0.45)
kit.coat(handle, lambda P, N: np.exp(-((P[:, 2] - 0.26) / 0.06) ** 2) * (0.4 + 0.5 * kit.noise3(P, 0.03, 2, 65)), color='#8d7c63', rough=0.85)   # dirt above the socket
kit.vary([sand], value=0.05, noise=0.12, scale=0.01, seed=6)
kit.tint(rivets, '#c4c2be')

metal = [blade, frog, socket] + steps
kit.bake_ao(distance=0.06, refine=0.15)
kit.dirt(metal + rivets, amount=0.7, color='#6e4a2c', rough=0.3)           # rust and dirt in the joints
kit.dirt([handle], amount=0.4, color='#6b5a45', rough=0.2)

# ── what the game reads ──
tip_y, tip_z = sheet(0.0, 1.0)
tip = crank(np.array([[0.0, float(tip_y), float(tip_z)]]))[0]
mid_y, mid_z = sheet(0.0, 0.55)
mid = crank(np.array([[0.0, float(mid_y), float(mid_z)]]))[0]
kit.anchor('grip', (0, 0, END - 0.11))
kit.anchor('hand', (0, 0, 0.60))
kit.anchor('blade', tuple(mid), rot=(-LIFT, 0, 0))
kit.anchor('tip', tuple(tip), rot=(-LIFT, 0, 0))

st = kit.export_bpk('shovel', lods=[(0.35, 5)],
                    meta=dict(kind='tool', length=round(END - float(tip[2]), 3), lift=round(math.degrees(LIFT), 1),
                              hold='origin on the handle axis at the top of the blade; +Y up the handle; the hollow of the blade faces -Z'))

if '--no-preview' not in sys.argv:
    stuck = Matrix.Translation((0, 0, 0.20)) @ Matrix.Rotation(math.radians(-14), 4, 'X')        # stuck in the sand, leaning back
    quick = '--quick' in sys.argv
    kit.preview('shovel', views=('hero',) if quick else ('hero', 'hero_back', 'side'), rest=stuck, extra=() if quick else ('ao', 'wire'),
                closeups={'blade': ((0, -0.02, -0.08), 0.21, -30, 18), 'socket': ((0, 0, 0.13), 0.11, -55, 12), 'end': ((0, 0, 1.15), 0.10, -35, 18),
                          'blade_back': ((0, 0.0, -0.06), 0.21, 150, 16)})
    # lying on the sand: on the back of the blade and the end of the handle, hollow up
    lying = Matrix.Translation((0, 0, 0.12)) @ Matrix.Rotation(math.radians(-90 + 4), 4, 'X')
    kit.preview('shovel_lying', views=(('top', 0, 80), ('low', -50, 14)) if not quick else (('low', -50, 14),), rest=lying,
                closeups={'scoop': ((0, -0.05, -0.1), 0.24, -25, 42)})
