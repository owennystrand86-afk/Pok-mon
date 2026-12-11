"""Everything inside the log cabin (src/52-cabin.js): furniture, kitchen, bedroom, the plank partition and lamps.

The game shows it with the cabin (models/cabin.py) in the same frame (models/cabin_layout.py: origin on the floor
in the middle of the cabin, the porch towards -z) and hides it when the player is far away.
  Kitchen along the back wall: painted base cabinets with frame-and-panel doors, drawers and iron pulls, a
  butcher-block worktop, a fireclay farmhouse sink with a brass bridge tap, a cast-iron wood cook stove with a
  nickel rail and warming shelf (its flue goes up into the cabin's stovepipe), an enamel kettle, a frying pan,
  open shelves with crocks, jars, plates and mugs, a pot rail with pans, a plank table with turned legs and two
  ladder-back chairs, a pendant lamp.
  Living room: the plank partition with a doorway, a sofa with cushions and a plaid throw, a Morris chair, a
  live-edge coffee table, a kilim rug, a floor lamp, a bookshelf full of books, a window seat with cushions,
  fire tools, andirons, a log rack, things on the mantel, two pictures, a ceiling fan.
  Bedroom: a log bed with a patchwork quilt and pillows, bedside tables with a lamp, a wardrobe, a blanket chest,
  a writing desk and chair under the window, a rug, a potted plant.

Moving part: 'fan' (the ceiling fan's blades and motor: assetPose(m, 'fan', 0, angle, 0)).
Materials the game changes: 'cabin_lamp' (the bulbs: lit at night).
Anchors (positions in the cabin frame; data where the game wants more):
  'lamp_table' 'lamp_floor' 'lamp_bed'   where the warm lamp lights sit (the bulbs)
  'kettle'                               the kettle's spout (steam)
  'seat_window' 'seat_sofa' 'seat_table' 'bed'   eye points of someone sitting / lying there; data: yaw (cabin
                                         frame, radians), pitch, at = [x, z] where the prompt is
meta.boxes: the furniture the player collides with, [x0, x1, z0, z1, top] in the cabin frame.

    /opt/bl/venv/bin/python models/cabin_interior.py [--quick | --no-preview | --fastao]  -> models/out/cabin_interior.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpkit as kit
import numpy as np
from cabin_layout import *

QUICK = '--quick' in sys.argv
FASTAO = QUICK or '--fastao' in sys.argv
kit.reset()
rng = np.random.default_rng(57)
TAU = 2 * math.pi
R = lambda a, b: float(rng.uniform(a, b))
IN_X0, IN_X1, IN_Z0, IN_Z1 = -CW + LOG_W, CW - LOG_W, -CD + LOG_W, CD - LOG_W     # inner faces of the log walls

# ───────────────────────── the picture atlas: rug, quilt, two paintings, a plaid ─────────────────────────
def atlas():
    A = np.zeros((512, 512, 3))
    yy, xx = np.mgrid[0:512, 0:512]
    noise = rng.uniform(-1, 1, (512, 512))
    def hexc(h):
        return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    # kilim rug 256 x 192: red ground, bordered, a row of stepped diamonds
    ry, rx = np.mgrid[0:192, 0:256].astype(float)
    rug = np.tile(hexc('#8b3a2b'), (192, 256, 1))
    bd = np.minimum(np.minimum(rx, 255 - rx), np.minimum(ry, 191 - ry))
    rug[(bd >= 10) & (bd < 16)] = hexc('#e0cfa6')
    rug[(bd >= 16) & (bd < 26)] = hexc('#2e4256')
    rug[(bd >= 26) & (bd < 30)] = hexc('#e0cfa6')
    zig = (bd >= 18) & (bd < 24) & (((rx + ry) // 6) % 2 == 0)
    rug[zig] = hexc('#d9a441')
    for i in range(4):
        cx, cy = 56 + i * 48, 96
        d = np.abs(rx - cx) + np.abs(ry - cy) * 1.2
        dd = np.floor(d / 7)
        rug[(d < 40) & (dd % 2 == 0)] = hexc('#2e4256')
        rug[(d < 40) & (dd % 2 == 1)] = hexc('#d9a441')
        rug[d < 9] = hexc('#e0cfa6')
    rug[(ry % 4 == 0)] *= 0.93                       # weft lines
    rug *= (1 + 0.06 * noise[:192, :256, None])
    A[0:192, 0:256] = rug
    A[192:256, 0:256] = hexc('#3b2e24')
    # log-cabin patchwork quilt 256 x 256: 4 x 4 blocks, light strips on one half and dark on the other
    qy, qx = np.mgrid[0:256, 0:256]
    by, bx_ = qy % 64, qx % 64
    lights = [hexc(c) for c in ('#ece3cf', '#d9cdb0', '#c9d6cf', '#e8d9b8')]
    darks = [hexc(c) for c in ('#2f5d66', '#a5543a', '#5f7a52', '#2b3a57')]
    q = np.zeros((256, 256, 3))
    ring = np.maximum(np.abs(bx_ - 31.5), np.abs(by - 31.5))
    strip = np.floor((ring - 4) / 7).astype(int).clip(0, 3)
    light_half = (bx_ - by) > 0
    blk = (qy // 64) * 4 + qx // 64
    for s_ in range(4):
        for b_ in range(16):
            m = (strip == s_) & (blk == b_)
            q[m & light_half] = lights[(s_ + b_) % 4]
            q[m & ~light_half] = darks[(s_ * 3 + b_) % 4]
    q[ring < 4] = hexc('#b8312c')
    edge = ((ring - 4) % 7 < 0.6) | (bx_ == 0) | (by == 0)
    q[edge] *= 0.8
    q *= (1 + 0.05 * noise[:256, :256, None])
    A[0:256, 256:512] = q
    # painting 1 (128 x 96): an island at sunset; painting 2: a lake under hills
    py, px = np.mgrid[0:96, 0:128].astype(float)
    p1 = np.zeros((96, 128, 3))
    sky = np.clip(py / 60, 0, 1)[..., None]
    p1[:] = hexc('#f2b36b') * sky + hexc('#7a8fb5') * (1 - sky)
    sea = py > 60
    p1[sea] = (hexc('#2f5d73') * (1 + 0.15 * np.sin(px * 0.5 + py))[..., None])[sea]
    isl = (py > 52 - 10 * np.exp(-((px - 80) / 18) ** 2)) & (py <= 62)
    p1[isl] = hexc('#2a3b2a')
    sun = (px - 40) ** 2 + (py - 48) ** 2 < 49
    p1[sun] = hexc('#fff0c8')
    p2 = np.zeros((96, 128, 3))
    p2[:] = hexc('#a9c4d6') * (1 - py / 96)[..., None] + hexc('#dfe8e8') * (py / 96)[..., None]
    hill = py > 40 + 14 * np.sin(px / 20) + 6 * np.sin(px / 7)
    p2[hill] = hexc('#4c6b47')
    lake = py > 70
    p2[lake] = hexc('#5b7f95')
    p2 *= (1 + 0.08 * noise[:96, :128, None])
    A[256:352, 0:128] = p1
    A[256:352, 128:256] = p2
    # plaid 128 x 128: red and black buffalo check with a thin green line
    ly, lx = np.mgrid[0:128, 0:128]
    cx_ = (lx // 16) % 2; cy_ = (ly // 16) % 2
    pl = np.where(((cx_ + cy_) == 2)[..., None], hexc('#1c1a1a'), np.where(((cx_ + cy_) == 1)[..., None], hexc('#6e1f1c'), hexc('#a8302a')))
    pl[(lx % 32 == 8) | (ly % 32 == 8)] = hexc('#3f5a3a')
    pl = pl * (1 + 0.06 * noise[:128, :128, None])
    A[256:384, 256:384] = pl
    return np.clip(A, 0, 1)
kit.image('cabin_textiles', atlas(), wrap='clamp')
RECT = {'rug': (0.0, 1 - 192 / 512, 0.5, 1.0), 'quilt': (0.5, 0.5, 1.0, 1.0), 'paint1': (0.0, 1 - 352 / 512, 0.25, 0.5),
        'paint2': (0.25, 1 - 352 / 512, 0.5, 0.5), 'plaid': (0.5, 0.25, 0.75, 0.5)}

# ───────────────────────── materials ─────────────────────────
M_PINE = kit.lib('pine', 'in_pine', rough=0.6)
M_OAK = kit.lib('oak', 'in_oak', rough=0.55)
M_WALNUT = kit.lib('walnut', 'in_walnut', rough=0.5)
M_BOARD = kit.material('partition_board', '#a77b4f', rough=0.62, detail='wood', detail_strength=0.8)
M_SAGE = kit.paint('cabinet_sage', '#6c8574', gloss=0.35, detail='wood', detail_strength=0.3)
M_BLOCK = kit.material('butcher_block', '#b8875a', rough=0.45, detail='wood', detail_strength=0.8, detail_scale=0.8)
M_IRON = kit.lib('cast_iron', 'stove_iron', rough=0.55)
M_NICKEL = kit.material('nickel', kit.linear(0.66, 0.64, 0.6), rough=0.22, metal=1.0, detail='brushed', detail_strength=0.3)
M_BRASS = kit.lib('brass', 'in_brass', rough=0.28)
M_COPPER = kit.lib('copper', 'in_copper', rough=0.3)
M_ENAMEL = kit.lib('enamel_white', 'fireclay')
M_KETTLE = kit.material('kettle_red', '#b0281c', rough=0.25, coat=0.6)
M_CERAMIC = kit.material('ceramic', '#efe9dc', rough=0.25)
M_STONEWARE = kit.material('stoneware', '#a58c6c', rough=0.5, detail='grunge', detail_strength=0.4)
M_TERRA = kit.material('terracotta', '#b2623c', rough=0.85, detail='grunge', detail_strength=0.5)
M_GLASS = kit.lib('glass', 'jar_glass', cast_shadow=False)
M_SOFA = kit.fabric('sofa_fabric', '#56677a')
M_LINEN = kit.fabric('linen', '#ece6da')
M_CUSHION = kit.fabric('cushion_cream', '#ddd2b8')
M_CORAL = kit.fabric('cushion_coral', '#c8634a')
M_MUSTARD = kit.fabric('cushion_mustard', '#c99b3a')
M_TEAL = kit.fabric('cushion_teal', '#2f6a6c')
M_SHADE = kit.fabric('lamp_shade', '#eadcc0')
M_LEATHER = kit.lib('leather', 'in_leather')
M_RUSH = kit.material('rush', '#b99a62', rough=0.9, detail='weave', detail_strength=1.0, detail_scale=0.5)
M_TEX = kit.material('textiles', '#ffffff', rough=0.92, map='cabin_textiles')
M_PAPER = kit.material('paper', '#e9e1cc', rough=0.85)
M_BOOK = kit.material('book_cloth', '#ffffff', rough=0.7)
M_LEAF = kit.material('in_leaf', '#3b6b34', rough=0.55, double_sided=True)
M_SOIL = kit.material('in_soil', '#3a2c22', rough=1.0)
M_LAMP = kit.material('cabin_lamp', '#fff3dc', rough=0.4, emissive='#ffb35c', emissive_strength=0.5, own=True, cast_shadow=False)
M_WAX = kit.material('wax', '#efe6cf', rough=0.5)
M_BREAD = kit.material('bread', '#c08a4a', rough=0.8, detail='grunge', detail_strength=0.6)
M_FRUIT = kit.material('fruit', '#ffffff', rough=0.35)
M_CORD = kit.lib('rubber', 'cord')

ALL = {}
def keep(group, o):
    ALL.setdefault(group, []).extend(o if isinstance(o, list) else [o])
    return o

def V(x, y, z):
    return (x, z, y)

def gbox(name, sx, sy, sz, x, y, z, mat, bevel=0.004, segments=1, group='wood', rot=None):
    o = kit.box(name, (sx, sz, sy), V(x, y, z), mat=mat, bevel=bevel, segments=segments, rot=rot)
    return keep(group, o)

def gcyl(name, r, h, x, y, z, mat, verts=16, r2=None, group='misc', axis='z', bevel=None):
    o = kit.cylinder(name, r, h, V(x, y, z), mat=mat, verts=verts, radius2=r2, axis=axis, bevel=bevel)
    return keep(group, o)

def glathe(name, prof, x, y, z, mat, steps=16, group='misc'):
    o = kit.lathe(name, prof, steps=steps, mat=mat, loc=V(x, y, z))
    return keep(group, o)

def nrm(v):
    v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)

def beam(name, p0, p1, w, h, mat, up=(0, 1, 0), bevel=0.004, group='wood'):
    A, B = np.array(V(*p0)), np.array(V(*p1)); upb = np.array(V(*up))
    a = nrm(B - A); s = nrm(np.cross(a, upb)); u = np.cross(s, a)
    vs = []
    for P in (A, B):
        for (i, j) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(tuple(P + s * i * w / 2 + u * j * h / 2))
    f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = kit.mesh_object(name, vs, f, mat); kit.fix_normals(o)
    if bevel:
        kit.bevel(o, bevel)
    return keep(group, o)

def cushion(name, sx, sy, sz, x, y, z, mat, puff=0.25, r=None, group='cloth', yaw=0.0, tilt=0.0, rot=None):
    """a stuffed cushion: rounded box whose big faces bulge (sx, sy, sz game sizes while it lies flat; sy is its
    thickness), then turned by rot (Blender Euler) or tilt about x and yaw"""
    r = r or min(sy * 0.45, 0.05)
    o = kit.box(name, (sx, sz, sy), V(x, y, z), mat=mat, bevel=r, segments=3, rot=rot or (tilt, 0, yaw))
    hx, hz, hy = sx / 2, sz / 2, sy / 2
    def f(P):
        u = np.clip(1 - (P[:, 0] / hx) ** 2, 0, 1); v = np.clip(1 - (P[:, 1] / hz) ** 2, 0, 1)
        k = puff * sy * u * v
        P = P.copy(); P[:, 2] += np.sign(P[:, 2]) * k * 0.5
        # the welt pulls in a little round the middle
        P[:, 0] *= 1 - 0.02 * (1 - np.abs(P[:, 2]) / (hy + 1e-6))
        return P
    kit.deform(o, f)
    return keep(group, o)

def remap_uv(o, rect):
    """squeeze the object's UVs into a rectangle of the atlas"""
    me = o.data
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lo, hi = uv.min(0), uv.max(0)
    t = (uv - lo) / np.maximum(hi - lo, 1e-9)
    u0, v0, u1, v1 = rect
    out = np.stack([u0 + t[:, 0] * (u1 - u0) * 0.995 + 0.002 * (u1 - u0), v0 + t[:, 1] * (v1 - v0) * 0.995 + 0.002 * (v1 - v0)], 1)
    me.uv_layers.active.data.foreach_set('uv', out.astype(np.float32).reshape(-1))

