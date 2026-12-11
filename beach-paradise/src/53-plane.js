// ───────────────────── 16c. The plane ─────────────────────
// A four-seat high-wing tourer parked on the beach (the Blender model models/c172.py: built like a 1970s Cessna 172M,
// at its real size: 11 m span, 1,100 kg, 150 hp). Throttle up, roll down the sand on the tricycle gear, rotate at
// about 55 knots and climb out. Local space: nose toward -z, up +y, right +x; the origin is the centre of mass.
// It is a rigid body: gravity, thrust, lift and drag act at the centre of mass, the controls and the airframe's
// stability as rates it is steered towards, and every point that can touch the ground (the main wheels on their
// spring-steel legs, the nosewheel on its oleo, the tail tie-down, the wingtips, the cowl, the belly, the roof) is a
// spring and a damper with friction. So a normal landing rolls out on the mains and then lowers the nose, a firm
// one bounces, a really hard one folds the gear, and landing on the nosewheel first can fold it (prop strike).
// Flaps (0, 10, 20, 30 degrees) give more lift and more drag. Trees, rocks and the cabin are solid: a wing that
// hits one (or the ground, or the sea) loses its outer panel outboard of the strut, which smashes into pieces,
// and the plane flies on lopsided. Hit something with the fuselage at speed and it is a crash.
const PLANE = {
  mesh: null, isAsset: false, home: null, x: 0, y: 0, z: 0, q: new THREE.Quaternion(), vel: new THREE.Vector3(), w: new THREE.Vector3(),
  throttle: 0, onGround: true, state: 'parked', stick: new THREE.Vector2(), head: { yaw: 0, pitch: 0 }, sinkT: 0, wreck: null, crashT: 0,
  wing: { l: 0, r: 0 }, propBroken: false, noseGone: false, flipped: false, brake: 0, ctl: { pitch: 0, roll: 0 }, propA: 0, rpm: 0,
  flaps: 0, flapA: 0, groundEffect: 1, door: 0, doorT: 0, wheelA: [0, 0, 0], noseSteer: 0, oilT: 20, lastBump: 0, probesPrev: false, treeMap: null, lodPinned: false, disc: null,
};
// The measures, in the model's space (origin on the ground under the firewall, game axes, metres). The model's
// anchors and meta override these; they are also what the game falls back on without the asset pack.
const PL = {
  main: [new THREE.Vector3(-1.265, 0, 1.46), new THREE.Vector3(1.265, 0, 1.46)], mainR: 0.222,
  nose: new THREE.Vector3(0, 0, -0.19), noseR: 0.188,
  tip: new THREE.Vector3(5.40, 2.07, 1.58), stub: new THREE.Vector3(3.15, 2.03, 0.97),
  hub: new THREE.Vector3(0, 1.205, -0.905), propR: 0.952, eye: new THREE.Vector3(-0.27, 1.745, 1.30), door: new THREE.Vector3(-1.0, 0, 0.85),
  wing: { span: 5.485, root: 0.56, y: 2.005, le: 0.62, chord: 1.636, tipChord: 1.12, te: 2.256, kink: 2.55, dih: 0.0302, brk: 3.03 },
  flap: [0.585, 3.005], flapSlide: [0, -0.13, 0.20],
  inertia: new THREE.Vector3(1.5, 2.2, 1.4),           // pitch, yaw, roll: squared radii of gyration (m²)
  susp: { k: 110, c: 9, travel: 0.22, mu: 0.75, cl: 30 }, noseSusp: { k: 100, c: 8, travel: 0.16, mu: 0.6, cl: 24 },
  com: new THREE.Vector3(0, 1.12, 1.00),               // the centre of mass: just behind the front seats, 70% on the mains
  crashVs: 5.2,                                         // m/s into the ground on the mains that folds the gear
  noseVs: 4.0,                                          // ... and on the nosewheel
  sink: 0.035,                                          // how far the tyres squash under the weight at rest
};
let PL_REST = 0;                                          // the attitude it sits at on its wheels (level)
const PL_CT = [];                                         // contact points
const PL_PROBES = [];                                     // points that run into trees and walls
const planeMat = patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.5, metalness: 0.05 }), { key: 'plane' });
function plReadModel() {
  if (!assetHas('c172')) return;
  const A = n => { const a = assetAnchor('c172', n); return a ? a.rest.position.clone() : null; };
  const wl = A('wheel_l'), wr = A('wheel_r'), ns = A('nose'), tp = A('tip_r'), st = A('stubtip_r'), eye = A('eye'), hub = A('hub'), dr = A('door_l');
  if (wl && wr) PL.main = [wl, wr];
  if (ns) PL.nose = ns; if (tp) PL.tip = tp; if (st) PL.stub = st; if (eye) PL.eye = eye; if (hub) PL.hub = hub; if (dr) PL.door = dr;
  const m = assetMeta('c172').meta || {};
  if (m.prop) PL.propR = m.prop.r;
  if (m.com) PL.com.fromArray(m.com);
  if (m.gear) { PL.mainR = m.gear.main_r; PL.noseR = m.gear.nose_r; }
  if (m.wing) Object.assign(PL.wing, { span: m.wing.span, y: m.wing.y, le: m.wing.le, chord: m.wing.chord, tipChord: m.wing.tip_chord, te: m.wing.te, kink: m.wing.kink, dih: m.wing.dihedral, brk: m.wing.brk });
  if (m.flaps) PL.flapSlide = m.flaps.slide;
}
// the wing in the model's space: the height and leading edge at a distance x from the centre line, and its chord
function plWingY(x) { const W = PL.wing; return W.y + Math.max(0, x - W.root) * Math.tan(W.dih); }
function plWingC(x) { const W = PL.wing; return x <= W.kink ? W.chord : W.chord + (W.tipChord - W.chord) * (x - W.kink) / (W.span - W.kink); }
function plWingLE(x) { return PL.wing.te - plWingC(x); }
// from here on everything is measured from the centre of mass (body space); the model hangs off it (planeModel)
function plToBody() {
  if (PL.body) return; PL.body = true;
  for (const v of [...PL.main, PL.nose, PL.tip, PL.stub, PL.hub, PL.eye, PL.door]) v.sub(PL.com);
}
function plSetupPoints() {
  const M = (x, y, z) => new THREE.Vector3(x, y, z).sub(PL.com);         // a point given in model space
  const lo = new THREE.Vector3(0, -PL.sink, 0);                            // the springs' points: a little below the tyres
  PL_REST = Math.atan((PL.main[0].y - PL.nose.y) / (PL.main[0].z - PL.nose.z));
  PL_CT.length = 0;
  const add = (kind, p, o = {}) => PL_CT.push({ kind, p: p.clone(), touch: false, spin: 0, ...o });
  add('wheel', PL.main[0].clone().add(lo), { side: -1, s: PL.susp }); add('wheel', PL.main[1].clone().add(lo), { side: 1, s: PL.susp });
  add('nosewheel', PL.nose.clone().add(lo), { s: PL.noseSusp });
  for (const sd of [-1, 1]) add('tip', new THREE.Vector3(Math.abs(PL.tip.x) * sd, PL.tip.y, PL.tip.z), { side: sd });
  add('nose', M(0, 0.62, -0.62)); add('nose', M(0, 1.2, -1.12));                         // the cowl's chin, the spinner
  add('belly', M(0, 0.64, 0.6)); add('belly', M(0, 0.70, 2.6)); add('belly', M(0, 0.86, 4.6));
  add('tail', M(0, 0.95, 6.45));                                                         // the tie-down ring under the tail
  add('top', M(0, 2.12, 1.4)); add('top', M(0, 2.62, 6.55)); add('top', M(0, 1.6, -0.6));
  // probes for trees and walls: along both leading edges (inside and outside the break), the gear and the fuselage
  PL_PROBES.length = 0;
  for (const sd of [-1, 1]) {
    for (const x of [0.9, 1.6, 2.3, 2.9, 3.45, 4.0, 4.55, 5.05, 5.4]) PL_PROBES.push({ zone: 'wing', side: sd, outer: x > PL.wing.brk, r: 0.16, p: M(sd * x, plWingY(x) - 0.06, plWingLE(x) + 0.3) });
    PL_PROBES.push({ zone: 'wing', side: sd, outer: false, r: 0.3, p: M(sd * 1.75, 0.75, 6.45) });                 // the stabiliser
    PL_PROBES.push({ zone: 'body', side: 0, outer: false, r: 0.3, p: M(sd * 1.2, 0.3, 1.46) });                     // the main gear
  }
  for (const [y, z, r] of [[1.15, -0.9, 0.5], [1.25, 0.2, 0.6], [1.3, 1.8, 0.58], [1.2, 3.6, 0.45], [1.25, 5.4, 0.38], [1.95, 6.5, 0.4], [0.35, -0.2, 0.3]]) PL_PROBES.push({ zone: 'body', side: 0, outer: false, nose: z < -0.5, r, p: M(0, y, z) });
  for (const pr of PL_PROBES) { pr.w = new THREE.Vector3(); pr.w0 = new THREE.Vector3(); }
}

