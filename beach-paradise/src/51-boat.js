
// ───────────────────── 16b. The motorboat ─────────────────────
// A 19-foot centre-console fibreglass boat with a four-stroke outboard, modelled in Blender (models/motorboat.py):
// the hull, console, T-top, seats and fittings are one model whose engine turns with the wheel, whose propeller
// spins with the throttle and whose fenders go away when you cast off. Where you sit, stand and walk, where the
// lights and scuppers are come from its anchors and meta. Without the asset pack a plain stand-in boat is built.
// Bow toward local -z, keel at y = 0, the transom at z = +2.75 (the physics below and the deck use these lines).
const HULL = { zs: 2.75, zb: -3.05, beam: 1.12 };
const hullT = z => (HULL.zs - z) / (HULL.zs - HULL.zb);
function hullHalfJS(z) {
  const t = hullT(z); if (t < 0 || t > 1) return -1;
  const b = t < 0.5 ? 1 : Math.pow(Math.max(Math.cos(((t - 0.5) / 0.5) * Math.PI / 2), 0), 0.7);
  return HULL.beam * b * (0.93 + 0.07 * smoothstep(0, 0.15, t)) + 0.02;
}
// the planform and the sheer for the sea's shader (it hides the sea inside the hull, up to the gunwale)
const HULL_GLSL = /* glsl */`float hullHalf(float z){ float t = (2.75 - z) / 5.8; if (t < 0.0 || t > 1.0) return -1.0; float b = t < 0.5 ? 1.0 : pow(max(cos((t - 0.5) / 0.5 * 1.5707963), 0.0), 0.7); return 1.12 * b * (0.93 + 0.07 * smoothstep(0.0, 0.15, t)) + 0.02; }
float hullSheer(float z){ float t = clamp((2.75 - z) / 5.8, 0.0, 1.0); return 1.02 + 0.34 * t * t; }`;
const sheerY = t => 1.02 + 0.34 * t * t;
const keelY = t => 0.02 + 0.55 * Math.pow(t, 2.2);
const DECK_Y = 0.52;
// where things are on board, in hull coordinates (the model's anchors replace these when it is there)
const BOAT_AT = {
  helm: new THREE.Vector3(0, 2.02, 0.74), stand: new THREE.Vector3(0.18, DECK_Y + 0.02, 0.32), lantern: new THREE.Vector3(0, 2.42, 1.2),
  heads: [new THREE.Vector3(-1.02, 1.12, -2.3), new THREE.Vector3(1.02, 1.12, -2.3)], scuppers: [new THREE.Vector3(-0.44, 0.5, 2.77), new THREE.Vector3(0.44, 0.5, 2.77)],
  steerArm: 0.25, model: false,
};

// sky and sea reflected in glossy surfaces (there is no environment map): the stand-in boat and the water on deck
const GLOSS_HEAD = /* glsl */`
vec3 glossSky(vec3 d){
  vec3 c = mix(skyHaze(d), uSkyZenith, smoothstep(0.02, 0.6, d.y));
  return d.y < 0.0 ? mix(c, uWaterFog * 0.6 + vec3(0.02, 0.06, 0.08) * uDaylight, smoothstep(0.0, -0.22, d.y)) : c;
}`;
const glossLight = (k, metal) => /* glsl */`
{ vec3 nW = inverseTransformDirection(normal, viewMatrix); vec3 Vw = normalize(cameraPosition - vWPos); vec3 Rw = reflect(-Vw, nW);
  float fr = ${metal ? '0.6 + 0.4' : '0.04 + 0.96'} * pow(1.0 - clamp(dot(nW, Vw), 0.0, 1.0), 5.0);
  vec3 sky = glossSky(Rw); ${metal ? 'sky = mix(sky, vec3(dot(sky, vec3(0.33))), 0.65) * diffuseColor.rgb * 1.1 + 0.04;' : ''}
  float sunS = pow(max(dot(Rw, uSunDir), 0.0), 700.0) * 4.0 * smoothstep(-0.05, 0.1, uSunDir.y);
  outgoingLight = outgoingLight * ${metal ? '0.35' : '1.0'} + (sky * ${k.toFixed(2)} + uSunLin * sunS * 0.2) * fr; }`;