BOXES = []      # colliders [x0, x1, z0, z1, top]
def collide(x0, x1, z0, z1, top):
    BOXES.append([round(min(x0, x1), 3), round(max(x0, x1), 3), round(min(z0, z1), 3), round(max(z0, z1), 3), round(top, 3)])

# ───────────────────────── the partition ─────────────────────────
PH = CWALL + 0.02 - 0.12               # up to the tie beam
PD0, PD1, PDH = PART_DOOR
for side in (-1, 1):
    xb = PART_X + side * 0.042
    z = IN_Z0
    i = 0
    while z < IN_Z1 - 0.02:
        w = min(0.135, IN_Z1 - z)
        zc = z + w / 2
        if PD0 - 0.02 < zc < PD1 + 0.02:
            gbox('pboard_top_%d_%d' % (side, i), 0.02, PH - PDH, w - 0.004, xb, PDH + (PH - PDH) / 2, zc, M_BOARD, bevel=0.0025, group='boards')
        else:
            gbox('pboard_%d_%d' % (side, i), 0.02, PH, w - 0.004, xb, PH / 2, zc, M_BOARD, bevel=0.0025, group='boards')
        z += w; i += 1
    # base board and a cap rail
    for (a, b) in ((IN_Z0, PD0 - 0.07), (PD1 + 0.07, IN_Z1)):
        gbox('pbase_%d_%d' % (side, int(a * 10)), 0.018, 0.12, b - a, xb + side * 0.019, 0.06, (a + b) / 2, M_BOARD, bevel=0.004, group='boards')
    # door casing
    for zz in (PD0 - 0.035, PD1 + 0.035):
        gbox('pcas_%d_%d' % (side, int(zz * 100)), 0.022, PDH + 0.07, 0.09, xb + side * 0.02, (PDH + 0.07) / 2, zz, M_BOARD, bevel=0.004, group='boards')
    gbox('pcas_h_%d' % side, 0.024, 0.12, PD1 - PD0 + 0.2, xb + side * 0.021, PDH + 0.09, 0, M_BOARD, bevel=0.004, group='boards')
for zz in (PD0 + 0.012, PD1 - 0.012):
    gbox('pjamb_%d' % int(zz * 100), 0.105, PDH, 0.024, PART_X, PDH / 2, zz, M_BOARD, bevel=0.003, group='boards')
gbox('pjamb_h', 0.105, 0.024, PD1 - PD0, PART_X, PDH - 0.012, 0, M_BOARD, bevel=0.003, group='boards')
# the two halves of the partition are boarded; between the boards: studs at the ends of the doorway
for zz in (PD0 - 0.04, PD1 + 0.04, IN_Z0 + 0.04, IN_Z1 - 0.04):
    gbox('pstud_%d' % int(zz * 100), 0.064, PH, 0.06, PART_X, PH / 2, zz, M_PINE, bevel=0.002, group='wood')
collide(PART_X - 0.06, PART_X + 0.06, IN_Z0, PD0, 2.5); collide(PART_X - 0.06, PART_X + 0.06, PD1, IN_Z1, 2.5)

# ───────────────────────── kitchen ─────────────────────────
K_X0, K_X1, K_D, K_H = IN_X0 + 0.01, -2.1, 0.6, 0.86
KZ1 = IN_Z1 - 0.005; KZ0 = KZ1 - K_D
SINK_X = (WIN_C[1] + WIN_C[2]) / 2               # under the back window
# carcass, toe kick, face frame
gbox('k_carcass', K_X1 - K_X0, K_H - 0.1, K_D - 0.04, (K_X0 + K_X1) / 2, 0.1 + (K_H - 0.1) / 2, KZ1 - (K_D - 0.04) / 2, M_SAGE, bevel=0.004, group='paint')
gbox('k_toe', K_X1 - K_X0 - 0.02, 0.1, K_D - 0.1, (K_X0 + K_X1) / 2, 0.05, KZ1 - (K_D - 0.1) / 2, M_IRON, bevel=0.002, group='dark')
# worktop of butcher block, cut out for the sink
for (a, b) in ((K_X0, SINK_X - 0.33), (SINK_X + 0.33, K_X1 + 0.03)):
    gbox('k_top_%d' % int(a * 10), b - a, 0.045, K_D + 0.035, (a + b) / 2, K_H + 0.0225, KZ1 - (K_D + 0.035) / 2, M_BLOCK, bevel=0.004, group='wood')
gbox('k_top_back', 0.66, 0.045, 0.08, SINK_X, K_H + 0.0225, KZ1 - 0.04, M_BLOCK, bevel=0.004, group='wood')
gbox('k_splash', K_X1 - K_X0 + 0.03, 0.12, 0.018, (K_X0 + K_X1) / 2 + 0.015, K_H + 0.105, KZ1 - 0.009, M_BLOCK, bevel=0.003, group='wood')
# bays: doors and drawers across the front
FZ = KZ0 - 0.005
bays = [(K_X0 + 0.02, SINK_X - 0.35, 'drawers'), (SINK_X - 0.35, SINK_X + 0.35, 'sink'), (SINK_X + 0.35, K_X1 - 0.02, 'doors')]
def panel_door(name, x0, x1, y0, y1, z):
    w, h = x1 - x0, y1 - y0
    st = 0.055
    gbox(name + '_s0', st, h, 0.02, x0 + st / 2, (y0 + y1) / 2, z, M_SAGE, bevel=0.004, group='paint')
    gbox(name + '_s1', st, h, 0.02, x1 - st / 2, (y0 + y1) / 2, z, M_SAGE, bevel=0.004, group='paint')
    gbox(name + '_r0', w - 2 * st, st, 0.02, (x0 + x1) / 2, y0 + st / 2, z, M_SAGE, bevel=0.004, group='paint')
    gbox(name + '_r1', w - 2 * st, st, 0.02, (x0 + x1) / 2, y1 - st / 2, z, M_SAGE, bevel=0.004, group='paint')
    gbox(name + '_p', w - 2 * st + 0.01, h - 2 * st + 0.01, 0.012, (x0 + x1) / 2, (y0 + y1) / 2, z + 0.004, M_SAGE, bevel=0.006, segments=2, group='paint')
def pull(name, x, y, z, horizontal=True):
    if horizontal:
        keep('metal', kit.tube(name, [V(x - 0.05, y, z), V(x - 0.045, y, z - 0.025), V(x + 0.045, y, z - 0.025), V(x + 0.05, y, z)], 0.006, mat=M_IRON, verts=6, smooth=2))
    else:
        gcyl(name, 0.014, 0.028, x, y, z - 0.014, M_IRON, verts=10, axis='y', group='metal')
for (x0, x1, kind) in bays:
    if kind == 'drawers':
        n = 3
        hs = [0.16, 0.24, 0.3]
        y = K_H - 0.02
        for i, hh in enumerate(hs):
            panel_door('k_drw_%d' % i, x0, x1, y - hh + 0.006, y - 0.006, FZ)
            pull('k_drw_pull_%d' % i, (x0 + x1) / 2, y - hh / 2, FZ - 0.012)
            y -= hh
    elif kind == 'sink':
        pass
    else:
        n = max(1, int(round((x1 - x0) / 0.5)))
        dw = (x1 - x0) / n
        gbox('k_drawer_row', x1 - x0 - 0.01, 0.15, 0.02, (x0 + x1) / 2, K_H - 0.095, FZ, M_SAGE, bevel=0.004, group='paint')
        for i in range(n):
            a, b = x0 + i * dw, x0 + (i + 1) * dw
            panel_door('k_door_%d' % i, a + 0.004, b - 0.004, 0.12, K_H - 0.18, FZ)
            pull('k_door_knob_%d' % i, b - 0.06 if i % 2 == 0 else a + 0.06, K_H - 0.28, FZ - 0.012, horizontal=False)
            pull('k_drw2_pull_%d' % i, (a + b) / 2, K_H - 0.095, FZ - 0.012)
# the farmhouse sink: a fireclay box with its apron showing, a basin hollowed out of it
sink = kit.box('k_sink', (0.68, 0.5, 0.24), V(SINK_X, K_H - 0.1, KZ0 + 0.27), mat=M_ENAMEL, bevel=0.018, segments=3)
cut = kit.box('_k_sink_cut', (0.6, 0.42, 0.24), V(SINK_X, K_H - 0.07, KZ0 + 0.27), mat=M_ENAMEL, bevel=0.03, segments=3)
kit.boolean(sink, cut)
keep('sink', sink)
gcyl('k_drain', 0.025, 0.004, SINK_X, K_H - 0.19 + 0.003, KZ0 + 0.27, M_NICKEL, verts=14, group='metal')
gbox('k_sink_cab', 0.7, K_H - 0.24 - 0.1, 0.02, SINK_X, 0.1 + (K_H - 0.34) / 2, FZ, M_SAGE, bevel=0.003, group='paint')
for sx in (-1, 1):
    panel_door('k_sinkdoor_%d' % sx, SINK_X + (0 if sx > 0 else -0.34), SINK_X + (0.34 if sx > 0 else 0), 0.12, K_H - 0.25, FZ - 0.006)
    pull('k_sinkknob_%d' % sx, SINK_X + sx * 0.05, K_H - 0.33, FZ - 0.018, horizontal=False)
# a brass bridge tap from the backsplash
TZ = KZ1 - 0.06
for sx in (-1, 1):
    gcyl('k_tap_riser_%d' % sx, 0.012, 0.12, SINK_X + sx * 0.1, K_H + 0.105, TZ, M_BRASS, verts=10, group='metal')
    glathe('k_tap_handle_%d' % sx, [(0.0, 0.0), (0.012, 0.0), (0.014, 0.01), (0.03, 0.02), (0.03, 0.026), (0.006, 0.03), (0.006, 0.05), (0.0, 0.05)], SINK_X + sx * 0.1, K_H + 0.175, TZ, M_BRASS, steps=12, group='metal')
