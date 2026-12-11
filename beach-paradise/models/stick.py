"""The driftwood stick the player writes in the sand with (the first-person tool of src/88-activities.js).

A branch the sea has had for a year or two: never straight, thick at the end that snapped off the tree and
drawn out to a point that drawing in the sand has worn smooth. The bark is gone except for a few dark scraps
caught round the knots; the wood is silvered by salt and sun, checked with fine cracks along the grain, a
broken-off twig stub and two knots stand proud of it, and the snapped end is a splintered break, paler inside.

In the game: the origin is where the hand holds it; the stick runs down the model's -Y to the worn point, 0.86 m
from the hand, and 0.12 m up past the hand to the broken end. Anchors: 'tip' (the point), 'hand'.
meta: length (m).

    /opt/bl/venv/bin/python models/stick.py        -> models/out/stick.bpk, build/preview/stick_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
import bpkit as kit
import numpy as np
from mathutils import Matrix

kit.reset()
rng = np.random.default_rng(11)
drift = kit.lib('driftwood', 'stick_drift', rough=0.88, detail_strength=0.9)

TIP, TOP = -0.86, 0.12                # z of the worn point and of the broken end (the hand is at 0)
LEN = TOP - TIP
JAG = rng.uniform(0, 1, 17) ** 2.2    # the splinters of the break, round the end
SLANT = 2.4                           # which way the break runs long (the side the fibres tore last)


def centre(t):
    """The line of the branch, t = 0 at the point .. 1 at the break: a lazy S with a kink at the lower knot."""
    z = TIP + LEN * t
    x = 0.022 * np.sin(2.6 * t + 0.4) + 0.014 * np.sin(7.1 * t) - 0.010 * np.clip((t - 0.42) / 0.1, 0, 1)
    y = 0.016 * np.sin(3.3 * t + 2.0) + 0.006 * np.sin(9.0 * t + 1.0)
    return x, y, z


KNOTS = [(0.44, 0.6, 0.0060), (0.66, 3.4, 0.0070), (0.84, 5.2, 0.0055)]     # (t, angle round, height)


def radius(t, th):
    base = 0.0078 + 0.0140 * t ** 0.8                       # tapering from the break to the point
    base *= 1 + 0.10 * np.sin(2 * th + 1.3 + 3 * t) + 0.05 * np.sin(3 * th + 7 * t)      # never round
    flute = 0.025 * np.sin(5 * th + 0.8) * np.clip(t * 2, 0, 1)                         # shallow flutes along the grain
    k = sum(h * np.exp(-((t - tk) / 0.016) ** 2) * np.exp(-((np.angle(np.exp(1j * (th - ak)))) / 0.45) ** 2) for tk, ak, h in KNOTS)
    r = base * (1 + flute) + k
    d = t * LEN                                              # the worn point: a blunt cone with a rounded nose
    nose = np.clip(d / 0.0045, 0, 1)
    return r * (0.42 + 0.58 * np.clip(d / 0.05, 0, 1) ** 0.8) * np.sqrt(1 - (1 - nose) ** 2)


def jag(th):
    """Splinter height round the break (0..1), from a few random teeth."""
    a = (th / math.tau) * len(JAG)
    i = np.floor(a).astype(int) % len(JAG); f = a - np.floor(a)
    return JAG[i] * (1 - f) + JAG[(i + 1) % len(JAG)] * f


def stick_fn(u, v):
    th = u * math.tau
    t = np.clip(v / 0.84, 0, 1) ** 1.35                      # v 0..0.84 the length (rows crowd at the point), 0.84..1 the break
    e = np.clip((v - 0.84) / 0.16, 0, 1)                     # 0 at the rim of the break .. 1 in its middle
    cx, cy, cz = centre(t)
    r = radius(t, th) * np.clip(1 - e, 0, 1) ** 0.8
    rim = np.clip(1 - e / 0.25, 0, 1) ** 0.7                       # the outer fibres: long torn teeth
    long_side = (1 + np.cos(th - SLANT)) / 2
    w = np.clip((v - 0.79) / 0.05, 0, 1); w = w * w * (3 - 2 * w)      # only the last few centimetres tear
    dz = w * 0.022 * long_side ** 2 * (1 - 0.6 * e) + w * rim * (0.003 + 0.038 * jag(th) * (0.3 + 0.7 * long_side)) - 0.004 * e \
         + 0.007 * e * (1 - e) * 4 * (kit.noise3(np.stack([np.cos(th) * 3, np.sin(th) * 3, e * 2], -1).reshape(-1, 3), 0.8, 2, 7).reshape(th.shape) - 0.5)   # torn fibres across the break
    return cx + r * np.cos(th), cy + r * np.sin(th), cz + dz

stick = kit.surface('stick', stick_fn, 24, 72, mat=drift, closed_u=True, grain='v', smooth=70)
kit.fix_normals(stick)

# a twig snapped off short at the middle knot, its end worn round
kt, ka, _ = KNOTS[0]
cx, cy, cz = centre(kt)
r0 = float(radius(kt, ka))
d = np.array([math.cos(ka), math.sin(ka), 0.9]); d /= np.linalg.norm(d)
base = np.array([cx, cy, cz]) + np.array([math.cos(ka), math.sin(ka), 0]) * r0 * 0.6
twig = kit.tube('twig', [base, base + d * 0.008, base + d * 0.014, base + d * 0.016], [0.0070, 0.0064, 0.0060, 0.0052], mat=drift, verts=8, smooth=2)
kit.shade_smooth(twig, 70)

parts = [stick, twig]

# ── finish: silver-grey wood, darker in the cracks, scraps of bark at the knots, the point stained by wet sand ──
def along(P, scale, seed):
    """Noise stretched along the stick: grain, checks."""
    return kit.noise3(P * np.array([1.0, 1.0, 0.05]), scale, 2, seed)

kit.vary(parts, value=0.04, noise=0.10, scale=0.05, seed=3)
kit.tint(parts, fn=lambda P, N: (0.92 + 0.16 * along(P, 0.004, 21))[:, None] * np.array([1.0, 0.99, 0.97])[None, :])
# checks: thin dark cracks along the grain
kit.coat(parts, lambda P, N: np.clip((along(P, 0.003, 22) - 0.78) / 0.06, 0, 1) * 0.75, color='#4f483f', rough=0.95)
# the sun side bleached almost white, the underside warmer and browner
kit.coat(parts, lambda P, N: np.clip(N[:, 0] * 0.6 + 0.4, 0, 1) * (0.3 + 0.4 * kit.noise3(P, 0.12, 2, 23)), color='#b5aea3', rough=0.9)
kit.coat(parts, lambda P, N: np.clip(-N[:, 0], 0, 1) * 0.35, color='#8c7c66', rough=0.85)
# bark still caught round the knots and in the crotch of the twig
def knot_at(P, size):
    m = np.zeros(len(P))
    for tk, ak, h in KNOTS:
        cx, cy, cz = centre(tk)
        r = float(radius(tk, ak))
        c = np.array([cx + r * math.cos(ak), cy + r * math.sin(ak), cz])
        m = np.maximum(m, np.exp(-(np.linalg.norm((P - c) * np.array([1, 1, 0.6]), axis=1) / size) ** 2))
    return m
kit.coat(parts, lambda P, N: np.clip((knot_at(P, 0.016) * (0.6 + 0.7 * kit.noise3(P, 0.006, 2, 24)) - 0.55) / 0.15, 0, 1) * 0.8, color='#5b4a3a', rough=0.95, weight=0.4)
kit.coat(parts, lambda P, N: np.clip((knot_at(P, 0.009) - 0.45) / 0.2, 0, 1), color='#4a3c30', rough=0.8)     # the knot's hard dark core
# the point: smooth from drawing, stained dark by damp sand
kit.coat(stick, lambda P, N: np.clip((TIP + 0.10 - P[:, 2]) / 0.08, 0, 1), color='#7f7464', rough=0.7)
kit.coat(stick, lambda P, N: np.clip((TIP + 0.028 - P[:, 2]) / 0.02, 0, 1) * 0.7, color='#b8a688', rough=0.95)       # sand stuck on the very end
# where the hand holds it: a little darker and polished
kit.coat(stick, lambda P, N: np.exp(-(P[:, 2] / 0.06) ** 2) * 0.45, color='#8a8174', rough=0.6)
# the break: fresher, paler wood inside, with dark fibres
kit.coat(stick, lambda P, N: np.clip((P[:, 2] - (TOP - 0.004)) / 0.006, 0, 1) * np.clip(N[:, 2] * 1.5, 0, 1), color='#cdbb9c', rough=0.95)
kit.coat(stick, lambda P, N: np.clip((P[:, 2] - (TOP - 0.004)) / 0.006, 0, 1) * np.clip((along(P, 0.002, 25) - 0.6) / 0.15, 0, 1) * 0.6, color='#6d6050')
kit.coat(twig, lambda P, N: np.clip((np.linalg.norm(P - (base + d * 0.016), axis=1) < 0.006).astype(float), 0, 1) * 0.7, color='#c5b597', rough=0.9)

kit.bake_ao(distance=0.04)
kit.dirt(parts, amount=0.5, color='#5d5245', rough=0.05)

kit.anchor('tip', tuple(np.array(centre(0.0))), rot=(math.pi, 0, 0))
kit.anchor('hand', (float(centre(-TIP / LEN)[0]), float(centre(-TIP / LEN)[1]), 0.0))

kit.export_bpk('stick', lods=[(0.4, 6)], meta=dict(kind='tool', length=round(LEN + 0.02, 3), hold='origin at the hand; the point is down the -Y axis'))

if '--no-preview' not in sys.argv:
    quick = '--quick' in sys.argv
    lying = Matrix.Translation((0, 0, 0.03)) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Rotation(math.radians(20), 4, 'Z')
    kit.preview('stick', views=(('top', 20, 70), ('low', -40, 15)) if quick else (('top', 20, 70), ('low', -40, 15), ('side', 90, 10)), rest=lying,
                extra=() if quick else ('ao', 'wire'),
                closeups={'break': (tuple(centre(1.0)), 0.06, -60, 35), 'point': (tuple(centre(0.03)), 0.07, -30, 30), 'knot': (tuple(centre(KNOTS[0][0])), 0.07, 20, 35)})
