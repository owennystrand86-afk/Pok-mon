
// ───────────────────── 16c. The biplane ─────────────────────
// An open-cockpit 1930s biplane parked on the beach (the Blender model models/biplane.py: a single-seat sport
// biplane with a seven-cylinder radial). Throttle up, roll down the sand and lift off. Local space: nose toward
// -z, up +y, right +x; the origin is the centre of mass.
// It is a rigid body: gravity, thrust, lift and drag act at the centre of mass, the controls and the airframe's
// stability as rates it is steered towards, and every point that can touch the ground (the two main wheels on
// their oleo legs, the tailwheel on its leaf spring, the wingtips, the cowl, the belly, the top) is a spring and
// a damper with friction. So a normal landing rolls out, a firm one bounces, a really hard one folds the
// undercarriage; braking too hard on the sand stands it on its nose; letting it swing on the ground can drag a
// wingtip. Trees, rocks and the cabin are solid: a wing that hits one (or the ground, or the sea) loses its
// outer panels, which smash into pieces, and the plane flies on lopsided. Hit something with the fuselage at
// speed and it is a crash.
const PLANE = {
  mesh: null, isAsset: false, home: null, x: 0, y: 0, z: 0, q: new THREE.Quaternion(), vel: new THREE.Vector3(), w: new THREE.Vector3(),
  throttle: 0, onGround: true, state: 'parked', stick: new THREE.Vector2(), head: { yaw: 0, pitch: 0 }, sinkT: 0, wreck: null, crashT: 0,
  wing: { l: 0, r: 0 }, propBroken: false, flipped: false, brake: 0, ctl: { pitch: 0, roll: 0 }, propA: 0, rpm: 0,
  wheelA: [0, 0], tailSteer: 0, oilT: 20, lastBump: 0, probesPrev: false, treeMap: null, lodPinned: false, disc: null,
};
// The measures (game axes, metres). The model's anchors and meta override these; they are also what the game
// falls back on without the asset pack.
const PL = {
  wheel: [new THREE.Vector3(-0.85, -1.56, -1.0), new THREE.Vector3(0.85, -1.56, -1.0)], wheelR: 0.36,
  tail: new THREE.Vector3(0, -0.72, 3.25), tailR: 0.10,
  tipU: new THREE.Vector3(4.40, 1.43, -0.92), tipL: new THREE.Vector3(4.10, -0.24, -0.27),
  stubU: new THREE.Vector3(3.0, 1.38, -0.92), stubL: new THREE.Vector3(3.0, -0.26, -0.27),
  hub: new THREE.Vector3(0, 0.06, -2.62), propR: 1.2, eye: new THREE.Vector3(0, 0.98, 1.04), brk: 2.9,
  upper: { y: 1.32, le: -1.575, c: 1.45, span: 4.4, dih: 0.026 }, lower: { y: -0.36, le: -0.875, c: 1.35, span: 4.1, dih: 0.052 },
  inertia: new THREE.Vector3(2.6, 3.6, 2.3),          // pitch, yaw, roll: squared radii of gyration (m²)
  susp: { k: 150, c: 6.5, travel: 0.22, mu: 0.75, cl: 30 }, tailSusp: { k: 60, c: 3.5, travel: 0.14, mu: 0.5, cl: 18 },
  com: new THREE.Vector3(0, 0, -0.8),                  // the centre of mass in the model (under the wings, behind the wheels)
  crashVs: 5.2,                                        // m/s into the ground on the wheels that folds the undercarriage
};
let PL_TAILDOWN = 0.195;                                 // nose up while it sits on its wheels and tailwheel
const PL_CT = [];                                         // contact points
const PL_PROBES = [];                                     // points that run into trees and walls
const planeMat = patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.62, metalness: 0.05 }), { key: 'plane' });
function plReadModel() {
  if (!assetHas('biplane')) return;
  const A = n => { const a = assetAnchor('biplane', n); return a ? a.rest.position.clone() : null; };
  const wl = A('wheel_l'), wr = A('wheel_r'), tl = A('tail'), tu = A('tip_ru'), tlo = A('tip_rl'), st = A('stubtip_r'), eye = A('eye');
  if (wl && wr) PL.wheel = [wl, wr];
  if (tl) PL.tail = tl;
  if (tu) PL.tipU = tu; if (tlo) PL.tipL = tlo; if (st) PL.stubL = st;
  if (eye) PL.eye = eye;
  const m = assetMeta('biplane').meta || {};
  if (m.prop) { PL.hub.set(0, m.prop.y, m.prop.z); PL.propR = m.prop.r; }
  if (m.com) PL.com.fromArray(m.com);
  if (m.gear) { PL.wheelR = m.gear.wheel_r; PL.tailR = m.gear.tail_r; }
  if (m.wing) {
    PL.brk = m.wing.brk;
    PL.upper = { y: m.wing.upper[1], le: m.wing.upper[2], c: m.wing.upper[3], span: m.wing.upper[0], dih: PL.upper.dih };
    PL.lower = { y: m.wing.lower[1], le: m.wing.lower[2], c: m.wing.lower[3], span: m.wing.lower[0], dih: PL.lower.dih };
    PL.stubU.set(PL.brk + 0.1, PL.upper.y + (PL.brk - 0.75) * PL.upper.dih + 0.03, PL.upper.le + PL.upper.c * 0.45);
  }
}
// from here on everything is measured from the centre of mass (body space); the model hangs off it (planeModel)
function plToBody() {
  if (PL.body) return; PL.body = true;
  const c = PL.com;
  for (const v of [...PL.wheel, PL.tail, PL.tipU, PL.tipL, PL.stubU, PL.stubL, PL.hub, PL.eye]) v.sub(c);
  for (const w of [PL.upper, PL.lower]) { w.y -= c.y; w.le -= c.z; }
}
function plSetupPoints() {
  const M = (x, y, z) => new THREE.Vector3(x, y, z).sub(PL.com);         // a point given in model space
  PL_TAILDOWN = -Math.atan2(PL.wheel[0].y - PL.tail.y, PL.tail.z - PL.wheel[0].z);
  PL_CT.length = 0;
  const add = (kind, p, o = {}) => PL_CT.push({ kind, p: p.clone(), touch: false, spin: 0, ...o });
  add('wheel', PL.wheel[0], { side: -1, s: PL.susp }); add('wheel', PL.wheel[1], { side: 1, s: PL.susp });
  add('tail', PL.tail, { s: PL.tailSusp });
  for (const sd of [-1, 1]) {
    add('tip', new THREE.Vector3(PL.tipL.x * sd, PL.tipL.y, PL.tipL.z), { side: sd, lower: true });
    add('tip', new THREE.Vector3(PL.tipU.x * sd, PL.tipU.y, PL.tipU.z), { side: sd, lower: false });
  }
  add('nose', M(0, -0.55, -2.34)); add('nose', M(0, 0.62, -2.34));
  add('belly', M(0, -0.50, -0.6)); add('belly', M(0, -0.42, 1.5)); add('belly', M(0, -0.22, 3.5));
  add('top', M(0, 1.47, -0.85)); add('top', M(0, 0.80, 1.65)); add('top', M(0, 1.24, 3.62));
  // probes for trees and walls: along the leading edges of both wings (inner and outer panels) and down the fuselage
  PL_PROBES.length = 0;
  const U = PL.upper, Lw = PL.lower;
  for (const sd of [-1, 1]) {
    for (const x of [0.9, 1.6, 2.3, 2.85, 3.35, 3.85, 4.3]) PL_PROBES.push({ zone: 'wing', side: sd, outer: x > PL.brk, r: 0.14, p: new THREE.Vector3(sd * x, U.y + Math.max(0, x - 0.75) * U.dih, U.le + 0.35) });
    for (const x of [0.8, 1.5, 2.2, 2.85, 3.3, 3.7, 4.05]) PL_PROBES.push({ zone: 'wing', side: sd, outer: x > PL.brk, r: 0.14, p: new THREE.Vector3(sd * x, Lw.y + (x - 0.36) * Lw.dih, Lw.le + 0.35) });
  }
  for (const [y, z, r] of [[0.06, -2.62, 0.6], [0.1, -1.4, 0.48], [0.1, 0.3, 0.46], [0.25, 2.0, 0.36], [0.5, 3.45, 0.45], [-1.2, -1.0, 0.45]]) PL_PROBES.push({ zone: 'body', side: 0, outer: false, r, p: M(0, y, z) });
  for (const pr of PL_PROBES) { pr.w = new THREE.Vector3(); pr.w0 = new THREE.Vector3(); }
}

