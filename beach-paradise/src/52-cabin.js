
// ───────────────────── 29. The log cabin ─────────────────────
// A hand-built log cabin on a fieldstone foundation behind the beach, facing the sunset. You start inside it.
// The building and everything in it are Blender models (models/cabin.py, cabin_interior.py, and cabin_bits.py for
// the stepping stones and the wreckage); this file sets them down, swings the doors and windows, lights the lamps
// and the fire, and gives walls, floors and furniture their colliders. Without the asset pack a plain cabin of
// boxes stands in, with all the same behaviour.
// Local space: x to the right, z toward the back (the porch and the sea are at -z), y up from the floor.
const CW = 5.0, CD = 3.5, CWALL = 2.6, CPORCH = 6.0;
// the underside of the roof boards is y = CROOF - CSLOPE * |z| (models/cabin_layout.py); the porch roof's eave
const CROOF = 5.334, CSLOPE = 0.70, CRIDGE = CROOF, CPEAVE = CPORCH + 0.32;
const CABIN = {
  x: 0, z: 0, yaw: 0, floor: 0, group: null, fireOn: false, lampsOn: 0, dayFill: 0.25, inside: false, spawn: null,
  tea: 0, fan: null, fanA: 0, flames: null, sleepT: -1, sleepTo: 0, model: null, interior: null, bulbs: [],
  uniforms: { uLamps: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uLampCol: { value: [0, 1, 2, 3].map(() => new THREE.Vector3()) }, uCabinInv: { value: new THREE.Matrix4().makeTranslation(1e5, 0, 0) }, uDoorOpen: { value: 1 }, uLampFill: { value: new THREE.Vector3() } },
};
// where things are when the models do not say (the same numbers the models are built to)
const CABIN_PLAN = {
  windows: [
    { id: 'a', wall: 'front', rect: [-4.45, -1.45, 0.80, 2.15] }, { id: 'b', wall: 'front', rect: [2.5, 4.3, 0.85, 2.1] },
    { id: 'c', wall: 'back', rect: [-3.7, -2.3, 1.05, 1.95] }, { id: 'd', wall: 'right', rect: [-1.2, 0.6, 0.9, 2.0] },
  ],
  door: { rect: [-0.7, 0.4, 0, 2.18], sign: -1, open: 1.55 },
  stairs: { drop: 1.09, n: 7, run: 0.33, hw: 1.25 },
  chimney: [-6.4, -5.17, -0.91, 0.91, 6.3], breast: [-4.9, -4.415, -1.0, 1.0, 2.55], hearth: [-4.9, -3.795, -1.14, 1.14, 0.17],
  woodpile: [-5.92, -5.32, 1.15, 2.75, 0.0], chairs: [[-3.1, -4.85, 0.12], [-1.7, -4.85, -0.1]], table: [-2.4, -4.6],
  porch_posts: [[-4.85, -1.6, 1.6, 4.85], -5.8],
  // furniture colliders [x0, x1, z0, z1, top]
  boxes: [[-4.75, -1.35, 2.85, 3.5, 0.95], [-0.95, 0.25, 1.63, 2.47, 0.8], [-1.8, -0.85, -1.2, 1.0, 0.7], [-3.2, -2.6, -0.6, 0.4, 0.45],
    [1.39, 1.75, -3.25, -2.05, 1.95], [-4.4, -1.5, -3.5, -2.85, 0.5], [2.5, 4.3, 1.25, 3.5, 0.65], [1.95, 2.45, 2.95, 3.5, 0.55],
    [4.35, 4.9, 2.95, 3.5, 0.55], [4.33, 5.0, -3.25, -1.95, 2.0]],
  lamps: [[-0.35, 1.62, 2.05], [-1.0, 1.4, -1.55], [2.2, 0.95, 3.2]], fireLight: [-4.57, 0.5, 0], fire: [-4.98, 0.17, 0],
  kettle: [-1.62, 1.0, 3.03], kettlePrompt: [-1.67, 2.12],
  seats: {
    window: { eye: [-2.95, 1.25, -2.85], at: [-2.95, -2.6], yaw: 0, pitch: 0.02 },
    sofa: { eye: [-1.4, 1.15, -0.1], at: [-2.2, -0.1], yaw: Math.PI / 2, pitch: -0.1 },
    table: { eye: [-1.17, 1.2, 2.05], at: [-1.17, 1.45], yaw: -Math.PI / 2, pitch: -0.15 },
    bed: { eye: [3.4, 0.95, 3.0], at: [3.4, 0.9], yaw: 0, pitch: 0.06 },
  },
};
const WALLS = []; // solid boxes: { x, z, hx, hz, rot, y0, y1 }
function cabinToWorld(x, y, z) {
  const c = Math.cos(CABIN.yaw), s = Math.sin(CABIN.yaw);
  return { x: CABIN.x + x * c + z * s, y: CABIN.floor + y, z: CABIN.z - x * s + z * c };
}
function worldToCabin(x, z) {
  const dx = x - CABIN.x, dz = z - CABIN.z, c = Math.cos(CABIN.yaw), s = Math.sin(CABIN.yaw);
  return { x: dx * c - dz * s, z: dx * s + dz * c };
}
function insideCabin(x, y, z) {
  if (!CABIN.group || CABIN.destroyed) return false;
  const l = worldToCabin(x, z);
  return Math.abs(l.x) < CW && Math.abs(l.z) < CD && y > CABIN.floor - 0.3 && y < CABIN.floor + CROOF - CSLOPE * Math.abs(l.z) + 0.1;
}
// choose a level-ish spot a little behind the arrival beach, clear of the trail and the river
function cabinSite() {
  const F = LAYOUT.F;
  let best = null;
  for (let fw = -22; fw >= -40; fw -= 2) for (let rt = -10; rt <= 16; rt += 2) {
    const p = LAYOUT.at(fw, rt);
    if (nearTrail(p.x, p.z, 9) || nearStream(p.x, p.z, 14)) continue;
    let lo = 1e9, hi = -1e9;
    CABIN.yaw = SPAWN.yaw; CABIN.x = p.x; CABIN.z = p.z; CABIN.floor = 0;
    for (let z = -CPORCH - 2; z <= CD; z += 1.5) for (let x = -CW; x <= CW; x += 1.5) { const w = cabinToWorld(x, 0, z), h = groundHeight(w.x, w.z); lo = Math.min(lo, h); hi = Math.max(hi, h); }
    if (lo < 1.9) continue;
    const score = (hi - lo) * 1.5 + Math.abs(fw + 26) * 0.12 + Math.abs(rt - 4) * 0.05;
    if (!best || score < best.score) best = { p, hi, lo, score };
  }
  if (!best) { const p = LAYOUT.at(-26, 4); best = { p, hi: groundHeight(p.x, p.z) + 0.5 }; }
  CABIN.x = best.p.x; CABIN.z = best.p.z; CABIN.yaw = SPAWN.yaw; CABIN.floor = best.hi + 0.65;
  const c = cabinToWorld(0, 0, -1); EXCLUDE.push({ x: c.x, z: c.z, r: 10 });
  const st = cabinToWorld(0, 0, -CPORCH - 2); EXCLUDE.push({ x: st.x, z: st.z, r: 4 }); { const dk = cabinToWorld(1, 0, CD + 6.5); EXCLUDE.push({ x: dk.x, z: dk.z, r: 16 }); const dk2 = cabinToWorld(8.5, 0, CD + 4.5); EXCLUDE.push({ x: dk2.x, z: dk2.z, r: 3 }); }
  const sp = cabinToWorld(-2.6, 0, -1.45);
  CABIN.spawn = { x: sp.x, z: sp.z, yaw: SPAWN.yaw };
}

