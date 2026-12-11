
// ───────────────────── 13c. The drain pump and its hose ─────────────────────
// A yellow submersible pump stands by the cabin's back door. Pick it up, set it down in any water (the
// pool, the hot tub, a hole you dug, the sea) and you're left holding the end of 30 m of hose: walk it
// wherever you want and set it down. The hose is a chain that lies on the ground, drapes over edges and
// wraps round walls and trees rather than passing through them. While the pump is under water it
// pumps: the water comes out of the far end (into the sea, onto the sand where it soaks in and runs,
// or into the pool if that's where you left it).
const PUMP = { carry: null, pos: new THREE.Vector3(), yaw: 0, deployed: false, endPlaced: false, end: new THREE.Vector3(), N: 72, seg: 0.66, nodes: [], prev: [], running: false, acc: 0, pourAcc: 0, its: {},
  infl: 0, floatA: 0, outlet: new THREE.Vector3(), mouth: new THREE.Vector3(), dir: new THREE.Vector3() };
const _ph = new THREE.Vector3(), _pf2 = new THREE.Vector3(), _pr2 = new THREE.Vector3(), _pq3 = new THREE.Vector3(), _pm4 = new THREE.Matrix4();
// The pump and the hose's far end are Blender models (models/pump.py, models/hose_end.py): a yellow electric
// submersible drainage pump on a slotted strainer, its outlet facing -Z, with a float switch ('float') and the
// lay-flat hose rolled up beside it ('coil'); the hose end is an aluminium cam-lock coupling (its mouth faces -Z,
// 'stub' is a piece of hose for the hand). Without the asset pack, a plain yellow drum stands in.
const PUMP_HOSE = { r: 0.026, flat: [0.040, 0.0045], shank: 0.105, sides: 10, sub: 3 };
function pumpModel(lod) {
  const m = assetModel('pump', lod === undefined ? {} : { lod });
  if (m) return m;
  const g = new THREE.Group();
  const d = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.105, 0.36, 16).translate(0, 0.18, 0), new THREE.MeshStandardMaterial({ color: 0xe3a21b, roughness: 0.5 }));
  d.castShadow = true; g.add(d); g.userData.nodes = {};
  return g;
}
// the lay-flat hose: a tube rebuilt from the chain every frame, flat while it is empty and round while water runs
// through it; it borrows the hose's own material from the asset so it takes the same light and woven texture
function hoseMesh() {
  const H = PUMP_HOSE, rings = (PUMP.N - 1) * H.sub + 1, sides = H.sides, nv = rings * (sides + 1);
  const g = new THREE.BufferGeometry();
  const dyn = (n, k) => new THREE.BufferAttribute(new Float32Array(n * k), k).setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('position', dyn(nv, 3)); g.setAttribute('normal', dyn(nv, 3)); g.setAttribute('uv', dyn(nv, 2));
  const col = new Float32Array(nv * 3), aux = new Float32Array(nv * 4), did = new Float32Array(nv);
  // colour, finish and detail from the stub of hose in the hose_end asset (or a plain blue without the pack)
  const ref = assetGeometry('hose_end', { node: 'stub' }), mat = assetMaterial('hose_end', 'layflat');
  const c0 = new THREE.Color().setRGB(0.024, 0.11, 0.33), a0 = [1, 0.55, 0, 0.8];
  let d0 = 0;
  if (ref && mat) {
    const rc = ref.attributes.color, ra = ref.attributes.bpAux, rd = ref.attributes.bpDid, n = rc.count;
    let r = 0, gg = 0, b = 0; for (let i = 0; i < n; i++) { r += rc.getX(i); gg += rc.getY(i); b += rc.getZ(i); }
    c0.setRGB(r / n, gg / n, b / n); a0[1] = ra.getY(0); a0[2] = ra.getZ(0); a0[3] = ra.getW(0); d0 = rd ? rd.getX(0) : 0;
  }
  for (let i = 0; i < rings; i++) {
    // dust and fading in patches that stay put along the hose; sand stuck to its underside
    const t = i / H.sub, k = 0.86 + 0.14 * Math.sin(t * 1.7) * Math.sin(t * 0.53 + 1.3) + 0.05 * Math.sin(t * 7.3);
    for (let j = 0; j <= sides; j++) {
      const o = i * (sides + 1) + j, under = Math.max(0, -Math.sin(j / sides * TAU));
      col[o * 3] = c0.r * k + under * 0.12; col[o * 3 + 1] = c0.g * k + under * 0.09; col[o * 3 + 2] = c0.b * k * (1 - under * 0.35);
      aux[o * 4] = 1 - 0.45 * under; aux[o * 4 + 1] = a0[1] + 0.25 * under; aux[o * 4 + 2] = a0[2]; aux[o * 4 + 3] = a0[3]; did[o] = d0;
    }
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setAttribute('bpAux', new THREE.BufferAttribute(aux, 4));
  if (d0) g.setAttribute('bpDid', new THREE.BufferAttribute(did, 1));
  const idx = []; for (let i = 0; i < rings - 1; i++) for (let k = 0; k < sides; k++) { const a = i * (sides + 1) + k, b = a + 1, c = a + sides + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
  g.setIndex(idx);
  const m = mat || patch(new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.55 }), { key: 'hose' });
  const hose = new THREE.Mesh(g, m);
  hose.frustumCulled = false; hose.castShadow = true; hose.receiveShadow = true; hose.visible = false;
  return hose;
}
function buildPump() {
  const w = cabinToWorld(0.9, 0, CD - 0.45);
  PUMP.home = { x: w.x, y: CABIN.floor, z: w.z, yaw: CABIN.yaw };      // outlet into the room, the rolled hose along the wall
  PUMP.pos.set(w.x, CABIN.floor, w.z); PUMP.yaw = CABIN.yaw;
  const m = pumpModel(); scene.add(m); PUMP.model = m;
  PUMP.coil = m.userData.nodes.coil || null;
  const oa = assetAnchor('pump', 'outlet'), hm = assetMeta('pump');
  PUMP.outletLocal = oa ? oa.rest.position.clone() : new THREE.Vector3(0, 0.32, -0.3);
  if (hm && hm.meta.hose) { PUMP_HOSE.r = hm.meta.hose.r; PUMP_HOSE.flat = hm.meta.hose.flat; }
  const em = assetMeta('hose_end'); if (em && em.meta.shank) PUMP_HOSE.shank = em.meta.shank;
  // the hose and the coupling at its far end
  PUMP.hose = hoseMesh(); scene.add(PUMP.hose);
  const end = assetModel('hose_end');
  if (end) { if (end.userData.nodes.stub) end.userData.nodes.stub.visible = false; end.visible = false; scene.add(end); PUMP.endModel = end; }
  for (let i = 0; i < PUMP.N; i++) { PUMP.nodes.push(new THREE.Vector3()); PUMP.prev.push(new THREE.Vector3()); }
  PUMP.its.pump = { x: 0, z: 0, y: 0, r: 1.3, label: 'Pick up the drain pump', short: 'Pick up', pumpPick: true };
  PUMP.its.hose = { x: 0, z: 0, y: 0, r: 1.3, label: 'Pick up the end of the hose', short: 'Pick up', hosePick: true };
  PUMP.its.reel = { x: 0, z: 0, y: 0, r: 1.4, label: 'Reel the hose in', short: 'Reel in', reel: true };
  placePumpModel();
}
// what you see in your hands while carrying the pump or the end of the hose (made once the first-person scene exists)
function buildPumpViewModels() {
  const grp = TOOL.vm.grp;
  const vp = pumpModel(0); if (vp.userData.nodes.coil) vp.userData.nodes.coil.visible = false;
  vp.traverse(c => { if (c.isMesh) { c.castShadow = c.receiveShadow = false; if (c.name.endsWith(':shadow') || (c.material && c.material.name === 'shadow')) c.visible = false; } });
  vp.position.set(0.26, -0.62, -0.72); vp.rotation.set(0.25, -0.6, 0.04); vp.visible = false; grp.add(vp); PUMP.vmPump = vp;
  // the end of the hose: the coupling in your hand, the laid hose itself running up to it from the ground
  const nz = assetModel('hose_end', { lod: 0, cast: false, receive: false }) || new THREE.Group();
  if (nz.userData.nodes && nz.userData.nodes.stub) nz.userData.nodes.stub.visible = false;
  nz.position.set(0.2, -0.34, -0.55); nz.rotation.set(0.35, 0.18, 0); nz.visible = false; grp.add(nz); PUMP.vmHose = nz;
  PUMP.vmShank = new THREE.Vector3(0, 0, PUMP_HOSE.shank);       // where the hose goes in, in the coupling's own space
}
// the end of the hose while you carry it: the shank of the coupling in your hand
function hoseHandPos(out) {
  const v = PUMP.vmHose; if (!v) return handPos(out);
  v.updateMatrix(); out.copy(PUMP.vmShank).applyMatrix4(v.matrix).applyQuaternion(camera.quaternion).add(camera.position);
  return out;
}
function handPos(out) {
  camera.getWorldDirection(_pf2); _pr2.set(-_pf2.z, 0, _pf2.x).normalize();
  return out.copy(camera.position).addScaledVector(_pf2, 0.5).addScaledVector(_pr2, 0.22).add(new THREE.Vector3(0, -0.4, 0));
}
function placePumpModel() {
  const m = PUMP.model;
  m.position.copy(PUMP.pos); m.rotation.y = PUMP.yaw; m.visible = PUMP.carry !== 'pump';
  if (PUMP.coil) PUMP.coil.visible = !PUMP.deployed;
  m.updateMatrixWorld(); PUMP.outlet.copy(PUMP.outletLocal).applyMatrix4(m.matrixWorld);
}
function pickPump() {
  // the hose winds back onto the pump and comes with it
  if (PUMP.deployed) { PUMP.deployed = false; PUMP.endPlaced = false; PUMP.running = false; PUMP.hose.visible = false; if (AUDIO.pump) AUDIO.pump(0); }
  PUMP.carry = 'pump'; if (TOOL.cur !== 'hands') setTool('hands');
  placePumpModel();
  showActivityHint(isTouch ? 'Tap Place to set the pump down in some water' : 'Click (or F) to set the pump down, ideally in some water', false, 4);
}
function pickHose() {
  PUMP.carry = 'hose'; PUMP.endPlaced = false; if (TOOL.cur !== 'hands') setTool('hands');
  showActivityHint(isTouch ? 'Walk the hose where you want the water to go, then tap Place' : 'Walk the hose where you want the water to go, then click (or F) to set it down', false, 4);
}
function reelHose() {
  PUMP.deployed = false; PUMP.endPlaced = false; PUMP.running = false; PUMP.hose.visible = false; PUMP.carry = null;
  placePumpModel();
  if (AUDIO.pump) AUDIO.pump(0);
}
// put down whatever you're carrying where you're looking
function placeCarried() {
  const a = aimGround(5, true);
  if (!a) { showActivityHint('Aim at the ground or the water', true, 1.4); return; }
  if (PUMP.carry === 'pump') {
    // in water it sinks to the bottom
    const bottom = supportHeight(a.x, a.z, a.y);
    PUMP.pos.set(a.x, a.water ? bottom : a.y, a.z);
    PUMP.yaw = Math.atan2(-(P.pos.x - a.x), -(P.pos.z - a.z));     // its outlet towards you: the hose comes your way
    placePumpModel();
    if (a.water && FX.splash) FX.splash(a.x, a.y, a.z, 0.6);
    if (AUDIO.splash && a.water) AUDIO.splash(0.4);
    if (!PUMP.deployed) {
      // lay the hose out from the pump to your hands; now you're holding its end
      PUMP.deployed = true; PUMP.hose.visible = true;
      handPos(_ph);
      for (let i = 0; i < PUMP.N; i++) { const t = i / (PUMP.N - 1); PUMP.nodes[i].lerpVectors(PUMP.outlet, _ph, t); PUMP.nodes[i].y += 0.2 * Math.sin(t * Math.PI); PUMP.prev[i].copy(PUMP.nodes[i]); }
      PUMP.carry = 'hose';
      showActivityHint(isTouch ? 'Now walk the hose where you want the water to go and tap Place' : 'Now walk the hose where you want the water to go and click to set it down', false, 4);
    } else PUMP.carry = null;
    placePumpModel();
    return;
  }
  if (PUMP.carry === 'hose') {
    PUMP.end.set(a.x, a.y + 0.04, a.z); PUMP.endPlaced = true; PUMP.carry = null;
    showActivityHint('Hose laid', false, 1.4);
  }
}
// where the pump is drawing from, and whether it's under water
function pumpSource() {
  const p = PUMP.pos, pw = poolWhere(p.x, p.z);
  if (pw === 'pool') return TUB.poolLevel > 0.02 && CABIN.floor + poolLevelY() > p.y + 0.12 ? 'pool' : null;
  if (pw === 'tub') return TUB.level > 0.05 && CABIN.floor + tubLevelY() > p.y + 0.12 ? 'tub' : null;
  const w = waterAt(p.x, p.z);
  if (w.level > p.y + 0.12) return w.kind === 'sea' || w.kind === 'river' ? 'endless' : 'sand';
  return null;
}
function updatePump(dt) {
  if (!PUMP.model) return;
  // the things you can pick up
  const its = PUMP.its, want = new Set();
  if (PUMP.carry !== 'pump') { its.pump.x = PUMP.pos.x; its.pump.z = PUMP.pos.z; its.pump.y = PUMP.pos.y; want.add(its.pump); }
  if (PUMP.deployed && PUMP.endPlaced && !PUMP.carry) { const e = PUMP.nodes[PUMP.N - 1]; its.hose.x = e.x; its.hose.z = e.z; its.hose.y = e.y; want.add(its.hose); }
  if (PUMP.deployed && !PUMP.carry) { its.reel.x = PUMP.pos.x + 0.6; its.reel.z = PUMP.pos.z; its.reel.y = PUMP.pos.y; want.add(its.reel); }
  for (const it of Object.values(its)) { const has = INTERACT.includes(it); if (want.has(it) && !has) INTERACT.push(it); else if (!want.has(it) && has) INTERACT.splice(INTERACT.indexOf(it), 1); }
  // carrying
  if (!PUMP.vmPump && TOOL.vm.grp) buildPumpViewModels();
  if (PUMP.vmPump) { PUMP.vmPump.visible = PUMP.carry === 'pump'; PUMP.vmHose.visible = PUMP.carry === 'hose'; }
  if (PUMP.carry === 'pump') { handPos(PUMP.pos); PUMP.pos.y -= 0.25; }
  placePumpModel();
  if (!PUMP.deployed) { PUMP.running = false; PUMP.infl = 0; if (PUMP.endModel) PUMP.endModel.visible = false; poseFloat(dt); if (AUDIO.pump) AUDIO.pump(0); return; }
  // the hose: a chain of points under gravity, pinned at the pump's outlet and at its end
  const N = PUMP.N, nodes = PUMP.nodes, prev = PUMP.prev, h = Math.min(dt, 1 / 30), H = PUMP_HOSE;
  const a = nodes[0], b = nodes[N - 1];
  a.copy(PUMP.outlet);
  if (PUMP.carry === 'hose') hoseHandPos(b); else if (PUMP.endPlaced) b.copy(PUMP.end);
  // the hose pays out as far as you take it: always a little longer than the gap, so it lies slack
  PUMP.seg = Math.max(0.08, a.distanceTo(b) * 1.05 / (N - 1));
  const seg = PUMP.seg;
  // full of water it swells round; empty it lies flat (a second or so either way)
  PUMP.infl += ((PUMP.running ? 1 : 0) - PUMP.infl) * Math.min(1, dt * 1.6);
  const halfH = lerp(H.flat[1], H.r, PUMP.infl);
  for (let i = 1; i < N - 1; i++) {
    const p = nodes[i], q = prev[i], vx = (p.x - q.x) * 0.985, vy = (p.y - q.y) * 0.985, vz = (p.z - q.z) * 0.985;
    q.copy(p); p.x += vx; p.y += vy - 9.8 * h * h; p.z += vz;
  }
  for (let it = 0; it < 16; it++) {
    for (let i = 0; i < N - 1; i++) {
      const p = nodes[i], q = nodes[i + 1], dx = q.x - p.x, dy = q.y - p.y, dz = q.z - p.z, d = Math.hypot(dx, dy, dz) || 1e-6, diff = (d - seg) / d;
      const wp = i === 0 ? 0 : i + 1 === N - 1 ? 1 : 0.5, wq = i + 1 === N - 1 ? 0 : i === 0 ? 1 : 0.5;
      p.x += dx * diff * wp; p.y += dy * diff * wp; p.z += dz * diff * wp;
      q.x -= dx * diff * wq; q.y -= dy * diff * wq; q.z -= dz * diff * wq;
    }
    // stiffness: a reinforced hose bends in long curves, not in little zigzags from point to point
    for (let i = 1; i < N - 1; i++) {
      const A = nodes[i - 1], B = nodes[i + 1], dx = B.x - A.x, dy = B.y - A.y, dz = B.z - A.z, d = Math.hypot(dx, dy, dz) || 1e-6, m = seg * 1.9;
      if (d >= m) continue;
      const wa = i - 1 === 0 ? 0 : i + 1 === N - 1 ? 1 : 0.5, wb = i + 1 === N - 1 ? 0 : i - 1 === 0 ? 1 : 0.5, k = (d - m) / d * 0.5;
      A.x += dx * k * wa; A.y += dy * k * wa; A.z += dz * k * wa;
      B.x -= dx * k * wb; B.y -= dy * k * wb; B.z -= dz * k * wb;
    }
    if (it % 4 === 3) for (let i = 1; i < N - 1; i++) {
      const p = nodes[i];
      // a hose does not fold sharply: ease each point a little towards the line of its neighbours
      const A = nodes[i - 1], B = nodes[i + 1];
      p.x += ((A.x + B.x) * 0.5 - p.x) * 0.12; p.z += ((A.z + B.z) * 0.5 - p.z) * 0.12;
      // lie on whatever is underneath, and slide round walls, trees and posts instead of through them
      const [nx, nz] = collide(p.x, p.z, p.y - 0.05); p.x = lerp(p.x, nx, 0.6); p.z = lerp(p.z, nz, 0.6);
      const e = Math.min(i, N - 1 - i), g = supportHeight(p.x, p.z, p.y + 0.25) + (e < 2 ? H.r : halfH);   // round by the couplings
      if (p.y < g) { p.y = g; const q = prev[i]; q.x = lerp(q.x, p.x, 0.5); q.z = lerp(q.z, p.z, 0.5); }
    }
  }
  updateHoseMesh(halfH);
  // the coupling at the far end (in your hands it is the first-person model instead)
  _pf2.subVectors(b, nodes[N - 2]); if (_pf2.lengthSq() < 1e-8) _pf2.set(0, 0, -1); _pf2.normalize();
  PUMP.dir.copy(_pf2); PUMP.mouth.copy(b).addScaledVector(_pf2, H.shank);
  if (PUMP.endModel) {
    const em = PUMP.endModel; em.visible = PUMP.carry !== 'hose';
    if (em.visible) {
      _pr2.set(0, 1, 0).cross(_pf2); if (_pr2.lengthSq() < 1e-4) _pr2.set(1, 0, 0); _pr2.normalize();
      _ph.crossVectors(_pf2, _pr2);                               // up, square to the hose
      _pm4.makeBasis(_pr2.negate(), _ph, _pq3.copy(_pf2).negate()); em.quaternion.setFromRotationMatrix(_pm4);   // its -Z along the flow
      em.position.copy(PUMP.mouth);
    }
  }
  // pumping: whenever the pump is down in some water, water comes out of the end
  const src = PUMP.carry === 'pump' ? null : pumpSource();
  PUMP.running = !!src;
  const flow = settings.pumpFlow ?? 1;                 // set in the settings panel
  const q = src ? 0.32 * flow * dt : 0;               // m³ this frame
  if (src === 'pool') TUB.poolLevel = Math.max(0, TUB.poolLevel - q / (35 * 1.8));
  else if (src === 'tub') TUB.level = Math.max(0, TUB.level - q / (4.6 * 0.8));
  else if (src === 'sand') { PUMP.acc += q; if (PUMP.acc > 0.04) { scoopAt(PUMP.pos.x, PUMP.pos.z, PUMP.acc); PUMP.acc = 0; } }
  if (q > 0) {
    // where it comes out
    const e = nodes[N - 1], ew = poolWhere(e.x, e.z), mo = PUMP.mouth;
    if (ew === 'pool' && src !== 'pool') TUB.poolLevel = Math.min(1, TUB.poolLevel + q / (35 * 1.8));
    else if (ew === 'tub' && src !== 'tub') TUB.level = Math.min(1, TUB.level + q / (4.6 * 0.8));
    else if (!ew && SAND.count && waterAt(e.x, e.z).level < e.y - 0.05 && groundHeight(e.x, e.z) > -0.5) { PUMP.pourAcc += q; if (PUMP.pourAcc > 0.06 * Math.max(1, flow)) { pourAt(e.x, e.z, PUMP.pourAcc); PUMP.pourAcc = 0; } }
    // the gush
    _pf2.subVectors(e, nodes[N - 3]).normalize();
    const fk = Math.sqrt(flow), n = Math.round(dt * 90 * Q.particles * Math.min(2.5, fk));
    for (let i = 0; i < n; i++) sprayDrop(mo.x, mo.y + 0.01, mo.z, _pf2.x * rand(1.5, 2.6) * fk + rand(-0.25, 0.25), _pf2.y * 2 * fk + rand(0.3, 1.0), _pf2.z * rand(1.5, 2.6) * fk + rand(-0.25, 0.25), rand(0.4, 0.8), rand(0.02, 0.045) * Math.min(1.6, fk));
    PUMP.ripT = (PUMP.ripT || 0) - dt;
    if (PUMP.ripT <= 0) { PUMP.ripT = 0.12; const w = waterAt(e.x + _pf2.x * 0.8, e.z + _pf2.z * 0.8); if (w.level > groundHeight(e.x, e.z) + 0.03) rippleDrop(e.x + _pf2.x * 0.8, e.z + _pf2.z * 0.8, 0.5, 0.03, 0.4); }
  }
  poseFloat(dt);
  const dc = Math.min(PUMP.pos.distanceTo(camera.position), nodes[N - 1].distanceTo(camera.position));
  if (AUDIO.pump) AUDIO.pump(PUMP.running ? Math.min(1.4, 0.5 + 0.5 * Math.sqrt(flow)) / (1 + (dc / 5) ** 2) : 0);
}