gcyl('k_tap_bridge', 0.012, 0.2, SINK_X, K_H + 0.155, TZ, M_BRASS, verts=10, axis='x', group='metal')
keep('metal', kit.tube('k_tap_spout', [V(SINK_X, K_H + 0.155, TZ), V(SINK_X, K_H + 0.3, TZ - 0.02), V(SINK_X, K_H + 0.32, TZ - 0.12), V(SINK_X, K_H + 0.24, TZ - 0.2), V(SINK_X, K_H + 0.2, TZ - 0.2)], 0.011, mat=M_BRASS, verts=10, smooth=4))
collide(K_X0, K_X1 + 0.03, KZ0 - 0.04, IN_Z1, K_H + 0.05)

# the wood cook stove (its flue rises into the cabin's stovepipe at x = -1.52)
SX0, SX1 = -2.04, -1.3
SZ0, SZ1 = IN_Z1 - 0.62, IN_Z1 - 0.06
SH = 0.79
scx, scz = (SX0 + SX1) / 2, (SZ0 + SZ1) / 2
stove = []
gbox('st_body', SX1 - SX0, 0.5, SZ1 - SZ0, scx, 0.2 + 0.25, scz, M_IRON, bevel=0.012, group='iron')
gbox('st_top', SX1 - SX0 + 0.06, 0.04, SZ1 - SZ0 + 0.06, scx, SH - 0.02, scz, M_IRON, bevel=0.008, group='iron')
gbox('st_base', SX1 - SX0 + 0.02, 0.05, SZ1 - SZ0 + 0.02, scx, 0.2 - 0.025, scz, M_IRON, bevel=0.01, group='iron')
for sx in (-1, 1):
    for sz in (-1, 1):
        keep('iron', kit.lathe('st_leg_%d_%d' % (sx, sz), [(0.0, 0.0), (0.035, 0.0), (0.03, 0.03), (0.022, 0.1), (0.03, 0.15), (0.035, 0.155), (0.0, 0.155)], steps=10, mat=M_IRON, loc=V(scx + sx * ((SX1 - SX0) / 2 - 0.04), 0.0, scz + sz * ((SZ1 - SZ0) / 2 - 0.05))))
# four lids on the cooktop with their lifter notches
for i, (dx, dz) in enumerate(((-0.17, -0.12), (0.17, -0.12), (-0.17, 0.12), (0.17, 0.12))):
    gcyl('st_lid_%d' % i, 0.1, 0.012, scx + dx, SH + 0.004, scz + dz, M_IRON, verts=20, group='iron', bevel=0.003)
    gbox('st_notch_%d' % i, 0.04, 0.006, 0.012, scx + dx, SH + 0.012, scz + dz, M_IRON, bevel=0.0, group='iron')
# the front: a firebox door on the left, the oven door, an ash drawer; nickel trim and handles
FZS = SZ0 - 0.003
gbox('st_firedoor', 0.24, 0.24, 0.02, SX0 + 0.16, 0.56, FZS, M_IRON, bevel=0.006, segments=2, group='iron')
gbox('st_ovendoor', 0.4, 0.34, 0.02, SX1 - 0.24, 0.48, FZS, M_IRON, bevel=0.006, segments=2, group='iron')
gbox('st_ashdoor', 0.24, 0.12, 0.02, SX0 + 0.16, 0.3, FZS, M_IRON, bevel=0.005, group='iron')
gbox('st_trim_top', SX1 - SX0 + 0.04, 0.03, 0.012, scx, SH - 0.06, FZS - 0.01, M_NICKEL, bevel=0.004, group='metal')
gbox('st_trim_bot', SX1 - SX0 + 0.04, 0.025, 0.012, scx, 0.215, FZS - 0.01, M_NICKEL, bevel=0.004, group='metal')
gbox('st_oven_trim', 0.42, 0.025, 0.012, SX1 - 0.24, 0.66, FZS - 0.012, M_NICKEL, bevel=0.004, group='metal')
keep('metal', kit.tube('st_oven_handle', [V(SX1 - 0.4, 0.6, FZS - 0.01), V(SX1 - 0.39, 0.6, FZS - 0.05), V(SX1 - 0.09, 0.6, FZS - 0.05), V(SX1 - 0.08, 0.6, FZS - 0.01)], 0.008, mat=M_NICKEL, verts=8, smooth=2))
gcyl('st_thermo', 0.04, 0.01, SX1 - 0.24, 0.48, FZS - 0.012, M_NICKEL, verts=16, axis='y', group='metal')
gcyl('st_thermo_face', 0.032, 0.004, SX1 - 0.24, 0.48, FZS - 0.018, M_CERAMIC, verts=16, axis='y', group='misc')
gbox('st_fire_latch', 0.08, 0.02, 0.02, SX0 + 0.22, 0.6, FZS - 0.02, M_NICKEL, bevel=0.004, group='metal')
gcyl('st_damper', 0.03, 0.02, SX0 + 0.16, 0.48, FZS - 0.015, M_NICKEL, verts=12, axis='y', group='metal')
# towel rail along the front, a high back with a warming shelf
keep('metal', kit.tube('st_rail', [V(SX0 - 0.03, SH - 0.1, FZS - 0.0), V(SX0 - 0.02, SH - 0.1, FZS - 0.07), V(SX1 + 0.02, SH - 0.1, FZS - 0.07), V(SX1 + 0.03, SH - 0.1, FZS - 0.0)], 0.008, mat=M_NICKEL, verts=8, smooth=2))
gbox('st_back', SX1 - SX0 + 0.06, 0.42, 0.03, scx, SH + 0.21, SZ1 + 0.015, M_IRON, bevel=0.006, group='iron')
gbox('st_shelf', SX1 - SX0 + 0.06, 0.025, 0.2, scx, SH + 0.43, SZ1 - 0.08, M_IRON, bevel=0.006, group='iron')
for sx in (-1, 1):
    keep('iron', kit.strap('st_bracket_%d' % sx, [V(scx + sx * 0.3, SH + 0.3, SZ1), V(scx + sx * 0.3, SH + 0.42, SZ1 - 0.17)], 0.02, 0.006, mat=M_IRON, width_axis=(1, 0, 0)))
gbox('st_shelf_trim', SX1 - SX0 + 0.06, 0.02, 0.01, scx, SH + 0.43, SZ1 - 0.18, M_NICKEL, bevel=0.003, group='metal')
# flue collar up to where the cabin's stovepipe starts (1.32 m)
gcyl('st_collar', 0.078, 1.32 - SH + 0.02, -1.52, (SH + 1.32) / 2, 2.98, M_IRON, verts=16, group='iron')
gcyl('st_collar_ring', 0.083, 0.03, -1.52, SH + 0.03, 2.98, M_IRON, verts=16, group='iron')
collide(SX0 - 0.03, SX1 + 0.03, SZ0 - 0.08, IN_Z1, SH + 0.05)
# a hearth plate of slate under the stove
gbox('st_slate', SX1 - SX0 + 0.3, 0.015, SZ1 - SZ0 + 0.25, scx, 0.0075, scz - 0.1, M_IRON, bevel=0.003, group='dark')

# the enamel kettle on the front left lid
KX, KZ = scx - 0.17, scz - 0.12
glathe('kettle_body', [(0.0, 0.0), (0.105, 0.0), (0.115, 0.02), (0.11, 0.08), (0.08, 0.13), (0.05, 0.15), (0.0, 0.15)], KX, SH + 0.012, KZ, M_KETTLE, steps=20, group='kettle')
glathe('kettle_knob', [(0.0, 0.0), (0.03, 0.0), (0.028, 0.01), (0.012, 0.02), (0.016, 0.035), (0.0, 0.04)], KX, SH + 0.16, KZ, M_IRON, steps=10, group='kettle')
SP = (KX + 0.19, SH + 0.15, KZ)
keep('kettle', kit.tube('kettle_spout', [V(KX + 0.09, SH + 0.06, KZ), V(KX + 0.14, SH + 0.09, KZ), V(SP[0], SP[1], SP[2])], [0.025, 0.016, 0.009], mat=M_KETTLE, verts=10, smooth=3))
keep('kettle', kit.tube('kettle_handle', [V(KX - 0.07, SH + 0.13, KZ), V(KX - 0.06, SH + 0.24, KZ), V(KX + 0.06, SH + 0.24, KZ), V(KX + 0.07, SH + 0.13, KZ)], 0.008, mat=M_IRON, verts=8, smooth=3))
# a cast iron pan on the back lid
glathe('pan_body', [(0.0, 0.0), (0.12, 0.0), (0.13, 0.04), (0.122, 0.045), (0.112, 0.008), (0.0, 0.008)], scx + 0.17, SH + 0.012, scz + 0.12, M_IRON, steps=20, group='iron')
keep('iron', kit.box('pan_handle', (0.16, 0.026, 0.02), V(scx + 0.36, SH + 0.05, scz + 0.12), rot=(0, -0.25, 0), mat=M_IRON, bevel=0.006))

# open shelves left of the window: crocks, jars, plates and mugs
SH_X0, SH_X1 = IN_X0 + 0.01, WIN_C[1] - 0.18
for i, y in enumerate((1.5, 1.88)):
    gbox('shelf_%d' % i, SH_X1 - SH_X0, 0.035, 0.24, (SH_X0 + SH_X1) / 2, y, IN_Z1 - 0.12, M_PINE, bevel=0.005, group='wood')
    for x in (SH_X0 + 0.15, SH_X1 - 0.15):
        keep('metal', kit.strap('shelf_br_%d_%d' % (i, int(x * 10)), [V(x, y - 0.17, IN_Z1 - 0.004), V(x, y - 0.02, IN_Z1 - 0.004), V(x, y - 0.02, IN_Z1 - 0.2)], 0.02, 0.005, mat=M_IRON, width_axis=(1, 0, 0)))
x = SH_X0 + 0.06
jar_cols = ['#d29a4a', '#7c9a6a', '#e7d8b0', '#8c4a32', '#d6b35a']
while x < SH_X1 - 0.08:
    r = R(0.035, 0.055); h = R(0.1, 0.2)
    if R(0, 1) < 0.55:
        glathe('jar_%d' % int(x * 100), [(0.0, 0.0), (r, 0.0), (r, h * 0.85), (r * 0.7, h * 0.9), (r * 0.7, h)], x + r, 1.52, IN_Z1 - 0.12, M_GLASS, steps=12, group='glass')
        m = kit.material('jarfill_%s' % jar_cols[int(x * 37) % 5][1:], jar_cols[int(x * 37) % 5], rough=0.8)
        gcyl('jarfill_%d' % int(x * 100), r * 0.9, h * 0.6, x + r, 1.52 + h * 0.3, IN_Z1 - 0.12, m, verts=10, group='misc')
        gcyl('jarlid_%d' % int(x * 100), r * 0.75, 0.018, x + r, 1.52 + h + 0.009, IN_Z1 - 0.12, M_BRASS, verts=10, group='metal')
    else:
        glathe('crock_%d' % int(x * 100), [(0.0, 0.0), (r * 0.9, 0.0), (r, h * 0.3), (r, h * 0.8), (r * 0.8, h), (0.0, h)], x + r, 1.52, IN_Z1 - 0.12, M_STONEWARE, steps=12, group='misc')
    x += 2 * r + R(0.015, 0.04)
# plates standing on the upper shelf, bowls and mugs
for i in range(5):
    keep('misc', kit.cylinder('plate_%d' % i, 0.12, 0.016, V(SH_X0 + 0.2 + i * 0.02, 1.9 + 0.12, IN_Z1 - 0.07), rot=(math.pi / 2 - 0.12, 0, 0), mat=M_CERAMIC, verts=20))
for i in range(3):
    glathe('bowl_%d' % i, [(0.0, 0.0), (0.04, 0.0), (0.075, 0.05), (0.072, 0.052), (0.0, 0.01)], SH_X0 + 0.45, 1.9 + i * 0.012, IN_Z1 - 0.12, M_CERAMIC, steps=16, group='misc')