// ghost: a copy for another player's boat (no deck, no water, nothing registered)
function buildMotorboat(ghost = false) {
  const outerG = new THREE.Group(), grp = new THREE.Group(); grp.position.z = -HULL_CG; outerG.add(grp);
  const u = { inner: grp, model: null };
  const navMat = new THREE.MeshBasicMaterial({ vertexColors: true });
  const m = assetModel('motorboat', { materials: { nav_lens: navMat } });
  if (m) {
    grp.add(m); u.model = m; u.navMat = navMat;
    const scr = assetMaterial('motorboat', 'screen');
    if (scr && scr.map && !scr.emissiveMap) { scr.emissiveMap = scr.map; scr.emissive.setRGB(1, 1, 1); scr.needsUpdate = true; }
    u.screen = scr;
    if (!ghost) {
      const A = n => { const a = assetAnchor('motorboat', n); return a ? a.rest.position.clone() : null; };
      BOAT_AT.model = true;
      for (const [k, n] of [['helm', 'helm'], ['stand', 'stand'], ['lantern', 'lantern']]) BOAT_AT[k] = A(n) || BOAT_AT[k];
      const hl = A('headlight_l'), hr = A('headlight_r'), sl = A('scupper_l'), sr = A('scupper_r');
      if (hl && hr) BOAT_AT.heads = [hl, hr].sort((p, q) => p.x - q.x);
      if (sl && sr) BOAT_AT.scuppers = [sl, sr].sort((p, q) => p.x - q.x);
      const md = assetMeta('motorboat'), mt = md && md.meta;
      if (mt && mt.engine) BOAT_AT.steerArm = mt.engine.steer_arm;
      if (mt) deckSetup(mt);
    }
  } else buildStandInBoat(grp, u, navMat);
  if (!ghost) u.water = bilgeWaterMesh(grp);
  outerG.userData = u;
  return outerG;
}
// the boat without the asset pack: a plain hull, a deck, a console and an outboard, so the game still plays
function buildStandInBoat(grp, u, navMat) {
  const N = 24, outer = [], parts = [], white = [0.92, 0.92, 0.9];
  for (let i = 0; i <= N; i++) {
    const t = Math.min(i / N, 0.999), z = HULL.zs - t * (HULL.zs - HULL.zb), hb = Math.max(0.02, hullHalfJS(z));
    const yk = keelY(t), ys = sheerY(t), yc = yk + 0.84 * hb * lerp(0.36, 1.05, smoothstep(0.35, 1, t));
    outer.push([[-hb, ys, z], [-0.84 * hb, yc, z], [0, yk, z], [0.84 * hb, yc, z], [hb, ys, z]]);
  }
  const pos = [], idx = [], cols = 5;
  for (const r of outer) for (const q of r) pos.push(q[0], q[1], q[2]);
  for (let i = 0; i < N; i++) for (let j = 0; j < cols - 1; j++) { const a = i * cols + j, b = a + 1, c = a + cols, d = c + 1; idx.push(a, c, b, b, c, d); }
  const hull = new THREE.BufferGeometry(); hull.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); hull.setIndex(idx); hull.computeVertexNormals();
  parts.push(prep(hull, white));
  { // transom and deck
    const r = outer[0], sh = new THREE.Shape(r.map(q => new THREE.Vector2(q[0], q[1])));
    parts.push(prep(new THREE.ShapeGeometry(sh).translate(0, 0, HULL.zs), white));
    const pts = []; for (let i = 0; i <= N; i++) { const z = HULL.zs - 0.03 - i / N * (HULL.zs - DECK_FORE); pts.push([Math.max(0.05, hullHalfJS(z) - 0.1), z]); }
    const shape = new THREE.Shape([...pts.map(([x, z]) => new THREE.Vector2(x, -z)), ...pts.slice().reverse().map(([x, z]) => new THREE.Vector2(-x, -z))]);
    parts.push(prep(new THREE.ShapeGeometry(shape).rotateX(-Math.PI / 2).translate(0, DECK_Y, 0), [0.85, 0.84, 0.8]));
  }
  for (const b of DECK_BOXES) { const h = Math.min(b.h, 0.9); parts.push(bx(2 * b.hx, h, b.z1 - b.z0, white, 0, DECK_Y + h / 2, (b.z0 + b.z1) / 2)); }
  parts.push(bx(0.42, 0.62, 0.5, [0.16, 0.17, 0.19], 0, 1.2, 3.05), bx(0.16, 0.9, 0.26, [0.16, 0.17, 0.19], 0, 0.5, 3.08));
  parts.push(bx(0.04, 0.06, 0.12, [1, 0.12, 0.08], -0.62, 1.3, -2.45), bx(0.04, 0.06, 0.12, [0.1, 1, 0.3], 0.62, 1.3, -2.45));
  const g = mergeGeos(parts.map(stripGeo)), mesh = new THREE.Mesh(g, propMatDouble); mesh.castShadow = mesh.receiveShadow = true; grp.add(mesh);
  const wheel = new THREE.Group(); wheel.position.set(0, DECK_Y + 0.98, -0.02); wheel.rotation.x = -0.6; grp.add(wheel);
  wheel.add(new THREE.Mesh(prep(new THREE.TorusGeometry(0.16, 0.014, 6, 24), [0.8, 0.8, 0.82]), propMat));
  const throttle = new THREE.Group(); throttle.position.set(0.47, DECK_Y + 0.82, -0.45); grp.add(throttle);
  throttle.add(new THREE.Mesh(prep(new THREE.BoxGeometry(0.04, 0.2, 0.03).translate(0, 0.1, 0), [0.2, 0.2, 0.22]), propMat));
  const prop = new THREE.Group(); prop.position.set(0, 0.06, 3.2); grp.add(prop);
  for (let i = 0; i < 3; i++) prop.add(new THREE.Mesh(prep(new THREE.BoxGeometry(0.07, 0.15, 0.01).translate(0, 0.085, 0).rotateY(0.5).rotateZ(i * TAU / 3), [0.7, 0.7, 0.72]), propMat));
  Object.assign(u, { wheel, throttle, prop });
}
function stripGeo(p) { const q = new THREE.BufferGeometry(); for (const n of ['position', 'normal', 'color', 'uv']) q.setAttribute(n, p.attributes[n]); return q; }