const CABIN_HEAD = /* glsl */`
uniform vec4 uLamps[4]; uniform vec3 uLampFill; uniform vec3 uLampCol[4]; uniform mat4 uCabinInv; uniform float uDoorOpen;
// inside the room: within the walls and under the roof boards
float cabinInside(vec3 wp){ vec3 l = (uCabinInv * vec4(wp, 1.0)).xyz; return step(abs(l.x), 4.98) * step(abs(l.z), 3.48) * step(-0.1, l.y) * step(l.y, 5.334 - 0.70 * abs(l.z) + 0.05); }
float cRect(vec2 q, vec4 r){ return step(r.x, q.x) * step(q.x, r.y) * step(r.z, q.y) * step(q.y, r.w); }
// does sunlight reach this point inside the cabin? only through the windows and the open door
float cabinSunVis(vec3 wp){
  vec3 p = (uCabinInv * vec4(wp, 1.0)).xyz, d = normalize((uCabinInv * vec4(uSunDir, 0.0)).xyz);
  if (d.y <= 0.0) return 0.0;
  float tx = abs(d.x) > 1e-4 ? (sign(d.x) * 5.0 - p.x) / d.x : 1e9;
  float tz = abs(d.z) > 1e-4 ? (sign(d.z) * 3.5 - p.z) / d.z : 1e9;
  float t = min(tx, tz); vec3 e = p + d * t;
  if (e.y > 2.6) return 0.0;
  float v = 0.0;
  if (tz < tx) {
    if (d.z < 0.0) {
      v = max(cRect(e.xy, vec4(-4.45, -1.45, 0.8, 2.15)) * (1.0 - step(abs(e.x + 3.95), 0.03)) * (1.0 - step(abs(e.x + 2.95), 0.03)) * (1.0 - step(abs(e.x + 1.95), 0.03)),
              max(cRect(e.xy, vec4(-0.7, 0.4, -0.1, 2.18)) * uDoorOpen, cRect(e.xy, vec4(2.5, 4.3, 0.85, 2.1)) * (1.0 - step(abs(e.x - 3.4), 0.03))));
      // the porch roof shades the front of the cabin unless the sun is low
      float t2 = (-6.32 - p.z) / d.z; vec3 e2 = p + d * t2;
      if (e2.y > 2.25 && abs(e2.x) < 5.5) v = 0.0;
    } else v = cRect(e.xy, vec4(-3.7, -2.3, 1.05, 1.95)) * (1.0 - step(abs(e.x + 3.0), 0.03));
  } else if (d.x > 0.0) v = cRect(e.zy, vec4(-1.2, 0.6, 0.9, 2.0)) * (1.0 - step(abs(e.z + 0.3), 0.03));
  return v;
}
`;
const CABIN_LIGHT = /* glsl */`
{ vec3 lampL = vec3(0.0);
  for (int i = 0; i < 4; i++) { vec3 d = uLamps[i].xyz - vWPos; lampL += uLampCol[i] * uLamps[i].w / (1.0 + dot(d, d) * 0.75); }
  float ins = cabinInside(vWPos);
  // the lamps and the fire, and the warm light they bounce round the room
  outgoingLight += diffuseColor.rgb * (lampL * mix(0.25, 1.0, ins) + uLampFill * ins); }
`;
// indoors the sky only gets in through the windows, and the sun only where it shines through them
const CABIN_SHADE = /* glsl */`
#include <aomap_fragment>
if (cabinInside(vWPos) > 0.5) {
  float sv = cabinSunVis(vWPos);
  reflectedLight.directDiffuse *= sv; reflectedLight.directSpecular *= sv;
  reflectedLight.indirectDiffuse *= 0.72; reflectedLight.indirectSpecular *= 0.45;
}
`;
const cabinShader = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <aomap_fragment>', CABIN_SHADE); };
function cabinMat(key, o = {}) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: o.rough ?? 0.85, metalness: o.metal || 0, map: o.map || null, side: o.side || THREE.FrontSide });
  return patch(m, { key, uniforms: CABIN.uniforms, fHead: CABIN_HEAD, fLight: CABIN_LIGHT, onShader: cabinShader, fColor: o.grain ? `{ float gr = texture2D(uNoiseTex, vec2((vWPos.x + vWPos.z) * 0.33, vWPos.y * 2.6)).a; diffuseColor.rgb *= 0.84 + 0.3 * gr; }` : (o.fColor || ''), fNormal: o.fNormal || '' });
}
// a horizontal log from a to b along one axis, with lighter end grain
function logGeo(len, r, color) {
  const g = new THREE.CylinderGeometry(r, r * 0.97, len, 12, 1).toNonIndexed();
  const n = g.attributes.position.count, col = new Float32Array(n * 3), nr = g.attributes.normal;
  const v = rand(0.85, 1.12);
  for (let i = 0; i < n; i++) {
    const cap = Math.abs(nr.getY(i)) > 0.9;
    const c = cap ? [0.55, 0.4, 0.25] : [color[0] * v, color[1] * v, color[2] * v];
    col.set(c, i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}
function cutSpans(from, to, holes, y, r) {
  let segs = [[from, to]];
  for (const o of holes) {
    if (!(y + r * 0.8 > o.y0 && y - r * 0.8 < o.y1)) continue;
    segs = segs.flatMap(([a, b]) => { if (o.b <= a || o.a >= b) return [[a, b]]; const out = []; if (o.a > a) out.push([a, o.a]); if (o.b < b) out.push([o.b, b]); return out; });
  }
  return segs;
}
const _cabY = new THREE.Vector3(0, 1, 0);
const cabinDir = (x, z) => new THREE.Vector3(x, 0, z).applyAxisAngle(_cabY, CABIN.yaw);
function buildCabin() {
  const group = new THREE.Group(); group.position.set(CABIN.x, CABIN.floor, CABIN.z); group.rotation.y = CABIN.yaw;
  scene.add(group); group.updateMatrixWorld(true);
  CABIN.group = group;
  CABIN.uniforms.uCabinInv.value.copy(group.matrixWorld).invert();
  CABIN.mats = {
    wood: cabinMat('cabinWood', { grain: true }), dark: cabinMat('cabinDark', { rough: 0.7 }), stone: cabinMat('cabinStone', { rough: 0.95 }),
    fabric: cabinMat('cabinFabric', { rough: 0.95 }), paint: cabinMat('cabinPaint', { rough: 0.6 }), roof: cabinMat('cabinRoof', { rough: 0.42, metal: 0.45, side: THREE.DoubleSide }),
  };
  const PATCH = { key: 'cabin', uniforms: CABIN.uniforms, fHead: CABIN_HEAD, fLight: CABIN_LIGHT, onShader: cabinShader };
  const shell = assetHas('cabin') ? assetModel('cabin', { patch: PATCH, materials: { window_glass: CABIN.glassMat = makeWindowGlass(THREE.FrontSide) } }) : null;
  const inner = shell && assetHas('cabin_interior') ? assetModel('cabin_interior', { patch: PATCH }) : null;
  const sm = shell && assetMeta('cabin').meta, im = inner && assetMeta('cabin_interior').meta;
  const L = { ...CABIN_PLAN, ...(sm || {}) };
  if (im && im.boxes) L.boxes = im.boxes;
  const A = (model, name, fb) => { const a = model && assetAnchor(model.userData.asset, name); return a ? a.rest.position.toArray() : fb; };
  const AD = (model, name) => { const a = model && assetAnchor(model.userData.asset, name); return a ? a.data : null; };
  // the stairs reach from the porch down to the sand wherever it lies
  const fw = cabinToWorld(0, 0, -CPORCH - 1.2), drop = Math.max(0.5, CABIN.floor - groundHeight(fw.x, fw.z));
  const st = L.stairs, nSt = st.n, rise = drop / nSt, run = st.run, SW = st.hw ?? 1.25;
  CABIN.openables = [];
  if (shell) {
    group.add(shell); CABIN.model = shell;
    if (inner) { group.add(inner); CABIN.interior = inner; }
    const sn = shell.userData.nodes.stairs; if (sn) sn.scale.y = drop / st.drop;
    // the lamps' bulbs and the lanterns: their glow follows the lights
    for (const [model, mat] of [[shell, 'cabin_bulb'], [inner, 'cabin_lamp']]) {
      const m = model && assetMaterial(model.userData.asset, mat, { patch: PATCH });
      if (m && m.emissive) CABIN.bulbs.push({ m, base: m.emissive.clone() });
    }
    for (const w of L.windows) CABIN.openables.push(cabinWindow(w, w.sashes.map(s => ({ set: e => assetPose(shell, s.name, 0, s.sign * e * 1.25, 0), node: shell.userData.nodes[s.name] }))));
    const dn = shell.userData.nodes.door, d = L.door;
    CABIN.door = cabinDoor(d, e => assetPose(shell, 'door', 0, d.sign * e * d.open, 0), dn);
  } else buildCabinFallback(group, L, drop);
  CABIN.openables.push(CABIN.door);
  // the fire in the hearth, and the glow it throws into the room
  CABIN.flames = makeFlames(); CABIN.flames.position.fromArray(A(shell, 'fire', L.fire)); group.add(CABIN.flames);
  CABIN.fireAt = A(shell, 'fire', L.fire);
  // steps down to the sand, and stepping stones on toward the beach
  for (let s = 1; s < nSt; s++) {
    const w = cabinToWorld(0, 0, -CPORCH - (s - 0.5) * run);
    PLATFORMS.push({ x: w.x, z: w.z, hx: SW, hz: run / 2 + 0.01, rot: CABIN.yaw, top: CABIN.floor - s * rise, wood: true, cabin: true });
  }
  cabinStones(group, -CPORCH - (nSt - 0.6) * run);
  // collisions: outer walls (a gap at the door), chimney and hearth, partition, furniture, porch, under the floor
  const wallBox = (x0, x1, z0, z1, y1 = CROOF, y0 = -0.2) => { const c = cabinToWorld((x0 + x1) / 2, 0, (z0 + z1) / 2); WALLS.push({ x: c.x, z: c.z, hx: (x1 - x0) / 2, hz: (z1 - z0) / 2, rot: CABIN.yaw, y0: CABIN.floor + y0, y1: CABIN.floor + y1 }); };
  const [d0, d1] = L.door.rect;
  wallBox(-CW - 0.17, d0, -CD - 0.17, -CD + 0.15); wallBox(d1, CW + 0.17, -CD - 0.17, -CD + 0.15);
  { const c = cabinToWorld((d0 + d1) / 2, 0, -CD); CABIN.doorWall = { x: c.x, z: c.z, hx: (d1 - d0) / 2 + 0.02, hz: 0.12, rot: CABIN.yaw, y0: CABIN.floor - 0.2, y1: CABIN.floor + 2.3 }; }
  wallBox(-CW - 0.17, -1.15, CD - 0.15, CD + 0.17); wallBox(-0.15, CW + 0.17, CD - 0.15, CD + 0.17); wallBox(-1.15, -0.15, CD - 0.15, CD + 0.17, CROOF, 2.18);
  wallBox(-CW - 0.17, -CW + 0.15, -CD, CD); wallBox(CW - 0.15, CW + 0.17, -CD, CD);
  for (const b of [L.chimney, L.breast, L.woodpile]) wallBox(b[0], b[1], b[2], b[3], Math.max(b[4], 1.2), b === L.woodpile ? -2 : -0.2);
  { const h = L.hearth, c = cabinToWorld((h[0] + h[1]) / 2, 0, (h[2] + h[3]) / 2); PLATFORMS.push({ x: c.x, z: c.z, hx: (h[1] - h[0]) / 2, hz: (h[3] - h[2]) / 2, rot: CABIN.yaw, top: CABIN.floor + h[4], cabin: true }); }
  wallBox(1.74, 1.86, -CD, -0.55); wallBox(1.74, 1.86, 0.55, CD);
  for (const b of L.boxes) wallBox(b[0], b[1], b[2], b[3], b[4]);
  wallBox(-CW - 0.1, CW + 0.1, -CPORCH, CD, -0.05, -4);
  for (const [x, z] of [...L.chairs, L.table]) wallBox(x - 0.33, x + 0.33, z - 0.3, z + 0.4, 0.45);
  { const [px, pz] = L.porch_posts, ex = px[px.length - 1];
    wallBox(-ex - 0.06, px[1] + 0.06, pz - 0.06, pz + 0.06, 1.0); wallBox(px[2] - 0.06, ex + 0.06, pz - 0.06, pz + 0.06, 1.0);
    for (const s of [-1, 1]) wallBox(s * ex - 0.06, s * ex + 0.06, pz, -CD, 1.0); }
  { const c = cabinToWorld(0, 0, (CD - CPORCH) / 2); PLATFORMS.push({ x: c.x, z: c.z, hx: CW, hz: (CD + CPORCH) / 2, rot: CABIN.yaw, top: CABIN.floor, wood: true, cabin: true }); }
  // places to sit, a bed to sleep in, a kettle, the fire
  const seat = (label, short, name, kind, extra = {}) => {
    const fb = L.seats[name], data = AD(inner, 'seat_' + name) || AD(inner, name) || fb;
    const eye = A(inner, name === 'bed' ? 'bed' : 'seat_' + name, fb.eye), at = data.at || fb.at;
    const p = cabinToWorld(at[0], 0, at[1]), e = cabinToWorld(eye[0], eye[1], eye[2]);
    INTERACT.push({ x: p.x, z: p.z, y: CABIN.floor, r: 1.6, label, short, eye: new THREE.Vector3(e.x, e.y, e.z), yaw: CABIN.yaw + (data.yaw ?? fb.yaw), pitch: data.pitch ?? fb.pitch, kind, cabin: true, ...extra });
  };
  seat('Sit on the window seat', 'Sit', 'window', 'bench');
  seat('Sit on the sofa', 'Sit', 'sofa', 'sofa');
  seat('Sit at the table', 'Sit', 'table', 'chair');
  for (const [i, [x, z]] of L.chairs.entries()) {
    const eye = A(shell, 'seat_porch_' + (i + 1), [x, 1.2, z + 0.05]), p = cabinToWorld(x, 0, z + 0.45), e = cabinToWorld(eye[0], eye[1] + 0.05, eye[2]);
    INTERACT.push({ x: p.x, z: p.z, y: CABIN.floor, r: 1.6, label: 'Sit on the porch', short: 'Sit', eye: new THREE.Vector3(e.x, e.y, e.z), yaw: CABIN.yaw, pitch: -0.02, kind: 'chair', cabin: true });
  }
  seat('Go to sleep', 'Sleep', 'bed', 'bed', { bed: true, standLabel: 'Get up' });
  const kp = A(inner, 'kettle_prompt', [L.kettlePrompt[0], 0, L.kettlePrompt[1]]), k = cabinToWorld(kp[0], 0, kp[2]);
  INTERACT.push({ x: k.x, z: k.z, y: CABIN.floor, r: 1.5, label: 'Put the kettle on', short: 'Tea', kind: 'kettle', action: true, cabin: true });
  const fa = CABIN.fireAt, f = cabinToWorld(fa[0] + 1.6, 0, fa[2]);
  INTERACT.push({ x: f.x, z: f.z, y: CABIN.floor, r: 1.7, label: 'Let the fire burn down', short: 'Fire', kind: 'fire', action: true, cabin: true });
  { const kt = A(inner, 'kettle', L.kettle); CABIN.kettle = { x: kt[0], y: kt[1], z: kt[2] }; }
  const lp = ['lamp_table', 'lamp_floor', 'lamp_bed'].map((n, i) => A(inner, n, L.lamps[i]));
  CABIN.lampPos = [...lp, A(shell, 'fire_light', L.fireLight)].map(p => cabinToWorld(p[0], p[1], p[2]));
  CABIN.center = cabinToWorld(0, 1.5, -1);
  // where the rain runs off the roof: the gutters, the gable ends and the downpipes (for 82-weather)
  CABIN.eaves = { back: L.eave_back || [CD + 0.62, 2.62], porch: L.eave_porch || [-CPEAVE, 2.27], gable: (L.gable_x || CW + 0.55) + 0.02,
    spouts: L.spouts || [[CW + 0.32, 0.05, CD + 0.57], [-CW - 0.3, -0.95, -CPORCH + 0.7]] };
}
// a window: two casements that swing out; sashes are { set(e) } with e from 0 (shut) to 1 (open)
function cabinWindow(w, sashes) {
  const [a0, a1, y0, y1] = w.rect, cy = (y0 + y1) / 2, ca = (a0 + a1) / 2;
  const side = w.wall !== 'front' && w.wall !== 'back';
  const lc = side ? [w.wall === 'right' ? CW : -CW, cy, ca] : [ca, cy, w.wall === 'front' ? -CD : CD];
  const n = side ? cabinDir(w.wall === 'right' ? 1 : -1, 0) : cabinDir(0, w.wall === 'front' ? -1 : 1), along = side ? cabinDir(0, 1) : cabinDir(1, 0);
  const c = cabinToWorld(lc[0], lc[1], lc[2]);
  const win = { kind: 'window', open: false, a: 0, sashes, node: sashes[0].node };
  win.it = { x: c.x, z: c.z, y: CABIN.floor, r: 0, label: 'Open the window', short: 'Open', kind: 'window', action: true, cabin: true, open: win,
    aim: { c: new THREE.Vector3(c.x, c.y, c.z), n, a: along, hw: (a1 - a0) / 2, hh: (y1 - y0) / 2 } };
  INTERACT.push(win.it);
  return win;
}
function cabinDoor(d, set, node) {
  const [d0, d1, , h] = d.rect, c = cabinToWorld((d0 + d1) / 2, h / 2, -CD);
  const door = { kind: 'door', open: true, a: 1, set, node };
  door.it = { x: c.x, z: c.z, y: CABIN.floor, r: 0, label: 'Close the door', short: 'Close', kind: 'door', action: true, cabin: true, open: door,
    aim: { c: new THREE.Vector3(c.x, c.y, c.z), n: cabinDir(0, -1), a: cabinDir(1, 0), hw: (d1 - d0) / 2 + 0.07, hh: h / 2 } };
  INTERACT.push(door.it);
  return door;
}
// flat stones laid from the foot of the stairs toward the beach
function cabinStones(group, zb) {
  const g0 = assetGeometry('cabin_bits', { node: 'stone' }), mat = g0 && assetMaterial('cabin_bits', 'fieldstone', { patch: { key: 'cabin', uniforms: CABIN.uniforms, fHead: CABIN_HEAD, fLight: CABIN_LIGHT, onShader: cabinShader } });
  const list = [], M = new THREE.Matrix4(), Q = new THREE.Quaternion();
  for (let k = 0; k < 7; k++) {
    const z = zb - 1.0 - k * 0.95, x = Math.sin(k * 1.3) * 0.35, w = cabinToWorld(x, 0, z), gy = groundHeight(w.x, w.z) - CABIN.floor;
    const s = 0.9 + 0.25 * Math.abs(Math.sin(k * 2.7));
    if (g0) { M.compose(new THREE.Vector3(x, gy - 0.07, z), Q.setFromAxisAngle(_cabY, k * 1.9), new THREE.Vector3(s, 1, s)); list.push(g0.clone().applyMatrix4(M)); }
    else list.push(cy(0.36 * s, 0.4 * s, 0.12, 9, [0.52, 0.5, 0.46].map(v => v * rand(0.85, 1.1)), x, gy + 0.03, z));
  }
  const m = new THREE.Mesh(g0 ? cabinMergeIndexed(list) : mergeGeos(list.map(p => { const q = new THREE.BufferGeometry(); for (const n of ['position', 'normal', 'color']) q.setAttribute(n, p.attributes[n]); return q; })), g0 ? mat : CABIN.mats.stone);
  m.receiveShadow = true; group.add(m);
}
// copies of one indexed asset geometry joined into one (keeps each attribute's type and normalisation, which
// the asset's packed occlusion/roughness/metalness channels need)
function cabinMergeIndexed(list) {
  const out = new THREE.BufferGeometry(), g0 = list[0];
  for (const [name, a0] of Object.entries(g0.attributes)) {
    const arr = new a0.array.constructor(a0.array.length * list.length);
    list.forEach((g, i) => arr.set(g.attributes[name].array, i * a0.array.length));
    out.setAttribute(name, new THREE.BufferAttribute(arr, a0.itemSize, a0.normalized));
  }
  const n = g0.index.count, nv = g0.attributes.position.count, idx = new Uint32Array(n * list.length);
  list.forEach((g, i) => { for (let k = 0; k < n; k++) idx[i * n + k] = g.index.array[k] + i * nv; });
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  out.computeBoundingSphere();
  return out;
}
// ---- without the asset pack: a plain cabin of logs and boards with the same doors, windows and rooms ----
function buildCabinFallback(group, L, drop) {
  const G = { wood: [], dark: [], stone: [], fabric: [], paint: [], roof: [] };
  const add = (k, g) => G[k].push(g);
  const B = (k, w, h, d, c, x, y, z, rx, ry, rz) => add(k, bx(w, h, d, c, x, y, z, rx, ry, rz));
  const LOG = [0.3, 0.19, 0.11], r = 0.15;
  const holes = wall => L.windows.filter(w => w.wall === wall).map(w => ({ a: w.rect[0], b: w.rect[1], y0: w.rect[2], y1: w.rect[3] }));
  const front = [...holes('front'), { a: L.door.rect[0], b: L.door.rect[1], y0: -1, y1: 2.18 }], back = [...holes('back'), { a: -1.15, b: -0.15, y0: -1, y1: 2.18 }];
  for (let k = 0; k < 10; k++) {
    const yF = 0.15 + k * 0.28, yS = 0.29 + k * 0.28;
    if (yF < CWALL) for (const [z, hs] of [[-CD, front], [CD, back]]) for (const [a, b] of cutSpans(-CW - 0.32, CW + 0.32, hs, yF, r)) if (b - a > 0.12) { const g = logGeo(b - a, r, LOG); g.rotateZ(Math.PI / 2); g.translate((a + b) / 2, yF, z); add('wood', g); }
    if (yS < CWALL) for (const [x, hs] of [[-CW, []], [CW, holes('right')]]) for (const [a, b] of cutSpans(-CD - 0.32, CD + 0.32, hs, yS, r)) if (b - a > 0.12) { const g = logGeo(b - a, r, LOG); g.rotateX(Math.PI / 2); g.translate(x, yS, (a + b) / 2); add('wood', g); }
  }
  const roofY = z => CROOF + 0.05 - CSLOPE * Math.abs(z);
  for (const x of [-CW, CW]) for (let z = -CD + 0.1; z < CD; z += 0.21) { const h = roofY(z) - CWALL; if (h > 0.05) B('wood', 0.06, h, 0.2, [0.34, 0.23, 0.14], x, CWALL + h / 2, z); }
  for (let z = -CD + 0.1; z < CD - 0.05; z += 0.17) { const top = Math.abs(z) < 0.55 ? 2.12 : 0; B('wood', 0.07, CWALL - top, 0.16, [0.4, 0.29, 0.19], 1.8, top + (CWALL - top) / 2, z); }
  for (let x = -CW + 0.09; x < CW; x += 0.18) B('wood', 0.17, 0.06, CD + CPORCH, [0.36, 0.245, 0.15].map(v => v * rand(0.85, 1.1)), x, -0.03, (CD - CPORCH) / 2);
  B('stone', 2 * CW + 0.3, 1.3, 2 * CD + 0.3, [0.45, 0.43, 0.4], 0, -0.71, 0);
  const ang = Math.atan(CSLOPE);
  for (const sd of [-1, 1]) { const len = (CD + 0.62) / Math.cos(ang); B('roof', 2 * CW + 1.1, 0.08, len, [0.18, 0.3, 0.24], 0, CROOF + 0.3 - CSLOPE * (CD + 0.62) / 2, sd * (CD + 0.62) / 2, sd * ang); }
  B('roof', 2 * CW + 0.8, 0.06, CPEAVE - CD, [0.18, 0.3, 0.24], 0, 2.7 - 0.2 * (CPEAVE - CD) / 2, -(CD + CPEAVE) / 2, -Math.atan(0.2));
  const [px, pz] = L.porch_posts;
  for (const x of px) add('wood', cy(0.09, 0.1, 2.5, 8, [0.45, 0.32, 0.21], x, 1.25, pz));
  for (const s of [-1, 1]) { B('wood', 0.07, 0.07, CW - 1.6, [0.55, 0.41, 0.27], s * (CW + 1.6) / 2, 0.95, pz); B('wood', 0.07, 0.07, -CD - pz, [0.55, 0.41, 0.27], s * px[3], 0.95, (pz - CD) / 2); }
  { const [c0, c1, z0, z1, top] = L.chimney; B('stone', c1 - c0, top + 1.3, z1 - z0, [0.45, 0.43, 0.4], (c0 + c1) / 2, (top - 1.3) / 2, (z0 + z1) / 2); }
  { const b = L.breast; B('stone', b[1] - b[0], b[4], b[3] - b[2], [0.42, 0.4, 0.37], (b[0] + b[1]) / 2, b[4] / 2, 0); B('dark', 0.1, 0.8, 0.9, [0.06, 0.05, 0.04], b[1] + 0.02, 0.57, 0); }
  const rise = drop / L.stairs.n, run = L.stairs.run, SW = L.stairs.hw;
  for (let s = 1; s < L.stairs.n; s++) B('wood', 2 * SW, 0.055, run + 0.05, [0.56, 0.42, 0.28], 0, -s * rise - 0.027, -CPORCH - (s - 0.5) * run);
  for (const b of L.boxes) B(b[4] > 1.5 ? 'wood' : 'fabric', b[1] - b[0], b[4], b[3] - b[2], [0.45, 0.36, 0.3].map(v => v * rand(0.8, 1.2)), (b[0] + b[1]) / 2, b[4] / 2, (b[2] + b[3]) / 2);
  for (const [k, list] of Object.entries(G)) {
    if (!list.length) continue;
    const m = new THREE.Mesh(mergeGeos(list.map(p => { const q = new THREE.BufferGeometry(); for (const n of ['position', 'normal', 'color']) q.setAttribute(n, p.attributes[n]); return q; })), CABIN.mats[k]);
    m.castShadow = m.receiveShadow = true; group.add(m);
  }
  // lamps: small glowing bulbs
  const glow = new THREE.MeshStandardMaterial({ color: 0xfff1d8, emissive: 0xffb35c, emissiveIntensity: 1 }); CABIN.bulbs.push({ m: glow, base: new THREE.Color(0xffb35c).multiplyScalar(0.4) });
  for (const p of L.lamps) { const b = new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 8), glow); b.position.fromArray(p); group.add(b); }
  // windows: two casements each, hinged at the outer edges
  CABIN.glassMat = makeWindowGlass(THREE.DoubleSide);
  const sashCol = [0.6, 0.46, 0.3];
  for (const w of L.windows) {
    const [a0, a1, y0, y1] = w.rect, sw = (a1 - a0) / 2, h = y1 - y0, side = w.wall === 'right' || w.wall === 'left';
    const out = side ? (w.wall === 'right' ? 1 : -1) : (w.wall === 'front' ? -1 : 1), wallAt = side ? out * CW : out * CD;
    const sashes = [];
    for (const k of [-1, 1]) {
      const sash = new THREE.Group(), pane = new THREE.Mesh(new THREE.PlaneGeometry(sw, h).translate(sw / 2, 0, 0), CABIN.glassMat);
      pane.renderOrder = 8; sash.add(pane);
      const bars = [bx(sw, 0.05, 0.05, sashCol, sw / 2, h / 2 - 0.025, 0), bx(sw, 0.05, 0.05, sashCol, sw / 2, -h / 2 + 0.025, 0), bx(0.05, h, 0.05, sashCol, 0.025, 0, 0), bx(0.05, h, 0.05, sashCol, sw - 0.025, 0, 0)];
      const bm = new THREE.Mesh(mergeGeos(bars.map(p => { const q = new THREE.BufferGeometry(); for (const n of ['position', 'normal', 'color']) q.setAttribute(n, p.attributes[n]); return q; })), CABIN.mats.wood);
      sash.add(bm);
      const hingeAt = k < 0 ? a0 : a1;
      // the sash runs from its hinge toward the middle of the window
      const base = side ? (k < 0 ? -Math.PI / 2 : Math.PI / 2) : (k < 0 ? 0 : Math.PI);
      if (side) sash.position.set(wallAt, (y0 + y1) / 2, hingeAt); else sash.position.set(hingeAt, (y0 + y1) / 2, wallAt);
      const nx = side ? out : 0, nz = side ? 0 : out, end = t => Math.cos(base + t) * nx - Math.sin(base + t) * nz;
      const sign = end(1.2) > end(-1.2) ? 1 : -1;
      sash.rotation.y = base; group.add(sash);
      sashes.push({ set: e => { sash.rotation.y = base + sign * e * 1.25; }, node: sash });
    }
    CABIN.openables.push(cabinWindow(w, sashes));
  }
  // the front door: red planks, hinged on the right, opening out onto the porch
  const [d0, d1, , dh] = L.door.rect;
  const dg = bx(d1 - d0 - 0.04, dh - 0.04, 0.05, [0.48, 0.17, 0.12], -(d1 - d0) / 2, 0, 0);
  const dm = new THREE.Mesh(dg, CABIN.mats.paint); dm.castShadow = dm.receiveShadow = true;
  const hinge = new THREE.Group(); hinge.position.set(d1 - 0.03, dh / 2, -CD - 0.12); hinge.add(dm); group.add(hinge);
  CABIN.door = cabinDoor(L.door, e => { hinge.rotation.y = L.door.sign * e * L.door.open; }, hinge);
  // ceiling fan
  const fan = new THREE.Group(); fan.position.set(-1.8, 2.42, -0.1);
  for (let i = 0; i < 4; i++) { const b = new THREE.Mesh(prep(new THREE.BoxGeometry(0.58, 0.012, 0.13).translate(0.38, -0.04, 0), [0.42, 0.3, 0.19]), CABIN.mats.wood); b.rotation.y = i * Math.PI / 2; fan.add(b); }
  group.add(fan); CABIN.fan = fan;
}
function makeWindowGlass(side = THREE.DoubleSide) {
  const m = new THREE.ShaderMaterial({
    uniforms: { ...U, ...WATER, uIndoor: { value: 0 } },
    vertexShader: `varying vec2 vUv; varying vec3 vWPos; varying vec3 vN; void main(){ vUv = vec2(position.x + position.z, position.y); vec4 w = modelMatrix * vec4(position, 1.0); vWPos = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `${COMMON}
      uniform vec3 uSpecCol; uniform float uIndoor;
      varying vec2 vUv; varying vec3 vWPos; varying vec3 vN;
      float h12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
      // one layer of drops sliding down the pane: x = drop, y = trail, z = highlight
      vec3 slide(vec2 uv, float t, float sc){
        vec2 g = uv * vec2(sc, sc * 0.4); vec2 id = floor(g); vec2 st = fract(g);
        float n = h12(id), on = step(0.58, n);
        float y = fract(-t * (0.04 + n * 0.11) + n * 7.0);
        float x = 0.5 + (h12(id + 5.3) - 0.5) * 0.45 + sin(y * 9.0 + n * 30.0) * 0.06;
        vec2 d = (st - vec2(x, y)) * vec2(1.0, 0.42);
        float r = 0.05 + 0.04 * h12(id + 1.7);
        float m = smoothstep(r, r * 0.7, length(d)) * on;
        float hl = m * (1.0 - smoothstep(0.0, r * 0.45, length(d - vec2(-0.3, 0.35) * r)));
        float trail = smoothstep(0.03, 0.0, abs(st.x - x)) * smoothstep(y, y + 0.04, st.y) * (1.0 - smoothstep(y + 0.04, y + 0.4, st.y)) * on;
        vec2 bq = fract(vec2(st.x * 7.0, st.y * 16.0)) - 0.5;
        float beads = smoothstep(0.3, 0.2, length(bq)) * trail * step(0.5, h12(floor(vec2(st.x * 7.0, st.y * 16.0)) + id));
        return vec3(clamp(m + beads * 0.6, 0.0, 1.0), trail, hl + beads * 0.3);
      }
      // still beads that land and sit on the glass
      vec2 speckle(vec2 uv, float t){
        vec2 g = uv * 34.0; vec2 id = floor(g); vec2 st = fract(g) - 0.5; float n = h12(id);
        float life = fract(t * 0.25 + n * 9.0);
        vec2 o = (vec2(h12(id + 3.1), h12(id + 7.7)) - 0.5) * 0.5;
        float r = 0.1 + 0.14 * h12(id + 2.2);
        float m = smoothstep(r, r * 0.6, length(st - o)) * step(0.72, n) * smoothstep(0.0, 0.08, life) * (1.0 - smoothstep(0.85, 1.0, life));
        float hl = m * (1.0 - smoothstep(0.0, r * 0.5, length(st - o - vec2(-0.3, 0.3) * r)));
        return vec2(m, hl);
      }
      void main(){
        vec3 V = normalize(cameraPosition - vWPos); vec3 N = normalize(vN); if (dot(N, V) < 0.0) N = -N;
        float F = 0.04 + 0.96 * pow(1.0 - max(dot(N, V), 0.0), 5.0);
        vec3 refl = skyHaze(reflect(-V, N));
        float rain = smoothstep(0.02, 0.4, uRain + uWet * 0.3);
        vec2 uv = vUv * vec2(0.55, 0.9);
        vec3 a = slide(uv, uTime, 9.0), b = slide(uv + 0.37, uTime * 1.3, 14.0);
        vec2 sp = speckle(uv, uTime);
        float m = clamp(a.x + b.x * 0.8 + sp.x, 0.0, 1.0) * rain;
        float hl = clamp(a.z + b.z * 0.8 + sp.y, 0.0, 1.0) * rain;
        float wetSheen = clamp(a.y + b.y, 0.0, 1.0) * rain * 0.25;
        // drops act like tiny lenses: a dark refracted core with a bright highlight where they catch the light
        float lightK = 0.25 + 0.75 * uDaylight + uIndoor * 0.5;
        vec3 hlCol = mix(vec3(0.85, 0.9, 0.95) * lightK, vec3(1.0, 0.82, 0.6), uIndoor * (1.0 - uDaylight) * 0.6);
        vec3 pm = refl * F * 0.9 + hlCol * hl * 0.7 + vec3(0.04, 0.05, 0.06) * m * 0.3 + vec3(0.55, 0.62, 0.68) * lightK * wetSheen * 0.3 + uSpecCol * hl * 0.25;
        float alpha = clamp(0.04 + F * 0.55 + m * 0.3 + hl * 0.45 + wetSheen * 0.25, 0.0, 0.85);
        vec3 col = pm / max(alpha, 1e-3);
        col = applyFog(col, vWPos, 1.0);
        gl_FragColor = vec4(outCol(col), alpha);
      }`,
    transparent: true, depthWrite: false, side,
  });
  return m;
}
function makeFlames() {
  const grp = new THREE.Group();
  // flames: tongues of fire, each one licking up with its own rhythm; drawn hot white-yellow at the
  // root, orange in the middle, deep red at the ragged tips
  const mat = new THREE.ShaderMaterial({
    uniforms: { ...U, uOn: { value: 1 }, uSeed: { value: 0 } },
    vertexShader: `uniform float uTime; varying vec2 vUv; varying float vSeed; attribute float aSeed;
      void main(){ vUv = uv; vSeed = aSeed; vec3 p = position;
        p.x += sin(uTime * (3.0 + aSeed * 2.0) + p.y * 6.0 + aSeed * 9.0) * 0.04 * uv.y;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
    fragmentShader: `${COMMON} uniform float uOn; varying vec2 vUv; varying float vSeed;
      void main(){
        vec2 uv = vUv; float t = uTime * (1.0 + vSeed * 0.4);
        float n = texture2D(uNoiseTex, vec2(uv.x * 0.8 + vSeed, uv.y * 0.55 - t * 1.6)).r;
        float n2 = texture2D(uNoiseTex, vec2(uv.x * 2.1 + 0.3 + vSeed, uv.y * 1.3 - t * 2.7)).g;
        float n3 = texture2D(uNoiseTex, vec2(uv.x * 4.0 + vSeed * 3.0, uv.y * 2.4 - t * 4.1)).b;
        float w = (0.5 - abs(uv.x - 0.5)) * 2.0;
        float flame = w * (1.0 - uv.y * 0.9) + (n * 0.55 + n2 * 0.4 + n3 * 0.2) * 0.85 - 0.62 - uv.y * 0.35;
        float f = smoothstep(0.0, 0.35, flame) * smoothstep(0.0, 0.08, uv.y) * uOn;
        float core = smoothstep(0.25, 0.65, flame);
        vec3 col = mix(vec3(0.55, 0.06, 0.01), vec3(1.0, 0.42, 0.06), smoothstep(0.0, 0.5, f));
        col = mix(col, vec3(1.0, 0.86, 0.5), core);
        gl_FragColor = vec4(outCol(col * f * 2.2), 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  for (let i = 0; i < 10; i++) {
    const w = rand(0.32, 0.6), h = i < 3 ? rand(0.85, 1.05) : rand(0.5, 0.85);
    const g = new THREE.PlaneGeometry(w, h).translate(rand(-0.14, 0.14), h / 2 - 0.02, rand(-0.2, 0.2));
    g.setAttribute('aSeed', new THREE.Float32BufferAttribute(new Float32Array(4).fill(rng()), 1));
    const p = new THREE.Mesh(g, mat); p.rotation.y = i * Math.PI / 10 * 2 + rand(-0.2, 0.2); p.renderOrder = 9; grp.add(p);
  }
  // the glow of the fire itself, filling the firebox with orange light
  { const tex = canvasTex(64, 64, c => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,190,110,1)'); g.addColorStop(0.35, 'rgba(255,120,40,0.45)'); g.addColorStop(1, 'rgba(255,80,20,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); });
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    glow.scale.set(1.5, 1.2, 1); glow.position.y = 0.35; glow.renderOrder = 9; grp.add(glow); grp.userData.glow = glow; }
  // the logs, charred on top, with hot cracks glowing through the char and a bed of embers
  const logMat = new THREE.ShaderMaterial({
    uniforms: { ...U, uOn: { value: 1 } },
    vertexShader: `varying vec3 vP; varying vec3 vN; void main(){ vP = position; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `${COMMON} uniform float uOn; varying vec3 vP; varying vec3 vN;
      void main(){
        float cr = texture2D(uNoiseTex, vP.xz * 6.0 + vP.y * 3.0).a;
        float pulse = 0.75 + 0.25 * sin(uTime * 3.0 + vP.x * 20.0) * sin(uTime * 1.7 + vP.z * 13.0);
        float crack = smoothstep(0.62, 0.8, cr) * uOn * pulse;
        float under = smoothstep(0.08, -0.05, vP.y) * uOn * 0.6;
        vec3 c = vec3(0.05, 0.035, 0.03) * (0.6 + 0.4 * max(vN.y, 0.0));
        c += vec3(1.0, 0.32, 0.05) * crack * 1.6 + vec3(1.0, 0.25, 0.04) * under;
        gl_FragColor = vec4(outCol(c), 1.0); }`,
  });
  for (const [ry, y, len] of [[0.5, 0.06, 0.62], [-0.55, 0.06, 0.6], [0.05, 0.15, 0.58]]) {
    const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.07, len, 10).rotateZ(Math.PI / 2).rotateY(ry), logMat); lg.position.y = y; grp.add(lg);
  }
  const bed = new THREE.Mesh(new THREE.CircleGeometry(0.34, 20).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: { ...U, uOn: logMat.uniforms.uOn },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `${COMMON} uniform float uOn; varying vec2 vUv;
      void main(){ float n = texture2D(uNoiseTex, vUv * 3.0 + uTime * 0.02).r; float glow = smoothstep(0.45, 0.85, n) * (1.0 - length(vUv - 0.5) * 1.6) * (0.7 + 0.3 * sin(uTime * 2.0 + n * 20.0));
        gl_FragColor = vec4(outCol(vec3(0.05, 0.04, 0.035) + vec3(1.0, 0.28, 0.04) * max(glow, 0.0) * 1.4 * uOn), 1.0); }` }));
  bed.position.y = 0.012; grp.add(bed);
  grp.userData.mat = mat; grp.userData.logMat = logMat;
  return grp;
}
const _cabOp = new THREE.Vector3(), _cabDay = new THREE.Vector3();
function updateCabin(dt, t) {
  if (!CABIN.group) return;
  if (CABIN.destroyed) { CABIN.inside = false; return; }
  const night = 1 - smoothstep(0.25, 0.6, ENV.daylight);
  CABIN.lampsOn = damp(CABIN.lampsOn, night > 0.5 ? 1 : (WX.cur.dark > 0.45 ? 0.7 : 0), 2, dt);
  if (!CABIN.fireManual) CABIN.fireOn = night > 0.6 || (WX.cur.rain > 0.5 && night > 0.2);
  const fireK = CABIN.fireOn ? 1 : 0;
  const flick = 0.8 + 0.13 * Math.sin(t * 11.3) * Math.sin(t * 5.7 + 1) + 0.07 * Math.sin(t * 23.0 + Math.sin(t * 3.1) * 2) + 0.05 * Math.sin(t * 37.0);
  const L = CABIN.uniforms.uLamps.value, LC = CABIN.uniforms.uLampCol.value;
  const lamp = [1.35, 0.95, 0.85].map(v => v * CABIN.lampsOn);
  for (let i = 0; i < 3; i++) { const p = CABIN.lampPos[i]; L[i].set(p.x, p.y, p.z, lamp[i]); LC[i].set(1.0, 0.56, 0.24); }   // warm tungsten
  const fo = CABIN.flames.userData.mat.uniforms.uOn.value;
  const fp = CABIN.lampPos[3]; L[3].set(fp.x + Math.sin(t * 5.3) * 0.05, fp.y + Math.sin(t * 3.1) * 0.04, fp.z + Math.sin(t * 4.2) * 0.05, 2.4 * flick * fo); LC[3].set(1.0, 0.45, 0.14);
  // by day the windows and the open door fill the rooms with soft daylight bounced off the floor and the logs
  const dayFill = CABIN.dayFill * smoothstep(0.15, 0.6, ENV.daylight) * (1 - 0.6 * WX.cur.dark);
  CABIN.uniforms.uLampFill.value.set(1.0, 0.6, 0.3).multiplyScalar(0.03 * CABIN.lampsOn + 0.04 * fo * flick).add(_cabDay.set(1.0, 0.93, 0.82).multiplyScalar(dayFill));
  { const gl = CABIN.flames.userData.glow; if (gl) { gl.material.opacity = fo * (0.3 + 0.25 * flick); gl.scale.set(1.0 + 0.2 * flick, 0.85 + 0.25 * flick, 1); } }
  CABIN.flames.userData.logMat.uniforms.uOn.value = fo;
  // the bulbs in the lamps and lanterns glow with the lights
  for (const b of CABIN.bulbs) b.m.emissive.copy(b.base).multiplyScalar(0.15 + 6 * CABIN.lampsOn);
  CABIN.glassMat.uniforms.uIndoor.value = CABIN.lampsOn;
  CABIN.flames.userData.mat.uniforms.uOn.value = damp(fo, fireK, 1.5, dt);
  const fa = CABIN.fireAt;
  if (fireK && rng() < dt * 9 && FX.spawn) { const e = cabinToWorld(fa[0], fa[1] + 0.3, fa[2] + rand(-0.15, 0.15)); FX.spawn(e.x, e.y, e.z, rand(-0.05, 0.05), rand(0.4, 0.9), rand(-0.05, 0.05), rand(0.8, 1.6), rand(0.012, 0.025), 4, -0.2); }
  CABIN.fanA += dt * 2.4;
  if (CABIN.fan) CABIN.fan.rotation.y = CABIN.fanA; else if (CABIN.interior) assetPose(CABIN.interior, 'fan', 0, CABIN.fanA, 0);
  // the rooms and all the things in them are only drawn from close by
  const cc = CABIN.center, far = Math.hypot(camera.position.x - cc.x, camera.position.z - cc.z) > 34 * Math.max(0.6, Q.near / 90);
  if (CABIN.interior) CABIN.interior.visible = !far;
  // doors and windows swing
  let openness = 0;
  for (const o of CABIN.openables) {
    o.a = damp(o.a, o.open ? 1 : 0, 4.5, dt);
    const e = o.a * o.a * (3 - 2 * o.a);
    // the outside gets in through an open door or window, more the nearer you are to it
    if (o.node) o.node.getWorldPosition(_cabOp); else _cabOp.set(cc.x, cc.y, cc.z);
    const dd = _cabOp.distanceTo(camera.position), near = 1 / (1 + (dd / 2.4) * (dd / 2.4));
    if (o.kind === 'door') { o.set(e); openness += e * (0.25 + 1.1 * near); }
    else { for (const s of o.sashes) s.set(e); openness += e * (0.08 + 0.75 * near); }
    o.it.label = o.kind === 'door' ? (o.open ? 'Close the door' : 'Open the door') : (o.open ? 'Close the window' : 'Open the window');
    o.it.short = o.open ? 'Close' : 'Open';
  }
  CABIN.openness = Math.min(1, openness);
  CABIN.uniforms.uDoorOpen.value = CABIN.door ? smoothstep(0.2, 0.9, CABIN.door.a) : 1;
  const dw = CABIN.doorWall, has = WALLS.includes(dw);
  if (CABIN.door && !CABIN.door.open && CABIN.door.a < 0.6 && !has) WALLS.push(dw);
  if (CABIN.door && (CABIN.door.open || CABIN.door.a > 0.6) && has) WALLS.splice(WALLS.indexOf(dw), 1);
  if (CABIN.tea > 0) {
    CABIN.tea -= dt;
    if (CABIN.tea < 24 && rng() < dt * 9 && FX.spawn) { const k = cabinToWorld(CABIN.kettle.x, CABIN.kettle.y, CABIN.kettle.z); FX.spawn(k.x, k.y, k.z, rand(-0.05, 0.05), rand(0.3, 0.55), rand(-0.05, 0.05), rand(1.5, 2.6), rand(0.08, 0.16), 2, -0.05); }
    if (CABIN.tea <= 0 && AUDIO.kettle) AUDIO.kettle(false);
  }
  CABIN.inside = insideCabin(camera.position.x, camera.position.y, camera.position.z);
  // interactions that are actions rather than seats
  for (const it of INTERACT) if (it.kind === 'fire') { it.label = CABIN.fireOn ? 'Let the fire burn down' : 'Light the fire'; }
  for (const it of INTERACT) if (it.kind === 'bed') { const h = ENV.hour; it.label = (h > 19 || h < 6) ? 'Go to sleep until morning' : 'Take a nap'; }
  // sleeping: fade out, let the hours pass, fade back in
  const fade = $('fade');
  if (CABIN.sleepT >= 0) {
    CABIN.sleepT += dt;
    const st = CABIN.sleepT;
    fade.style.opacity = st < 1.6 ? st / 1.6 : st < 3.4 ? 1 : Math.max(0, 1 - (st - 3.4) / 2.2);
    if (st >= 2.2 && !CABIN.slept) { CABIN.slept = true; ENV.hour = CABIN.sleepTo; if (settings.weather === 'auto') { WX.target = pickWeather(); snapWeather(); } }
    if (st > 5.6) { CABIN.sleepT = -1; fade.style.opacity = 0; }
  }
}
function cabinAction(it) {
  if (it.open) { it.open.open = !it.open.open; if (AUDIO.door) AUDIO.door(it.kind, it.open.open); return; }
  if (it.kind === 'kettle') { if (CABIN.tea <= 0) { CABIN.tea = 34; if (AUDIO.kettle) AUDIO.kettle(true); } }
  if (it.kind === 'fire') { CABIN.fireOn = !CABIN.fireOn; CABIN.fireManual = true; if (AUDIO.splash && !CABIN.fireOn) AUDIO.splash(0.2); }
}
function startSleep() {
  const h = ENV.hour;
  CABIN.sleepTo = (h > 19 || h < 6) ? 7.1 : (h + 2) % 24;
  CABIN.sleepT = 0; CABIN.slept = false;
}