for i in range(3):
    mx = SH_X0 + 0.62 + i * 0.1
    glathe('mug_%d' % i, [(0.0, 0.0), (0.04, 0.0), (0.042, 0.09), (0.036, 0.09), (0.034, 0.01), (0.0, 0.01)], mx, 1.9, IN_Z1 - 0.12, [M_TEAL, M_STONEWARE, M_CERAMIC][i] if i != 0 else M_KETTLE, steps=12, group='misc')
    keep('misc', kit.tube('mug_handle_%d' % i, [V(mx + 0.04, 1.97, IN_Z1 - 0.12), V(mx + 0.065, 1.96, IN_Z1 - 0.12), V(mx + 0.065, 1.93, IN_Z1 - 0.12), V(mx + 0.04, 1.92, IN_Z1 - 0.12)], 0.007, mat=M_CERAMIC, verts=6, smooth=2))
# a shelf over the window with a row of plates and a lantern jug
gbox('shelf_win', WIN_C[2] - WIN_C[1] + 0.5, 0.035, 0.2, (WIN_C[1] + WIN_C[2]) / 2, 2.22, IN_Z1 - 0.1, M_PINE, bevel=0.005, group='wood')
for i in range(6):
    keep('misc', kit.cylinder('wplate_%d' % i, 0.11, 0.014, V(WIN_C[1] + 0.05 + i * 0.26, 2.24 + 0.11, IN_Z1 - 0.06), rot=(math.pi / 2 - 0.1, 0, 0), mat=M_CERAMIC if i % 2 == 0 else M_STONEWARE, verts=18))
# on the worktop: a cutting board with bread, a fruit bowl, a crock of spoons
gbox('cboard', 0.38, 0.025, 0.26, K_X0 + 0.45, K_H + 0.058, KZ1 - 0.3, M_BLOCK, bevel=0.006, group='wood')
keep('misc', kit.sphere('bread', 0.09, V(K_X0 + 0.45, K_H + 0.1, KZ1 - 0.3), mat=M_BREAD, segments=14, rings=8, scale=(1.4, 0.9, 0.62)))
glathe('fbowl', [(0.0, 0.0), (0.06, 0.0), (0.13, 0.07), (0.125, 0.073), (0.0, 0.012)], K_X0 + 1.0, K_H + 0.045, KZ1 - 0.25, M_WALNUT, steps=18, group='wood')
for i, (c, dx, dz, dy) in enumerate((('#e0861c', -0.04, -0.02, 0.05), ('#d7c234', 0.04, 0.0, 0.05), ('#7da13a', 0.0, 0.05, 0.05), ('#c7301f', 0.0, -0.06, 0.06), ('#e0861c', 0.03, 0.04, 0.09))):
    m = kit.material('fruit_%s' % c[1:], c, rough=0.35)
    keep('misc', kit.sphere('fruit_%d' % i, 0.04, V(K_X0 + 1.0 + dx, K_H + 0.045 + dy, KZ1 - 0.25 + dz), mat=m, segments=10, rings=6))
glathe('spoon_crock', [(0.0, 0.0), (0.06, 0.0), (0.065, 0.12), (0.055, 0.15), (0.0, 0.15)], SINK_X + 0.55, K_H + 0.045, KZ1 - 0.12, M_STONEWARE, steps=14, group='misc')
for i in range(4):
    a = i * TAU / 4 + 0.4
    keep('wood', kit.tube('spoon_%d' % i, [V(SINK_X + 0.55, K_H + 0.08, KZ1 - 0.12), V(SINK_X + 0.55 + 0.04 * math.cos(a), K_H + 0.32, KZ1 - 0.12 + 0.04 * math.sin(a))], [0.008, 0.012], mat=M_PINE, verts=6))
# a pot rail on the left wall with pans
PR_Z0, PR_Z1 = 1.55, 2.55
keep('metal', kit.tube('potrail', [V(IN_X0, 1.72, PR_Z0), V(IN_X0 + 0.07, 1.72, PR_Z0 + 0.02), V(IN_X0 + 0.07, 1.72, PR_Z1 - 0.02), V(IN_X0, 1.72, PR_Z1)], 0.009, mat=M_IRON, verts=8, smooth=2))
for i, z in enumerate(np.linspace(PR_Z0 + 0.15, PR_Z1 - 0.15, 3)):
    keep('metal', kit.tube('pothook_%d' % i, [V(IN_X0 + 0.07, 1.735, z), V(IN_X0 + 0.085, 1.72, z), V(IN_X0 + 0.07, 1.68, z), V(IN_X0 + 0.07, 1.64, z)], 0.003, mat=M_IRON, verts=5, smooth=2))
    if i == 1:
        # copper saucepan hanging by its handle
        glathe('cpot_%d' % i, [(0.0, 0.0), (0.09, 0.0), (0.095, 0.01), (0.095, 0.11), (0.1, 0.115), (0.0, 0.115)], IN_X0 + 0.1, 1.31, z, M_COPPER, steps=18, group='metal')
        keep('metal', kit.box('cpot_handle', (0.02, 0.012, 0.22), V(IN_X0 + 0.085, 1.52, z), rot=(0, 0.1, 0), mat=M_BRASS, bevel=0.004))
    else:
        o = kit.lathe('fpan_%d' % i, [(0.0, 0.0), (0.11, 0.0), (0.12, 0.035), (0.113, 0.04), (0.104, 0.007), (0.0, 0.007)], steps=18, mat=M_IRON, loc=(0, 0, 0))
        o.rotation_euler = (0, -math.pi / 2, 0)
        o.location = V(IN_X0 + 0.045, 1.38, z)
        keep('iron', o)
        keep('iron', kit.box('fpan_handle_%d' % i, (0.025, 0.022, 0.2), V(IN_X0 + 0.07, 1.58, z), mat=M_IRON, bevel=0.006))

# ───────────────────────── table, chairs, pendant ─────────────────────────
TX, TZ, TW, TD, TH = -0.35, 2.05, 1.2, 0.8, 0.76
for i in range(4):
    gbox('table_plank_%d' % i, TW - 0.14, 0.045, TD / 4 - 0.004, TX + R(-0.003, 0.003), TH - 0.0225, TZ - TD / 2 + TD / 8 + i * TD / 4, M_PINE, bevel=0.004, group='wood')
for sx in (-1, 1):
    gbox('table_breadboard_%d' % sx, 0.07, 0.045, TD, TX + sx * (TW / 2 - 0.035), TH - 0.0225, TZ, M_PINE, bevel=0.005, group='wood')
for sx in (-1, 1):
    for sz in (-1, 1):
        glathe('table_leg_%d_%d' % (sx, sz), [(0.0, 0.0), (0.024, 0.0), (0.03, 0.04), (0.028, 0.2), (0.036, 0.3), (0.03, 0.42), (0.038, 0.5), (0.032, 0.56), (0.032, TH - 0.045), (0.0, TH - 0.045)],
               TX + sx * (TW / 2 - 0.1), 0, TZ + sz * (TD / 2 - 0.08), M_PINE, steps=12, group='wood')
gbox('table_apron_x0', TW - 0.24, 0.1, 0.022, TX, TH - 0.1, TZ - TD / 2 + 0.08, M_PINE, group='wood')
gbox('table_apron_x1', TW - 0.24, 0.1, 0.022, TX, TH - 0.1, TZ + TD / 2 - 0.08, M_PINE, group='wood')
for sx in (-1, 1):
    gbox('table_apron_z_%d' % sx, 0.022, 0.1, TD - 0.2, TX + sx * (TW / 2 - 0.1), TH - 0.1, TZ, M_PINE, group='wood')
collide(TX - TW / 2, TX + TW / 2, TZ - TD / 2, TZ + TD / 2, TH + 0.05)
# a jug of wildflowers and a candlestick on the table
glathe('jug', [(0.0, 0.0), (0.05, 0.0), (0.065, 0.06), (0.05, 0.14), (0.04, 0.17), (0.045, 0.19), (0.0, 0.19)], TX + 0.15, TH, TZ - 0.05, M_CERAMIC, steps=16, group='misc')
for i in range(6):
    a = i * TAU / 6
    tip = V(TX + 0.15 + 0.08 * math.cos(a), TH + 0.33 + R(0, 0.06), TZ - 0.05 + 0.08 * math.sin(a))
    keep('cloth', kit.tube('stem_%d' % i, [V(TX + 0.15, TH + 0.15, TZ - 0.05), tip], 0.003, mat=M_LEAF, verts=4))
    m = kit.material('wildflower_%d' % (i % 3), ['#e9c63a', '#f2efe6', '#7b5ba6'][i % 3], rough=0.6)
    keep('misc', kit.sphere('flower_%d' % i, 0.022, tip, mat=m, segments=6, rings=4, scale=(1, 1, 0.6)))
glathe('candlestick', [(0.0, 0.0), (0.045, 0.0), (0.045, 0.01), (0.012, 0.03), (0.012, 0.1), (0.025, 0.11), (0.0, 0.11)], TX - 0.25, TH, TZ + 0.1, M_BRASS, steps=12, group='metal')
gcyl('candle', 0.011, 0.14, TX - 0.25, TH + 0.18, TZ + 0.1, M_WAX, verts=8, group='misc')
def ladder_chair(name, cx, cz, face):
    """a ladder-back chair with a rush seat; face: +1 faces +x, -1 faces -x"""
    objs = []
    S0 = 0.44
    for (fx, back) in ((-1, True), (1, False)):
        for sz in (-1, 1):
            h = 1.02 if back else S0
            xx = cx - face * 0.2 if back else cx + face * 0.2
            o = kit.lathe('%s_post_%d_%d' % (name, fx, sz), [(0.0, 0.0), (0.017, 0.0), (0.019, 0.1), (0.017, h - 0.05), (0.014, h - 0.02), (0.0, h)], steps=10, mat=M_OAK, loc=V(xx, 0, cz + sz * 0.2))
            objs.append(o)
    for y in (0.18, ):
        for sz in (-1, 1):
            objs.append(kit.cylinder('%s_rung_%d' % (name, sz), 0.01, 0.4, V(cx, y, cz + sz * 0.2), mat=M_OAK, verts=6, axis='x'))
        for fx in (-1, 1):
            objs.append(kit.cylinder('%s_rungz_%d' % (name, fx), 0.01, 0.4, V(cx + fx * 0.2, y + 0.05, cz), mat=M_OAK, verts=6, axis='y'))
    # back slats curved a little
    for k_, y in enumerate((0.62, 0.77, 0.92)):
        objs.append(kit.box('%s_slat_%d' % (name, k_), (0.018, 0.38, 0.07), V(cx - face * 0.2, y, cz), mat=M_OAK, bevel=0.005))
    # the rush seat: a woven pad on seat rails
    seat = kit.box('%s_seat' % name, (0.42, 0.42, 0.04), V(cx, S0 - 0.01, cz), mat=M_RUSH, bevel=0.015, segments=2)
    objs.append(seat)
    keep('chairs', objs)
    collide(cx - 0.23, cx + 0.23, cz - 0.23, cz + 0.23, S0 + 0.02)
ladder_chair('chair_l', TX - 0.82, TZ, 1)
ladder_chair('chair_r', TX + 0.82, TZ, -1)
# the pendant lamp: an enamel shade on a cloth cord from the roof boards
PL = (TX, 1.62, TZ)
glathe('pendant_shade', [(0.03, 0.2), (0.04, 0.18), (0.08, 0.13), (0.17, 0.03), (0.19, 0.0), (0.185, -0.004), (0.165, 0.025), (0.075, 0.12), (0.035, 0.17), (0.025, 0.19)], PL[0], PL[1] - 0.05, PL[2], M_TEAL, steps=24, group='lamps')
glathe('pendant_inside', [(0.165, 0.024), (0.075, 0.118), (0.035, 0.168)], PL[0], PL[1] - 0.05, PL[2], M_ENAMEL, steps=24, group='lamps')
gcyl('pendant_socket', 0.022, 0.06, PL[0], PL[1] + 0.13, PL[2], M_BRASS, verts=10, group='lamps')
keep('bulbs', kit.sphere('pendant_bulb', 0.04, V(PL[0], PL[1] + 0.06, PL[2]), mat=M_LAMP, segments=10, rings=6, scale=(1, 1, 1.2)))
cord_top = rafter_bottom(TZ) + RV - 0.005
keep('lamps', kit.tube('pendant_cord', [V(PL[0], PL[1] + 0.16, PL[2]), V(PL[0], cord_top, PL[2])], 0.004, mat=M_CORD, verts=5))
gcyl('pendant_rose', 0.04, 0.02, PL[0], cord_top - 0.01, PL[2], M_BRASS, verts=10, group='lamps')