// the float switch rides up on the water and switches the motor on: up while the pump runs, hanging when it stops
function poseFloat(dt) {
  const want = PUMP.running ? -1.7 + 0.06 * Math.sin(P.t * 2.3) : 0;
  PUMP.floatA += (want - PUMP.floatA) * Math.min(1, dt * 2.5);
  if (PUMP.model.userData.nodes.float) assetPose(PUMP.model, 'float', 0, 0, PUMP.floatA);
}
// rebuild the hose's tube along the chain: a smooth curve through the points, an oval that is flat when the
// hose is empty and round when it is full (always round near the couplings)
const _hc = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], _hp = new THREE.Vector3(), _ht = new THREE.Vector3();
function updateHoseMesh(halfH) {
  const H = PUMP_HOSE, nodes = PUMP.nodes, N = PUMP.N, S = H.sub, sides = H.sides, g = PUMP.hose.geometry;
  const pos = g.attributes.position.array, nor = g.attributes.normal.array, uv = g.attributes.uv.array;
  const halfW = lerp(H.flat[0], H.r, PUMP.infl), rings = (N - 1) * S + 1, perim = TAU * H.r;
  let arc = 0;
  for (let r = 0; r < rings; r++) {
    const i = Math.min(N - 2, Math.floor(r / S)), t = r / S - i;
    const p0 = nodes[Math.max(0, i - 1)], p1 = nodes[i], p2 = nodes[i + 1], p3 = nodes[Math.min(N - 1, i + 2)];
    // Catmull-Rom point and tangent
    const t2 = t * t, t3 = t2 * t;
    for (const k of ['x', 'y', 'z']) {
      _hp[k] = 0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t3);
      _ht[k] = 0.5 * ((p2[k] - p0[k]) + 2 * (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t + 3 * (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t2);
    }
    if (_ht.lengthSq() < 1e-10) _ht.subVectors(p2, p1);
    _ht.normalize();
    _pr2.set(0, 1, 0).cross(_ht); if (_pr2.lengthSq() < 1e-4) _pr2.set(1, 0, 0); _pr2.normalize();   // across, level
    _ph.crossVectors(_ht, _pr2);                                                                        // up, square to the hose
    // round within a short way of either coupling
    const fromEnd = Math.min(r, rings - 1 - r) / S * PUMP.seg, round = 1 - smoothstep(0.05, 0.35, fromEnd);
    const aw = lerp(halfW, H.r, round), ah = lerp(halfH, H.r, round);
    if (r > 0) arc += PUMP.seg / S;
    for (let j = 0; j <= sides; j++) {
      const an = j / sides * TAU, c = Math.cos(an), sn = Math.sin(an), o = (r * (sides + 1) + j) * 3;
      // the oval, and its normal (the gradient of the ellipse)
      pos[o] = _hp.x + _pr2.x * c * aw + _ph.x * sn * ah; pos[o + 1] = _hp.y + _pr2.y * c * aw + _ph.y * sn * ah; pos[o + 2] = _hp.z + _pr2.z * c * aw + _ph.z * sn * ah;
      const nx = c / aw, ny = sn / ah, nl = Math.hypot(nx, ny);
      nor[o] = (_pr2.x * nx + _ph.x * ny) / nl; nor[o + 1] = (_pr2.y * nx + _ph.y * ny) / nl; nor[o + 2] = (_pr2.z * nx + _ph.z * ny) / nl;
      const u = (r * (sides + 1) + j) * 2; uv[u] = arc; uv[u + 1] = j / sides * perim;
    }
  }
  g.attributes.position.needsUpdate = true; g.attributes.normal.needsUpdate = true; g.attributes.uv.needsUpdate = true;
}