// ---- riding the water: a rigid hull resting on eight points along its bottom ----
// (x, height of the bottom there, z) in hull coordinates; the bow points only touch the water in waves
const HULL_PTS0 = [[0, 0.42, -2.7], [-0.5, 0.3, -1.6], [0.5, 0.3, -1.6], [-0.85, 0.14, 0.2], [0.85, 0.14, 0.2], [-0.9, 0.12, 2.3], [0.9, 0.12, 2.3], [0, 0.04, 1.0]];
const REST_WL = 0.36; // where the water sits on the hull when it's calm
const HULL_CG = (() => { let a = 0, m = 0; for (const p of HULL_PTS0) { const s = Math.max(0, REST_WL - p[1]); a += s * p[2]; m += s; } return a / m; })();
const BUOY_K = 9.8 / HULL_PTS0.reduce((a, p) => a + Math.max(0, REST_WL - p[1]), 0);
const HULL_PTS = HULL_PTS0.map(([x, y, z]) => [x, y, z - HULL_CG]); // relative to the centre of gravity
const BUOY_C = 1.6, I_PITCH = 2.6, I_ROLL = 0.55;
// Water shipped over the gunwale (see boatSwamp): b.water 0..1 of what the cockpit holds before she's awash. It weighs
// her down (she floats lower and answers slower), runs to the low side (she lists) and to the low end.
const SWAMP_M = 1.5;                 // the weight of a full cockpit, in boat weights
function boatPhysics(b, dt, thr) {
  const t = U.uTime.value;
  if (!b.hPrev) { b.hPrev = new Float32Array(HULL_PTS.length); b.hInit = false; b.pv = 0; b.rv = 0; b.vy = b.vy || 0; b.airT = 0; b.dvx = 0; b.dvz = 0; }
  if (!b.sw) b.sw = { sx: 0, sz: 0, vx: 0, vz: 0, list: 1, hinted: false, hitT: 0, ship: 0, drain: 0 };
  const sp = Math.abs(b.speed || 0), wf = b.water || 0, mw = SWAMP_M * wf, mass = 1 + mw;
  const subN = 3, h = dt / subN;
  const c = Math.cos(b.yaw), s = Math.sin(b.yaw);
  // the river's current or a tsunami's flood carries the boat along
  const w0 = b.airT < 0.5 ? waterAt(b.x, b.z) : null;
  const fx0 = w0 ? (w0.fx || 0) : 0, fz0 = w0 ? (w0.fz || 0) : 0, moving = Math.abs(fx0) + Math.abs(fz0) > 0.05;
  b.dvx = damp(b.dvx, fx0 * 0.85, moving ? 1.0 : 2.5, dt); b.dvz = damp(b.dvz, fz0 * 0.85, moving ? 1.0 : 2.5, dt);
  // where the water on deck lies: its centre moves with the slope of its surface (to the low side, the low end)
  const cwx = clamp(b.sw.sx * 1.1, -0.42, 0.42), cwz = clamp(b.sw.sz * 2.2, -1.4, 1.4) + 0.15;
  let wet = 0, bowSub = 0;
  for (let k = 0; k < subN; k++) {
    let ay = -9.8, ap = 0, ar = 0; wet = 0;
    for (let i = 0; i < HULL_PTS.length; i++) {
      const [lx, ly, lz] = HULL_PTS[i];
      const wx = b.x + lx * c + lz * s, wz = b.z - lx * s + lz * c;
      const y = b.y + ly - lz * b.pitch + lx * b.roll;
      const hw = k === 0 ? boatWaterLevel(wx, wz, t) : b.hNow[i];
      if (k === 0) { (b.hNow || (b.hNow = new Float32Array(HULL_PTS.length)))[i] = hw; }
      const wvy = b.hInit ? (hw - b.hPrev[i]) / dt : 0;
      if (i === 0 && k === 0) b.bowWv = wvy;
      const sub = hw - y;
      if (sub <= 0) continue;
      wet++;
      if (i === 0) bowSub = sub;
      const vrel = b.vy - lz * b.pv + lx * b.rv - wvy;
      const a = (BUOY_K * (Math.min(sub, 0.9) + 3 * Math.max(sub - 0.6, 0) ** 2) - BUOY_C * vrel) / mass;
      ay += a; ap += a * -lz / I_PITCH; ar += a * lx / I_ROLL;
    }
    if (wet) {
      const plane = smoothstep(3, 12, sp) * (1 - 0.7 * wf);
      ay += plane * 3.2;
      ap += ((smoothstep(2.5, 6, sp) - 0.75 * smoothstep(7, 13, sp)) * 1.6 + thr * 0.5 + plane * 0.25) / mass;
      ar += (b.yawRate || 0) * Math.min(sp, 14) * 0.13 / mass;
    }
    // the weight of the water where it lies, and a list to one side once there's a lot of it
    if (mw > 0.001) { ap += 9.8 * mw * cwz / (I_PITCH * mass) * 0.35; ar += (-9.8 * mw * cwx / I_ROLL * 0.35 + b.sw.list * wf * 4.5) / mass; }
    b.vy += ay * h; b.pv += ap * h; b.rv += ar * h;
    if (!wet) { b.pv *= Math.exp(-0.4 * h); b.rv *= Math.exp(-0.8 * h); }
    b.y += b.vy * h; b.pitch += b.pv * h; b.roll += b.rv * h;
    b.pitch = clamp(b.pitch, -0.45, 0.65); b.roll = clamp(b.roll, -0.55, 0.55);
  }
  for (let i = 0; i < HULL_PTS.length; i++) b.hPrev[i] = b.hNow[i];
  b.hInit = true;
  b.x += b.dvx * dt; b.z += b.dvz * dt;
  const gb = groundHeight(b.x, b.z);
  if (gb > b.y - 0.05) { b.y = Math.max(b.y, gb + 0.02); b.vy = Math.max(b.vy, 0); b.speed *= Math.exp(-3 * dt); b.dvx *= Math.exp(-6 * dt); b.dvz *= Math.exp(-6 * dt); }
  // a buried bow slows you down; landing from a jump slams
  if (bowSub > 0.55) b.speed *= 1 - Math.min(0.6, (bowSub - 0.55) * 1.6) * dt * 3;
  if (!wet) b.airT += dt;
  else {
    if (b.airT > 0.12 && b.vy < -1.2) {
      const k = Math.min(1.6, -b.vy / 3 + b.airT);
      const rx = Math.cos(b.yaw), rz = -Math.sin(b.yaw);
      if (FX.splash) { FX.splash(b.x + rx * 1.1, b.y + 0.3, b.z + rz * 1.1, k); FX.splash(b.x - rx * 1.1, b.y + 0.3, b.z - rz * 1.1, k); }
      if (AUDIO.slap) AUDIO.slap(k);
      if (b.driving) { P.shake = Math.min(1, k * 0.8); if (FX.lens && k > 0.8) FX.lens(Math.round(k * 12)); }
    }
    b.airT = 0;
  }
  boatSwamp(b, dt, t);
  b.mesh.position.set(b.x, b.y, b.z); b.mesh.rotation.set(b.pitch, b.yaw, b.roll, 'YXZ');
}
// the water under a point of the hull: the sea, the river, the pools or the spring
function boatWaterLevel(x, z, t) {
  const q = STREAM.near && STREAM.near.get(vIndex(x, z));
  if (!q && !(Math.hypot(x - POOL.x, z - POOL.z) < POOL.r + 2)) return oceanHeight(x, z, t);
  const w = waterAt(x, z);
  return w.kind === 'river' || w.kind === 'fresh' ? w.level : oceanHeight(x, z, t);
}
function returnBoat() {
  const b = BOATS.motor; if (!b) return;
  b.x = b.home.x; b.z = b.home.z; b.yaw = b.home.yaw; b.speed = 0; b.yawRate = 0; b.vy = 0; b.pv = b.rv = 0; b.dvx = b.dvz = 0; b.pitch = b.roll = 0;
  b.y = oceanHeight(b.x, b.z, U.uTime.value) - REST_WL; b.hInit = false; b.water = 0;
  if (b.sw) { b.sw.sx = b.sw.sz = b.sw.vx = b.sw.vz = 0; }
}