# ───────────────────────── living room ─────────────────────────
# the sofa, its back to the room, facing the fire (-x)
SF_X, SF_Z, SF_L = -1.35, -0.1, 2.1
sofa = []
gbox('sofa_base', 0.86, 0.26, SF_L - 0.06, SF_X, 0.2, SF_Z, M_SOFA, bevel=0.04, segments=3, group='cloth')
cushion('sofa_back', 0.56, 0.24, SF_L - 0.06, SF_X + 0.33, 0.6, SF_Z, M_SOFA, puff=0.15, r=0.06, group='cloth', rot=(0, math.pi / 2, 0))
for sz in (-1, 1):
    # rolled arms
    cushion('sofa_arm_%d' % sz, 0.88, 0.2, 0.62, SF_X, 0.36, SF_Z + sz * (SF_L / 2 - 0.1), M_SOFA, puff=0.12, r=0.05, group='cloth', tilt=math.pi / 2)
    keep('cloth', kit.cylinder('sofa_roll_%d' % sz, 0.08, 0.9, V(SF_X, 0.63, SF_Z + sz * (SF_L / 2 - 0.1)), mat=M_SOFA, verts=14, axis='x'))
for i, dz in enumerate((-0.45, 0.45)):
    cushion('sofa_seat_%d' % i, 0.66, 0.15, 0.86, SF_X - 0.06, 0.41, SF_Z + dz, M_SOFA, puff=0.3, r=0.05, group='cloth')
    cushion('sofa_bcush_%d' % i, 0.5, 0.17, 0.86, SF_X + 0.17, 0.72, SF_Z + dz, M_SOFA, puff=0.4, r=0.06, group='cloth', rot=(0, math.pi / 2 + 0.2, 0))
for sx in (-1, 1):
    for sz in (-1, 1):
        glathe('sofa_foot_%d_%d' % (sx, sz), [(0.0, 0.0), (0.022, 0.0), (0.03, 0.06), (0.032, 0.075), (0.0, 0.075)], SF_X + sx * 0.36, 0.0, SF_Z + sz * (SF_L / 2 - 0.08), M_WALNUT, steps=10, group='wood')
cushion('pillow_coral', 0.36, 0.13, 0.36, SF_X + 0.05, 0.68, SF_Z - 0.68, M_CORAL, puff=0.6, r=0.04, group='cloth', rot=(0.15, math.pi / 2 + 0.35, 0.1))
cushion('pillow_mustard', 0.34, 0.13, 0.34, SF_X + 0.05, 0.67, SF_Z + 0.66, M_MUSTARD, puff=0.6, r=0.04, group='cloth', rot=(-0.12, math.pi / 2 + 0.3, -0.1))
# a folded plaid throw on the seat by the left arm
throw = kit.box('throw', (0.45, 0.34, 0.06), V(SF_X - 0.1, 0.52, SF_Z - 0.62), rot=(0, 0, 0.2), mat=M_TEX, bevel=0.02, segments=2)
kit.uv_box(throw); remap_uv(throw, RECT['plaid']); keep('tex', throw)
collide(SF_X - 0.45, SF_X + 0.45, SF_Z - SF_L / 2, SF_Z + SF_L / 2, 0.72)

# the coffee table: a live-edge slab on four short log legs
CT_X, CT_Z = -2.9, -0.1
def slab(u, v):
    z = CT_Z - 0.52 + 1.04 * u
    edge = 0.31 + 0.025 * np.sin(u * 9.0) + 0.015 * np.sin(u * 23.0)
    x = CT_X + (v * 2 - 1) * edge
    return (x, z, np.full_like(u, 0.42))
top = kit.surface('ct_top', lambda u, v: (lambda p: (p[0], p[1], p[2]))(slab(u, v)), 12, 4, mat=M_WALNUT, thickness=0.06, grain='u')
keep('wood', top)
for sx in (-1, 1):
    for sz in (-1, 1):
        o = kit.cylinder('ct_leg_%d_%d' % (sx, sz), 0.045, 0.36, V(CT_X + sx * 0.2, 0.18, CT_Z + sz * 0.38), mat=M_PINE, verts=10)
        keep('wood', o)
for i, (h, c) in enumerate(((0.035, '#2f4e6e'), (0.03, '#7b2f2a'), (0.025, '#d8cfb5'))):
    m = kit.material('ctbook_%d' % i, c, rough=0.7)
    gbox('ctbook_%d' % i, 0.22 - i * 0.02, h, 0.3 - i * 0.03, CT_X + 0.05, 0.42 + 0.0 + sum(x for x, _ in ((0.035, 0), (0.03, 0), (0.025, 0))[:i]) + h / 2, CT_Z + 0.15, m, bevel=0.003, group='misc', rot=(0, 0, 0.1 * i))