// ---- the model ----
// A stand-in without the asset pack: a fuselage, two wings and a tail in plain colours, with the same named nodes.
function planeFallbackModel() {
  const g = new THREE.Group(), nodes = {};
  const box = (w, h, d, c, x, y, z, parent = g) => {
    const geo = new THREE.BoxGeometry(w, h, d), col = new Float32Array(geo.attributes.position.count * 3);
    for (let i = 0; i < col.length; i += 3) col.set(c, i);
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const m = new THREE.Mesh(geo, planeMat); m.position.set(x, y, z); m.castShadow = true; parent.add(m); return m;
  };
  const Y = [0.85, 0.62, 0.15], N = [0.06, 0.1, 0.2], W = [0.4, 0.26, 0.14], cz = -PL.com.z;   // built in body space
  box(0.84, 1.0, 5.6, N, 0, 0.1, 0.6 + cz);
  for (const s of [-1, 1]) {
    const k = s < 0 ? 'l' : 'r', node = nodes['wing_' + k] = new THREE.Group(); g.add(node);
    box(PL.brk - 0.3, 0.12, PL.upper.c, Y, s * (0.3 + PL.brk) / 2, PL.upper.y, PL.upper.le + PL.upper.c / 2);
    box(PL.brk - 0.4, 0.12, PL.lower.c, Y, s * (0.4 + PL.brk) / 2, PL.lower.y, PL.lower.le + PL.lower.c / 2);
    box(PL.upper.span - PL.brk, 0.12, PL.upper.c, Y, s * (PL.upper.span + PL.brk) / 2, PL.upper.y + 0.05, PL.upper.le + PL.upper.c / 2, node);
    box(PL.lower.span - PL.brk, 0.12, PL.lower.c, Y, s * (PL.lower.span + PL.brk) / 2, PL.lower.y + 0.1, PL.lower.le + PL.lower.c / 2, node);
    nodes['stub_' + k] = new THREE.Group(); g.add(nodes['stub_' + k]);
    box(0.06, 1.6, 0.06, W, s * PL.brk, 0.55, -0.6 + cz);
    const wh = nodes['wheel_' + k] = new THREE.Group(); wh.position.set(s * 0.85, -1.2, -1.0 + cz); g.add(wh); box(0.14, 0.72, 0.72, [0.05, 0.05, 0.05], 0, 0, 0, wh);
  }
  box(3.0, 0.06, 0.6, Y, 0, 0.2, 3.0 + cz); box(0.06, 1.0, 0.6, Y, 0, 0.7, 3.2 + cz);
  const prop = nodes.prop = new THREE.Group(); prop.position.copy(PL.hub); g.add(prop); box(0.14, 2.4, 0.05, W, 0, 0, 0, prop);
  g.userData = { nodes };
  return g;
}
// the model hangs in a group whose origin is the centre of mass
function planeModel() {
  const a = assetModel('biplane'); if (!a) return planeFallbackModel();
  const g = new THREE.Group(); a.position.copy(PL.com).negate(); g.add(a);
  g.userData = { nodes: a.userData.nodes, inner: a };
  return g;
}
function plNode(model, name) { return model && model.userData.nodes && model.userData.nodes[name]; }
function plPose(part, rx = 0, ry = 0, rz = 0) {
  const m = PLANE.mesh;
  if (PLANE.isAsset) { assetPose(m.userData.inner, part, rx, ry, rz); return; }
  const n = plNode(m, part); if (n) n.rotation.set(rx, ry, rz);
}
// show the wings as they are (intact or broken) on a model of the plane (the plane itself or a ghost)
function plShowWings(model, wl, wr) {
  for (const [k, b] of [['l', wl], ['r', wr]]) {
    const w = plNode(model, 'wing_' + k), s = plNode(model, 'stub_' + k);
    if (w) w.visible = !b; if (s) s.visible = !!b;
  }
}
// a model of the plane for another player's ghost (a fresh model: cloning would copy the asset bookkeeping)
function planeGhostModel() {
  const g = planeModel();
  plShowWings(g, 0, 0);
  if (PLANE.disc) { const d = PLANE.disc.clone(); d.material = d.material.clone(); d.material.opacity = 0.22; d.visible = true; g.add(d); }
  return g;
}
// the spinning propeller is drawn as a faint disc once the blades blur
function plPropDisc() {
  const g = new THREE.RingGeometry(0.12, PL.propR, 40, 2);
  const c = g.attributes.position, col = new Float32Array(c.count * 3);
  for (let i = 0; i < c.count; i++) { const r = Math.hypot(c.getX(i), c.getY(i)) / PL.propR; col.set(r > 0.75 ? [0.62, 0.48, 0.25] : [0.3, 0.19, 0.12], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
  m.position.copy(PL.hub); m.position.z -= 0.02; m.renderOrder = 3; m.visible = false;
  return m;
}
// a long flat stretch of beach to take off from
function planeSite() {
  let best = null;
  for (const side of [-1, 1]) for (const fw of [6, 9, 12]) {
    const p0 = LAYOUT.at(fw, side * 22), dir = { x: LAYOUT.R.x * side, z: LAYOUT.R.z * side };
    let run = 0;
    for (let d = 0; d < 260; d += 4) { const x = p0.x + dir.x * d, z = p0.z + dir.z * d, h = groundHeight(x, z); if (h < 0.6 || h > 4.5 || slopeAt(x, z) > 0.12 || (LAYOUT.dock && Math.hypot(x - LAYOUT.dock.x, z - LAYOUT.dock.z) < 16) || (CABIN.x && Math.hypot(x - CABIN.x, z - CABIN.z) < 16)) break; run = d; }
    if (!best || run > best.run) best = { p: p0, dir, run };
  }
  return best;
}
function buildPlane() {
  const site = planeSite(); if (!site) return;
  plReadModel(); plToBody(); plSetupPoints();
  const m = planeModel(); scene.add(m);
  PLANE.mesh = m; PLANE.isAsset = !!m.userData.inner;
  PLANE.disc = plPropDisc(); m.add(PLANE.disc);
  // the blades (their own material in the model; the hub and its bolts are another) hide inside the blur disc
  const rec = PLANE.isAsset && ASSETS.by.get('biplane'), pr = plNode(m, 'prop');
  PLANE.blades = rec && pr ? pr.children.filter(c => { const d = c.isMesh && rec.materials.find(md => md.name === c.name.split(':')[1]); return d && (d.name === 'prop_wood' || (d.src || []).includes('prop_wood')); }) : null;
  // the cockpit's small moving things cast no shadows
  PLANE.ckNodes = [];
  for (const n of ['stick', 'rudder_bar', 'throttle', 'compass', 'needle_asi', 'needle_alt', 'needle_rpm', 'needle_oilp', 'needle_oilt']) { const nd = plNode(m, n); if (nd) { PLANE.ckNodes.push(nd); nd.traverse(o => { if (o.isMesh) o.castShadow = false; }); } }
  plDebrisTypes();
  const yaw = Math.atan2(-site.dir.x, -site.dir.z);
  PLANE.home = { x: site.p.x, z: site.p.z, yaw };
  for (let d = -6; d < site.run; d += 6) EXCLUDE.push({ x: site.p.x + site.dir.x * d, z: site.p.z + site.dir.z * d, r: 7 });
  resetPlane();
  PLANE.seat = { x: PLANE.x, z: PLANE.z, y: groundHeight(PLANE.x, PLANE.z), r: 4, label: 'Fly the biplane', short: 'Fly', kind: 'plane' };
  INTERACT.push(PLANE.seat);
  PLACES.plane = { x: PLANE.x, z: PLANE.z, r: 16, name: 'The Old Biplane', sub: 'Throttle up and fly it off the beach' };
}
// put it back on the beach, whole
function resetPlane() {
  const H = PLANE.home; if (!H) return;
  PLANE.wreck = null;
  PLANE.mesh.visible = true;
  PLANE.x = H.x; PLANE.z = H.z;
  PLANE.q.setFromEuler(new THREE.Euler(PL_TAILDOWN, H.yaw, 0, 'YXZ'));
  PLANE.y = groundHeight(H.x, H.z) + planeGearHeight();
  PLANE.vel.set(0, 0, 0); PLANE.w.set(0, 0, 0); PLANE.throttle = 0; PLANE.state = 'parked'; PLANE.onGround = true; PLANE.sinkT = 0;
  PLANE.wing.l = PLANE.wing.r = 0; PLANE.crashWhy = null; PLANE.propBroken = false; PLANE.flipped = false; PLANE.brake = 0; PLANE.rpm = 0; PLANE.probesPrev = false;
  plShowWings(PLANE.mesh, 0, 0); plWingPoints();
  const pr = plNode(PLANE.mesh, 'prop'); if (pr) pr.visible = true;
  for (const c of PL_CT) c.touch = false;
  syncPlaneMesh(); planeAnimate(0, 0, 0, 0);
  if (PLANE.seat) { PLANE.seat.x = H.x; PLANE.seat.z = H.z; PLANE.seat.y = groundHeight(H.x, H.z); }
}
// how far the centre sits above the ground when resting on its wheels and tailwheel (the springs a little compressed)
function planeGearHeight() { return -PL.wheel[0].clone().applyEuler(new THREE.Euler(PL_TAILDOWN, 0, 0, 'YXZ')).y - 0.03; }
function syncPlaneMesh() { PLANE.mesh.position.set(PLANE.x, PLANE.y, PLANE.z); PLANE.mesh.quaternion.copy(PLANE.q); }
// level of detail: in the cockpit the plane always shows its full detail (the instruments live there)
function plPinLod(on) {
  if (!PLANE.isAsset || PLANE.lodPinned === on) return;
  PLANE.lodPinned = on;
  const a = PLANE.mesh.userData.inner, i = ASSETS.lod.findIndex(r => r.deref() === a);
  if (on) { if (i >= 0) ASSETS.lod.splice(i, 1); assetSetLod(a, 0); }
  else if (i < 0) ASSETS.lod.push(typeof WeakRef === 'function' ? new WeakRef(a) : { deref: () => a });
}
function boardPlane() {
  if (PLANE.state !== 'parked' && PLANE.state !== 'ground') return;
  P.mode = 'plane'; PLANE.state = 'ground'; PLANE.head.yaw = 0; PLANE.head.pitch = -0.05;
  if (TOOL.cur !== 'hands') setTool('hands');
  if (AUDIO.seat) AUDIO.seat('boat-seat');
  plPinLod(true);
  if (PLANE.propBroken) { showActivityHint('The propeller is broken. Climb out and bring the plane back from the menu', true); return; }
  showActivityHint(isTouch ? 'Joystick to fly (push forward for nose down) · ▲▼ throttle, hold ▼ at idle to brake · drag to look around' : 'W/S throttle (hold S at idle to brake) · mouse or arrows: stick (pull back to climb) · A/D roll and steer · E to get out on the ground');
}
function exitPlane(force) {
  if (!force && !(PLANE.onGround && PLANE.vel.length() < 3)) { showActivityHint('Land first!', true, 1.5); return; }
  const r = new THREE.Vector3(1, 0, 0).applyQuaternion(PLANE.q); r.y = 0; r.normalize();
  const x = PLANE.x - r.x * 2.4, z = PLANE.z - r.z * 2.4;           // out on the left, over the wing walk
  P.mode = 'walk'; P.pos.set(x, groundHeight(x, z) + EYE, z); P.vel.set(0, 0, 0); P.onGround = true; P.camY = P.pos.y;
  PLANE.throttle = 0; PLANE.state = PLANE.state === 'sunk' ? 'sunk' : 'ground';
  $('hud').hidden = true;
  plPinLod(false);
  if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
}

// ---- flight and ground physics ----
const _pf = new THREE.Vector3(), _pu = new THREE.Vector3(), _pr = new THREE.Vector3(), _pdq = new THREE.Quaternion(), _pe = new THREE.Euler(), _pv = new THREE.Vector3();
const _pn = new THREE.Vector3(), _pw = new THREE.Vector3(), _pom = new THREE.Vector3(), _pvp = new THREE.Vector3(), _pF = new THREE.Vector3(), _pT = new THREE.Vector3(), _pa = new THREE.Vector3(),
  _pdw = new THREE.Vector3(), _pqi = new THREE.Quaternion(), _pt1 = new THREE.Vector3(), _pt2 = new THREE.Vector3(), _pvd = new THREE.Vector3(), _pld = new THREE.Vector3(), _pc = new THREE.Vector3();
function updatePlane(dt, flying) {
  if (!PLANE.mesh) return;
  // the cockpit's small moving things are drawn only from close by (they are a dozen draw calls)
  const ck = flying || camera.position.distanceToSquared(PLANE.mesh.position) < 100;
  if (PLANE.ckNear !== ck && PLANE.ckNodes) { PLANE.ckNear = ck; for (const n of PLANE.ckNodes) n.visible = ck; }
  if (PLANE.state === 'sinking') return planeSinking(dt);
  if (PLANE.state === 'crashed' || PLANE.state === 'sunk') { updatePlaneWreck(dt); return; }
  if (PLANE.state === 'parked' && !flying) return;
  if (flying) P.shake = Math.max(0, (P.shake || 0) - dt * 2.5);
  // controls
  let thr = 0, pitchIn = 0, rollIn = 0, brake = 0;
  if (flying) {
    if (isTouch) { thr = (touch.up ? 1 : 0) - (touch.down ? 1 : 0); pitchIn = -input.my; rollIn = input.mx; PLANE.head.yaw -= input.lookX * 0.004; PLANE.head.pitch -= input.lookY * 0.004; input.lookX = input.lookY = 0; }
    else {
      thr = (keys.has('KeyW') ? 1 : 0) - (keys.has('KeyS') ? 1 : 0);
      PLANE.stick.x = clamp(PLANE.stick.x + input.lookX * 0.004 * settings.sensitivity, -1, 1); PLANE.stick.y = clamp(PLANE.stick.y + input.lookY * 0.004 * settings.sensitivity * (settings.invertY ? -1 : 1), -1, 1);
      input.lookX = input.lookY = 0;
      PLANE.stick.multiplyScalar(Math.exp(-dt * 2.2));                       // the stick drifts back to centre
      pitchIn = PLANE.stick.y + (keys.has('ArrowDown') ? 1 : 0) - (keys.has('ArrowUp') ? 1 : 0);
      rollIn = PLANE.stick.x + (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
    }
    PLANE.head.yaw = damp(PLANE.head.yaw, 0, isTouch ? 0.6 : 3, dt); PLANE.head.pitch = damp(PLANE.head.pitch, -0.05, isTouch ? 0.6 : 3, dt);
    // throttle; holding it closed brakes the wheels (the brakes come on progressively)
    if (thr < 0 && PLANE.throttle <= 0.001) brake = 1;
    PLANE.throttle = clamp(PLANE.throttle + thr * dt * 0.45, 0, 1);
    pitchIn = clamp(pitchIn, -1, 1); rollIn = clamp(rollIn, -1, 1);
  } else { PLANE.throttle = Math.max(0, PLANE.throttle - dt); brake = PLANE.vel.lengthSq() < 4 ? 1 : 0.3; }
  if (PLANE.propBroken || PLANE.flipped) PLANE.throttle = 0;
  PLANE.brake = damp(PLANE.brake, brake, brake > PLANE.brake ? 2.5 : 8, dt);
  PLANE.ctl.pitch = pitchIn; PLANE.ctl.roll = rollIn;
  const g0 = groundHeight(PLANE.x, PLANE.z), near = PLANE.y - Math.max(g0, 0) < 6;
  if (near) groundNormal(PLANE.x, PLANE.z, _pn); else _pn.set(0, 1, 0);
  const ev = { main: 0, mainBottom: false, tip: null, nose: 0, noseSpeed: 0, belly: 0, top: false, water: null, wheels: 0, prop: false };
  const sub = Math.max(2, Math.ceil(dt / 0.005)), h = dt / sub;
  for (let k = 0; k < sub; k++) planeStep(h, pitchIn, rollIn, near, ev);
  if (!near) { PLANE.onGround = false; for (const c of PL_CT) c.touch = false; }
  if (planeEvents(ev, flying)) return;
  if (planeObstacles(dt)) return;
  // rest: nobody aboard and stopped
  if (!flying && PLANE.onGround && PLANE.vel.lengthSq() < 0.01 && PLANE.w.lengthSq() < 0.001) PLANE.state = 'parked';
  // the moving parts, the instruments, the sound, the HUD
  const sf = PLANE.vel.dot(_pf.set(0, 0, -1).applyQuaternion(PLANE.q));
  PLANE.rpm = PLANE.propBroken ? 0 : damp(PLANE.rpm, flying || PLANE.throttle > 0 ? 8 + PLANE.throttle * 62 + Math.max(0, sf) * 0.45 : 0, 2.5, dt);
  planeAnimate(dt, pitchIn, rollIn, sf);
  if (flying) {
    const kmh = PLANE.vel.length() * 3.6, alt = PLANE.y - Math.max(0, groundHeight(PLANE.x, PLANE.z)) + PL.wheel[0].y;
    $('hud-speed').textContent = Math.round(kmh); $('hud-alt').textContent = Math.max(0, Math.round(alt)); $('hud-thr').style.width = Math.round(PLANE.throttle * 100) + '%';
    $('hud-vs').textContent = (PLANE.vel.y >= 0 ? '+' : '') + PLANE.vel.y.toFixed(1);
    $('hud-stall').hidden = PLANE.onGround || sf >= 19 / Math.sqrt(plLiftFactor());
    if (AUDIO.planeEngine) AUDIO.planeEngine(PLANE.propBroken ? 0 : PLANE.throttle, PLANE.vel.length(), !PLANE.propBroken);
    if (PLANE.throttle > 0.1 && PLANE.onGround && rng() < dt * 30 * PLANE.throttle && FX.spawn) { const t = _pw.set(0, -1.0, 1.0).applyQuaternion(PLANE.q); FX.spawn(PLANE.x + t.x + rand(-1, 1), groundHeight(PLANE.x, PLANE.z) + 0.1, PLANE.z + t.z + rand(-1, 1), rand(-1, 1), rand(0.5, 1.5), rand(-1, 1), rand(0.4, 0.9), rand(0.02, 0.04), 3, 6); }
  }
  syncPlaneMesh();
  if (PLANE.seat) { PLANE.seat.x = PLANE.x; PLANE.seat.z = PLANE.z; PLANE.seat.y = groundHeight(PLANE.x, PLANE.z); }
}
// what is left of the lift with broken wings (each side loses its outer panels: about a sixth of the lift)
function plLiftFactor() { return 1 - 0.16 * (PLANE.wing.l + PLANE.wing.r); }
// one small time step of the rigid body
function planeStep(h, pitchIn, rollIn, near, ev) {
  const q = PLANE.q, v = PLANE.vel, W = PLANE.wing;
  _pf.set(0, 0, -1).applyQuaternion(q); _pu.set(0, 1, 0).applyQuaternion(q); _pr.set(1, 0, 0).applyQuaternion(q);
  const s = v.length(), sf = v.dot(_pf), su = v.dot(_pu), sr = v.dot(_pr);
  const aoa = Math.atan2(-su, Math.max(sf, 0.5));
  const CL = aoa < 0.27 ? 0.35 + 5.0 * aoa : Math.max(0.15, 1.7 - 3.2 * (aoa - 0.27));
  const lift = 0.0175 * CL * sf * Math.abs(sf) * smoothstep(2, 8, sf) * plLiftFactor();
  const thrust = PLANE.propBroken ? 0 : PLANE.throttle * 9.5 * clamp(1 - sf / 92, 0, 1);
  const acc = _pa.set(0, -9.8, 0).addScaledVector(_pf, thrust);
  // lift is perpendicular to the flight path, in the plane's up direction
  if (s > 0.5) _pvd.copy(v).multiplyScalar(1 / s); else _pvd.copy(_pf);
  _pld.copy(_pu).addScaledVector(_pvd, -_pu.dot(_pvd)).normalize();
  acc.addScaledVector(_pld, lift);
  acc.addScaledVector(_pvd, -(0.0016 + 0.0175 * CL * CL * 0.05 + 0.0003 * (W.l + W.r)) * s * s);   // drag: parasitic, induced, splintered wood
  acc.addScaledVector(_pr, -sr * 1.5 * clamp(s / 25, 0, 1.5));             // the fuselage resists sideslip
  // rotation in body axes: the controls, weathervane stability and the turn you get from banking are rates the
  // airframe is steered towards, more firmly the faster the air flows over it
  const eff = clamp((sf - 4) / 26, 0, 1.25), aeroK = clamp(s / 18, 0.1, 1);
  const ground = PLANE.onGround;
  _pe.setFromQuaternion(q, 'YXZ');
  const bank = _pe.z;
  const ail = 1 - 0.42 * (W.l + W.r);                                       // the ailerons left on the plane
  const tp = pitchIn * 1.25 * eff - aoa * 1.6 * eff;
  const tr = -rollIn * 2.3 * eff * ail * (ground ? 0.15 : 1) + (W.l - W.r) * 0.75 * eff - (ground ? 0 : Math.sin(bank) * 0.15 * eff);   // dihedral: a slow return to level   // a lost wing panel drops that side
  const ty = Math.sin(bank) * 9.8 / Math.max(sf, 12) * (ground ? 0 : 1) - (sr / Math.max(s, 1)) * 1.5 * eff + (W.r - W.l) * 0.08 * eff;
  // contacts with the ground
  _pT.set(0, 0, 0); _pF.set(0, 0, 0);
  if (near) planeContactForces(rollIn, ev);
  v.addScaledVector(acc, h).addScaledVector(_pF, h);
  // contact torque (world) into body axes, divided by the inertia
  _pdw.copy(_pT).applyQuaternion(_pqi.copy(q).invert()).divide(PL.inertia);
  const w = PLANE.w;
  w.x = damp(w.x, tp, 5 * aeroK, h) + _pdw.x * h;
  w.z = damp(w.z, tr, 6 * aeroK, h) + _pdw.z * h;
  w.y = damp(w.y, ty, 4 * aeroK, h) + _pdw.y * h;
  // on the ground the pilot's feet keep it straight (rudder and tailwheel), up to what they can do: let it swing
  // too far, or brake one side hard, and it ground-loops
  PLANE.tailSteer = clamp(-rollIn * 0.45, -0.45, 0.45);
  if (ev.wheels > 0) {
    const vfw = v.dot(_pf), vl = v.dot(_pr), beta = Math.atan2(vl, Math.max(Math.abs(vfw), 1.5));
    const rateMax = lerp(0.8, 0.22, clamp((Math.abs(vfw) - 4) / 16, 0, 1)) * clamp(Math.abs(vfw) / 1.5, 0, 1);
    const want = -rollIn * rateMax - beta * 2.2 * clamp(Math.abs(vfw) / 6, 0, 1);
    const A = (1.2 + 1.3 * clamp(Math.abs(vfw) / 20, 0, 1) + 1.2 * PLANE.throttle) * (PLANE.flipped ? 0 : 1);
    w.y += clamp((want - w.y) * 6, -A, A) * h;
  }
  _pdq.setFromEuler(_pe.set(w.x * h, w.y * h, w.z * h, 'YXZ'));
  q.multiply(_pdq).normalize();
  PLANE.x += v.x * h; PLANE.y += v.y * h; PLANE.z += v.z * h;
}
// sand slows the wheels more than grass or rock
function plRolling(x, z) { const m = maskAt(x, z); return 0.03 + 0.08 * m[0] + 0.03 * (m[1] || 0); }
// the springs, dampers and friction of everything that touches the ground; adds their force (_pF) and torque (_pT)
function planeContactForces(rollIn, ev) {
  const q = PLANE.q, n = _pn, t = U.uTime.value;
  _pom.copy(PLANE.w).applyQuaternion(q);                   // angular velocity in the world
  _pt1.set(0, 0, -1).applyQuaternion(q); _pt1.addScaledVector(n, -_pt1.dot(n)).normalize();   // forward along the ground
  _pt2.crossVectors(_pt1, n);                                                                    // right along the ground
  let wheels = 0, any = false;
  for (const c of PL_CT) {
    _pw.copy(c.p).applyQuaternion(q);
    const wx = PLANE.x + _pw.x, wy = PLANE.y + _pw.y, wz = PLANE.z + _pw.z;
    const g = groundHeight(wx, wz);
    // over the sea, the water is what it meets
    if (g < 0.8) { const wl = oceanHeight(wx, wz, t); if (wl > g + 0.3 && wy < wl) { if (!ev.water || ev.water.kind === 'tip') ev.water = { kind: c.kind, side: c.side }; c.touch = false; continue; } }
    const d = (g - wy) * n.y;
    if (d <= 0) { c.touch = false; continue; }
    _pvp.crossVectors(_pom, _pw).add(PLANE.vel);
    const vn = _pvp.dot(n);
    const first = !c.touch; c.touch = true; any = true;
    if (c.kind === 'wheel' || c.kind === 'tail') {
      const S = c.s;
      let Fn = S.k * Math.min(d, S.travel) - S.c * vn * (vn > 0 ? 2.2 : 1);      // oleo legs damp the rebound harder
      if (d > S.travel) { Fn += 2200 * (d - S.travel) - 30 * vn; if (c.kind === 'wheel' && d > S.travel + 0.1) ev.mainBottom = true; }
      Fn = Math.max(0, Fn);
      if (c.kind === 'wheel' && first) ev.main = Math.min(ev.main, vn);
      wheels++;
      // rolling direction: the wheel's own; the tailwheel steers with the rudder
      let fx = _pt1.x, fy = _pt1.y, fz = _pt1.z, lx = _pt2.x, ly = _pt2.y, lz = _pt2.z;
      if (c.kind === 'tail' && PLANE.tailSteer) {
        const cs = Math.cos(PLANE.tailSteer), sn = Math.sin(PLANE.tailSteer);
        fx = _pt1.x * cs + _pt2.x * sn; fy = _pt1.y * cs + _pt2.y * sn; fz = _pt1.z * cs + _pt2.z * sn;
        lx = _pt2.x * cs - _pt1.x * sn; ly = _pt2.y * cs - _pt1.y * sn; lz = _pt2.z * cs - _pt1.z * sn;
      }
      const vf = _pvp.x * fx + _pvp.y * fy + _pvp.z * fz, vl = _pvp.x * lx + _pvp.y * ly + _pvp.z * lz;
      const br = c.kind === 'wheel' ? PLANE.brake * 0.22 * clamp(1 + c.side * rollIn * 0.8, 0.2, 1) : 0;   // steering with the brakes
      const Fr = -(plRolling(wx, wz) * clamp(vf * 3, -1, 1) + br * clamp(vf * 25, -1, 1)) * Fn;     // the brakes hold it still
      const Fl = -clamp(vl * S.cl, -S.mu * Fn, S.mu * Fn);
      _pv.set(n.x * Fn + fx * Fr + lx * Fl, n.y * Fn + fy * Fr + ly * Fl, n.z * Fn + fz * Fr + lz * Fl);
      c.spin = vf;
    } else {
      // skids: the airframe itself on the ground, stiff, with sliding friction
      const Fn = Math.max(0, 450 * d - 28 * vn);
      _pv.copy(_pvp).addScaledVector(n, -vn);                  // sliding velocity
      const vt = _pv.length(), mu = c.kind === 'tip' ? 0.6 : 0.5;
      const Ft = vt > 1e-4 ? Math.min(mu * Fn, vt * 30) / vt : 0;
      _pv.multiplyScalar(-Ft).addScaledVector(n, Fn);
      const sp = PLANE.vel.length();
      if (c.kind === 'tip') { if (!ev.tip || vn < ev.tip.vn) ev.tip = { side: c.side, vn, speed: sp, lower: c.lower }; }
      else if (c.kind === 'nose') { ev.nose = Math.min(ev.nose, vn - 1e-3); ev.noseSpeed = Math.max(ev.noseSpeed, sp); }
      else if (c.kind === 'belly') ev.belly = Math.min(ev.belly, vn - 1e-3);
      else if (c.kind === 'top') ev.top = true;
    }
    _pF.add(_pv);
    _pT.add(_pc.crossVectors(_pw, _pv));
  }
  ev.wheels = wheels;
  PLANE.onGround = any;
  // the propeller hitting the ground: the lowest point of its disc
  if (!PLANE.propBroken) {
    _pw.copy(PL.hub).applyQuaternion(q); _pv.set(0, 0, -1).applyQuaternion(q);
    const dn = _pc.set(0, -1, 0).addScaledVector(_pv, _pv.y).normalize();
    const px = PLANE.x + _pw.x + dn.x * PL.propR, py = PLANE.y + _pw.y + dn.y * PL.propR, pz = PLANE.z + _pw.z + dn.z * PL.propR;
    if (py < groundHeight(px, pz) - 0.02) ev.prop = true;
  }
}
// what the contacts mean: a bounce, a broken wing, a nose-over, or the end of the flight. True when it ended.
function planeEvents(ev, flying) {
  PLANE.lastEv = ev;
  const sp = PLANE.vel.length();
  if (ev.water) {
    if (ev.water.kind === 'tip') {
      if (!PLANE.wing[ev.water.side < 0 ? 'l' : 'r'] && sp > 5) { planeBreakWing(ev.water.side, 'water'); PLANE.vel.multiplyScalar(0.85); PLANE.w.y -= ev.water.side * 0.6; }
      else if (sp > 12) { planeDitch(); return true; }
    } else { planeDitch(); return true; }
  }
  if (ev.main < -PL.crashVs || (ev.mainBottom && ev.main < -3.5)) { planeExplode('The undercarriage folded'); return true; }
  if (ev.top && sp > 3) { planeExplode('It flipped over'); return true; }
  if (ev.top && !PLANE.flipped) { PLANE.flipped = true; if (!PLANE.propBroken) planePropStrike(); if (flying) showActivityHint('Upside down. Climb out and bring the plane back from the menu', true); }
  if (ev.belly < -4.5 || (ev.belly < 0 && sp > 18)) { planeExplode('You flew it into the ground'); return true; }
  if (ev.nose < 0) {
    if (ev.noseSpeed > 16 || ev.nose < -3.5) { planeExplode('Nose first into the ground'); return true; }
    ev.prop = true;
  }
  if (ev.prop && !PLANE.propBroken) {
    if (sp > 20) { planeExplode('The propeller dug in'); return true; }
    planePropStrike();
  }
  if (ev.tip) {
    const side = ev.tip.side, key = side < 0 ? 'l' : 'r';
    if (!PLANE.wing[key]) {
      if (ev.tip.vn < -4.5 && ev.tip.speed > 14) { planeExplode('It cartwheeled'); return true; }
      if (ev.tip.speed > 6) { planeBreakWing(side, 'ground'); PLANE.w.y -= side * 0.4; }
    } else if (ev.tip.speed > 16 || ev.tip.vn < -3.5) { planeExplode('It cartwheeled'); return true; }
  }
  // the thump of the wheels touching down
  if (ev.main < -0.6 && performance.now() - PLANE.lastBump > 250) {
    PLANE.lastBump = performance.now();
    if (AUDIO.planeBump) AUDIO.planeBump(clamp(-ev.main / 4, 0.1, 1));
    if (flying) P.shake = Math.max(P.shake || 0, clamp(-ev.main / 5, 0, 0.8));
    if (ev.main < -2.5 && flying) showActivityHint('Bounced it!', true, 1.5);
  }
  return false;
}
// the propeller strikes the ground: it splinters and the engine stops
function planePropStrike() {
  PLANE.propBroken = true; PLANE.throttle = 0; PLANE.rpm = 0;
  const pr = plNode(PLANE.mesh, 'prop'); if (pr) pr.visible = false;
  if (PLANE.disc) PLANE.disc.visible = false;
  plSpawnDebris([['spar', 4, PL.hub.x, PL.hub.y - 0.6, PL.hub.z]], 0.6);
  if (AUDIO.planeHit) AUDIO.planeHit(0.6);
  if (P.mode === 'plane') { P.shake = 1; showActivityHint('Prop strike! The engine has stopped', true, 4); }
}
// a wing side loses its outer panels (upper and lower, with their ailerons): they smash into pieces
function planeBreakWing(side, why) {
  const key = side < 0 ? 'l' : 'r'; if (PLANE.wing[key]) return;
  PLANE.wing[key] = 1;
  plShowWings(PLANE.mesh, PLANE.wing.l, PLANE.wing.r); plWingPoints();
  const U = PL.upper, L = PL.lower, xm = (PL.brk + U.span) / 2;
  plSpawnDebris([['panel', 3, side * xm, U.y + 0.1, U.le + U.c * 0.5], ['panel', 2, side * xm, L.y + 0.12, L.le + L.c * 0.5], ['tip', 1, side * (U.span - 0.2), U.y + 0.1, U.le + U.c * 0.5],
    ['spar', 4, side * xm, (U.y + L.y) / 2, U.le + 0.5], ['shred', 6, side * xm, (U.y + L.y) / 2, L.le + 0.6]], 1);
  if (AUDIO.planeHit) AUDIO.planeHit(1);
  if (P.mode === 'plane') {
    P.shake = 1;
    showActivityHint((side < 0 ? 'Left' : 'Right') + ' wing smashed! Hold the stick ' + (side < 0 ? 'right' : 'left') + ' to keep her level', true, 5);
    if (FX.lens && why === 'water') FX.lens(8);
  }
}
// which points touch the ground and run into trees, for the wings as they are now
function plWingPoints() {
  for (const c of PL_CT) {
    if (c.kind !== 'tip') continue;
    const broken = PLANE.wing[c.side < 0 ? 'l' : 'r'];
    const src = broken ? (c.lower ? PL.stubL : PL.stubU) : (c.lower ? PL.tipL : PL.tipU);
    c.p.set(Math.abs(src.x) * c.side, src.y, src.z);
  }
  for (const pr of PL_PROBES) pr.off = pr.zone === 'wing' && pr.outer && !!PLANE.wing[pr.side < 0 ? 'l' : 'r'];
}

// ---- debris: pieces of wing flying off, handed to the tree-fall system (instanced, tumbling, floating) ----
function plDebrisTypes() {
  if (TREEFALL.types.pl_panel) return;
  const parts = assetGeometries('biplane_bits', 0) || [];
  const fallback = { panel: () => new THREE.BoxGeometry(0.9, 0.1, 0.7), spar: () => new THREE.BoxGeometry(0.03, 0.06, 0.9), shred: () => new THREE.PlaneGeometry(0.5, 0.35), tip: () => new THREE.BoxGeometry(0.5, 0.08, 0.9) };
  const fbCol = { panel: [0.85, 0.62, 0.15], spar: [0.7, 0.55, 0.35], shred: [0.85, 0.62, 0.15], tip: [0.85, 0.62, 0.15] };
  for (const k of ['panel', 'spar', 'shred', 'tip']) {
    const a = parts.find(p => p.node === k);
    let geo, mat;
    if (a) { geo = a.geometry; mat = assetMaterial('biplane_bits', a.material); }
    else {
      geo = fallback[k](); const c = fbCol[k], col = new Float32Array(geo.attributes.position.count * 3); for (let i = 0; i < col.length; i += 3) col.set(c, i);
      geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
      mat = patch(new THREE.MeshLambertMaterial({ vertexColors: true, side: k === 'shred' ? THREE.DoubleSide : THREE.FrontSide }), { key: 'pl-bits-' + k });
    }
    const im = new THREE.InstancedMesh(geo, mat, k === 'shred' ? 60 : 40); im.count = 0; im.frustumCulled = false; im.castShadow = true; im.receiveShadow = true; scene.add(im);
    TREEFALL.types['pl_' + k] = { mesh: im, free: [], used: 0 };
  }
}
// list: [kind, count, x, y, z (plane space)], k: how violently. Returns the pieces.
function plSpawnDebris(list, k) {
  const out = [];
  for (const [kind, n, x, y, z] of list) {
    for (let i = 0; i < n; i++) {
      _pw.set(x + rand(-0.6, 0.6), y + rand(-0.2, 0.2), z + rand(-0.4, 0.4)).applyQuaternion(PLANE.q).add(_pv.set(PLANE.x, PLANE.y, PLANE.z));
      const vel = PLANE.vel.clone().multiplyScalar(rand(0.35, 0.8)).add(new THREE.Vector3(rand(-4, 4), rand(1, 5), rand(-4, 4)).multiplyScalar(k));
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, TAU), rand(0, TAU), rand(0, TAU)));
      const sc = kind === 'shred' ? rand(0.6, 1.3) : rand(0.8, 1.1);
      const before = TREEFALL.pieces.length;
      addPiece('pl_' + kind, _pw, q, new THREE.Vector3(sc, sc, sc), vel, new THREE.Vector3(rand(-8, 8), rand(-8, 8), rand(-8, 8)), kind === 'spar' ? 0.04 : 0.07, kind === 'spar' ? 0.8 : 1);
      if (TREEFALL.pieces.length > before || TREEFALL.pieces.length >= TREEFALL.max) out.push(TREEFALL.pieces[TREEFALL.pieces.length - 1]);
    }
  }
  if (FX.spawn) for (let i = 0; i < 26 * Q.particles; i++) FX.spawn(_pw.x + rand(-1, 1), _pw.y + rand(-0.5, 0.5), _pw.z + rand(-1, 1), PLANE.vel.x * 0.4 + rand(-3, 3), rand(0, 3), PLANE.vel.z * 0.4 + rand(-3, 3), rand(0.6, 1.4), rand(0.02, 0.05), 3, 9.8);
  return out;
}