// ---- the model ----
// A stand-in without the asset pack: a fuselage, a high wing, the tail and the gear in plain colours, with the
// same named nodes.
function planeFallbackModel() {
  const g = new THREE.Group(), nodes = {}, W = PL.wing, c = PL.com;
  const box = (w, h, d, col, x, y, z, parent = g) => {
    const geo = new THREE.BoxGeometry(w, h, d), cl = new Float32Array(geo.attributes.position.count * 3);
    for (let i = 0; i < cl.length; i += 3) cl.set(col, i);
    geo.setAttribute('color', new THREE.BufferAttribute(cl, 3));
    const m = new THREE.Mesh(geo, planeMat); m.position.set(x - c.x, y - c.y, z - c.z); m.castShadow = true; parent.add(m); return m;
  };
  const Wh = [0.92, 0.92, 0.9], R = [0.42, 0.09, 0.13], K = [0.05, 0.05, 0.05], G = [0.25, 0.3, 0.32];
  box(1.1, 1.15, 3.8, Wh, 0, 1.3, 0.75); box(1.12, 0.12, 3.6, R, 0, 1.05, 0.8); box(1.0, 0.5, 1.6, G, 0, 1.68, 0.9);
  box(0.6, 0.55, 3.6, Wh, 0, 1.25, 4.5); box(0.08, 1.25, 1.0, Wh, 0, 2.0, 6.4); box(3.45, 0.06, 0.8, Wh, 0, 1.08, 6.55);
  for (const s of [-1, 1]) {
    const k = s < 0 ? 'l' : 'r', node = nodes['wing_' + k] = new THREE.Group(); g.add(node);
    box(W.brk, 0.16, W.chord, Wh, s * W.brk / 2, W.y - 0.06, W.le + W.chord / 2);
    box(W.span - W.brk, 0.14, (W.chord + W.tipChord) / 2, Wh, s * (W.span + W.brk) / 2, plWingY((W.span + W.brk) / 2) - 0.06, W.te - (W.chord + W.tipChord) / 4, node);
    nodes['stub_' + k] = new THREE.Group(); g.add(nodes['stub_' + k]);
    const wh = nodes['wheel_' + k] = new THREE.Group(); wh.position.set(s * 1.265 - c.x, PL.mainR - c.y, 1.46 - c.z); g.add(wh); box(0.14, 0.44, 0.44, K, c.x, c.y, c.z, wh);
  }
  const ns = nodes.nose_steer = new THREE.Group(); ns.position.set(-c.x, 0.5 - c.y, -0.19 - c.z); g.add(ns); box(0.12, 0.38, 0.38, K, c.x, c.y - 0.31, c.z, ns);
  const prop = nodes.prop = new THREE.Group(); prop.position.copy(PL.hub); g.add(prop); box(0.12, 1.9, 0.04, [0.15, 0.15, 0.16], c.x, c.y, c.z, prop);
  g.userData = { nodes };
  return g;
}
// the model hangs in a group whose origin is the centre of mass
function planeModel() {
  const a = assetModel('c172'); if (!a) return planeFallbackModel();
  const g = new THREE.Group(); a.position.copy(PL.com).negate(); g.add(a);
  g.userData = { nodes: a.userData.nodes, inner: a };
  return g;
}
function plNode(model, name) { return model && model.userData.nodes && model.userData.nodes[name]; }
function plPose(part, rx = 0, ry = 0, rz = 0, slide = null) {
  const m = PLANE.mesh;
  if (PLANE.isAsset) { assetPose(m.userData.inner, part, rx, ry, rz, slide); return; }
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
  for (const n of plCockpitNames()) { const nd = plNode(g, n); if (nd) nd.visible = false; }
  if (PLANE.disc) { const d = PLANE.disc.clone(); d.material = d.material.clone(); d.material.opacity = 0.22; d.visible = true; g.add(d); }
  return g;
}
// the small moving things in the cockpit (each one is a draw call or two: they are drawn only from close by)
function plCockpitNames() {
  return ['yoke_l', 'yoke_r', 'pedal_l', 'pedal_r', 'throttle', 'mixture', 'flap_lever', 'trim_wheel', 'att_roll', 'hdg_card', 'tc_plane',
    ...['asi', 'alt', 'alt2', 'vsi', 'rpm', 'oilt', 'oilp', 'fuel_l', 'fuel_r'].map(k => 'needle_' + k)];
}
// the spinning propeller is drawn as a faint disc once the blades blur: dark metal with the painted tips
function plPropDisc() {
  const g = new THREE.RingGeometry(0.17, PL.propR, 40, 3);
  const c = g.attributes.position, col = new Float32Array(c.count * 3);
  for (let i = 0; i < c.count; i++) { const r = Math.hypot(c.getX(i), c.getY(i)) / PL.propR; col.set(r > 0.9 ? [0.85, 0.82, 0.78] : r > 0.84 ? [0.6, 0.15, 0.12] : [0.2, 0.2, 0.21], i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
  m.position.copy(PL.hub); m.position.z -= 0.03; m.renderOrder = 3; m.visible = false;
  return m;
}
// a long flat stretch of beach to take off from. A real 172 wants 250 m or more on sand; the island's longest
// strip is shorter (about 130 m, gently uphill), so the flight model gives it a short-field kick (see planeStep).
function planeSite() {
  let best = null;
  const ok = (x, z) => { const h = groundHeight(x, z); return !(h < 0.6 || h > 5 || slopeAt(x, z) > 0.12 || (LAYOUT.dock && Math.hypot(x - LAYOUT.dock.x, z - LAYOUT.dock.z) < 16) || (CABIN.x && Math.hypot(x - CABIN.x, z - CABIN.z) < 16)); };
  for (const side of [-1, 1]) for (const fw of [6, 9, 12]) {
    const p0 = LAYOUT.at(fw, side * 22), dir = { x: LAYOUT.R.x * side, z: LAYOUT.R.z * side };
    let run = 0, h0 = groundHeight(p0.x, p0.z);
    for (let d = 0; d < 300; d += 4) { const x = p0.x + dir.x * d, z = p0.z + dir.z * d, h = groundHeight(x, z); if (!ok(x, z) || Math.abs(h - h0) > 0.9) break; h0 = h; run = d; }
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
  // the blades (their own draw batch in the model; the spinner is another) hide inside the blur disc
  const rec = PLANE.isAsset && ASSETS.by.get('c172'), pr = plNode(m, 'prop'), bl = ['prop_back', 'prop_alu'];
  PLANE.blades = rec && pr ? pr.children.filter(c => { const d = c.isMesh && rec.materials.find(md => md.name === c.name.split(':')[1]); return d && (bl.includes(d.name) || (d.src || []).some(s => bl.includes(s))); }) : null;
  // the cockpit's small moving things cast no shadows
  PLANE.ckNodes = [];
  for (const n of plCockpitNames()) { const nd = plNode(m, n); if (nd) { PLANE.ckNodes.push(nd); nd.traverse(o => { if (o.isMesh) o.castShadow = false; }); } }
  plDebrisTypes();
  const yaw = Math.atan2(-site.dir.x, -site.dir.z);
  PLANE.home = { x: site.p.x, z: site.p.z, yaw, run: site.run };
  // keep the strip clear, and a widening lane beyond its end where no trees grow, so a 172 can climb out over the gully
  for (let d = -6; d < site.run + 240; d += 6) EXCLUDE.push({ x: site.p.x + site.dir.x * d, z: site.p.z + site.dir.z * d, r: d < site.run ? 8 : 9 + (d - site.run) * 0.07 });
  resetPlane();
  PLANE.seat = { x: PLANE.x, z: PLANE.z, y: groundHeight(PLANE.x, PLANE.z), r: 4.5, label: 'Fly the plane', short: 'Fly', kind: 'plane' };
  INTERACT.push(PLANE.seat);
  PLACES.plane = { x: PLANE.x, z: PLANE.z, r: 16, name: 'The Island Plane', sub: 'Four seats and one engine: throttle up and fly it off the beach' };
  // flaps: F lowers them a notch, R raises them; on a touch screen one button steps them down and back up
  addEventListener('keydown', e => { if (P.mode !== 'plane' || e.repeat) return; if (e.code === 'KeyF') plSetFlaps(PLANE.flaps + 1); else if (e.code === 'KeyR') plSetFlaps(PLANE.flaps - 1); });
  const fb = document.getElementById('t-flaps');
  if (fb) fb.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); plSetFlaps(PLANE.flaps >= 3 ? 0 : PLANE.flaps + 1); });
}
function plSetFlaps(n) {
  PLANE.flaps = clamp(n | 0, 0, 3);
  const t = 'Flaps ' + PLANE.flaps * 10 + '°', fb = document.getElementById('t-flaps'), hv = document.getElementById('hud-flaps');
  if (fb) fb.textContent = t; if (hv) hv.textContent = PLANE.flaps * 10;
  if (AUDIO.beep && P.mode === 'plane') AUDIO.beep();
}
// put it back on the beach, whole
function resetPlane() {
  const H = PLANE.home; if (!H) return;
  PLANE.wreck = null;
  PLANE.mesh.visible = true;
  PLANE.x = H.x; PLANE.z = H.z;
  PLANE.q.setFromEuler(new THREE.Euler(PL_REST, H.yaw, 0, 'YXZ'));
  PLANE.y = groundHeight(H.x, H.z) + planeGearHeight();
  PLANE.vel.set(0, 0, 0); PLANE.w.set(0, 0, 0); PLANE.throttle = 0; PLANE.state = 'parked'; PLANE.onGround = true; PLANE.sinkT = 0;
  PLANE.wing.l = PLANE.wing.r = 0; PLANE.crashWhy = null; PLANE.propBroken = false; PLANE.noseGone = false; PLANE.flipped = false; PLANE.brake = 0; PLANE.rpm = 0; PLANE.probesPrev = false;
  PLANE.flapA = 0; PLANE.door = 0; PLANE.doorT = 0; plSetFlaps(0);
  plShowWings(PLANE.mesh, 0, 0); plWingPoints();
  for (const n of ['prop', 'nose_steer']) { const nd = plNode(PLANE.mesh, n); if (nd) nd.visible = true; }
  for (const c of PL_CT) c.touch = false;
  syncPlaneMesh(); planeAnimate(0, 0, 0, 0);
  if (PLANE.seat) { PLANE.seat.x = H.x; PLANE.seat.z = H.z; PLANE.seat.y = groundHeight(H.x, H.z); }
}
// how far the centre sits above the ground when resting on its wheels (the springs squashed by its weight)
function planeGearHeight() { return -PL.main[0].clone().applyEuler(new THREE.Euler(PL_REST, 0, 0, 'YXZ')).y; }
function syncPlaneMesh() { PLANE.mesh.position.set(PLANE.x, PLANE.y, PLANE.z); PLANE.mesh.quaternion.copy(PLANE.q); }
// level of detail: in the cockpit the plane always shows its full detail (the instruments live there)
function plPinLod(on) {
  if (!PLANE.isAsset || PLANE.lodPinned === on) return;
  PLANE.lodPinned = on;
  const a = PLANE.mesh.userData.inner, i = ASSETS.lod.findIndex(r => r.deref() === a);
  if (on) { if (i >= 0) ASSETS.lod.splice(i, 1); assetSetLod(a, 0); }
  else if (i < 0) ASSETS.lod.push(typeof WeakRef === 'function' ? new WeakRef(a) : { deref: () => a });
}
// the pilot's door swings open to climb in or out, and shuts again
function plDoor(dt) {
  PLANE.doorT = Math.max(0, PLANE.doorT - dt);
  const want = PLANE.doorT > 0 ? 1 : 0;
  if (PLANE.door === want) return;
  PLANE.door = want > PLANE.door ? Math.min(1, PLANE.door + dt * 2.2) : Math.max(0, PLANE.door - dt * 1.6);
  plPose('door_l', 0, -1.15 * smoothstep(0, 1, PLANE.door), 0);
}
function plHideFlapsButton(h) { const fb = document.getElementById('t-flaps'); if (fb && fb.hidden !== h) fb.hidden = h; }
function boardPlane() {
  if (PLANE.state !== 'parked' && PLANE.state !== 'ground') return;
  P.mode = 'plane'; PLANE.state = 'ground'; PLANE.head.yaw = 0; PLANE.head.pitch = -0.08;
  if (TOOL.cur !== 'hands') setTool('hands');
  if (AUDIO.seat) AUDIO.seat('boat-seat');
  PLANE.doorT = 1.4;
  plPinLod(true); plSetFlaps(PLANE.flaps); plHideFlapsButton(!isTouch);
  if (PLANE.propBroken) { showActivityHint('The propeller is bent. Climb out and bring the plane back from the menu', true); return; }
  showActivityHint(isTouch ? 'Joystick to fly (pull back to climb) · ▲▼ throttle, hold ▼ at idle to brake · Flaps button: 10° for takeoff · drag to look around' : 'W/S throttle (hold S at idle to brake) · mouse or arrows: the yoke (pull back to climb) · A/D roll and steer · F/R flaps down/up (10° for takeoff) · E to get out on the ground');
}
function exitPlane(force) {
  if (!force && !(PLANE.onGround && PLANE.vel.length() < 3)) { showActivityHint('Land first!', true, 1.5); return; }
  _pw.copy(PL.door).applyQuaternion(PLANE.q);
  const x = PLANE.x + _pw.x, z = PLANE.z + _pw.z;                                         // out of the left door
  P.mode = 'walk'; P.pos.set(x, groundHeight(x, z) + EYE, z); P.vel.set(0, 0, 0); P.onGround = true; P.camY = P.pos.y;
  PLANE.throttle = 0; PLANE.state = PLANE.state === 'sunk' ? 'sunk' : 'ground'; PLANE.doorT = 1.4;
  $('hud').hidden = true; plHideFlapsButton(true);
  plPinLod(false);
  if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
}

