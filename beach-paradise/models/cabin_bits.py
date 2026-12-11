"""Loose pieces of the log cabin (src/52-cabin.js, src/89-destruction.js): stepping stones, and the wreckage the
tsunami leaves when it smashes the cabin.

Every piece is its own moving part with its pivot in its middle, so the game takes each one alone with
assetGeometry('cabin_bits', { node }) and throws it about:
  'stone'        a flat stepping stone (origin on its underside)
  'deb_log'      a wall log broken off at one end, splinters and a saddle notch at the other
  'deb_logs'     two logs still held together by their chinking
  'deb_planks'   floorboards still nailed to a joist
  'deb_rafter'   a rafter with roof boards hanging off it
  'deb_roof'     a crumpled sheet of the green standing-seam steel
  'deb_door'     the red plank door torn off its hinges
  'deb_sash'     a window casement, its glass gone
  'deb_sofa'     the sofa, soaked
  'deb_mattress' the mattress with the quilt still on it
  'deb_table'    the kitchen table
  'deb_chair'    a ladder-back chair
  'deb_cabinet'  a kitchen base cabinet
meta.pieces: {name: {size: [x, y, z], float: bool}} (game axes, metres).

    /opt/bl/venv/bin/python models/cabin_bits.py [--quick | --no-preview]  -> models/out/cabin_bits.bpk
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpkit as kit
import numpy as np

kit.reset()
rng = np.random.default_rng(77)
R = lambda a, b: float(rng.uniform(a, b))
TAU = 2 * math.pi

M_LOG = kit.material('log', '#a7835a', rough=0.78, detail='wood', detail_strength=0.85, detail_scale=1.4)
M_LOGEND = kit.material('log_end', '#c4a47a', rough=0.85, detail='grunge', detail_strength=0.6)
M_CHINK = kit.material('chinking', '#cbc3b0', rough=0.95, detail='grunge', detail_strength=0.6)
M_STONE = kit.material('fieldstone', '#8e887e', rough=0.9, detail='grunge', detail_strength=0.8, detail_scale=0.7)
M_TIMBER = kit.material('timber', '#8d6a45', rough=0.72, detail='wood', detail_strength=0.8)
M_FLOOR = kit.material('floorboard', '#9a6c42', rough=0.55, detail='wood', detail_strength=0.7)
M_ROOF = kit.paint('roof_steel', '#2f4b3c', gloss=0.45, double_sided=True)
M_DOOR = kit.paint('door_red', '#7b2d22', gloss=0.4, detail='wood', detail_strength=0.45)
M_TRIM = kit.paint('trim_cream', '#e4dac3', gloss=0.35, detail='wood', detail_strength=0.35)
M_IRON = kit.lib('cast_iron', 'black_iron', rough=0.62)
M_SOFA = kit.fabric('sofa_fabric', '#4c5b6b')
M_LINEN = kit.fabric('linen', '#d9d2c4')
M_QUILT = kit.fabric('quilt', '#2f5d66')
M_PINE = kit.lib('pine', 'in_pine', rough=0.6)
M_OAK = kit.lib('oak', 'in_oak', rough=0.55)
M_SAGE = kit.paint('cabinet_sage', '#6c8574', gloss=0.35)
M_BLOCK = kit.material('butcher_block', '#b8875a', rough=0.45, detail='wood', detail_strength=0.8)
M_RUSH = kit.material('rush', '#b99a62', rough=0.9, detail='weave', detail_strength=1.0, detail_scale=0.5)

PIECES = {}
def piece(name, objs, floats=True):
    lo, hi = kit.bounds(objs)
    c = (lo + hi) / 2
    if name == 'stone':
        c[2] = lo[2]
    # lay each piece out on its own spot for the previews; the pivot is its middle
    PIECES[name] = dict(objs=objs, centre=c, size=[round(float(hi[0] - lo[0]), 3), round(float(hi[2] - lo[2]), 3), round(float(hi[1] - lo[1]), 3)], float=floats)

def log_piece(name, L, r=0.16, y=0.0, z=0.0, broken=True, seed=0):
    rr = np.random.default_rng(seed)
    n, k = 14, max(3, int(L / 0.4))
    verts = []
    for i in range(k + 1):
        t = i / k
        for j in range(n):
            th = j * TAU / n
            rad = r * (1 + 0.03 * math.sin(2 * th + seed) + 0.02 * math.sin(t * 7 + seed))
            x = -L / 2 + L * t
            if broken and i == k:
                x += rr.uniform(-0.05, 0.25)              # a ragged break
            verts.append((x, y + math.cos(th) * rad, z + math.sin(th) * rad * 0.8))
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)]
    faces.append(tuple(range(n - 1, -1, -1)))
    if broken:
        tip = len(verts); verts.append((L / 2 + 0.3, y + rr.uniform(-0.03, 0.03), z))
        faces += [((k * n) + j, (k * n) + (j + 1) % n, tip) for j in range(n)]
    else:
        faces.append(tuple(range(k * n, k * n + n)))
    o = kit.mesh_object(name, verts, faces, M_LOG)
    o.data.materials.append(M_LOGEND)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
        if len(p.vertices) != 4:
            p.material_index = 1
    kit.fix_normals(o)
    kit.uv_box(o, grain='x')
    return o

# stepping stone: a flat irregular slab
st = kit.cylinder('stone_slab', 0.38, 0.12, (0, 0, 0.06), mat=M_STONE, verts=11, bevel=0.03, segments=2)
def _stone_shape(P):
    th = np.arctan2(P[:, 1], P[:, 0])
    return P * np.c_[1 + 0.08 * np.sin(th * 3), 0.9 + 0.08 * np.cos(th * 2), np.ones(len(P))]
kit.deform(st, _stone_shape)
kit.uv_box(st)
piece('stone', [st], floats=False)

objs = [log_piece('dl_log', 2.8, seed=1)]
piece('deb_log', objs)
a = log_piece('dl2_a', 2.2, y=0.0, z=0.0, seed=2); b = log_piece('dl2_b', 2.0, y=0.0, z=0.27, seed=3)
c = kit.box('dl2_chink', (1.9, 0.2, 0.08), (0.0, 0.0, 0.135), mat=M_CHINK, bevel=0.01)
kit.uv_box(c)
piece('deb_logs', [a, b, c])
pl = [kit.box('dp_joist', (0.05, 1.4, 0.18), (0.0, 0.0, -0.11), mat=M_TIMBER, bevel=0.004)]
for i in range(5):
    pl.append(kit.box('dp_plank_%d' % i, (0.158, R(1.2, 1.9), 0.032), (-0.32 + i * 0.162, R(-0.2, 0.2), 0.0), mat=M_FLOOR, bevel=0.003))
kit.uv_tube(pl)
piece('deb_planks', pl)
rf = [kit.box('dr_rafter', (0.065, 3.0, 0.2), (0.0, 0.0, 0.0), mat=M_TIMBER, bevel=0.005)]
for i in range(6):
    rf.append(kit.box('dr_board_%d' % i, (R(0.8, 1.6), 0.14, 0.024), (R(-0.3, 0.3), -1.2 + i * 0.32 + R(-0.05, 0.05), 0.112), rot=(0, 0, R(-0.15, 0.15)), mat=M_TIMBER, bevel=0.003))
kit.uv_tube(rf)
piece('deb_rafter', rf)
def crumple(u, v):
    x = (u - 0.5) * 2.4; y = (v - 0.5) * 1.6
    seam = 0.035 * np.exp(-((np.mod(x + 1.2, 0.42) - 0.21) / 0.025) ** 2)     # the standing seams
    z = 0.12 * np.sin(u * 7 + v * 3) * np.sin(v * 4) + 1.0 * np.clip(u - 0.6, 0, 1) ** 2 + seam
    return (x, y, z)
sheet = kit.surface('drf_sheet', crumple, 72, 10, mat=M_ROOF, thickness=0.004)
piece('deb_roof', [sheet])
dd = []
for i in range(6):
    dd.append(kit.box('dd_board_%d' % i, (0.165, 0.045, 2.13 - (0.3 if i == 5 else 0)), (-0.42 + i * 0.168, 0, -(0.15 if i == 5 else 0)), mat=M_DOOR, bevel=0.006))
for z in (-0.75, 0.0, 0.75):
    dd.append(kit.box('dd_ledge_%d' % int(z * 10), (0.9, 0.03, 0.15), (0, 0.037, z), mat=M_DOOR, bevel=0.006))
dd.append(kit.strap('dd_strap', [(0.45, -0.026, 0.7), (-0.2, -0.026, 0.7)], [0.05, 0.03], 0.005, mat=M_IRON, width_axis=(0, 0, 1)))
kit.uv_tube(dd)
piece('deb_door', dd)
sa = []
for nm, (sx, sz, x, z) in (('a', (0.055, 1.25, -0.35, 0)), ('b', (0.055, 1.25, 0.35, 0)), ('c', (0.65, 0.065, 0, 0.6)), ('d', (0.65, 0.09, 0, -0.6)), ('m', (0.022, 1.1, 0, 0)), ('n', (0.65, 0.022, 0, 0.2)), ('o', (0.65, 0.022, 0, -0.2))):
    sa.append(kit.box('ds_%s' % nm, (sx, 0.045, sz), (x, 0, z), mat=M_TRIM, bevel=0.004))
kit.uv_tube(sa)
piece('deb_sash', sa)
sf = [kit.box('dsf_base', (2.0, 0.8, 0.3), (0, 0, 0.0), mat=M_SOFA, bevel=0.06, segments=3),
      kit.box('dsf_back', (2.0, 0.22, 0.5), (0, 0.32, 0.35), rot=(0.25, 0, 0), mat=M_SOFA, bevel=0.06, segments=3)]
for sx in (-1, 1):
    sf.append(kit.box('dsf_arm_%d' % sx, (0.2, 0.8, 0.5), (sx * 0.95, 0, 0.15), mat=M_SOFA, bevel=0.06, segments=3))
kit.uv_box(sf)
piece('deb_sofa', sf)
mt = [kit.box('dm_mattress', (1.5, 1.95, 0.2), (0, 0, 0), mat=M_LINEN, bevel=0.05, segments=3)]
def quilt(u, v):
    x = (u - 0.5) * 1.7; y = (v - 0.5) * 1.7
    z = 0.12 - 0.5 * np.clip(np.abs(x) - 0.75, 0, 1) + 0.02 * np.sin(u * 13 + v * 5)
    return (x, y + 0.1, z)
mt.append(kit.surface('dm_quilt', quilt, 14, 10, mat=M_QUILT, thickness=0.02))
kit.uv_box(mt[0])
piece('deb_mattress', mt)
tb = []
for i in range(4):
    tb.append(kit.box('dt_plank_%d' % i, (1.06, 0.196, 0.045), (0, -0.3 + i * 0.2, 0.36), mat=M_PINE, bevel=0.004))
for sx in (-1, 1):
    for sy in (-1, 1):
        if sx == 1 and sy == 1:
            tb.append(kit.cylinder('dt_leg_broken', 0.03, 0.3, (0.5, 0.32, 0.18), mat=M_PINE, verts=10))
        else:
            tb.append(kit.cylinder('dt_leg_%d_%d' % (sx, sy), 0.03, 0.71, (sx * 0.5, sy * 0.32, 0.0), mat=M_PINE, verts=10))
kit.uv_tube(tb)
piece('deb_table', tb)
ch = []
for sx in (-1, 1):
    for sy in (-1, 1):
        h = 1.02 if sy > 0 else 0.44
        ch.append(kit.cylinder('dc_post_%d_%d' % (sx, sy), 0.017, h, (sx * 0.2, sy * 0.2, h / 2 - 0.4), mat=M_OAK, verts=8))
ch.append(kit.box('dc_seat', (0.42, 0.42, 0.04), (0, 0, 0.03), mat=M_RUSH, bevel=0.015))
for k in range(3):
    ch.append(kit.box('dc_slat_%d' % k, (0.38, 0.018, 0.07), (0, 0.2, 0.22 + k * 0.15), mat=M_OAK, bevel=0.005))
kit.uv_tube(ch)
piece('deb_chair', ch)
cb = [kit.box('dcb_body', (0.9, 0.6, 0.76), (0, 0, 0), mat=M_SAGE, bevel=0.006),
      kit.box('dcb_top', (0.95, 0.64, 0.045), (0, -0.02, 0.4), mat=M_BLOCK, bevel=0.004)]
for i in range(2):
    cb.append(kit.box('dcb_door_%d' % i, (0.43, 0.02, 0.55), (-0.22 + i * 0.44, -0.31, -0.05), mat=M_SAGE, bevel=0.006, segments=2))
kit.uv_tube(cb)
piece('deb_cabinet', cb, floats=False)

# lay the pieces out in a row (each round its own middle), so that they do not shade each other in the bake
x = 0.0
for name, p in PIECES.items():
    w = p['size'][0]
    x += w / 2
    for o in p['objs']:
        o.location = (o.location[0] - p['centre'][0] + x, o.location[1] - p['centre'][1], o.location[2] - p['centre'][2])
    p['x'] = x
    x += w / 2 + 0.4
alls = [o for p in PIECES.values() for o in p['objs']]
kit.vary(alls, value=0.08, hue=0.03, noise=0.06, scale=0.3, seed=3)
wreck = [o for o in alls if o not in PIECES['stone']['objs']]
kit.tint(wreck, '#c9c2b6')                         # the wreckage is soaked and muddy
kit.gradient(wreck, 'z', -0.3, 0.3, color_lo='#9c907c', color_hi='#ffffff')
kit.gradient(PIECES['stone']['objs'], 'z', 0.0, 0.1, color_lo='#b5ad9c', color_hi='#ffffff')   # damp where it beds in the sand
kit.bake_ao(alls, distance=0.3, samples=8, refine=0.0, spacing=0.03)
# each piece is a part with its pivot in its middle
meta = {}
for name, p in PIECES.items():
    kit.part(name, p['objs'], pivot=(p['x'], 0.0, 0.0))
    meta[name] = dict(size=p['size'], float=p['float'])
stats = kit.export_bpk('cabin_bits', lods=[(0.35, 18)], meta=dict(kind='pieces', pieces=meta), ao=False)
if '--no-preview' not in sys.argv:
    kit.preview('cabin_bits', views=(('row', 180, 35),), size=(1200, 400), samples=8)