// ---- swamping: stuff the bow into a wave and the sea comes aboard ----
// Points along the gunwale (x, z in hull coordinates, how much water a metre of submergence lets in): where green
// water comes over. Only a hard nose-dive (or a wave breaking over the stern of a boat already low) puts them under.
const SHEER_PTS = [[0, -2.8, 1.0], [-0.55, -2.0, 0.6], [0.55, -2.0, 0.6], [-1.05, 2.55, 0.35], [1.05, 2.55, 0.35]].map(([x, z, k]) => [x, sheerY(hullT(z)) - 0.02, z - HULL_CG, k]);
const SWAMP_DEPTH = 0.24;     // how deep the water stands on the cockpit sole when b.water = 1
const SWAMP_ZC = 0.1;         // the middle of the cockpit, in hull z
function boatSwamp(b, dt, t) {
  const S = b.sw, sp = Math.abs(b.speed || 0), c = Math.cos(b.yaw), s = Math.sin(b.yaw);
  let ship = 0;
  // the bow driving down into a rising wave face rams deeper than where it stands (the bow wave climbs it)
  const ram = Math.max(0, (b.bowWv || 0) - (b.vy - SHEER_PTS[0][2] * b.pv)) * 0.1 * smoothstep(4, 12, sp);
  // only the sea comes aboard: the river's steps and the falls' lip are not waves
  const atSea = !b.climb && !(STREAM.near && STREAM.near.get(vIndex(b.x, b.z))) && !(Math.hypot(b.x - POOL.x, b.z - POOL.z) < POOL.r + 6);
  if (b.airT <= 0 && atSea) SHEER_PTS.forEach(([lx, ly, lz, k], i) => {
    const y = b.y + ly - lz * b.pitch + lx * b.roll, sub = boatWaterLevel(b.x + lx * c + lz * s, b.z - lx * s + lz * c, t) - y + (i === 0 ? ram : i < 3 ? ram * 0.5 : 0);
    if (sub > 0.03) ship += Math.min(sub - 0.03, 0.8) * k;
  });
  S.ship = ship;
  const w0 = b.water || 0;
  let w = w0 + ship * (2.5 + sp * 0.3) * dt;
  // the scuppers drain her: a trickle at rest, fast once she's moving and the stern lifts
  const drain = w > 0 ? 0.012 + 0.11 * smoothstep(4, 10, sp) : 0;
  w = clamp(w - drain * dt, 0, 1);
  b.water = w; S.drain = drain * (w > 0.003 ? 1 : 0);
  if (ship > 0.02) b.speed *= 1 - Math.min(0.5, ship * 1.2) * dt * 3;    // the sea coming aboard stops her
  // the surface of the water on deck: level in the world, so tilted in the boat, and lagging behind (sloshing)
  const acc = S.spPrev === undefined ? 0 : (b.speed - S.spPrev) / Math.max(dt, 1e-3); S.spPrev = b.speed;
  const ex = -b.roll + clamp((b.yawRate || 0) * sp * 0.012, -0.12, 0.12), ez = b.pitch + clamp(acc * 0.012, -0.08, 0.08);
  S.vx += ((ex - S.sx) * 7.5 - S.vx * 1.1) * dt; S.vz += ((ez - S.sz) * 1.9 - S.vz * 0.55) * dt;
  if (ship > 0.02) S.vz -= ship * 1.5 * dt;                                // it pours in over the bow and runs aft
  S.sx = clamp(S.sx + S.vx * dt, -0.5, 0.5); S.sz = clamp(S.sz + S.vz * dt, -0.3, 0.3);
  if (w0 < 0.003 && w >= 0.003) S.list = rng() < 0.5 ? -1 : 1;           // she settles to one side or the other
  // the moment she ships it: a wall of water over the bow, onto whoever is aboard
  S.hitT = Math.max(0, S.hitT - dt);
  if (ship > 0.05 && S.hitT <= 0 && b.mesh) {
    S.hitT = 0.9;
    const k = clamp(ship * 1.6 + sp / 14, 0.3, 1.6), fx = -s, fz = -c, bowD = 2.6 + HULL_CG;
    if (FX.splash) { FX.splash(b.x + fx * bowD, b.y + 1.2, b.z + fz * bowD, 1.2 * k); FX.splash(b.x + fx * (bowD - 1.2), b.y + 1.1, b.z + fz * (bowD - 1.2), 0.8 * k); }
    for (let i = 0; i < 40 * k * Q.particles; i++) sprayDrop(b.x + fx * (bowD - rand(0, 1.4)) + rand(-0.6, 0.6), b.y + 1.2 + rand(0, 0.4), b.z + fz * (bowD - rand(0, 1.4)) + rand(-0.6, 0.6), -fx * rand(1, 4) + rand(-1, 1), rand(1.5, 4), -fz * rand(1, 4) + rand(-1, 1), rand(0.6, 1.1), rand(0.04, 0.09));
    if (AUDIO.splash) AUDIO.splash(Math.min(1.4, 0.6 + k * 0.5));
    boatSwampHitsPlayer(b, k, fx, fz);
  }
  // the scuppers spitting it out over the stern
  if (S.drain > 0.05 && w > 0.01 && rng() < dt * 30 * Q.particles) {
    const sc = BOAT_AT.scuppers[rng() < 0.5 ? 0 : 1], fx = -s, fz = -c;
    const lx = sc.x, lz = sc.z - HULL_CG, wy = b.y + sc.y - lz * b.pitch + lx * b.roll;
    sprayDrop(b.x + lx * c + lz * s, wy, b.z - lx * s + lz * c, -fx * (1.2 + sp * 0.4) + rand(-0.3, 0.3), rand(0.2, 0.9), -fz * (1.2 + sp * 0.4) + rand(-0.3, 0.3), 0.5, rand(0.03, 0.05));
  }
  // the first time: what to do about it
  if (w > 0.06 && !S.hinted && (b.driving || DECK.boat === b)) { S.hinted = true; showActivityHint('Water on deck: scoop it out with the bucket or drive fast to drain it', false, 7); }
}
// on deck when she ships it: soaked, knocked down, and if it was violent, over the side
function boatSwampHitsPlayer(b, k, fx, fz) {
  const onDeck = DECK.boat === b && P.mode === 'walk', aboard = onDeck || (b.driving && P.mode === 'boat');
  if (!aboard) return;
  if (FX.lens) FX.lens(Math.round(14 + k * 22));
  P.shake = Math.max(P.shake || 0, Math.min(1, 0.4 + k * 0.4));
  if (!onDeck) return;
  P.stumble = 1; P.onGround = false;
  const side = rng() < 0.5 ? -1 : 1, violent = k > 1.05;
  P.vel.x += -fx * (2 + k * 2.5) + fz * side * (violent ? 3.4 : 0.6);
  P.vel.z += -fz * (2 + k * 2.5) - fx * side * (violent ? 3.4 : 0.6);
  P.vel.y += violent ? 3.6 : 1.4;
  if (violent) showActivityHint('Washed off your feet!', false, 2.5);
}
// the water sloshing about on deck: a sheet over the cockpit whose height is worked out in the vertex shader
function bilgeWaterMesh(grp) {
  const NZ = 28, NX = 12, z0 = -2.15, z1 = 2.7, pos = [], idx = [];
  for (let i = 0; i <= NZ; i++) {
    const z = lerp(z0, z1, i / NZ), hw = Math.max(0.05, hullHalfJS(z) - 0.16 - 0.12 * (1 - smoothstep(-2.2, -1.0, z)));
    for (let j = 0; j <= NX; j++) pos.push((j / NX * 2 - 1) * hw, 0, z);
  }
  for (let i = 0; i < NZ; i++) for (let j = 0; j < NX; j++) { const a = i * (NX + 1) + j, b = a + 1, c = a + NX + 1, d = c + 1; idx.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, DECK_Y, 0), 3.2);
  const uni = { uBwLvl: { value: DECK_Y }, uBwS: { value: new THREE.Vector2() }, uBwRip: { value: 0 } };
  const mat = patch(new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(0.06, 0.27, 0.25, THREE.SRGBColorSpace), roughness: 0.06, metalness: 0, transparent: true, depthWrite: false }), {
    key: 'bilge', uniforms: uni,
    vHead: 'uniform float uBwLvl; uniform vec2 uBwS; uniform float uBwRip; varying float vBwD;',
    vBegin: `float bwr = uBwRip * (sin(position.x * 7.0 + position.z * 3.0 + uTime * 5.3) + sin(position.z * 5.0 - position.x * 2.0 - uTime * 4.1)) * 0.5;
      transformed.y = uBwLvl + uBwS.x * position.x + uBwS.y * (position.z - ${SWAMP_ZC.toFixed(2)}) + bwr; vBwD = transformed.y - ${DECK_Y.toFixed(2)};`,
    vNormal: 'objectNormal = normalize(vec3(-uBwS.x, 1.0, -uBwS.y) + vec3(cos(position.x * 7.0 + position.z * 3.0 + uTime * 5.3) * uBwRip * 3.0, 0.0, cos(position.z * 5.0 - position.x * 2.0 - uTime * 4.1) * uBwRip * 2.0));',
    fHead: 'varying float vBwD;' + GLOSS_HEAD,
    fColor: `if (vBwD < 0.004) discard;
      // clear and pale where it is a film on the sole, green-grey where it stands deep, a line of froth at its edge
      diffuseColor.rgb = mix(vec3(0.5, 0.6, 0.56), diffuseColor.rgb, smoothstep(0.0, 0.1, vBwD));
      diffuseColor.a = 0.4 + 0.45 * smoothstep(0.0, 0.14, vBwD);
      float bwFoam = (1.0 - smoothstep(0.004, 0.02, vBwD)) * (0.55 + 0.45 * sin(vWPos.x * 23.0 + vWPos.z * 17.0 + uTime * 2.0));
      diffuseColor = mix(diffuseColor, vec4(0.92, 0.95, 0.94, 0.85), clamp(bwFoam, 0.0, 1.0));`,
    fLight: glossLight(1.6, false),
  });
  // drawn with the solid things (layer 0, after them): it is inside the hull, where the sea is cut away anyway
  const mesh = new THREE.Mesh(g, mat); mesh.visible = false; mesh.renderOrder = 6; mesh.layers.set(0); mesh.userData.layerSet = true; mesh.userData.noGhost = true;
  mesh.userData.uni = uni; grp.add(mesh);
  return mesh;
}
// moving parts, lights, the water on deck and the sea's mask, every frame
function updateMotorboatParts(b, dt, thr, steer) {
  const u = b.mesh.userData;
  b.wheelA = damp(b.wheelA || 0, b.driving ? -steer * 2.4 : 0, 6, dt);
  b.engA = damp(b.engA || 0, b.driving ? steer * 0.5 : 0, 3.5, dt);         // the outboard swings with the wheel
  b.thrA = damp(b.thrA || 0, b.driving ? thr * 0.7 : 0, 8, dt);
  b.propA = ((b.propA || 0) + dt * (b.driving ? 8 + Math.abs(thr) * 70 + Math.abs(b.speed) * 2.5 : 0) * Math.sign(b.speed || 1)) % (TAU * 64);
  const night = 1 - smoothstep(0.2, 0.55, ENV.daylight), home = Math.hypot(b.x - b.home.x, b.z - b.home.z) < 3;
  if (u.model) {
    const m = u.model;
    assetPose(m, 'wheel', 0, b.wheelA, 0);
    assetPose(m, 'throttle', -b.thrA, 0, 0);
    assetPose(m, 'engine', 0, b.engA, 0);
    assetPose(m, 'prop', 0, 0, b.propA);
    assetPose(m, 'ram', 0, 0, 0, [-BOAT_AT.steerArm * Math.sin(b.engA), 0, 0]);
    const f = m.userData.nodes.fenders; if (f) f.visible = !b.driving && home;
    u.navMat.color.setScalar(0.45 + night * 1.6);
    if (u.screen) u.screen.emissiveIntensity = 0.25 + night * 0.9;
  } else {
    u.wheel.rotation.z = b.wheelA; u.throttle.rotation.x = -b.thrA; u.prop.rotation.z = b.propA;
  }
  if (u.water) {
    const wf = b.water || 0, S = b.sw, vis = wf > 0.003;
    u.water.visible = vis;
    if (vis) {
      const un = u.water.userData.uni;
      un.uBwLvl.value = DECK_Y + SWAMP_DEPTH * Math.sqrt(wf) * 0.8 + SWAMP_DEPTH * wf * 0.2;
      un.uBwS.value.set(S.sx, S.sz);
      un.uBwRip.value = Math.min(0.03, 0.004 + (Math.abs(S.vx) + Math.abs(S.vz)) * 0.02 + Math.abs(b.speed) * 0.0008);
    }
  }
  b.mesh.updateMatrixWorld();
  WATER.uBoatInv.value.copy(u.inner.matrixWorld).invert(); WATER.uBoatOn.value = 1;
}
// the hull pushing water aside, the bow throwing spray and the propeller churning a white trail
function boatWaterFX(b, dt, thr) {
  if (b.airT > 0) return;
  const sp = Math.abs(b.speed), fx = -Math.sin(b.yaw), fz = -Math.cos(b.yaw), rx = Math.cos(b.yaw), rz = -Math.sin(b.yaw);
  const bowF = HULL_CG + 3.05 - 1.5, sternB = 2.75 - HULL_CG + 0.5;
  b.fxT = (b.fxT || 0) + dt;
  if (b.fxT > 0.066) {
    b.fxT = 0;
    rippleDrop(b.x + fx * bowF, b.z + fz * bowF, 0.8, Math.min(0.18, 0.02 + sp * 0.009), Math.min(0.45, sp * 0.03));
    for (const s of [-1, 1]) rippleDrop(b.x + fx * (bowF - 2.2) + rx * s * 1.15, b.z + fz * (bowF - 2.2) + rz * s * 1.15, 0.6, Math.min(0.14, sp * 0.008), Math.min(0.75, sp * 0.055));
    rippleDrop(b.x - fx * sternB, b.z - fz * sternB, 0.7 + sp * 0.03, 0.03 + Math.abs(thr) * 0.05, Math.min(1, 0.15 + sp * 0.07 + Math.abs(thr) * 0.35));
  }
  if (sp > 3.5) {
    const n = Math.min(14, dt * sp * 10 * Q.particles);
    for (let i = 0; i < n; i++) {
      const s = rng() < 0.5 ? -1 : 1, along = rand(-0.4, 0.6);
      const px = b.x + fx * (bowF + along) + rx * s * (0.55 + along * 0.2), pz = b.z + fz * (bowF + along) + rz * s * (0.55 + along * 0.2);
      sprayDrop(px, b.y + REST_WL + 0.05, pz, rx * s * rand(1.2, 3.2) + fx * sp * 0.35, rand(1.0, 2.8) * Math.min(1.6, sp / 8), rz * s * rand(1.2, 3.2) + fz * sp * 0.35, rand(0.5, 1.0), rand(0.025, 0.06));
    }
  }
  if (Math.abs(thr) > 0.3 && sp < 6 && rng() < dt * 20 * Q.particles) sprayDrop(b.x - fx * sternB + rand(-0.3, 0.3), b.y + REST_WL, b.z - fz * sternB + rand(-0.3, 0.3), -fx * rand(1, 3) + rand(-0.5, 0.5), rand(0.5, 1.6), -fz * rand(1, 3) + rand(-0.5, 0.5), 0.6, rand(0.02, 0.04));
}