// ---- flight and ground physics ----
const _pf = new THREE.Vector3(), _pu = new THREE.Vector3(), _pr = new THREE.Vector3(), _pdq = new THREE.Quaternion(), _pe = new THREE.Euler(), _pv = new THREE.Vector3();
const _pn = new THREE.Vector3(), _pw = new THREE.Vector3(), _pom = new THREE.Vector3(), _pvp = new THREE.Vector3(), _pF = new THREE.Vector3(), _pT = new THREE.Vector3(), _pa = new THREE.Vector3(),
  _pdw = new THREE.Vector3(), _pqi = new THREE.Quaternion(), _pt1 = new THREE.Vector3(), _pt2 = new THREE.Vector3(), _pvd = new THREE.Vector3(), _pld = new THREE.Vector3(), _pc = new THREE.Vector3();
function updatePlane(dt, flying) {
  if (!PLANE.mesh) return;
  plDoor(dt);
  if (!flying) plHideFlapsButton(true);
  // the cockpit's small moving things are drawn only from close by (they are a few dozen draw calls)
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
      PLANE.stick.multiplyScalar(Math.exp(-dt * 2.2));                       // the yoke drifts back to centre
      pitchIn = PLANE.stick.y + (keys.has('ArrowDown') ? 1 : 0) - (keys.has('ArrowUp') ? 1 : 0);
      rollIn = PLANE.stick.x + (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
    }
    PLANE.head.yaw = damp(PLANE.head.yaw, 0, isTouch ? 0.6 : 3, dt); PLANE.head.pitch = damp(PLANE.head.pitch, -0.08, isTouch ? 0.6 : 3, dt);
    // throttle; holding it closed brakes the wheels (the brakes come on progressively)
    if (thr < 0 && PLANE.throttle <= 0.001) brake = 1;
    PLANE.throttle = clamp(PLANE.throttle + thr * dt * 0.9, 0, 1);
    pitchIn = clamp(pitchIn, -1, 1); rollIn = clamp(rollIn, -1, 1);
  } else { PLANE.throttle = Math.max(0, PLANE.throttle - dt); brake = PLANE.vel.lengthSq() < 4 ? 1 : 0.3; }
  if (PLANE.propBroken || PLANE.flipped) PLANE.throttle = 0;
  PLANE.brake = damp(PLANE.brake, brake, brake > PLANE.brake ? 2.5 : 8, dt);
  PLANE.ctl.pitch = pitchIn; PLANE.ctl.roll = rollIn;
  // the flaps run down or up at about 6 degrees a second, like the electric ones
  const fT = PLANE.flaps * 10 * Math.PI / 180;
  PLANE.flapA = PLANE.flapA < fT ? Math.min(fT, PLANE.flapA + dt * 0.105) : Math.max(fT, PLANE.flapA - dt * 0.105);
  const g0 = groundHeight(PLANE.x, PLANE.z), near = PLANE.y - Math.max(g0, 0) < 9;
  PLANE.groundEffect = 1 + 0.15 * clamp(1 - (PLANE.y - Math.max(g0, 0) - 1.1) / 5, 0, 1);
  if (near) groundNormal(PLANE.x, PLANE.z, _pn); else _pn.set(0, 1, 0);
  const ev = { main: 0, mainBottom: false, nosewheel: 0, noseSpeed2: 0, tip: null, nose: 0, noseSpeed: 0, belly: 0, tail: 0, top: false, water: null, wheels: 0, prop: false };
  const sub = Math.max(2, Math.ceil(dt / 0.005)), h = dt / sub;
  for (let k = 0; k < sub; k++) planeStep(h, pitchIn, rollIn, near, ev);
  if (!near) { PLANE.onGround = false; for (const c of PL_CT) c.touch = false; }
  if (planeEvents(ev, flying)) return;
  if (planeObstacles(dt)) return;
  // rest: nobody aboard and stopped
  if (!flying && PLANE.onGround && PLANE.vel.lengthSq() < 0.01 && PLANE.w.lengthSq() < 0.001) PLANE.state = 'parked';
  // the moving parts, the instruments, the sound, the HUD
  const sf = PLANE.vel.dot(_pf.set(0, 0, -1).applyQuaternion(PLANE.q));
  PLANE.rpm = PLANE.propBroken ? 0 : damp(PLANE.rpm, flying || PLANE.throttle > 0 ? 20 + PLANE.throttle * 52 + Math.max(0, sf) * 0.08 : 0, 2.5, dt);
  planeAnimate(dt, pitchIn, rollIn, sf);
  if (flying) {
    const kmh = PLANE.vel.length() * 3.6, alt = PLANE.y - Math.max(0, groundHeight(PLANE.x, PLANE.z)) + PL.main[0].y;
    $('hud-speed').textContent = Math.round(kmh); $('hud-alt').textContent = Math.max(0, Math.round(alt)); $('hud-thr').style.width = Math.round(PLANE.throttle * 100) + '%';
    $('hud-vs').textContent = (PLANE.vel.y >= 0 ? '+' : '') + PLANE.vel.y.toFixed(1);
    $('hud-stall').hidden = PLANE.onGround || sf >= plStallSpeed() * 1.08;
    plHideFlapsButton(!isTouch);
    if (AUDIO.planeEngine) AUDIO.planeEngine(PLANE.propBroken ? 0 : PLANE.throttle, PLANE.vel.length(), !PLANE.propBroken);
    if (PLANE.throttle > 0.1 && PLANE.onGround && rng() < dt * 30 * PLANE.throttle && FX.spawn) { const t = _pw.set(0, -1.0, 1.4).applyQuaternion(PLANE.q); FX.spawn(PLANE.x + t.x + rand(-1, 1), groundHeight(PLANE.x, PLANE.z) + 0.1, PLANE.z + t.z + rand(-1, 1), rand(-1, 1), rand(0.5, 1.5), rand(-1, 1), rand(0.4, 0.9), rand(0.02, 0.04), 3, 6); }
  }
  syncPlaneMesh();
  if (PLANE.seat) { PLANE.seat.x = PLANE.x; PLANE.seat.z = PLANE.z; PLANE.seat.y = groundHeight(PLANE.x, PLANE.z); }
}
// what is left of the lift with broken wings (each side loses its panel outboard of the strut: a fifth of the lift)
function plLiftFactor() { return 1 - 0.2 * (PLANE.wing.l + PLANE.wing.r); }
// the wing: lift coefficient against the angle of attack (radians) with the flaps at n tens of degrees. It stalls
// at about 15 degrees and loses lift gently past that; the flaps add lift and stall a little earlier.
function plCL(aoa, n) {
  const a0 = 0.263 - 0.01 * n, base = 0.35 + 0.2 * n;
  if (aoa < a0) return Math.max(-0.9, base + 5.2 * aoa);
  const top = base + 5.2 * a0;
  return Math.max(top * 0.55, top - 2.5 * (aoa - a0));
}
// level-flight stall speed as it is now (flaps, broken wings): about 25 m/s clean, 22 m/s with full flaps
function plStallSpeed() { const n = PLANE.flapA / 0.1745; return Math.sqrt(9.8 / (0.009 * plCL(0.263 - 0.01 * n - 1e-4, n) * plLiftFactor())); }
// one small time step of the rigid body. Accelerations: lift 0.009·CL·v² (½ρS/m for 16.2 m² and 1,100 kg),
// drag 0.009·v²·(0.031 + 0.057·CL² + flaps), thrust falling off with speed (150 hp on a fixed-pitch propeller):
// a cruise of about 57 m/s and a climb of about 3.5 m/s at 38 m/s.
function planeStep(h, pitchIn, rollIn, near, ev) {
  const q = PLANE.q, v = PLANE.vel, W = PLANE.wing;
  _pf.set(0, 0, -1).applyQuaternion(q); _pu.set(0, 1, 0).applyQuaternion(q); _pr.set(1, 0, 0).applyQuaternion(q);
  const s = v.length(), sf = v.dot(_pf), su = v.dot(_pu), sr = v.dot(_pr);
  const aoa = Math.atan2(-su, Math.max(sf, 0.5)), n = PLANE.flapA / 0.1745;
  const CL = plCL(aoa, n);
  const lift = 0.009 * CL * sf * Math.abs(sf) * smoothstep(2, 8, sf) * plLiftFactor() * PLANE.groundEffect;   // more lift within half a span of the ground
  const thrust = PLANE.propBroken ? 0 : PLANE.throttle * plThrust(sf);
  const acc = _pa.set(0, -9.8, 0).addScaledVector(_pf, thrust);
  // lift is perpendicular to the flight path, in the plane's up direction
  if (s > 0.5) _pvd.copy(v).multiplyScalar(1 / s); else _pvd.copy(_pf);
  _pld.copy(_pu).addScaledVector(_pvd, -_pu.dot(_pvd)).normalize();
  acc.addScaledVector(_pld, lift);
  const CD = 0.031 + 0.057 * CL * CL + 0.05 * Math.pow(n / 3, 1.6) + 0.012 * (W.l + W.r) + (PLANE.noseGone ? 0.01 : 0);   // parasitic, induced, flaps, torn metal
  acc.addScaledVector(_pvd, -0.009 * CD * s * s);
  acc.addScaledVector(_pr, -sr * 1.5 * clamp(s / 25, 0, 1.5));             // the fuselage resists sideslip
  // rotation in body axes: the controls, weathervane stability and the turn you get from banking are rates the
  // airframe is steered towards, more firmly the faster the air flows over it
  const eff = clamp((sf - 5) / 28, 0, 1.3), aeroK = clamp(s / 18, 0.1, 1);
  const ground = PLANE.onGround;
  _pe.setFromQuaternion(q, 'YXZ');
  const bank = _pe.z;
  const ail = 1 - 0.45 * (W.l + W.r);                                       // the ailerons left on the plane
  const tp = pitchIn * 0.75 * eff - aoa * 1.7 * eff;                       // it trims itself to fly at a small angle of attack
  const tr = -rollIn * 1.25 * eff * ail * (ground ? 0.15 : 1) + (W.l - W.r) * 0.55 * eff - (ground ? 0 : Math.sin(bank) * 0.12 * eff);   // a lost panel drops that side; dihedral levels it slowly
  const ty = Math.sin(bank) * 9.8 / Math.max(sf, 12) * (ground ? 0 : 1) - (sr / Math.max(s, 1)) * 1.5 * eff + (W.r - W.l) * 0.06 * eff;
  // contacts with the ground
  _pT.set(0, 0, 0); _pF.set(0, 0, 0);
  if (near) planeContactForces(rollIn, ev);
  v.addScaledVector(acc, h).addScaledVector(_pF, h);
  // contact torque (world) into body axes, divided by the inertia
  _pdw.copy(_pT).applyQuaternion(_pqi.copy(q).invert()).divide(PL.inertia);
  const w = PLANE.w;
  w.x = damp(w.x, tp, 5 * aeroK, h) + _pdw.x * h;
  w.z = damp(w.z, tr, 4.5 * aeroK, h) + _pdw.z * h;
  w.y = damp(w.y, ty, 4 * aeroK, h) + _pdw.y * h;
  // on the ground the nosewheel steers with the rudder pedals (less as the speed builds and the rudder takes over)
  PLANE.noseSteer = PLANE.noseGone ? 0 : rollIn * lerp(0.45, 0.1, clamp(Math.abs(sf) / 20, 0, 1));
  if (ev.wheels > 0) {
    const vfw = v.dot(_pf), vl = v.dot(_pr), beta = Math.atan2(vl, Math.max(Math.abs(vfw), 1.5));
    const rateMax = lerp(0.7, 0.2, clamp((Math.abs(vfw) - 4) / 16, 0, 1)) * clamp(Math.abs(vfw) / 1.5, 0, 1);
    const want = -rollIn * rateMax * (PLANE.noseGone ? 0.2 : 1) - beta * 2.6 * clamp(Math.abs(vfw) / 6, 0, 1);
    const A = (1.4 + 1.3 * clamp(Math.abs(vfw) / 20, 0, 1) + 1.0 * PLANE.throttle) * (PLANE.flipped ? 0 : 1);
    w.y += clamp((want - w.y) * 6, -A, A) * h;
  }
  _pdq.setFromEuler(_pe.set(w.x * h, w.y * h, w.z * h, 'YXZ'));
  q.multiply(_pdq).normalize();
  PLANE.x += v.x * h; PLANE.y += v.y * h; PLANE.z += v.z * h;
}
// full-throttle thrust (m/s²) against airspeed: strong at low speed (a short-field kick: the island's strip is half
// what a real one needs, and the ground rises beyond it), 1.75 at the 38 m/s best-rate climb, about 1.1 at the 57 m/s
// cruise and nothing at 85 m/s
const PL_THRUST = [[0, 8], [20, 5], [30, 3.4], [38, 1.75], [57, 1.09], [85, 0]];
function plThrust(v) {
  const T = PL_THRUST; v = clamp(v, 0, 85);
  for (let i = 1; i < T.length; i++) if (v <= T[i][0]) return lerp(T[i - 1][1], T[i][1], (v - T[i - 1][0]) / (T[i][0] - T[i - 1][0]));
  return 0;
}
// sand slows the wheels more than grass or rock (the plane's big tyres roll on the firm beach)
function plRolling(x, z) { const m = maskAt(x, z); return 0.02 + 0.03 * m[0] + 0.025 * (m[1] || 0); }
// the springs, dampers and friction of everything that touches the ground; adds their force (_pF) and torque (_pT)
function planeContactForces(rollIn, ev) {
  const q = PLANE.q, n = _pn, t = U.uTime.value;
  _pom.copy(PLANE.w).applyQuaternion(q);                   // angular velocity in the world
  _pt1.set(0, 0, -1).applyQuaternion(q); _pt1.addScaledVector(n, -_pt1.dot(n)).normalize();   // forward along the ground
  _pt2.crossVectors(_pt1, n);                                                                    // right along the ground
  let wheels = 0, any = false;
  for (const c of PL_CT) {
    if (c.kind === 'nosewheel' && PLANE.noseGone) { c.touch = false; continue; }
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
    if (c.kind === 'wheel' || c.kind === 'nosewheel') {
      const S = c.s;
      let Fn = S.k * Math.min(d, S.travel) - S.c * vn * (vn > 0 ? 2.2 : 1);      // the legs damp the rebound harder
      if (d > S.travel) { Fn += 2200 * (d - S.travel) - 30 * vn; if (d > S.travel + 0.1) ev.mainBottom = ev.mainBottom || c.kind === 'wheel'; }
      Fn = Math.max(0, Fn);
      if (first) { if (c.kind === 'wheel') ev.main = Math.min(ev.main, vn); else { ev.nosewheel = Math.min(ev.nosewheel, vn); ev.noseSpeed2 = PLANE.vel.length(); } }
      wheels++;
      // rolling direction: the wheel's own; the nosewheel steers
      let fx = _pt1.x, fy = _pt1.y, fz = _pt1.z, lx = _pt2.x, ly = _pt2.y, lz = _pt2.z;
      if (c.kind === 'nosewheel' && PLANE.noseSteer) {
        const cs = Math.cos(PLANE.noseSteer), sn = Math.sin(PLANE.noseSteer);
        fx = _pt1.x * cs + _pt2.x * sn; fy = _pt1.y * cs + _pt2.y * sn; fz = _pt1.z * cs + _pt2.z * sn;
        lx = _pt2.x * cs - _pt1.x * sn; ly = _pt2.y * cs - _pt1.y * sn; lz = _pt2.z * cs - _pt1.z * sn;
      }
      const vf = _pvp.x * fx + _pvp.y * fy + _pvp.z * fz, vl = _pvp.x * lx + _pvp.y * ly + _pvp.z * lz;
      const br = c.kind === 'wheel' ? PLANE.brake * 0.26 * clamp(1 + c.side * rollIn * 0.8, 0.2, 1) : 0;   // toe brakes on the mains, harder on the side you steer to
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
      if (c.kind === 'tip') { if (!ev.tip || vn < ev.tip.vn) ev.tip = { side: c.side, vn, speed: sp }; }
      else if (c.kind === 'nose') { ev.nose = Math.min(ev.nose, vn - 1e-3); ev.noseSpeed = Math.max(ev.noseSpeed, sp); }
      else if (c.kind === 'belly') ev.belly = Math.min(ev.belly, vn - 1e-3);
      else if (c.kind === 'tail') ev.tail = Math.min(ev.tail, vn - 1e-3);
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
// what the contacts mean: a bounce, a broken wing, a folded nose leg, or the end of the flight. True when it ended.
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
  // the nose leg folds if it is slammed down (nosewheel first, or a hard drop onto it)
  if (ev.nosewheel < -PL.noseVs && !PLANE.noseGone) {
    if (ev.noseSpeed2 > 22) { planeExplode('The nose leg folded and it dug in'); return true; }
    planeNoseCollapse();
  }
  if (ev.nose < 0) {
    if (ev.noseSpeed > 22 || ev.nose < -4) { planeExplode('Nose first into the ground'); return true; }
    ev.prop = true;
  }
  if (ev.prop && !PLANE.propBroken) {
    if (sp > 26) { planeExplode('The propeller dug in'); return true; }
    planePropStrike();
  }
  // over-rotating scrapes the tail on the ground: noisy, not fatal
  if (ev.tail < -0.3 && performance.now() - PLANE.lastBump > 600) {
    PLANE.lastBump = performance.now();
    if (AUDIO.planeBump) AUDIO.planeBump(clamp(-ev.tail / 3, 0.15, 0.8));
    if (flying) showActivityHint('Tail strike! Ease the yoke forward', true, 2);
  }
  if (ev.tip) {
    const side = ev.tip.side, key = side < 0 ? 'l' : 'r';
    if (!PLANE.wing[key]) {
      if (ev.tip.vn < -4.5 && ev.tip.speed > 14) { planeExplode('It cartwheeled'); return true; }
      if (ev.tip.speed > 6) { planeBreakWing(side, 'ground'); PLANE.w.y -= side * 0.4; }
    } else if (ev.tip.speed > 16 || ev.tip.vn < -3.5) { planeExplode('It cartwheeled'); return true; }
  }
  // the thump of the wheels touching down
  const touch = Math.min(ev.main, ev.nosewheel * 0.7);
  if (touch < -0.6 && performance.now() - PLANE.lastBump > 250) {
    PLANE.lastBump = performance.now();
    if (AUDIO.planeBump) AUDIO.planeBump(clamp(-touch / 4, 0.1, 1));
    if (flying) P.shake = Math.max(P.shake || 0, clamp(-touch / 5, 0, 0.8));
    if (ev.main < -2.5 && flying) showActivityHint('Bounced it!', true, 1.5);
  }
  return false;
}
// the propeller strikes the ground: the blades bend and the engine stops
function planePropStrike() {
  PLANE.propBroken = true; PLANE.throttle = 0; PLANE.rpm = 0;
  const pr = plNode(PLANE.mesh, 'prop'); if (pr) pr.visible = false;
  if (PLANE.disc) PLANE.disc.visible = false;
  plSpawnDebris([['spar', 2, PL.hub.x, PL.hub.y - 0.5, PL.hub.z], ['shred', 2, PL.hub.x, PL.hub.y - 0.4, PL.hub.z]], 0.6);
  if (AUDIO.planeHit) AUDIO.planeHit(0.6);
  if (P.mode === 'plane') { P.shake = 1; showActivityHint('Prop strike! The engine has stopped', true, 4); }
}
// the nose leg folds: the plane sits down on its cowl, and the propeller hits the ground
function planeNoseCollapse() {
  PLANE.noseGone = true;
  const ns = plNode(PLANE.mesh, 'nose_steer'); if (ns) ns.visible = false;
  plSpawnDebris([['spar', 2, 0, PL.nose.y + 0.3, PL.nose.z]], 0.5);
  if (!PLANE.propBroken) planePropStrike();
  if (P.mode === 'plane') { P.shake = 1; showActivityHint('The nose leg folded! Land on the main wheels first, then lower the nose', true, 5); }
}
// a wing side loses its panel outboard of the strut (with its aileron, tip and light): it smashes into pieces
function planeBreakWing(side, why) {
  const key = side < 0 ? 'l' : 'r'; if (PLANE.wing[key]) return;
  PLANE.wing[key] = 1;
  plShowWings(PLANE.mesh, PLANE.wing.l, PLANE.wing.r); plWingPoints();
  const W = PL.wing, xm = (W.brk + W.span) / 2, M = (x, y, z) => [x - PL.com.x, y - PL.com.y, z - PL.com.z];
  plSpawnDebris([['panel', 3, ...M(side * xm, plWingY(xm), plWingLE(xm) + 0.6)], ['tip', 1, ...M(side * (W.span - 0.2), plWingY(W.span), plWingLE(W.span) + 0.5)],
    ['spar', 2, ...M(side * xm, plWingY(xm), plWingLE(xm) + 0.4)], ['shred', 5, ...M(side * xm, plWingY(xm) - 0.1, plWingLE(xm) + 0.9)]], 1);
  if (AUDIO.planeHit) AUDIO.planeHit(1);
  if (P.mode === 'plane') {
    P.shake = 1;
    showActivityHint((side < 0 ? 'Left' : 'Right') + ' wing smashed! Hold the yoke ' + (side < 0 ? 'right' : 'left') + ' to keep her level', true, 5);
    if (FX.lens && why === 'water') FX.lens(8);
  }
}
// which points touch the ground and run into trees, for the wings as they are now
function plWingPoints() {
  for (const c of PL_CT) {
    if (c.kind !== 'tip') continue;
    const src = PLANE.wing[c.side < 0 ? 'l' : 'r'] ? PL.stub : PL.tip;
    c.p.set(Math.abs(src.x) * c.side, src.y, src.z);
  }
  for (const pr of PL_PROBES) pr.off = pr.zone === 'wing' && pr.outer && !!PLANE.wing[pr.side < 0 ? 'l' : 'r'];
}

// ---- debris: pieces of wing flying off, handed to the tree-fall system (instanced, tumbling, floating) ----
function plDebrisTypes() {
  if (TREEFALL.types.pl_panel) return;
  const parts = assetGeometries('c172_bits', 0) || [];
  const fallback = { panel: () => new THREE.BoxGeometry(0.9, 0.1, 0.7), spar: () => new THREE.BoxGeometry(0.04, 0.08, 0.9), shred: () => new THREE.PlaneGeometry(0.5, 0.35), tip: () => new THREE.BoxGeometry(0.5, 0.1, 0.9) };
  const fbCol = { panel: [0.92, 0.92, 0.9], spar: [0.7, 0.72, 0.74], shred: [0.92, 0.92, 0.9], tip: [0.92, 0.92, 0.9] };
  for (const k of ['panel', 'spar', 'shred', 'tip']) {
    const a = parts.find(p => p.node === k);
    let geo, mat;
    if (a) { geo = a.geometry; mat = assetMaterial('c172_bits', a.material); }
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
    if (pr.nose && !PLANE.propBroken && PLANE.rpm > 5) planePropStrike();
  }
  return false;
}

// ---- moving parts and instruments ----
function planeAnimate(dt, pitchIn, rollIn, sf) {
  const D = Math.PI / 180;
  PLANE.propA -= PLANE.rpm * dt;                                        // clockwise as the pilot sees it
  plPose('prop', 0, 0, PLANE.propA);
  if (PLANE.disc) { PLANE.disc.material.opacity = smoothstep(18, 46, PLANE.rpm) * 0.28; PLANE.disc.visible = PLANE.disc.material.opacity > 0.01 && !PLANE.propBroken; }
  // the blades blur into the disc at speed (the spinner stays)
  if (PLANE.blades) for (const m of PLANE.blades) m.visible = PLANE.rpm < 46;
  // control surfaces follow the yoke (the rudder is coordinated with it)
  plPose('aileron_l', rollIn * 0.3); plPose('aileron_r', -rollIn * 0.3);
  plPose('elevator', -pitchIn * 0.42); plPose('trim_tab', PLANE.flapA * 0.25);
  plPose('rudder', 0, rollIn * 0.28);
  // Fowler flaps: they swing down and run back
  const fk = PLANE.flapA / 0.5236, sl = PL.flapSlide.map(v => v * fk);
  plPose('flap_l', PLANE.flapA, 0, 0, sl); plPose('flap_r', PLANE.flapA, 0, 0, sl);
  plPose('nose_steer', 0, -PLANE.noseSteer, 0);
  for (let i = 0; i < 3; i++) if (PL_CT[i] && PL_CT[i].touch) PLANE.wheelA[i] -= PL_CT[i].spin / (i < 2 ? PL.mainR : PL.noseR) * dt;
  plPose('wheel_l', PLANE.wheelA[0]); plPose('wheel_r', PLANE.wheelA[1]); plPose('nosewheel', PLANE.wheelA[2]);
  if (!PLANE.isAsset || PLANE.ckNear === false) return;
  // the cockpit: both yokes turn and slide, the pedals follow the rudder, the knobs and the flap switch
  for (const y of ['yoke_l', 'yoke_r']) plPose(y, 0, 0, -rollIn * 0.6, [0, 0, pitchIn * 0.06]);
  plPose('pedal_l', 0, 0, 0, [0, 0, rollIn * 0.04]); plPose('pedal_r', 0, 0, 0, [0, 0, -rollIn * 0.04]);
  plPose('throttle', 0, 0, 0, [0, 0, (1 - PLANE.throttle) * 0.055]);
  plPose('mixture', 0, 0, 0, [0, 0, PLANE.rpm > 1 || P.mode === 'plane' ? 0 : 0.05]);
  plPose('flap_lever', PLANE.flaps * 0.15); plPose('trim_wheel', PLANE.flapA * 2.5);
  // the instruments: the six (airspeed, attitude, altitude, turn, heading, climb), the tachometer, fuel and oil
  const kt = Math.max(0, sf) * 1.944, ft = Math.max(0, PLANE.y + PL.main[0].y) * 3.281, fpm = PLANE.vel.y * 196.85;
  PLANE.oilT = damp(PLANE.oilT, PLANE.rpm > 2 ? 75 + PLANE.throttle * 12 : 20, 0.02, dt);
  const deg = a => -a * D;                                                // dial angle (clockwise from the top) to a turn
  plPose('needle_asi', 0, 0, deg(kt >= 30 ? -160 + 320 * (Math.min(kt, 185) - 30) / 150 : -170 + 10 * kt / 30));
  plPose('needle_alt', 0, 0, deg((ft % 1000) / 1000 * 360)); plPose('needle_alt2', 0, 0, deg((ft % 10000) / 10000 * 360));
  plPose('needle_vsi', 0, 0, deg(-90 + 170 * clamp(fpm, -2000, 2000) / 2000));
  plPose('needle_rpm', 0, 0, deg(-140 + 280 * clamp(PLANE.rpm * 32 / 100, 0, 35) / 35));
  plPose('needle_fuel_l', 0, 0, deg(-75)); plPose('needle_fuel_r', 0, 0, deg(105));
  plPose('needle_oilt', 0, 0, deg(-120 + 60 * clamp((PLANE.oilT - 20) / 75, 0, 1)));
  plPose('needle_oilp', 0, 0, deg(PLANE.rpm > 2 ? 60 + 30 * clamp(PLANE.rpm / 40, 0, 1.2) : 60));
  _pe.setFromQuaternion(PLANE.q, 'YXZ');
  plPose('att_roll', 0, 0, -_pe.z); plPose('att_pitch', clamp(_pe.x, -0.6, 0.6));
  plPose('hdg_card', 0, 0, -_pe.y);
  _pw.copy(PLANE.w).applyQuaternion(PLANE.q);
  plPose('tc_plane', 0, 0, clamp(_pw.y / 0.0524 * 20 * D, -0.6, 0.6));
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
  const wy = PL.wing.y - PL.com.y, wz = PL.wing.le + 0.7 - PL.com.z;
  const wr = plSpawnDebris([['panel', 6, 0, wy, wz], ['tip', 2, 0, wy, wz], ['spar', 8, 0, 0, 0], ['shred', 10, 0, 0.1, 0.5]], 1.4);
  PLANE.wreck = wr.map((p, i) => ({ p, fire: i % 3 === 0 }));
  if (AUDIO.explode) AUDIO.explode(Math.hypot(camera.position.x - x, camera.position.z - z));
  if (wasIn) {
    $('hud').hidden = true; plHideFlapsButton(true); if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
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
    $('hud').hidden = true; plHideFlapsButton(true); if (AUDIO.planeEngine) AUDIO.planeEngine(0, 0, false);
    plPinLod(false);
    const r = new THREE.Vector3(1, 0, 0).applyQuaternion(PLANE.q);
    P.mode = 'swim'; P.pos.set(PLANE.x - r.x * 2.5, wl + 0.2, PLANE.z - r.z * 2.5); P.vel.set(0, 0, 0); P.dunk = 1; P.shake = 0.8;
    if (FX.lens) FX.lens(40);
    toast('Into the sea', 'The plane is going down');
  }
}
function planeSinking(dt) {
  PLANE.sinkT += dt;
  const floor = groundHeight(PLANE.x, PLANE.z) + planeGearHeight() - 0.2, wl = oceanHeight(PLANE.x, PLANE.z, U.uTime.value);
  // floats nose-down on its high wing for a few seconds, then slips under and settles on the bottom
  const k = smoothstep(2.5, 14, PLANE.sinkT);
  PLANE.vel.multiplyScalar(Math.exp(-dt * 1.5));
  PLANE.x += PLANE.vel.x * dt; PLANE.z += PLANE.vel.z * dt;
  PLANE.y = lerp(wl - 0.9, floor, k);
  _pe.setFromQuaternion(PLANE.q, 'YXZ');
  PLANE.q.setFromEuler(new THREE.Euler(damp(_pe.x, -0.3 * (1 - k) + 0.04 * k, 0.8, dt), _pe.y, damp(_pe.z, 0.12, 0.5, dt), 'YXZ'));
  PLANE.rpm = damp(PLANE.rpm, 0, 3, dt); planeAnimate(dt, 0, 0, 0);
  if (rng() < dt * 12 * (1 - k * 0.7) && FX.bubbles) FX.bubbles(PLANE.x + rand(-2, 2), PLANE.y, PLANE.z + rand(-2, 2), 3);
  if (k < 0.3 && rng() < dt * 8) rippleDrop(PLANE.x + rand(-3, 3), PLANE.z + rand(-3, 3), 0.6, 0.15, 0.5);
  syncPlaneMesh();
  if (PLANE.sinkT > 15) { PLANE.state = 'sunk'; PLACES.planeWreck = { x: PLANE.x, z: PLANE.z, r: 18, under: true, name: 'The Sunken Plane', sub: 'Lost to the sea' }; }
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
// the pilot's seat (the left one): position the player and the camera in the cockpit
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