glathe('ct_mug', [(0.0, 0.0), (0.04, 0.0), (0.042, 0.09), (0.036, 0.09), (0.034, 0.01), (0.0, 0.01)], CT_X - 0.1, 0.42, CT_Z - 0.25, M_STONEWARE, steps=12, group='misc')
glathe('ct_candle', [(0.0, 0.0), (0.04, 0.0), (0.04, 0.09), (0.0, 0.09)], CT_X - 0.05, 0.42, CT_Z + 0.36, M_WAX, steps=12, group='misc')
collide(CT_X - 0.32, CT_X + 0.32, CT_Z - 0.52, CT_Z + 0.52, 0.45)
# the kilim under it
def flat_rug(name, cx, cz, w, d, rect, yaw=0.0):
    hw, hd = w / 2, d / 2
    c, s = math.cos(yaw), math.sin(yaw)
    P = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    vs = [V(cx + px * c - pz * s, 0.008, cz + px * s + pz * c) for (px, pz) in P]
    u0, v0, u1, v1 = rect
    o = kit.mesh_object(name, vs, [(0, 1, 2, 3)], M_TEX, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    kit.fix_normals(o)
    if o.data.polygons[0].normal[2] < 0:
        o.data.flip_normals()
    kit.rim(o, 0.008)
    keep('tex', o)
flat_rug('rug_living', -2.85, -0.1, 2.6, 1.9, RECT['rug'], yaw=math.pi / 2)
flat_rug('rug_bed', 3.25, -0.35, 1.7, 1.1, RECT['rug'], yaw=0.0)

# the Morris chair by the fire: a slatted oak frame with a leather seat and back cushion
MC_X, MC_Z, MC_YAW = -3.55, 1.45, 0.75           # turned to face the fire
mc = []
def mc_box(nm, sx, sy, sz, x, y, z, mat, rx=0.0, bevel=0.006, segments=1, group='wood'):
    c, s = math.cos(MC_YAW), math.sin(MC_YAW)
    X = MC_X + x * c - z * s; Z = MC_Z + x * s + z * c
    o = kit.box('mc_' + nm, (sx, sz, sy), V(X, y, Z), rot=(-rx, 0, MC_YAW), mat=mat, bevel=bevel, segments=segments)
    return keep(group, o)
for sz in (-1, 1):
    mc_box('arm_%d' % sz, 0.82, 0.03, 0.12, 0.0, 0.62, sz * 0.36, M_OAK)
    for sx in (-1, 1):
        mc_box('leg_%d_%d' % (sx, sz), 0.055, 0.6, 0.055, sx * 0.33, 0.3, sz * 0.36, M_OAK)
    for k_ in range(4):
        mc_box('slat_%d_%d' % (sz, k_), 0.04, 0.4, 0.016, -0.18 + k_ * 0.12, 0.38, sz * 0.36, M_OAK)
    mc_box('rail_%d' % sz, 0.66, 0.06, 0.03, 0.0, 0.17, sz * 0.36, M_OAK)
for sx in (-1, 1):
    mc_box('front_%d' % sx, 0.03, 0.08, 0.66, sx * 0.33, 0.3, 0.0, M_OAK)
mc_seat = cushion('mc_seat', 0.62, 0.13, 0.62, 0, 0, 0, M_LEATHER, puff=0.35, r=0.035, group='cloth')
mc_back = cushion('mc_back', 0.62, 0.12, 0.62, 0, 0, 0, M_LEATHER, puff=0.4, r=0.035, group='cloth')
for o, (x, y, z), rx in ((mc_seat, (-0.02, 0.38, 0.0), 0.0), (mc_back, (0.3, 0.72, 0.0), 0.0)):
    c, s = math.cos(MC_YAW), math.sin(MC_YAW)
    o.location = V(MC_X + x * c - z * s, y, MC_Z + x * s + z * c)
    o.rotation_euler = (0, math.pi / 2 + 0.25, MC_YAW) if o is mc_back else (0, 0, MC_YAW)
for sx in (-1, 1):
    mc_box('backpost_%d' % sx, 0.05, 0.62, 0.05, 0.4, 0.75, sx * 0.3, M_OAK, rx=0.0)
mc_box('backrail', 0.04, 0.06, 0.66, 0.4, 1.02, 0.0, M_OAK)
collide(MC_X - 0.45, MC_X + 0.45, MC_Z - 0.45, MC_Z + 0.45, 0.6)

# the floor lamp beside the sofa
FL = (-1.0, -1.55)
glathe('flamp_base', [(0.0, 0.0), (0.15, 0.0), (0.15, 0.015), (0.06, 0.04), (0.02, 0.05), (0.0, 0.05)], FL[0], 0, FL[1], M_IRON, steps=20, group='lamps')
gcyl('flamp_pole', 0.012, 1.32, FL[0], 0.7, FL[1], M_BRASS, verts=10, group='lamps')
gcyl('flamp_socket', 0.02, 0.06, FL[0], 1.38, FL[1], M_BRASS, verts=10, group='lamps')
keep('bulbs', kit.sphere('flamp_bulb', 0.035, V(FL[0], 1.43, FL[1]), mat=M_LAMP, segments=10, rings=6, scale=(1, 1, 1.25)))
sh = kit.lathe('flamp_shade', [(0.21, 0.0), (0.16, 0.3)], steps=28, mat=M_SHADE, loc=V(FL[0], 1.33, FL[1]))
kit.solidify(sh, 0.004); keep('cloth', sh)
for k_ in range(3):
    a = k_ * TAU / 3
    keep('lamps', kit.tube('flamp_spider_%d' % k_, [V(FL[0], 1.44, FL[1]), V(FL[0] + 0.16 * math.cos(a), 1.62, FL[1] + 0.16 * math.sin(a))], 0.003, mat=M_BRASS, verts=4))
collide(FL[0] - 0.15, FL[0] + 0.15, FL[1] - 0.15, FL[1] + 0.15, 1.6)

# the bookshelf against the partition
BS_X0, BS_X1, BS_Z0, BS_Z1, BS_H = PART_X - 0.06 - 0.34, PART_X - 0.065, -3.25, -2.05, 1.95
for zz in (BS_Z0 + 0.015, BS_Z1 - 0.015):
    gbox('bs_side_%d' % int(zz * 10), BS_X1 - BS_X0, BS_H, 0.03, (BS_X0 + BS_X1) / 2, BS_H / 2, zz, M_OAK, bevel=0.004, group='wood')
gbox('bs_back', 0.012, BS_H - 0.02, BS_Z1 - BS_Z0 - 0.04, BS_X1 - 0.006, BS_H / 2, (BS_Z0 + BS_Z1) / 2, M_OAK, bevel=0.0, group='wood')
gbox('bs_top', BS_X1 - BS_X0 + 0.03, 0.03, BS_Z1 - BS_Z0 + 0.04, (BS_X0 + BS_X1) / 2 - 0.015, BS_H + 0.015, (BS_Z0 + BS_Z1) / 2, M_OAK, bevel=0.006, group='wood')
gbox('bs_kick', 0.02, 0.08, BS_Z1 - BS_Z0 - 0.06, BS_X0 + 0.02, 0.04, (BS_Z0 + BS_Z1) / 2, M_OAK, bevel=0.003, group='wood')
shelves_y = [0.08, 0.46, 0.84, 1.22, 1.58]
book_cols = ['#7b2f2a', '#2f4e6e', '#3f5d3f', '#c9b48a', '#5a3a26', '#8a6b2e', '#2b2b30', '#a8442e', '#e2d8bf', '#466a7a']
for i, y in enumerate(shelves_y):
    gbox('bs_shelf_%d' % i, BS_X1 - BS_X0 - 0.01, 0.025, BS_Z1 - BS_Z0 - 0.06, (BS_X0 + BS_X1) / 2, y, (BS_Z0 + BS_Z1) / 2, M_OAK, bevel=0.004, group='wood')
    z = BS_Z0 + 0.04
    zend = BS_Z1 - 0.04 - (0.25 if i == 2 else 0)
    k_ = 0
    while z < zend - 0.03:
        t = R(0.022, 0.05); h = R(0.2, 0.3); d = R(0.15, 0.22)
        if z + t > zend:
            break
        lean = 0.0
        if k_ > 3 and R(0, 1) < 0.08 and z + 0.25 < zend:
            lean = 0.25
        c = book_cols[int(rng.integers(len(book_cols)))]
        m = kit.material('book_%s' % c[1:], c, rough=0.7)
        o = kit.box('book_%d_%d' % (i, k_), (d, t, h), V(BS_X1 - 0.02 - d / 2, y + 0.0125 + h / 2 * math.cos(lean), z + t / 2 + h / 2 * math.sin(lean)), rot=(-lean, 0, 0), mat=m, bevel=0.003)
        keep('books', o)
        # pages at the fore edge
        p = kit.box('pages_%d_%d' % (i, k_), (0.004, t * 0.8, h * 0.94), V(BS_X1 - 0.02 - d - 0.0005, y + 0.0125 + h / 2 * math.cos(lean), z + t / 2 + h / 2 * math.sin(lean)), rot=(-lean, 0, 0), mat=M_PAPER)
        keep('books', p)
        z += t + (h * math.sin(lean) if lean else 0.002); k_ += 1
    if i == 2:
        glathe('bs_jar', [(0.0, 0.0), (0.06, 0.0), (0.07, 0.1), (0.05, 0.16), (0.03, 0.18), (0.0, 0.18)], (BS_X0 + BS_X1) / 2, y + 0.0125, BS_Z1 - 0.15, M_TERRA, steps=14, group='misc')
collide(BS_X0, BS_X1 + 0.06, BS_Z0, BS_Z1, BS_H)

# the window seat under the big front window
WS_X0, WS_X1 = WIN_A[1] + 0.05, WIN_A[2] - 0.05
WS_Z0, WS_Z1, WS_H = IN_Z0 - 0.002, IN_Z0 + 0.46, 0.4
gbox('ws_front', WS_X1 - WS_X0, WS_H - 0.03, 0.025, (WS_X0 + WS_X1) / 2, (WS_H - 0.03) / 2, WS_Z1 - 0.0125, M_PINE, bevel=0.004, group='wood')
for k_ in range(3):
    x0 = WS_X0 + k_ * (WS_X1 - WS_X0) / 3
    panel_x = x0 + (WS_X1 - WS_X0) / 6
    gbox('ws_panel_%d' % k_, (WS_X1 - WS_X0) / 3 - 0.12, WS_H - 0.16, 0.012, panel_x, (WS_H - 0.03) / 2, WS_Z1 + 0.002, M_PINE, bevel=0.004, segments=2, group='wood')
for xx in (WS_X0 + 0.0125, WS_X1 - 0.0125):
    gbox('ws_end_%d' % int(xx * 10), 0.025, WS_H - 0.03, WS_Z1 - WS_Z0, xx, (WS_H - 0.03) / 2, (WS_Z0 + WS_Z1) / 2, M_PINE, bevel=0.004, group='wood')
gbox('ws_top', WS_X1 - WS_X0 + 0.02, 0.03, WS_Z1 - WS_Z0 + 0.02, (WS_X0 + WS_X1) / 2, WS_H - 0.015, (WS_Z0 + WS_Z1) / 2 + 0.01, M_PINE, bevel=0.005, group='wood')
cushion('ws_cushion', WS_X1 - WS_X0 - 0.06, 0.08, WS_Z1 - WS_Z0 - 0.06, (WS_X0 + WS_X1) / 2, WS_H + 0.04, (WS_Z0 + WS_Z1) / 2, M_CUSHION, puff=0.25, r=0.03, group='cloth')
for k_, (x, m) in enumerate(((WS_X0 + 0.3, M_TEAL), (WS_X0 + 0.75, M_CORAL), (WS_X1 - 0.35, M_MUSTARD))):
    cushion('ws_pillow_%d' % k_, 0.36, 0.12, 0.34, x, WS_H + 0.24, WS_Z0 + 0.12, m, puff=0.6, r=0.035, group='cloth', rot=(math.pi / 2 + 0.3, R(-0.15, 0.15), 0))
collide(WS_X0, WS_X1, IN_Z0, WS_Z1, WS_H + 0.08)

# fire things: andirons in the firebox, a tool stand, a log rack, things on the mantel
FX_, FZ_ = FIRE
for sz in (-1, 1):
    a = []
    a.append(kit.box('andiron_bar_%d' % sz, (0.55, 0.025, 0.025), V(FX_ + 0.02, 0.22, sz * 0.2), mat=M_IRON, bevel=0.004))
    a.append(kit.box('andiron_leg_%d' % sz, (0.02, 0.12, 0.06), V(FX_ + 0.25, 0.2, sz * 0.2), mat=M_IRON, bevel=0.004))
    a.append(kit.lathe('andiron_post_%d' % sz, [(0.0, 0.0), (0.025, 0.0), (0.02, 0.1), (0.03, 0.2), (0.0, 0.24)], steps=10, mat=M_IRON, loc=V(FX_ + 0.3, 0.17, sz * 0.2)))
    keep('iron', a)
TS = (-4.3, -1.15)
glathe('tools_base', [(0.0, 0.0), (0.12, 0.0), (0.12, 0.015), (0.03, 0.03), (0.0, 0.03)], TS[0], 0, TS[1], M_IRON, steps=16, group='iron')
gcyl('tools_post', 0.01, 0.72, TS[0], 0.38, TS[1], M_IRON, verts=8, group='iron')
gcyl('tools_bar', 0.008, 0.16, TS[0], 0.68, TS[1], M_IRON, verts=6, axis='y', group='iron')
for k_, a in enumerate((0, TAU / 4, TAU / 2, 3 * TAU / 4)):
    x, z = TS[0] + 0.07 * math.cos(a), TS[1] + 0.07 * math.sin(a)
    keep('iron', kit.tube('tool_%d' % k_, [V(x * 0.9 + TS[0] * 0.1, 0.72, z * 0.9 + TS[1] * 0.1), V(x, 0.1, z)], 0.006, mat=M_IRON, verts=6))
    gcyl('tool_grip_%d' % k_, 0.012, 0.08, x * 0.9 + TS[0] * 0.1, 0.76, z * 0.9 + TS[1] * 0.1, M_BRASS, verts=8, group='metal')
    if k_ == 1:
        gbox('tool_shovel', 0.1, 0.12, 0.01, x, 0.1, z, M_IRON, bevel=0.002, group='iron')
    elif k_ == 2:
        gcyl('tool_brush', 0.035, 0.14, x, 0.1, z, M_RUSH, verts=8, group='misc')
collide(TS[0] - 0.13, TS[0] + 0.13, TS[1] - 0.13, TS[1] + 0.13, 0.8)
LR = (-4.35, 1.3)
for sz in (-1, 1):
    keep('iron', kit.tube('lrack_hoop_%d' % sz, [V(LR[0] + 0.22, 0.0, LR[1] + sz * 0.18), V(LR[0] + 0.2, 0.3, LR[1] + sz * 0.18), V(LR[0], 0.45, LR[1] + sz * 0.18), V(LR[0] - 0.2, 0.3, LR[1] + sz * 0.18), V(LR[0] - 0.22, 0.0, LR[1] + sz * 0.18)], 0.01, mat=M_IRON, verts=6, smooth=4))
for sx in (-1, 1):
    gcyl('lrack_tie_%d' % sx, 0.008, 0.38, LR[0] + sx * 0.12, 0.08, LR[1], M_IRON, verts=6, axis='y', group='iron')
for k_ in range(9):
    row = k_ // 4; col = k_ % 4
    x = LR[0] - 0.15 + col * 0.1 + (0.05 if row % 2 else 0)
    if x > LR[0] + 0.16:
        continue
    o = kit.cylinder('rack_log_%d' % k_, R(0.04, 0.055), 0.5, V(x, 0.06 + row * 0.085, LR[1]), mat=M_PINE, verts=8, axis='y')
    keep('firewood', o)
collide(LR[0] - 0.24, LR[0] + 0.24, LR[1] - 0.26, LR[1] + 0.26, 0.45)
# on the mantel (top at 1.47): a clock, candlesticks, a jug
MX = -CW + 0.165 + 0.42 + 0.06
glathe('m_clock', [(0.0, 0.0), (0.08, 0.0), (0.08, 0.02), (0.06, 0.04), (0.06, 0.15), (0.0, 0.2)], MX, 1.47, 0.0, M_WALNUT, steps=4, group='wood')
gcyl('m_clockface', 0.045, 0.006, MX + 0.065, 1.57, 0.0, M_CERAMIC, verts=16, axis='x', group='misc')
for sz in (-1, 1):
    glathe('m_candlestick_%d' % sz, [(0.0, 0.0), (0.04, 0.0), (0.04, 0.012), (0.011, 0.03), (0.011, 0.2), (0.022, 0.21), (0.0, 0.21)], MX, 1.47, sz * 0.55, M_BRASS, steps=12, group='metal')
    gcyl('m_candle_%d' % sz, 0.01, 0.15, MX, 1.47 + 0.285, sz * 0.55, M_WAX, verts=8, group='misc')
glathe('m_jug', [(0.0, 0.0), (0.05, 0.0), (0.065, 0.07), (0.045, 0.15), (0.05, 0.17), (0.0, 0.17)], MX, 1.47, -0.3, M_STONEWARE, steps=14, group='misc')

# two pictures: one on the partition, one on the back wall by the table
def picture(name, centre, w, h, normal, rect):
    """a framed picture hanging on a wall; normal: the way it faces (game x or z axis, +-1)"""
    cx, cy, cz = centre
    ax, sgn = normal
    fw = 0.045
    def P(a, y, d):
        return (cx + d * sgn, cy + y, cz + a) if ax == 'x' else (cx + a, cy + y, cz + d * sgn)
    def S(sa, sy, sd):
        return (sd, sy, sa) if ax == 'x' else (sa, sy, sd)
    for nm, (sa, sy, a, y) in (('t', (w + 2 * fw, fw, 0, h / 2 + fw / 2)), ('b', (w + 2 * fw, fw, 0, -h / 2 - fw / 2)), ('l', (fw, h, -w / 2 - fw / 2, 0)), ('r', (fw, h, w / 2 + fw / 2, 0))):
        s3 = S(sa, sy, 0.025); p3 = P(a, y, 0.0125)
        gbox('%s_frame_%s' % (name, nm), s3[0], s3[1], s3[2], p3[0], p3[1], p3[2], M_WALNUT, bevel=0.005, group='wood')
    corners = [P(-w / 2, -h / 2, 0.008), P(w / 2, -h / 2, 0.008), P(w / 2, h / 2, 0.008), P(-w / 2, h / 2, 0.008)]
    u0, v0, u1, v1 = rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if (ax == 'x' and sgn < 0) or (ax == 'z' and sgn > 0):
        pass
    o = kit.mesh_object('%s_canvas' % name, [V(*c) for c in corners], [(0, 1, 2, 3)], M_TEX, uvs=uvs)
    # face the room
    n = np.array(o.data.polygons[0].normal)
    want = np.array([sgn, 0, 0]) if ax == 'x' else np.array([0, sgn, 0])
    if n @ want < 0:
        o.data.flip_normals()
        # flipping reverses the winding: mirror the picture back so it is not seen in a mirror
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        uv[:, 0] = u0 + u1 - uv[:, 0]
        me.uv_layers.active.data.foreach_set('uv', uv.reshape(-1))
    keep('tex', o)
picture('pic_part', (PART_X - 0.045, 1.62, -1.35), 0.56, 0.42, ('x', -1), RECT['paint1'])
picture('pic_back', (0.75, 1.62, IN_Z1 - 0.01), 0.5, 0.38, ('z', -1), RECT['paint2'])

# ───────────────────────── bedroom ─────────────────────────
BX, BZ1, BW, BL = 3.4, IN_Z1 - 0.01, 1.55, 2.05
BZ0 = BZ1 - BL
# log bed: four posts, a headboard of a log rail and spindles, side rails
for sx in (-1, 1):
    for sz, h in ((1, 1.15), (-1, 0.72)):
        o = kit.lathe('bed_post_%d_%d' % (sx, sz), [(0.0, 0.0), (0.068, 0.0), (0.07, 0.3), (0.064, h - 0.05), (0.05, h - 0.01), (0.0, h)], steps=14, mat=M_PINE, loc=V(BX + sx * (BW / 2 + 0.03), 0, BZ1 - 0.05 if sz > 0 else BZ0 + 0.05))
        kit.uv_tube(o, axis='z'); keep('bedwood', o)
for sz, (y1_, y2_) in ((1, (0.5, 1.0)), (-1, (0.42, 0.62))):
    zz = BZ1 - 0.05 if sz > 0 else BZ0 + 0.05
    for y in (y1_, y2_):
        o = kit.cylinder('bed_rail_%d_%d' % (sz, int(y * 100)), 0.045, BW + 0.02, V(BX, y, zz), mat=M_PINE, verts=10, axis='x')
        keep('bedwood', o)
    n = 7 if sz > 0 else 5
    for k_ in range(n):
        x = BX - BW / 2 + (k_ + 1) * BW / (n + 1)
        o = kit.cylinder('bed_spindle_%d_%d' % (sz, k_), 0.022, y2_ - y1_, V(x, (y1_ + y2_) / 2, zz), mat=M_PINE, verts=8)
        keep('bedwood', o)
for sx in (-1, 1):
    o = kit.cylinder('bed_side_%d' % sx, 0.05, BL - 0.1, V(BX + sx * (BW / 2 + 0.03), 0.3, (BZ0 + BZ1) / 2), mat=M_PINE, verts=10, axis='y')
    keep('bedwood', o)
gbox('bed_slats', BW - 0.02, 0.03, BL - 0.15, BX, 0.33, (BZ0 + BZ1) / 2, M_PINE, bevel=0.004, group='wood')
cushion('mattress', BW - 0.04, 0.2, BL - 0.14, BX, 0.45, (BZ0 + BZ1) / 2, M_LINEN, puff=0.05, r=0.05, group='cloth')
# the quilt: a sheet over the mattress from the foot to under the pillows, hanging down the sides in soft folds
QZ0, QZ1 = BZ0 + 0.04, BZ1 - 0.55
def quilt_fn(u, v):
    z = QZ0 - 0.18 + (QZ1 - QZ0 + 0.18) * u
    w = BW / 2 + 0.02
    s = (v - 0.5) * (2 * w + 2 * 0.28)
    xs = np.clip(s, -w, w)
    hang = np.clip(np.abs(s) - w, 0, None)
    fold = 0.012 * np.sin(u * 22 + v * 3) * np.clip(hang / 0.1, 0, 1) + 0.006 * np.sin(u * 13)
    x = BX + xs + np.sign(s) * (0.012 + fold)
    y = 0.57 + 0.012 * np.cos(np.clip(s / w, -1, 1) * math.pi / 2) - hang - 0.04 * np.clip(hang / 0.05, 0, 1) * 0
    # over the foot of the bed too
    over = np.clip(QZ0 - z, 0, None)
    y = y - over * (1 - np.clip(hang / 0.3, 0, 1)) * 0 - over
    z = np.maximum(z, QZ0 - 0.015) - over * 0.0
    return (x, z, y)
quilt = kit.surface('quilt', lambda u, v: quilt_fn(u, v), 18, 20, mat=M_TEX, thickness=0.02)
remap_uv(quilt, RECT['quilt'])
keep('tex', quilt)
# pillows and a folded blanket at the foot
for sx in (-1, 1):
    cushion('pillow_%d' % sx, 0.62, 0.15, 0.4, BX + sx * 0.36, 0.63, BZ1 - 0.3, M_LINEN, puff=0.7, r=0.05, group='cloth', tilt=-0.18)
cushion('bed_blanket', BW - 0.1, 0.06, 0.38, BX, 0.6, BZ0 + 0.32, M_TEAL, puff=0.2, r=0.025, group='cloth')
collide(BX - BW / 2 - 0.1, BX + BW / 2 + 0.1, BZ0, IN_Z1, 0.62)
# bedside tables, a lamp on the left one
for k_, nx in enumerate((BX - BW / 2 - 0.36, BX + BW / 2 + 0.33)):
    nz = IN_Z1 - 0.24
    gbox('nt_top_%d' % k_, 0.46, 0.03, 0.42, nx, 0.59, nz, M_WALNUT, bevel=0.006, group='wood')
    gbox('nt_body_%d' % k_, 0.42, 0.42, 0.38, nx, 0.36, nz, M_WALNUT, bevel=0.005, group='wood')
    gbox('nt_drawer_%d' % k_, 0.38, 0.13, 0.02, nx, 0.48, nz - 0.19, M_WALNUT, bevel=0.005, segments=2, group='wood')
    gcyl('nt_knob_%d' % k_, 0.014, 0.025, nx, 0.48, nz - 0.21, M_BRASS, verts=10, axis='y', group='metal')
    for sx in (-1, 1):
        for sz in (-1, 1):
            gbox('nt_leg_%d_%d_%d' % (k_, sx, sz), 0.04, 0.15, 0.04, nx + sx * 0.18, 0.075, nz + sz * 0.16, M_WALNUT, bevel=0.004, group='wood')
    collide(nx - 0.23, nx + 0.23, nz - 0.21, IN_Z1, 0.6)
NL = (BX - BW / 2 - 0.36, IN_Z1 - 0.24)
glathe('blamp_base', [(0.0, 0.0), (0.06, 0.0), (0.08, 0.06), (0.07, 0.14), (0.03, 0.2), (0.015, 0.22), (0.0, 0.22)], NL[0], 0.605, NL[1], M_STONEWARE, steps=16, group='lamps')
gcyl('blamp_neck', 0.008, 0.12, NL[0], 0.86, NL[1], M_BRASS, verts=8, group='lamps')
keep('bulbs', kit.sphere('blamp_bulb', 0.03, V(NL[0], 0.95, NL[1]), mat=M_LAMP, segments=10, rings=6, scale=(1, 1, 1.2)))
sh = kit.lathe('blamp_shade', [(0.15, 0.0), (0.09, 0.2)], steps=24, mat=M_SHADE, loc=V(NL[0], 0.88, NL[1]))
kit.solidify(sh, 0.004); keep('cloth', sh)
# the other table: a book and an alarm clock
gbox('nt_book', 0.15, 0.03, 0.22, BX + BW / 2 + 0.3, 0.62, IN_Z1 - 0.26, kit.material('book_7b2f2a', '#7b2f2a', rough=0.7), bevel=0.003, group='misc', rot=(0, 0, 0.3))
glathe('nt_clock', [(0.0, 0.0), (0.04, 0.0), (0.045, 0.04), (0.04, 0.08), (0.0, 0.085)], BX + BW / 2 + 0.38, 0.605, IN_Z1 - 0.15, M_NICKEL, steps=12, group='metal')
# the wardrobe in the front corner
WD_X0, WD_X1, WD_Z0, WD_Z1, WD_H = IN_X1 - 0.6, IN_X1 - 0.01, -3.23, -1.98, 2.0
gbox('wd_body', WD_X1 - WD_X0, WD_H - 0.18, WD_Z1 - WD_Z0, (WD_X0 + WD_X1) / 2, 0.1 + (WD_H - 0.18) / 2, (WD_Z0 + WD_Z1) / 2, M_WALNUT, bevel=0.006, group='wood')
gbox('wd_plinth', WD_X1 - WD_X0 + 0.02, 0.1, WD_Z1 - WD_Z0 + 0.04, (WD_X0 + WD_X1) / 2, 0.05, (WD_Z0 + WD_Z1) / 2, M_WALNUT, bevel=0.008, group='wood')
gbox('wd_crown', WD_X1 - WD_X0 + 0.06, 0.08, WD_Z1 - WD_Z0 + 0.1, (WD_X0 + WD_X1) / 2 - 0.02, WD_H - 0.04, (WD_Z0 + WD_Z1) / 2, M_WALNUT, bevel=0.015, segments=2, group='wood')
for k_, (z0, z1) in enumerate(((WD_Z0 + 0.02, (WD_Z0 + WD_Z1) / 2 - 0.004), ((WD_Z0 + WD_Z1) / 2 + 0.004, WD_Z1 - 0.02))):
    x = WD_X0 - 0.012
    st = 0.07
    for nm, (sz_, sy_, zz, yy) in (('s0', (st, WD_H - 0.32, z0 + st / 2, 0.16 + (WD_H - 0.32) / 2)), ('s1', (st, WD_H - 0.32, z1 - st / 2, 0.16 + (WD_H - 0.32) / 2)),
                                   ('r0', (z1 - z0 - 2 * st, st, (z0 + z1) / 2, 0.16 + st / 2)), ('r1', (z1 - z0 - 2 * st, st, (z0 + z1) / 2, WD_H - 0.16 - st / 2)),
                                   ('r2', (z1 - z0 - 2 * st, st, (z0 + z1) / 2, 0.16 + (WD_H - 0.32) * 0.38))):
        gbox('wd_door_%d_%s' % (k_, nm), 0.024, sy_, sz_, x, yy, zz, M_WALNUT, bevel=0.004, group='wood')
    for (ya, yb) in ((0.16 + st, 0.16 + (WD_H - 0.32) * 0.38 - st / 2), (0.16 + (WD_H - 0.32) * 0.38 + st / 2, WD_H - 0.16 - st)):
        gbox('wd_panel_%d_%d' % (k_, int(ya * 100)), 0.014, yb - ya + 0.01, z1 - z0 - 2 * st + 0.01, x + 0.004, (ya + yb) / 2, (z0 + z1) / 2, M_WALNUT, bevel=0.008, segments=2, group='wood')
    hz = z1 - 0.05 if k_ == 0 else z0 + 0.05
    keep('metal', kit.tube('wd_handle_%d' % k_, [V(x - 0.012, 1.0, hz), V(x - 0.04, 1.02, hz), V(x - 0.04, 1.14, hz), V(x - 0.012, 1.16, hz)], 0.007, mat=M_IRON, verts=6, smooth=2))
collide(WD_X0 - 0.05, IN_X1, WD_Z0 - 0.03, WD_Z1 + 0.03, WD_H)
# the blanket chest at the foot of the bed
CH = (BX, BZ0 - 0.3)
gbox('chest_body', 1.0, 0.4, 0.42, CH[0], 0.24, CH[1], M_OAK, bevel=0.006, group='wood')
gbox('chest_lid', 1.04, 0.04, 0.46, CH[0], 0.46, CH[1], M_OAK, bevel=0.008, segments=2, group='wood')
gbox('chest_base', 1.04, 0.05, 0.46, CH[0], 0.025, CH[1], M_OAK, bevel=0.006, group='wood')
for sx in (-1, 1):
    keep('metal', kit.strap('chest_strap_%d' % sx, [V(CH[0] + sx * 0.32, 0.2, CH[1] - 0.212), V(CH[0] + sx * 0.32, 0.482, CH[1] - 0.212), V(CH[0] + sx * 0.32, 0.482, CH[1] + 0.2)], 0.04, 0.004, mat=M_IRON, width_axis=(1, 0, 0)))
    keep('metal', kit.tube('chest_handle_%d' % sx, [V(CH[0] + sx * 0.505, 0.36, CH[1] - 0.08), V(CH[0] + sx * 0.54, 0.33, CH[1] - 0.06), V(CH[0] + sx * 0.54, 0.33, CH[1] + 0.06), V(CH[0] + sx * 0.505, 0.36, CH[1] + 0.08)], 0.008, mat=M_IRON, verts=6, smooth=2))
gbox('chest_hasp', 0.05, 0.1, 0.008, CH[0], 0.41, CH[1] - 0.216, M_IRON, bevel=0.002, group='metal')
collide(CH[0] - 0.52, CH[0] + 0.52, CH[1] - 0.23, CH[1] + 0.23, 0.5)
# a writing desk and a chair under the front window of the bedroom
DK_X0, DK_X1, DK_Z0, DK_Z1, DK_H = WIN_B[1] + 0.12, WIN_B[2] - 0.32, IN_Z0, IN_Z0 + 0.55, 0.75
gbox('desk_top', DK_X1 - DK_X0, 0.03, DK_Z1 - DK_Z0, (DK_X0 + DK_X1) / 2, DK_H - 0.015, (DK_Z0 + DK_Z1) / 2, M_OAK, bevel=0.005, group='wood')
for sx in (-1, 1):
    for sz in (-1, 1):
        gbox('desk_leg_%d_%d' % (sx, sz), 0.045, DK_H - 0.03, 0.045, (DK_X0 + DK_X1) / 2 + sx * ((DK_X1 - DK_X0) / 2 - 0.04), (DK_H - 0.03) / 2, (DK_Z0 + DK_Z1) / 2 + sz * ((DK_Z1 - DK_Z0) / 2 - 0.04), M_OAK, bevel=0.004, group='wood')
gbox('desk_apron', DK_X1 - DK_X0 - 0.08, 0.12, 0.02, (DK_X0 + DK_X1) / 2, DK_H - 0.09, DK_Z1 - 0.04, M_OAK, bevel=0.003, group='wood')
gbox('desk_paper', 0.21, 0.004, 0.297, (DK_X0 + DK_X1) / 2 - 0.1, DK_H + 0.002, (DK_Z0 + DK_Z1) / 2 + 0.05, M_PAPER, bevel=0, group='misc', rot=(0, 0, 0.15))
gcyl('desk_pen', 0.004, 0.14, (DK_X0 + DK_X1) / 2 + 0.05, DK_H + 0.005, (DK_Z0 + DK_Z1) / 2 + 0.05, M_IRON, verts=6, axis='x', group='misc')
glathe('desk_jar', [(0.0, 0.0), (0.035, 0.0), (0.035, 0.11), (0.0, 0.11)], DK_X1 - 0.12, DK_H, DK_Z0 + 0.12, M_STONEWARE, steps=10, group='misc')
collide(DK_X0, DK_X1, DK_Z0, DK_Z1, DK_H)
ladder_chair('desk_chair', (DK_X0 + DK_X1) / 2, DK_Z1 + 0.12, 1)
for o in ALL['chairs'][-11:]:
    pass
# a potted fig in the corner
PT = (PART_X + 0.38, -3.0)
glathe('pot', [(0.0, 0.0), (0.12, 0.0), (0.16, 0.26), (0.175, 0.27), (0.17, 0.3), (0.15, 0.3), (0.0, 0.29)], PT[0], 0, PT[1], M_TERRA, steps=18, group='misc')
gcyl('pot_soil', 0.15, 0.01, PT[0], 0.29, PT[1], M_SOIL, verts=14, group='misc')
leaves = []
for k_ in range(26):
    a = R(0, TAU); h = R(0.45, 1.35); r = 0.08 + 0.2 * (1.35 - h) / 0.9 + R(0, 0.06)
    base = np.array(V(PT[0], 0.3 + h * 0.5, PT[1]))
    tip = np.array(V(PT[0] + r * math.cos(a), 0.3 + h, PT[1] + r * math.sin(a)))
    keep('cloth', kit.tube('fig_stem_%d' % k_, [tuple(base), tuple(tip)], 0.005, mat=M_PINE, verts=4))
    L_, W_ = R(0.14, 0.22), R(0.07, 0.1)
    d = np.array([math.cos(a), math.sin(a), R(-0.3, 0.4)]); d /= np.linalg.norm(d)
    side = np.cross(d, [0, 0, 1.0]); side /= np.linalg.norm(side)
    def leaf_fn(u, v, tip=tip, d=d, side=side, L_=L_, W_=W_):
        w = np.sin(np.clip(u, 0, 1) * math.pi) ** 0.8 * W_ * (v - 0.5) * 2
        droop = -0.25 * (u * L_) ** 2 / L_ - 0.02 * (2 * v - 1) ** 2
        return (tip[0] + d[0] * u * L_ + side[0] * w, tip[1] + d[1] * u * L_ + side[1] * w, tip[2] + d[2] * u * L_ + droop)
    leaves.append(kit.surface('fig_leaf_%d' % k_, leaf_fn, 4, 2, mat=M_LEAF))
keep('leaves', leaves)
collide(PT[0] - 0.18, PT[0] + 0.18, PT[1] - 0.18, PT[1] + 0.18, 1.0)

# ───────────────────────── the ceiling fan (moving part) ─────────────────────────
FAN = (-1.8, 2.42, -0.1)
fan = []
fan.append(kit.lathe('fan_motor', [(0.0, -0.05), (0.06, -0.05), (0.11, -0.02), (0.12, 0.03), (0.08, 0.08), (0.03, 0.1), (0.0, 0.1)], steps=20, mat=M_BRASS, loc=V(*FAN)))
for k_ in range(5):
    a = k_ * TAU / 5
    c, s = math.cos(a), math.sin(a)
    arm = kit.box('fan_arm_%d' % k_, (0.2, 0.03, 0.012), V(FAN[0] + 0.15 * c, FAN[1] - 0.01, FAN[2] + 0.15 * s), rot=(0, 0, -a), mat=M_BRASS, bevel=0.003)
    blade = kit.box('fan_blade_%d' % k_, (0.5, 0.12, 0.01), V(FAN[0] + 0.45 * c, FAN[1] - 0.025, FAN[2] + 0.45 * s), rot=(0.12, 0, -a), mat=M_WALNUT, bevel=0.004, segments=2)
    fan += [arm, blade]
keep('fan', fan)
rod_top = RIDGE_UNDER - (RV + 0.0) - 0.17 * 2 + 0.02
keep('metal', kit.cylinder('fan_rod', 0.012, rod_top - FAN[1] - 0.1, V(FAN[0], (rod_top + FAN[1] + 0.1) / 2, FAN[2]), mat=M_BRASS, verts=8))
keep('metal', kit.cylinder('fan_canopy', 0.05, 0.06, V(FAN[0], rod_top - 0.03, FAN[2]), mat=M_BRASS, verts=12, radius2=0.03))

# ───────────────────────── surfaces ─────────────────────────
for o in kit.export_objects():
    if o.data.uv_layers.active is None:
        kit.uv_tube(o)
woods = [o for g in ('wood', 'boards', 'bedwood', 'chairs', 'firewood') for o in ALL.get(g, [])]
kit.vary(woods, value=0.08, hue=0.03, noise=0.05, scale=0.3, seed=2)
kit.vary(ALL['books'], value=0.12, hue=0.04, noise=0.05, scale=0.2, seed=3)
kit.vary(ALL.get('misc', []), value=0.06, hue=0.02, noise=0.04, scale=0.2, seed=4)
kit.vary(ALL['cloth'], value=0.04, noise=0.05, scale=0.3, seed=5)
kit.vary(ALL['paint'], value=0.03, noise=0.04, scale=0.4, seed=6)
kit.wear(ALL['paint'], amount=0.5, color='#a88a64', rough=0.6, breakup=0.65, scale=0.04)
kit.wear(woods, amount=0.45, lighten=0.22, breakup=0.6)
kit.wear(ALL['iron'] + ALL['metal'], amount=0.5, lighten=0.35, breakup=0.6)
kit.coat(ALL['iron'], lambda P, N: np.clip((kit.noise3(P, 0.06, 3, 9) - 0.6) / 0.15, 0, 1) * 0.5, color='#5c3a26', rough=0.85)
kit.gradient(woods + ALL['paint'], 'z', 0.0, 0.25, color_lo='#cdbfa8', color_hi='#ffffff')       # scuffed low down
kit.detail_only([o for o in kit.export_objects() if any(k in o.name for k in ('pull', 'knob', 'hinge', 'pages_', 'jarlid', 'flower_', 'stem_', 'spoon', 'pothook', 'candle', 'desk_pen', 'nt_book', 'nt_clock', 'm_candle', 'm_clockface', 'fig_stem', 'tool_grip', 'hasp', 'strap', 'mug_handle', 'thermo', 'notch', 'drain', 'spider'))], upto=0)

# ───────────────────────── into the exporter frame, part, anchors, occlusion ─────────────────────────
every = kit.export_objects()
# the room itself (floor, walls, roof) shades the furniture in the bake, but is not exported
room = []
room.append(kit.box('_room_floor', (2 * CW, 2 * CD, 0.04), (0, 0, -0.02)))
for sx in (-1, 1):
    room.append(kit.box('_room_wx%d' % sx, (0.1, 2 * CD, 2.6), (sx * (IN_X1 + 0.05), 0, 1.3)))
for sz in (-1, 1):
    room.append(kit.box('_room_wz%d' % sz, (2 * CW, 0.1, 2.6), (0, sz * (IN_Z1 + 0.05), 1.3)))
room.append(kit.box('_room_breast', (0.45, 2.0, 2.5), (-CW + 0.165 + 0.21, 0, 1.25)))
to_export_frame(kit, every + room)
kit.part('fan', fan, pivot=ex(FAN))
kit.anchor('lamp_table', ex((PL[0], PL[1] + 0.06, PL[2])))
kit.anchor('lamp_floor', ex((FL[0], 1.43, FL[1])))
kit.anchor('lamp_bed', ex((NL[0], 0.95, NL[1])))
kit.anchor('kettle', ex(SP))
kit.anchor('seat_window', ex((-2.95, 1.25, IN_Z0 + 0.32)), yaw=0.0, pitch=0.02, at=[-2.95, IN_Z0 + 0.9])
kit.anchor('seat_sofa', ex((SF_X - 0.05, 1.15, SF_Z)), yaw=math.pi / 2, pitch=-0.1, at=[SF_X - 0.85, SF_Z])
kit.anchor('seat_table', ex((TX - 0.82, 1.2, TZ)), yaw=-math.pi / 2, pitch=-0.15, at=[TX - 0.82, TZ - 0.6])
kit.anchor('bed', ex((BX, 0.95, BZ1 - 0.4)), yaw=0.0, pitch=0.06, at=[BX - 0.7 * 0, BZ0 - 0.5 + 0.05])
kit.anchor('kettle_prompt', ex((scx, 0, SZ0 - 0.5)))

kit.log('cabin interior: %d triangles in %d objects' % (kit.tri_count(), len(kit.export_objects())))
_ex = set(o.name for o in kit.export_objects())
_tc = sorted(((kit.tri_count([o for o in v if o.name in _ex]), k) for k, v in ALL.items() if v), reverse=True)
kit.log('  by group: ' + ', '.join('%s %d' % (k, n) for n, k in _tc[:24]))
_ex = set(o.name for o in kit.export_objects())
baked, dirty = join_for_bake(kit, kit.export_objects(), [o for o in woods + ALL['paint'] if o.name in _ex])
if '--noao' in sys.argv:
    pass
elif FASTAO:
    kit.bake_ao(baked + room, distance=0.45, samples=8, refine=0.0, spacing=0.05)
else:
    kit.bake_ao(baked + room, distance=0.5, samples=16, refine=0.05, spacing=0.035)
for o in room:
    kit.delete(o)
if '--noao' not in sys.argv:
    kit.dirt(dirty, amount=0.4)

meta = dict(kind='interior', boxes=BOXES, lamps=['lamp_table', 'lamp_floor', 'lamp_bed'], stove=[SX0, SX1, SZ0, SZ1, SH], kettle=[KX, SH, KZ])
stats = kit.export_bpk('cabin_interior', lods=[(0.4, 9), (0.15, 22)], meta=meta, ao=False, pos_step=0.0003)

if '--no-preview' not in sys.argv:
    views = (('in_kitchen', 20, 35), ('in_living', 250, 40), ('in_bed', 150, 45))
    kit.preview('cabin_interior', views=('top', ('hero2', 200, 35)) if QUICK else ('top', ('hero2', 200, 35), ('back2', 20, 35)), extra=() if QUICK else ('ao',), size=(800, 560), samples=10 if QUICK else 16, ground=0.0,
                closeups=None if QUICK else {'kitchen': (ex((-2.9, 1.0, 2.9)), 1.6, 10, 15), 'stove': (ex((-1.66, 0.8, 2.9)), 0.8, 10, 20), 'sofa': (ex((-2.0, 0.6, -0.1)), 1.6, 290, 20),
                                             'bed': (ex((3.4, 0.6, 2.2)), 1.5, 170, 30), 'shelf': (ex((1.6, 1.0, -2.65)), 1.1, 270, 5), 'fire': (ex((-4.4, 0.8, 0.0)), 1.4, 270, 15)})