// ---- trees, rocks and the cabin are solid ----
function plTreeAt(c) {
  if (!PLANE.treeMap) { PLANE.treeMap = new Map(); for (const t of allTrees()) PLANE.treeMap.set(Math.round(t.x * 20) + ',' + Math.round(t.z * 20), t); }
  return PLANE.treeMap.get(Math.round(c.x * 20) + ',' + Math.round(c.z * 20)) || null;
}
// distance in the ground plane from point (cx, cz) to the segment a-b, and where along it
const _pseg = { d: 0, t: 0 };
function plSeg2(cx, cz, ax, az, bx, bz) {
  const dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz;
  const t = L > 1e-9 ? clamp(((cx - ax) * dx + (cz - az) * dz) / L, 0, 1) : 0;
  _pseg.d = Math.hypot(ax + dx * t - cx, az + dz * t - cz); _pseg.t = t;
  return _pseg;
}
// does the probe (moving from a to b this frame) hit the collider c? The point it hit, or null.
function plHitCollider(c, a, b, r) {
  if (c.top < -1e8 || (U.uDestroyRect.value.w && destroyedAt(c.x, c.z) > 0.45)) return null;
  const t = plTreeAt(c);
  if (t) {
    if (t.down) return null;
    const palm = t.kind === 'palm', H = palm ? t.H : 8 * t.s;
    const tx = palm ? t.x + Math.cos(t.leanDir) * t.lean * t.H : t.x, tz = palm ? t.z + Math.sin(t.leanDir) * t.lean * t.H : t.z;
    // the trunk (a palm leans)
    if (b.y > t.y - 0.3 && b.y < t.y + (palm ? H : H * 0.72)) {
      const f = clamp((b.y - t.y) / H, 0, 1), cx = lerp(t.x, tx, f), cz = lerp(t.z, tz, f);
      if (plSeg2(cx, cz, a.x, a.z, b.x, b.z).d < c.r + r) return _pc.set(cx, b.y, cz);
    }
    // the heart of the crown
    const R = palm ? 1.1 * t.s : 1.6 * t.s, cy = palm ? t.y + H + 0.2 : t.y + H * 0.8;
    if (Math.abs(b.y - cy) < R + r) { const s = plSeg2(tx, tz, a.x, a.z, b.x, b.z); if (Math.hypot(s.d, lerp(a.y, b.y, s.t) - cy) < R + r) return _pc.set(tx, cy, tz); }
    return null;
  }
  // anything else: a post or a rock from the ground up to its top
  if (b.y > c.top || b.y < groundHeight(c.x, c.z) - 1) return null;
  return plSeg2(c.x, c.z, a.x, a.z, b.x, b.z).d < c.r + r ? _pc.set(c.x, b.y, c.z) : null;
}
function plHitWall(w, b, r) {
  if (b.y < w.y0 - r || b.y > w.y1 + r) return null;
  const dx = b.x - w.x, dz = b.z - w.z, c = Math.cos(w.rot), s = Math.sin(w.rot);
  const lx = dx * c - dz * s, lz = dx * s + dz * c;
  if (Math.abs(lx) > w.hx + r || Math.abs(lz) > w.hz + r) return null;
  return _pc.set(w.x, b.y, w.z);
}
function planeObstacles(dt) {
  const q = PLANE.q, sp = PLANE.vel.length();
  _pv.set(PLANE.x, PLANE.y, PLANE.z);
  for (const pr of PL_PROBES) { pr.w0.copy(pr.w); pr.w.copy(pr.p).applyQuaternion(q).add(_pv); }
  if (!PLANE.probesPrev) { PLANE.probesPrev = true; for (const pr of PL_PROBES) pr.w0.copy(pr.w); return false; }
  const reach = 6 + sp * dt, cands = [];
  COLLIDERS.query(PLANE.x, PLANE.z, reach, c => { if (Math.abs(c.x - PLANE.x) < reach + 2 && Math.abs(c.z - PLANE.z) < reach + 2) cands.push(c); });
  const walls = WALLS.filter(w => Math.abs(w.x - PLANE.x) < reach + w.hx + w.hz && Math.abs(w.z - PLANE.z) < reach + w.hx + w.hz);
  if (!cands.length && !walls.length) return false;
  for (const pr of PL_PROBES) {
    if (pr.off) continue;
    let hit = null, tree = null;
    for (const c of cands) { const h = plHitCollider(c, pr.w0, pr.w, pr.r); if (h) { hit = h.clone(); tree = plTreeAt(c); break; } }
    if (!hit) for (const w of walls) { const h = plHitWall(w, pr.w, pr.r); if (h) { hit = h.clone(); break; } }
    if (hit && plHit(pr, hit, tree)) return true;
  }
  return false;
}
// the plane runs into something solid: what breaks, and what stops. True when the flight ended.
function plHit(pr, at, tree) {
  PLANE.lastHit = { zone: pr.zone, outer: pr.outer, px: pr.p.x, py: pr.p.y, tree: tree ? tree.kind : null, at: at.toArray().map(v => +v.toFixed(2)) };
  const sp = PLANE.vel.length(), key = pr.side < 0 ? 'l' : 'r';
  const fell = () => { if (tree && sp > 16 && !tree.down) breakTree(tree, PLANE.vel.clone().setY(0).normalize(), clamp(sp * 0.35, 4, 18)); };
  if (pr.zone === 'wing' && pr.outer && !PLANE.wing[key] && sp > 5) {
    planeBreakWing(pr.side, 'tree'); fell();
    PLANE.vel.multiplyScalar(0.93); PLANE.w.y -= pr.side * 0.5; PLANE.w.z += pr.side * 0.15;
    return false;
  }
  if (pr.zone === 'wing' && sp > 5) {
    if (sp > 14) { fell(); planeExplode('A wing caught ' + (tree ? 'a tree' : 'something solid')); return true; }
    if (!PLANE.wing[key]) { planeBreakWing(pr.side, 'tree'); PLANE.vel.multiplyScalar(0.8); return false; }
  }
  if (pr.zone === 'body' && sp > 10) { fell(); planeExplode(tree ? 'You flew into a tree' : 'You crashed into it'); return true; }
  // slow: it just stops against it
  _pv.set(pr.w.x - at.x, 0, pr.w.z - at.z); if (_pv.lengthSq() < 1e-8) _pv.set(-PLANE.vel.x, 0, -PLANE.vel.z); _pv.normalize();
  const vn = PLANE.vel.dot(_pv);
  if (vn < 0) PLANE.vel.addScaledVector(_pv, -vn * 1.25);
  PLANE.x += _pv.x * 0.05; PLANE.z += _pv.z * 0.05;
  if (sp > 1.5 && performance.now() - PLANE.lastBump > 400) {
    PLANE.lastBump = performance.now();
    if (AUDIO.planeBump) AUDIO.planeBump(clamp(sp / 8, 0.2, 1));
    if (P.mode === 'plane') P.shake = Math.max(P.shake || 0, 0.5);
    if (pr.zone === 'body' && pr.p.z < -2 && !PLANE.propBroken && PLANE.rpm > 5) planePropStrike();
  }
  return false;
}

