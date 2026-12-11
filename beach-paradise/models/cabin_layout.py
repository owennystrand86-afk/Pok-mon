"""Shared measures of the log cabin (models/cabin.py, models/cabin_interior.py, models/cabin_bits.py).

Everything here is in the GAME's cabin frame (src/52-cabin.js): x across the cabin (the fireplace wall at -x, the
bedroom at +x), y up from the floor, z from the porch (-z, facing the sea) to the back (+z). The scripts build in
that frame inside Blender (Blender X = game x, Y = game z, Z = up) and mirror the finished model across X just
before export (to_export_frame), which turns it into the exporter's convention (front towards -Y, left at +X),
so the game gets back exactly these numbers.
"""
import math
from mathutils import Matrix

CW, CD, CWALL, CPORCH = 5.0, 3.5, 2.6, 6.0         # half width and half depth of the log walls (centre lines), eave wall height, porch edge
LOG_W, LOG_H = 0.165, 0.128                          # half width (wall thickness / 2) and half height of a log
COURSE = 0.28                                        # one course of logs, per wall
Y_FB0, Y_S0 = 0.02, -0.12                            # centre of the lowest log of the front/back walls and of the side walls
SLOPE = 0.70                                         # main roof: 35 degrees
SEAT_Y = 2.64                                        # rafters sit on the eave plates here (bottom edge of the rafters at |z| = CD)
RAFTER = 0.20                                        # rafter depth (square to the slope)
RV = RAFTER / math.cos(math.atan(SLOPE))             # ... measured vertically
SHEATH = 0.024                                       # roof boards
EAVE_Z = CD + 0.62                                   # back eave (rafter tails)
GABLE_X = CW + 0.55                                  # gable overhang (barge rafters)
PORCH_SLOPE = 0.20                                   # the porch roof, a lower pitch from the front wall plate
PORCH_EAVE = CPORCH + 0.32
PORCH_RAFTER = 0.15
POST_Z = -(CPORCH - 0.2)                             # porch posts and beam
POST_X = (-4.85, -1.6, 1.6, 4.85)
STAIR_HW, STAIR_RUN = 1.25, 0.33                     # stairs down from the porch: half width, run per step
STAIR_DROP, STAIR_N = 1.09, 7                        # designed for this drop (floor to ground in front); the game scales it


def rafter_bottom(z):
    """height of the underside of the main rafters at z"""
    return SEAT_Y + (CD - abs(z)) * SLOPE


def roof_under(z):
    """height of the underside of the roof boards (= top of the rafters); the porch roof in front of the front wall"""
    if z < -CD:
        return SEAT_Y + RV - (-CD - z) * PORCH_SLOPE
    return SEAT_Y + RV + (CD - abs(z)) * SLOPE


RIDGE_UNDER = roof_under(0.0)                        # 5.334: the game's "inside the cabin" test uses roof_under

# openings in the log walls: (wall, a0, a1, y0, y1) along x for the front/back walls, along z for the side walls
WIN_A = ('front', -4.45, -1.45, 0.80, 2.15)
DOOR = ('front', -0.70, 0.40, 0.00, 2.18)
WIN_B = ('front', 2.50, 4.30, 0.85, 2.10)
WIN_C = ('back', -3.70, -2.30, 1.05, 1.95)
BACKDOOR = ('back', -1.15, -0.15, 0.00, 2.18)
WIN_D = ('right', -1.20, 0.60, 0.90, 2.00)
FIREBOX = ('left', -0.55, 0.55, -0.30, 0.98)
OPENINGS = [WIN_A, DOOR, WIN_B, WIN_C, BACKDOOR, WIN_D, FIREBOX]
WINDOWS = {'a': WIN_A, 'b': WIN_B, 'c': WIN_C, 'd': WIN_D}

PART_X = 1.8                                         # the plank partition between the living room and the bedroom
PART_DOOR = (-0.55, 0.55, 2.12)

FIRE = (-4.98, 0.0)                                  # the fire on the hearth inside the firebox (x, z)


def to_export_frame(kit, objs):
    """Mirror the finished objects across X (game frame -> exporter frame). Call before kit.part / kit.anchor;
    give parts and anchors positions through ex()."""
    M = Matrix.Scale(-1, 4, (1, 0, 0))
    for o in objs:
        o.matrix_world = M @ o.matrix_world


def ex(p):
    """a game-frame point (x, y, z) as a Blender point in the exporter frame"""
    x, y, z = p
    return (-x, z, y)


def join_for_bake(kit, objs, dirty=(), soft=None):
    """Join the model's many small objects into a few (one per moving part, detail level and whether they get
    dirt), so the occlusion bake runs a handful of Cycles sessions instead of one per object (it bakes every
    object on its own, re-reading the whole scene each time). Returns (joined objects, those that get dirt)."""
    dirty = set(o.name for o in dirty); want_soft = soft is not None; soft = set(o.name for o in (soft or ()))
    groups = {}
    for o in objs:
        if o.type != 'MESH' or not len(o.data.polygons):
            continue
        key = (o.parent.name if o.parent else '', int(o.get('bpk_lod_max', -1)), o.name in dirty, o.name in soft)
        groups.setdefault(key, []).append(o)
    out, dirt, softs = [], [], []
    for i, ((par, lod, d, sf), L) in enumerate(sorted(groups.items(), key=lambda kv: str(kv[0]))):
        j = kit.join(L, 'j%02d_%s' % (i, par or 'static')) if len(L) > 1 else L[0]
        out.append(j)
        if d:
            dirt.append(j)
        if sf:
            softs.append(j)
    return (out, dirt, softs) if want_soft else (out, dirt)


def soften_ao(kit, objs, k=0.35):
    """keep only k of the baked occlusion (leafy clumps shade themselves black otherwise)"""
    import numpy as np
    for o in objs:
        me = o.data; a = kit._get_layer(me, 'bpk_ao')
        if a is None:
            continue
        a = np.array(a, dtype=np.float32).reshape(-1, 4)
        a[:, :3] = 1 - (1 - a[:, :3]) * k
        kit._set_layer(me, 'bpk_ao', a)
