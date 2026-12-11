"""The far end of the drain pump's lay-flat hose (src/52c-pump.js): the female cam-lock coupling the water comes out
of, the same as the one locked on to the pump (models/pump.py builds both), with a short piece of hose for when
the end is carried in the hand.

In the game: origin at the mouth of the coupling, the mouth (where the water leaves) faces -Z, the hose runs back
along +Z. The coupling's shank ends 0.105 m behind the mouth (anchor 'hose': the laid hose of the game joins
there, forward = the way the water flows). Part 'stub': 0.5 m of hose curving down from the shank, only for the
first-person view: hide it where the game draws the hose itself.

    /opt/bl/venv/bin/python models/hose_end.py        -> models/out/hose_end.bpk, build/preview/hose_end_*.png
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpkit as kit
import numpy as np
from mathutils import Matrix
from pump import coupling, HOSE_R, HOSE_BLUE

kit.reset()
alu = kit.lib('aluminium', 'pump_alu', rough=0.45)
steel = kit.lib('steel', 'pump_steel', rough=0.45)
hose = kit.material('layflat', HOSE_BLUE, rough=0.55, detail='weave', detail_strength=0.8, detail_scale=0.45)

cpl = coupling('end', Matrix.Rotation(math.radians(-90), 4, 'X'), (alu, steel, hose))     # local +Z (mouth -> shank) to +Y
kit.uv_box([o for o in cpl if 'ear' in o.name or 'screw' in o.name or 'pin' in o.name or o.name.endswith('_clamp')])
kit.uv_tube([o for o in cpl if o.name.endswith('_body') or o.name.endswith('_sleeve')], 'auto')

# the piece of hose for the hand: round by the coupling, going flat as it hangs away
stub = kit.tube('stub', [(0, 0.100, 0), (0, 0.17, -0.004), (0, 0.26, -0.03), (0, 0.36, -0.09), (0, 0.44, -0.18), (0, 0.50, -0.30)],
                [HOSE_R, HOSE_R, HOSE_R * 0.95, HOSE_R * 0.9, HOSE_R * 0.85, HOSE_R * 0.8], mat=hose, verts=12, smooth=3)
p_stub = kit.part('stub', [stub], pivot=(0, 0.1, 0))

alu_bits = [o for o in cpl if o.name.endswith('_body') or 'lever' in o.name or 'ear' in o.name]
kit.vary(alu_bits, value=0.05, noise=0.08, scale=0.02, seed=15)
kit.coat(alu_bits, lambda P, N: np.clip((kit.noise3(P, 0.01, 3, 16) - 0.45) / 0.3, 0, 1) * 0.45, color='#8b8b86', rough=0.7, metal=0.6)
kit.coat(alu_bits, lambda P, N: np.clip((0.012 - P[:, 1]) / 0.012, 0, 1) * np.clip((kit.noise3(P, 0.006, 2, 18) - 0.3) / 0.4, 0, 1) * 0.6, color='#a08d6b', rough=0.9, metal=0.0)   # sand in the mouth
kit.coat([o for o in cpl if o.name.endswith('_sleeve')] + [stub], lambda P, N: np.clip((kit.noise3(P, 0.03, 3, 17) - 0.4) / 0.4, 0, 1) * 0.4, color='#5f7590', rough=0.7)
kit.detail_only([o for o in cpl if 'pin' in o.name or 'ring' in o.name or 'screw' in o.name], upto=0)

kit.bake_ao(distance=0.04)
kit.dirt(cpl, amount=0.5, color='#4a3e30', rough=0.2)

kit.anchor('hose', (0, 0.105, 0))
kit.export_bpk('hose_end', lods=[(0.4, 6)], meta=dict(kind='prop', shank=0.105, hose_r=HOSE_R))

if '--no-preview' not in sys.argv:
    kit.preview('hose_end', views=('hero', 'side'), ground=-0.32, closeups={'mouth': ((0, 0.03, 0), 0.07, -30, 20)})