// ---- moving parts and instruments ----
function planeAnimate(dt, pitchIn, rollIn, sf) {
  const D = Math.PI / 180;
  PLANE.propA -= PLANE.rpm * dt;
  plPose('prop', 0, 0, PLANE.propA);
  if (PLANE.disc) { PLANE.disc.material.opacity = smoothstep(15, 45, PLANE.rpm) * 0.3; PLANE.disc.visible = PLANE.disc.material.opacity > 0.01 && !PLANE.propBroken; }
  // the blades blur into the disc at speed (the hub stays)
  if (PLANE.blades) for (const m of PLANE.blades) m.visible = PLANE.rpm < 48;
  // control surfaces follow the stick (the rudder is coordinated with it)
  plPose('aileron_lu', rollIn * 0.35); plPose('aileron_ll', rollIn * 0.35); plPose('aileron_ru', -rollIn * 0.35); plPose('aileron_rl', -rollIn * 0.35);
  plPose('elevator', -pitchIn * 0.4);
  plPose('rudder', 0, rollIn * 0.3); plPose('tailwheel', 0, -PLANE.tailSteer);
  plPose('stick', pitchIn * 0.28, 0, -rollIn * 0.28); plPose('rudder_bar', 0, rollIn * 0.25); plPose('throttle', -PLANE.throttle * 0.9);
  for (let i = 0; i < 2; i++) if (PL_CT[i] && PL_CT[i].touch) PLANE.wheelA[i] -= PL_CT[i].spin / PL.wheelR * dt;
  plPose('wheel_l', PLANE.wheelA[0]); plPose('wheel_r', PLANE.wheelA[1]);
  if (!PLANE.isAsset) return;
  // the instruments
  const mph = Math.max(0, sf) * 2.237, alt = Math.max(0, PLANE.y - Math.max(0, groundHeight(PLANE.x, PLANE.z)) + PL.wheel[0].y) * 3.281;
  PLANE.oilT = damp(PLANE.oilT, PLANE.rpm > 2 ? 70 + PLANE.throttle * 15 : 20, 0.02, dt);
  const dial = (v, lo, hi) => -(-150 + 300 * clamp((v - lo) / (hi - lo), 0, 1)) * D;
  plPose('needle_asi', 0, 0, dial(mph, 0, 160));
  plPose('needle_alt', 0, 0, -((alt % 1000) / 1000) * TAU);
  plPose('needle_rpm', 0, 0, dial(PLANE.rpm / 70 * 22, 0, 25));
  plPose('needle_oilp', 0, 0, dial(PLANE.rpm > 2 ? 55 + PLANE.throttle * 25 : 0, 0, 100));
  plPose('needle_oilt', 0, 0, dial(PLANE.oilT, 0, 100));
  _pe.setFromQuaternion(PLANE.q, 'YXZ');
  plPose('compass', 0, _pe.y, 0);
}

// ---- crashes ----
function planeExplode(why) {
  const x = PLANE.x, y = PLANE.y, z = PLANE.z, g = groundHeight(x, z);
  PLANE.state = 'crashed'; PLANE.crashWhy = why; PLANE.crashT = 0; PLANE.mesh.visible = false;
  const wasIn = P.mode === 'plane';
  // a fireball, burning wreckage and a scorched crater
  for (let i = 0; i < 70 * Q.particles; i++) FX.spawn(x + rand(-2, 2), y + rand(0, 2), z + rand(-2, 2), rand(-6, 6), rand(2, 12), rand(-6, 6), rand(0.6, 1.6), rand(0.06, 0.16), 4, 9.8);
  for (let i = 0; i < 26; i++) FX.spawn(x + rand(-3, 3), y + rand(0, 3), z + rand(-3, 3), rand(-1, 1), rand(1, 4), rand(-1, 1), rand(3, 7), rand(2, 5), 2, -0.2);
  for (let i = 0; i < 40 * Q.particles; i++) FX.spawn(x, g + 0.2, z, rand(-7, 7), rand(3, 9), rand(-7, 7), rand(0.8, 1.5), rand(0.03, 0.06), 3, 9.8);
  PLANE.boom = { x, y, z, t: 0 };
  blastTrees(x, z, 14, 14);
  if (maskAt(x, z)[0] > 0.5) { for (let i = 0; i < 6; i++) digAt(x + rand(-1.5, 1.5), z + rand(-1.5, 1.5)); }
  // the wreckage: pieces of the airframe thrown about, some of them burning
  const Uw = PL.upper, Lw = PL.lower;
  const wr = plSpawnDebris([['panel', 5, 0, Uw.y, Uw.le + 0.7], ['panel', 4, 0, Lw.y, Lw.le + 0.7], ['tip', 2, 0, Uw.y, Uw.le + 0.7], ['spar', 8, 0, 0.2, 0], ['shred', 10, 0, 0.3, 0.5]], 1.4);
  PLANE.wreck = wr.map((p, i) => ({ p, fire: i % 3 === 0 }));
  if (AUDIO.explode) AUDIO.explode(Math.hypot(camera.position.x - x, camera.position.z - z));
  if (wasIn) {
    $('hud').hidden = true; if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
    plPinLod(false);
    P.mode = 'dead'; P.shake = 1; P.dunk = 1;
    const fl = $('flash'); fl.style.transition = 'none'; fl.style.background = '#ffb070'; fl.style.opacity = 0.9; requestAnimationFrame(() => { fl.style.transition = 'opacity 1.4s ease-out'; fl.style.opacity = 0; setTimeout(() => fl.style.background = '', 1500); });
    toast(why || 'You crashed', 'You wake up back at the cabin');
    const fade = $('fade'); fade.style.transition = 'opacity 0.8s'; fade.style.opacity = 1;
    setTimeout(() => { spawnPlayer(); fade.style.opacity = 0; setTimeout(() => fade.style.transition = '', 900); }, 1600);
  }
}
function planeDitch() {
  PLANE.state = 'sinking'; PLANE.sinkT = 0;
  const wl = oceanHeight(PLANE.x, PLANE.z, U.uTime.value);
  splashAt(PLANE.x, wl, PLANE.z, 2.4); splashAt(PLANE.x - 3, wl, PLANE.z, 1.6); splashAt(PLANE.x + 3, wl, PLANE.z, 1.6);
  if (AUDIO.waveHit) AUDIO.waveHit(1.6);
  PLANE.vel.multiplyScalar(0.15);
  if (P.mode === 'plane') {
    $('hud').hidden = true; if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
    plPinLod(false);
    const r = new THREE.Vector3(1, 0, 0).applyQuaternion(PLANE.q);
    P.mode = 'swim'; P.pos.set(PLANE.x + r.x * 2.5, wl + 0.2, PLANE.z + r.z * 2.5); P.vel.set(0, 0, 0); P.dunk = 1; P.shake = 0.8;
    if (FX.lens) FX.lens(40);
    toast('Into the sea', 'The plane is going down');
  }
}
function planeSinking(dt) {
  PLANE.sinkT += dt;
  const floor = groundHeight(PLANE.x, PLANE.z) - PL.wheel[0].y - 0.2, wl = oceanHeight(PLANE.x, PLANE.z, U.uTime.value);
  // floats nose-down for a few seconds, then slips under and settles on the bottom
  const k = smoothstep(2.5, 14, PLANE.sinkT);
  PLANE.vel.multiplyScalar(Math.exp(-dt * 1.5));
  PLANE.x += PLANE.vel.x * dt; PLANE.z += PLANE.vel.z * dt;
  PLANE.y = lerp(wl - 0.4, floor, k);
  _pe.setFromQuaternion(PLANE.q, 'YXZ');
  PLANE.q.setFromEuler(new THREE.Euler(damp(_pe.x, -0.35 * (1 - k) + 0.05 * k, 0.8, dt), _pe.y, damp(_pe.z, 0.15, 0.5, dt), 'YXZ'));
  PLANE.rpm = damp(PLANE.rpm, 0, 3, dt); planeAnimate(dt, 0, 0, 0);
  if (rng() < dt * 12 * (1 - k * 0.7) && FX.bubbles) FX.bubbles(PLANE.x + rand(-2, 2), PLANE.y, PLANE.z + rand(-2, 2), 3);
  if (k < 0.3 && rng() < dt * 8) rippleDrop(PLANE.x + rand(-3, 3), PLANE.z + rand(-3, 3), 0.6, 0.15, 0.5);
  syncPlaneMesh();
  if (PLANE.sinkT > 15) { PLANE.state = 'sunk'; PLACES.planeWreck = { x: PLANE.x, z: PLANE.z, r: 18, under: true, name: 'The Sunken Biplane', sub: 'Lost to the sea' }; }
}
function updatePlaneWreck(dt) {
  PLANE.crashT += dt;
  if (PLANE.wreck && PLANE.crashT < 25) for (const w of PLANE.wreck) {
    const p = w.p && w.p.p; if (!p || !w.fire || rng() > dt * 10 || !FX.spawn) continue;
    FX.spawn(p.x + rand(-0.3, 0.3), p.y + 0.2, p.z + rand(-0.3, 0.3), rand(-0.3, 0.3), rand(1, 2.5), rand(-0.3, 0.3), rand(0.4, 0.9), rand(0.04, 0.09), 4, -0.5);
    if (rng() < 0.4) FX.spawn(p.x, p.y + 0.5, p.z, rand(-0.3, 0.3), rand(1, 2), rand(-0.3, 0.3), rand(3, 6), rand(1, 2.5), 2, -0.15);
  }
  // a new plane is waiting on the beach once you've walked away from the wreck
  if (PLANE.state === 'crashed' && P.mode !== 'plane' && Math.hypot(P.pos.x - PLANE.home.x, P.pos.z - PLANE.home.z) > 40 && PLANE.crashT > 30) resetPlane();
}
// the pilot's seat: position the player and the camera in the cockpit
const _pq = new THREE.Quaternion(), _peye = new THREE.Vector3();
function placeInPlane() {
  _peye.copy(PL.eye).applyQuaternion(PLANE.q).add(_pv.set(PLANE.x, PLANE.y, PLANE.z));
  P.pos.copy(_peye); P.camY = P.pos.y; P.vel.copy(PLANE.vel);
}
function cameraInPlane() {
  _peye.copy(PL.eye).applyQuaternion(PLANE.q).add(_pv.set(PLANE.x, PLANE.y, PLANE.z));
  camera.position.copy(_peye);
  const rough = PLANE.onGround ? Math.min(1, PLANE.vel.length() / 20) * (0.004 + 0.006 * plRolling(PLANE.x, PLANE.z) / 0.11) : 0.0015 * Math.min(1, PLANE.vel.length() / 40);
  const shake = (P.shake || 0) * 0.02 + rough;
  camera.position.y += (rng() - 0.5) * shake; camera.position.x += (rng() - 0.5) * shake * 0.5;
  _pq.setFromEuler(new THREE.Euler(PLANE.head.pitch + (rng() - 0.5) * (P.shake || 0) * 0.02, PLANE.head.yaw, 0, 'YXZ'));
  camera.quaternion.copy(PLANE.q).multiply(_pq);
  P.yaw = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ').y;
}
