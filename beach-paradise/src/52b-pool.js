
// ───────────────────── 13b. The back deck: a pool, a hot tub and the equipment that runs them ─────────────────────
// Out of the cabin's back door onto a deck at floor height: a tiled pool with travertine coping (a shallow end
// with steps, a slope, a deep end with a ladder), an acrylic hot tub set into the deck, and at the back of the
// deck the equipment pad that runs them both: pump, sand filter, heater, valves and the electrical box. The
// controls (on the tub's topside panel and at the pad) run the power, bubbles, jets, the heater, draining and
// filling both, and the lights. In the cabin there's a drain pump on a long hose (52c-pump.js).
// Coordinates here are the cabin's own: x across the front, z toward the back, y from the floor (= the deck).
//
// The three are Blender models (models/pool.py, models/spa.py, models/pool_pad.py; their docstrings are the
// contract). Each is placed turned half round (rotation.y = PI) so that Blender +X is the cabin's +x and Blender +Y
// faces the cabin. Without the asset pack, plain stand-ins are built from boxes (poolFallback).
const DECKZ = CD, POOLB = { x0: -5.5, x1: 1.5, z0: CD + 3, z1: CD + 8, floor: -1.95, top: -0.15 };
// the floor along x: shallow at the hot tub end (x > sx1), a slope, deep at the ladder end (x < sx0); steps across
// the shallow corner on the cabin side; the coping round the rim (its width) — all from the pool model's meta
const POOLF = { shallow: -1.15, deep: -1.95, sx0: -3.4, sx1: -1.0, coping: 0.3, steps: { x0: 0.6, x1: 1.5, z0: CD + 3, z1: CD + 5, tops: [-0.29, -0.58, -0.87] } };
const TUBB = { x: 4.0, z: CD + 5.5, half: 1.065, inner: 0.975, corner: 0.24, floor: -0.55, top: 0.25, lip: 0.42, step: { top: 0.21, x0: -0.45, x1: 0.45, d: 0.4 }, cover: { x0: 1.185, x1: 2.255, half: 1.065, top: 0.2 } };
const PADB = { x: 5.6, z: CD + 12.15, hx: 1.2, hz: 0.6 };
const TUB = {
  power: true, bubbles: false, jets: 0, heat: 38, temp: 27, lights: true,
  level: 1, poolLevel: 1, tubFlow: 0, poolFlow: 0, changed: 0, group: null, panelOpen: false,
  pose: { lever: 0, mpv: 0, needle: 0, vPool: 0, vSpa: 0, vDrain: 0 },
};
const _pl = new THREE.Vector3(), _pl2 = new THREE.Vector3();
// the terrain is not drawn inside the pool (it is dug into the ground): the pool's rectangle in the deck's own space
U.uPoolInv = { value: new THREE.Matrix4() }; U.uPoolHole = { value: new THREE.Vector4() };
const poolLevelY = () => POOLB.floor + (POOLB.top - POOLB.floor) * TUB.poolLevel;
const tubLevelY = () => TUBB.floor + (TUBB.top - TUBB.floor) * TUB.level;
function poolFloorAt(x) {
  const t = clamp((POOLF.sx1 - x) / (POOLF.sx1 - POOLF.sx0), 0, 1);
  return POOLF.shallow + (POOLF.deep - POOLF.shallow) * (0.55 * t + 0.45 * t * t * (3 - 2 * t));
}
// inside a rounded square of half size h and corner radius r, centred on the origin
function inRoundSq(x, z, h, r) {
  const qx = Math.abs(x) - (h - r), qz = Math.abs(z) - (h - r);
  return Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - r < 0;
}
// is (x,z) over the pool or in the tub? (world coordinates)
function poolWhere(x, z) {
  if (!TUB.group || !CABIN.group || CABIN.destroyed) return null;
  const l = worldToCabin(x, z);
  if (l.x > POOLB.x0 && l.x < POOLB.x1 && l.z > POOLB.z0 && l.z < POOLB.z1) return 'pool';
  if (inRoundSq(l.x - TUBB.x, l.z - TUBB.z, TUBB.inner - 0.08, TUBB.corner)) return 'tub';
  return null;
}
function poolWaterAt(x, z) {
  const w = poolWhere(x, z); if (!w) return null;
  const lvl = CABIN.floor + (w === 'pool' ? poolLevelY() : tubLevelY());
  const floor = CABIN.floor + (w === 'pool' ? poolFloorAt(worldToCabin(x, z).x) : TUBB.floor);
  if (lvl < floor + 0.03) return null;
  return { level: lvl, kind: 'fresh', fx: 0, fz: 0, pool: w };
}
// water you can see through, lit from below at night, churned by bubbles and jets
function poolWaterMaterial(kind) {
  return new THREE.ShaderMaterial({
    uniforms: { ...U, ...WATER, ...WFX.uniforms, uBub: { value: 0 }, uJet: { value: 0 }, uLight: { value: 0 }, uWarm: { value: 0 }, uC: { value: new THREE.Vector2() } },
    vertexShader: /* glsl */`varying vec3 vWPos; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vWPos = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`${COMMON}
      uniform sampler2D uNormTex; uniform sampler2D uFoamTex; uniform vec3 uSpecCol; uniform vec3 uWaterLight; uniform float uBub; uniform float uJet; uniform float uLight; uniform float uWarm; uniform vec2 uC;
      varying vec3 vWPos;
      void main(){
        vec3 V = normalize(cameraPosition - vWPos);
        float churn = uBub * 0.6 + uJet;
        vec3 n1 = texture2D(uNormTex, vWPos.xz * 0.35 + uTime * vec2(0.02, 0.015) * (1.0 + churn * 4.0)).xyz * 2.0 - 1.0;
        vec3 n2 = texture2D(uNormTex, vWPos.xz * 1.1 - uTime * vec2(0.03, 0.05) * (1.0 + churn * 6.0)).xyz * 2.0 - 1.0;
        vec3 N = normalize(vec3((n1.x + n2.x * 0.6) * (0.08 + churn * 0.35), 1.0, (n1.y + n2.y * 0.6) * (0.08 + churn * 0.35)));
        float F = 0.03 + 0.97 * pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 5.0);
        vec3 R = reflect(-V, N); R.y = abs(R.y);
        vec3 sky = skyHaze(R) * mix(0.35, 1.0, uDaylight);
        vec3 body = mix(vec3(0.26, 0.7, 0.78), vec3(0.08, 0.42, 0.55), 0.5) * uWaterLight;
        body += vec3(0.25, 0.75, 1.0) * uLight * 0.7;
        // bubbles and the boil over the jets
        float bub = texture2D(uFoamTex, vWPos.xz * 1.6 + vec2(uTime * 0.13, -uTime * 0.11)).b;
        float b2 = texture2D(uFoamTex, vWPos.xz * 0.7 - vec2(uTime * 0.07, uTime * 0.05)).g;
        float foam = smoothstep(0.55, 0.85, b2 * (0.5 + 0.5 * bub)) * uBub * 0.55;
        foam = max(foam, smoothstep(0.4, 0.9, b2) * uJet * smoothstep(0.9, 0.2, length(vWPos.xz - uC)) * 0.7);
        vec3 col = body * (1.0 - F) + sky * F + uSpecCol * pow(max(dot(R, uLightDir), 0.0), 300.0) * 2.0;
        col = mix(col, vec3(0.92, 0.96, 1.0) * mix(0.4, 1.0, uDaylight) + vec3(0.2, 0.6, 0.8) * uLight * 0.4, foam);
        float a = clamp(0.38 + F * 0.5 + foam, 0.0, 0.95);
        col = applyFog(col, vWPos, 1.0);
        gl_FragColor = vec4(outCol(col) * a, a);
      }`,
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  });
}
// the underwater lights (two in the pool walls, one in the tub's footwell) light the shells round them: a patch for
// the pool's and the tub's materials (xyz = world position, w = strength)
const POOL_LAMPS = [0, 1, 2].map(() => new THREE.Vector4());
const POOL_LIT = {
  key: 'poollit', uniforms: { uPoolLamp: { value: POOL_LAMPS }, uPoolLampCol: { value: new THREE.Vector3(0.45, 0.8, 1.0) } },
  fHead: 'uniform vec4 uPoolLamp[3]; uniform vec3 uPoolLampCol;\n',
  fLight: `{
    vec3 nW = inverseTransformDirection(normal, viewMatrix), acc = vec3(0.0);
    for (int i = 0; i < 3; i++) {
      vec3 d = uPoolLamp[i].xyz - vWPos; float r2 = dot(d, d);
      float wet = smoothstep(uPoolLamp[i].y + 0.62, uPoolLamp[i].y + 0.45, vWPos.y);
      acc += uPoolLamp[i].w * wet * (0.3 + 0.7 * max(dot(nW, d * inversesqrt(r2)), 0.0)) / (1.0 + r2 * 0.8);
    }
    outgoingLight += material.diffuseColor * acc * uPoolLampCol;
  }`,
};
// the ground behind the cabin is dug down so the deck stands clear of it
function levelDeckGround() {
  let i0 = 1e9, j0 = 1e9, i1 = -1, j1 = -1;
  const lim = CABIN.floor - 0.7;
  for (let j = 0; j <= T.res; j++) for (let i = 0; i <= T.res; i++) {
    const x = T.min + i * T.cell, z = T.min + j * T.cell, l = worldToCabin(x, z);
    const dx = Math.max(-7.6 - l.x, 0, l.x - 9.5), dz = Math.max(CD - 0.5 - l.z, 0, l.z - (CD + 13.6));
    const out = Math.hypot(dx, dz); if (out > 6) continue;
    const k = j * T.n + i, want = lim + out * 0.55;
    if (T.h[k] > want) { T.h[k] = lerp(T.h[k], want, 1 - smoothstep(4, 6, out)); i0 = Math.min(i0, i); i1 = Math.max(i1, i); j0 = Math.min(j0, j); j1 = Math.max(j1, j); }
  }
  if (i1 >= 0 && typeof flushTerrain === 'function') { DESTROY.dirty = { i0, j0, i1, j1 }; flushTerrain(); }
}
// the pool, the tub and the pad from the asset pack (null for any that is missing)
function poolModels(grp) {
  const screenMat = new THREE.MeshBasicMaterial({ map: TUB.screen, toneMapped: false });
  const place = (m, x, z) => { if (!m) return null; m.position.set(x, 0, z); m.rotation.y = Math.PI; grp.add(m); return m; };
  const pm = assetMeta('pool'), sm = assetMeta('spa');
  if (pm && pm.meta) {
    const M = pm.meta, cx = (POOLB.x0 + POOLB.x1) / 2;
    Object.assign(POOLF, { shallow: M.shallow, deep: M.deep, sx0: cx + M.slope_x0, sx1: cx + M.slope_x1, coping: M.coping });
    const s = M.steps; POOLF.steps = { x0: cx + s.x0, x1: cx + s.x1, z0: (POOLB.z0 + POOLB.z1) / 2 - s.y1, z1: (POOLB.z0 + POOLB.z1) / 2 - s.y0, tops: s.tops };
  }
  if (sm && sm.meta) { const M = sm.meta; Object.assign(TUBB, { half: M.half, inner: M.inner, corner: M.corner, floor: M.floor, top: M.water, lip: M.top }); TUBB.step = { top: M.step.top, x0: M.step.x0, x1: M.step.x1, d: M.step.y1 - M.step.y0 }; if (M.cover && M.cover.x0 != null) TUBB.cover = M.cover; }
  const pool = place(assetModel('pool', { static: true, patch: POOL_LIT }), (POOLB.x0 + POOLB.x1) / 2, (POOLB.z0 + POOLB.z1) / 2);
  const spa = place(assetModel('spa', { static: true, patch: POOL_LIT, materials: { spa_screen: screenMat } }), TUBB.x, TUBB.z);
  const pad = place(assetModel('pool_pad', { materials: { pad_screen: screenMat } }), PADB.x, PADB.z);
  TUB.models = { pool, spa, pad };
  TUB.mats = {
    lamp: pool && assetMaterial('pool', 'pool_lamp', { patch: POOL_LIT }), led: spa && assetMaterial('spa', 'spa_led', { patch: POOL_LIT }),
    spaPower: spa && assetMaterial('spa', 'spa_power', { patch: POOL_LIT }), padLed: pad && assetMaterial('pool_pad', 'pad_led'),
  };
  grp.updateMatrixWorld(true);
  return TUB.models;
}
// without the asset pack: a plain tiled box of a pool with a stone rim, a boxy tub, an equipment block
function poolFallback(grp, have) {
  const S = [], M = [];
  const pw = POOLB.x1 - POOLB.x0, pd = POOLB.z1 - POOLB.z0, pcx = (POOLB.x0 + POOLB.x1) / 2, pcz = (POOLB.z0 + POOLB.z1) / 2, c = POOLF.coping;
  if (!have.pool) {
    const tile = [0.3, 0.55, 0.68], plaster = [0.78, 0.85, 0.85];
    // the floor in three flat pieces (shallow, slope, deep), the walls, a tile band, the steps, the coping
    S.push(bx(POOLB.x1 - POOLF.sx1, 0.02, pd, plaster, (POOLB.x1 + POOLF.sx1) / 2, POOLF.shallow - 0.01, pcz));
    S.push(bx(POOLF.sx0 - POOLB.x0, 0.02, pd, plaster, (POOLF.sx0 + POOLB.x0) / 2, POOLF.deep - 0.01, pcz));
    const sl = Math.hypot(POOLF.sx1 - POOLF.sx0, POOLF.shallow - POOLF.deep);
    S.push(bx(sl, 0.02, pd, plaster, (POOLF.sx0 + POOLF.sx1) / 2, (POOLF.shallow + POOLF.deep) / 2 - 0.01, pcz, 0, 0, Math.atan2(POOLF.shallow - POOLF.deep, POOLF.sx1 - POOLF.sx0)));
    for (const [w, d, x, z] of [[pw, 0.04, pcx, POOLB.z0 - 0.02], [pw, 0.04, pcx, POOLB.z1 + 0.02], [0.04, pd, POOLB.x0 - 0.02, pcz], [0.04, pd, POOLB.x1 + 0.02, pcz]]) {
      S.push(bx(w, -POOLB.floor, d, plaster, x, POOLB.floor / 2, z));
      S.push(bx(w > 1 ? w : 0.044, 0.3, d > 1 ? d : 0.044, tile, x, -0.19, z));
    }
    const st = POOLF.steps;
    st.tops.forEach((t, k) => S.push(bx(0.3 * (k + 1), t - POOLF.shallow, st.z1 - st.z0, plaster, st.x1 - 0.15 * (k + 1), (t + POOLF.shallow) / 2, (st.z0 + st.z1) / 2)));
    const stone = [0.82, 0.77, 0.68];
    for (const [w, d, x, z] of [[pw + 2 * c, c, pcx, POOLB.z0 - c / 2], [pw + 2 * c, c, pcx, POOLB.z1 + c / 2], [c, pd, POOLB.x0 - c / 2, pcz], [c, pd, POOLB.x1 + c / 2, pcz]]) S.push(bx(w, 0.05, d, stone, x, -0.013, z));
  }
  if (!have.spa) {
    const h = TUBB.half;
    for (const [w, d, x, z] of [[2 * h, h - TUBB.inner, TUBB.x, TUBB.z - (h + TUBB.inner) / 2], [2 * h, h - TUBB.inner, TUBB.x, TUBB.z + (h + TUBB.inner) / 2], [h - TUBB.inner, 2 * TUBB.inner, TUBB.x - (h + TUBB.inner) / 2, TUBB.z], [h - TUBB.inner, 2 * TUBB.inner, TUBB.x + (h + TUBB.inner) / 2, TUBB.z]])
      S.push(bx(w, TUBB.lip - TUBB.floor, d, [0.45, 0.38, 0.32], x, (TUBB.lip + TUBB.floor) / 2, z));
    S.push(bx(2 * TUBB.inner, 0.02, 2 * TUBB.inner, [0.9, 0.9, 0.88], TUBB.x, TUBB.floor - 0.01, TUBB.z));
  }
  if (!have.pad) {
    S.push(bx(2 * PADB.hx, 0.05, 2 * PADB.hz, [0.38, 0.39, 0.4], PADB.x, 0.025, PADB.z));
    S.push(cy(0.27, 0.27, 0.9, 16, [0.22, 0.23, 0.25], PADB.x - 0.75, 0.5, PADB.z), bx(0.63, 0.75, 0.58, [0.75, 0.74, 0.7], PADB.x + 0.63, 0.43, PADB.z));
    M.push(bx(0.28, 0.38, 0.12, [0.62, 0.63, 0.62], PADB.x + 1.1, 1.2, PADB.z - 0.42));
    S.push(bx(0.09, 1.55, 0.09, [0.55, 0.42, 0.28], PADB.x + 1.1, 0.8, PADB.z - 0.32));
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.1), new THREE.MeshBasicMaterial({ map: TUB.screen, toneMapped: false }));
    scr.position.set(PADB.x + 1.1, 1.25, PADB.z - 0.485); scr.rotation.y = Math.PI; grp.add(scr);
  }
  const add = (list, mat) => { if (!list.length) return; const m = new THREE.Mesh(mergeGeos(list), mat); m.castShadow = true; m.receiveShadow = true; grp.add(m); };
  add(S, patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6 }), { ...POOL_LIT, key: 'pool-fallback' }));
  add(M, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0.6 }));
}
function buildPoolDeck() {
  if (!CABIN.group) return;
  levelDeckGround();
  const grp = new THREE.Group(); grp.position.set(CABIN.x, CABIN.floor, CABIN.z); grp.rotation.y = CABIN.yaw; scene.add(grp); TUB.group = grp;
  grp.updateMatrixWorld(true); U.uPoolInv.value.copy(grp.matrixWorld).invert(); U.uPoolHole.value.set(POOLB.x0 - 0.02, POOLB.z0 - 0.02, POOLB.x1 + 0.02, POOLB.z1 + 0.02);
  // the readout on the tub's topside panel and on the heater (one canvas, both screens)
  const cv = document.createElement('canvas'); cv.width = 128; cv.height = 64; TUB.cv = cv;
  TUB.screen = new THREE.CanvasTexture(cv); TUB.screen.colorSpace = THREE.SRGBColorSpace;
  const have = poolModels(grp);
  poolFallback(grp, have);
  const D = [], S = [];
  // deck boards over the joists, cut round the pool's coping and the tub's cabinet; butt joints staggered row to row
  const cop = POOLF.coping, th = TUBB.half;
  const holes = [[POOLB.x0 - cop - 0.004, POOLB.x1 + cop + 0.004, POOLB.z0 - cop - 0.004, POOLB.z1 + cop + 0.004], [TUBB.x - th - 0.006, TUBB.x + th + 0.006, TUBB.z - th - 0.006, TUBB.z + th + 0.006]];
  let row = 0;
  const board = (a, b, za, zb) => {
    const off = (row * 1.37) % 3.6, cuts = [a];
    for (let j = -7 + off; j < b; j += 3.6) if (j > a + 0.3 && j < b - 0.3) cuts.push(j);
    cuts.push(b);
    for (let i = 0; i < cuts.length - 1; i++) {
      const u0 = cuts[i] + (i ? 0.002 : 0), u1 = cuts[i + 1] - (i < cuts.length - 2 ? 0.002 : 0), k = rand(0.86, 1.08);
      D.push(bx(u1 - u0, 0.05, zb - za, [0.5 * k, 0.36 * k, 0.23 * k * rand(0.95, 1.03)], (u0 + u1) / 2, -0.025, (za + zb) / 2));
    }
  };
  for (let z = DECKZ + 0.08; z < DECKZ + 13; z += 0.16, row++) {
    const za = z - 0.0725, zb = z + 0.0725, xs = [-7, 7];
    for (const h of holes) if (h[3] > za && h[2] < zb) xs.push(h[0], h[1]);
    xs.sort((a, b) => a - b);
    for (let i = 0; i < xs.length - 1; i++) {
      const a = Math.max(-7, xs[i]), b = Math.min(7, xs[i + 1]); if (b - a < 0.03) continue;
      const mx = (a + b) / 2, h = holes.find(q => mx > q[0] && mx < q[1] && q[3] > za && q[2] < zb);
      if (!h) { board(a, b, za, zb); continue; }
      if (h[2] > za + 0.02) board(a, b, za, h[2]);          // the part of the board in front of the hole
      if (h[3] < zb - 0.02) board(a, b, h[3], zb);          // and behind it
    }
  }
  // the frame: rim joists, posts down to the ground, a fieldstone skirt round the open sides
  for (const [x, z, w, d] of [[0, DECKZ + 13, 14.2, 0.2], [-7, DECKZ + 6.5, 0.2, 13], [7, DECKZ + 6.5, 0.2, 13]]) D.push(bx(w, 0.3, d, [0.36, 0.25, 0.16], x, -0.2, z));
  const stoneCol = () => { const v = rand(0.62, 1.12); return [0.4 * v, 0.38 * v, 0.35 * v]; };
  const skirt = (x0, z0, x1, z1) => {
    const L = Math.hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L;
    for (let u = 0, row = 0; u < L - 0.05; row++) {
      const bl = Math.min(rand(0.42, 0.72), L - u), cx = x0 + ux * (u + bl / 2), cz = z0 + uz * (u + bl / 2);
      const w = cabinToWorld(cx, 0, cz), gl = groundHeight(w.x, w.z) - CABIN.floor - 0.3;
      let k = 0; for (let y = gl; y < -0.33; y += 0.26, k++) { const hh = Math.min(0.26, -0.33 - y); S.push(bx(Math.abs(ux) > 0.5 ? bl - 0.03 : 0.34, hh - 0.025, Math.abs(uz) > 0.5 ? bl - 0.03 : 0.34, stoneCol(), cx, y + hh / 2, cz)); }
      u += bl;
    }
  };
  skirt(-7.1, DECKZ, -7.1, DECKZ + 13.1); skirt(7.1, DECKZ, 7.1, DECKZ + 3.4); skirt(7.1, DECKZ + 5.6, 7.1, DECKZ + 13.1); skirt(-7.1, DECKZ + 13.1, 7.1, DECKZ + 13.1);
  // railing round the deck with an opening on the right side for the steps
  const railC = [0.48, 0.34, 0.22];
  const rail = (x0, z0, x1, z1) => {
    const L = Math.hypot(x1 - x0, z1 - z0), a = Math.atan2(x1 - x0, z1 - z0);
    D.push(part(new THREE.BoxGeometry(0.08, 0.08, L), railC, (x0 + x1) / 2, 1.0, (z0 + z1) / 2, 0, a, 0));
    for (let t = 0; t <= L + 0.01; t += 1.6) { const x = x0 + (x1 - x0) * t / L, z = z0 + (z1 - z0) * t / L; D.push(cy(0.055, 0.06, 1.0, 6, railC, x, 0.5, z)); }
    for (let t = 0.2; t < L; t += 0.16) { const x = x0 + (x1 - x0) * t / L, z = z0 + (z1 - z0) * t / L; D.push(bx(0.03, 0.82, 0.03, railC, x, 0.5, z)); }
  };
  rail(-7, DECKZ + 0.3, -7, DECKZ + 13); rail(-7, DECKZ + 13, 7, DECKZ + 13); rail(7, DECKZ + 13, 7, DECKZ + 5.6); rail(7, DECKZ + 3.4, 7, DECKZ + 0.3);
  // steps down from the right side of the deck
  const sw = cabinToWorld(8.2, 0, DECKZ + 4.5), gr = groundHeight(sw.x, sw.z), drop = CABIN.floor - gr, nS = Math.max(2, Math.ceil(drop / 0.18)), rise = drop / nS;
  for (let s = 1; s < nS; s++) {
    const x = 7 + (s - 0.5) * 0.32, y = -s * rise;
    D.push(bx(0.37, 0.05, 2.1, [0.5, 0.36, 0.23], x, y - 0.025, DECKZ + 4.5));
    const w = cabinToWorld(x, 0, DECKZ + 4.5);
    PLATFORMS.push({ x: w.x, z: w.z, hx: 0.17, hz: 1.05, rot: CABIN.yaw, top: CABIN.floor + y, wood: true, climb: true });
  }
  const add = (list, mat) => { if (!list.length) return null; const m = new THREE.Mesh(mergeGeos(list), mat); m.castShadow = true; m.receiveShadow = true; grp.add(m); return m; };
  add(D, patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8 }), { key: 'deck-wood', fColor: '{ float gr = texture2D(uNoiseTex, vec2((vWPos.x + vWPos.z) * 0.25, vWPos.y * 3.0 + vWPos.x * 1.7)).a; diffuseColor.rgb *= 0.84 + 0.3 * gr; }' }));
  add(S, patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }), { key: 'deck-stone' }));
  // the water: a sheet over the whole pool (its edges tucked into the walls) and one over the tub's opening
  const pw = POOLB.x1 - POOLB.x0, pd = POOLB.z1 - POOLB.z0, pcx = (POOLB.x0 + POOLB.x1) / 2, pcz = (POOLB.z0 + POOLB.z1) / 2;
  TUB.poolWater = new THREE.Mesh(new THREE.PlaneGeometry(pw + 0.04, pd + 0.04).rotateX(-Math.PI / 2), poolWaterMaterial('pool')); TUB.poolWater.position.set(pcx, poolLevelY(), pcz); TUB.poolWater.renderOrder = 6; grp.add(TUB.poolWater);
  const ti = TUBB.inner - 0.01, tr = TUBB.corner, sh = new THREE.Shape();
  sh.moveTo(-ti + tr, -ti); sh.lineTo(ti - tr, -ti); sh.quadraticCurveTo(ti, -ti, ti, -ti + tr); sh.lineTo(ti, ti - tr); sh.quadraticCurveTo(ti, ti, ti - tr, ti);
  sh.lineTo(-ti + tr, ti); sh.quadraticCurveTo(-ti, ti, -ti, ti - tr); sh.lineTo(-ti, -ti + tr); sh.quadraticCurveTo(-ti, -ti, -ti + tr, -ti);
  TUB.tubWater = new THREE.Mesh(new THREE.ShapeGeometry(sh, 6).rotateX(-Math.PI / 2), poolWaterMaterial('tub')); TUB.tubWater.position.set(TUBB.x, tubLevelY(), TUBB.z); TUB.tubWater.renderOrder = 6; grp.add(TUB.tubWater);
  // the tub's waterfall: a sheet of water from the spout in its back wall down to the water
  TUB.spill = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).translate(0, -0.5, 0), new THREE.MeshBasicMaterial({ color: 0xcfeef5, transparent: true, opacity: 0.45, depthWrite: false, side: THREE.DoubleSide }));
  TUB.spillTop = new THREE.Vector3(TUBB.x, TUBB.lip - 0.06, TUBB.z + TUBB.inner - 0.03); TUB.spillW = 0.27;
  if (have.spa) { const a = assetAnchor('spa', 'waterfall'); if (a) { TUB.spillTop.set(TUBB.x - a.rest.position.x, a.rest.position.y, TUBB.z - a.rest.position.z); TUB.spillW = a.data.width || 0.27; } }
  TUB.spill.position.copy(TUB.spillTop); TUB.spill.scale.set(TUB.spillW, 0.1, 1); TUB.spill.visible = false; grp.add(TUB.spill);
  // where you can walk: the deck round the holes, the tub's lip and step, the pool floor and steps, the tub floor
  const plat = (x0, z0, x1, z1, top, climb = true) => { const c = cabinToWorld((x0 + x1) / 2, 0, (z0 + z1) / 2); PLATFORMS.push({ x: c.x, z: c.z, hx: (x1 - x0) / 2, hz: (z1 - z0) / 2, rot: CABIN.yaw, top: CABIN.floor + top, wood: true, climb }); };
  const ti2 = TUBB.inner, st = TUBB.step;
  plat(-7, DECKZ, 7, POOLB.z0, 0); plat(-7, POOLB.z1, 7, DECKZ + 13, 0); plat(-7, POOLB.z0, POOLB.x0, POOLB.z1, 0);
  plat(POOLB.x1, POOLB.z0, 7, TUBB.z - th, 0); plat(POOLB.x1, TUBB.z + th, 7, POOLB.z1, 0); plat(POOLB.x1, TUBB.z - th, TUBB.x - th, TUBB.z + th, 0); plat(TUBB.x + th, TUBB.z - th, 7, TUBB.z + th, 0);
  plat(TUBB.x - th, TUBB.z - th, TUBB.x + th, TUBB.z - ti2, TUBB.lip, false); plat(TUBB.x - th, TUBB.z + ti2, TUBB.x + th, TUBB.z + th, TUBB.lip, false);
  plat(TUBB.x - th, TUBB.z - ti2, TUBB.x - ti2, TUBB.z + ti2, TUBB.lip, false); plat(TUBB.x + ti2, TUBB.z - ti2, TUBB.x + th, TUBB.z + ti2, TUBB.lip, false);
  plat(TUBB.x + st.x0, TUBB.z - th - st.d, TUBB.x + st.x1, TUBB.z - th, st.top, false);
  plat(TUBB.x - ti2, TUBB.z - ti2, TUBB.x + ti2, TUBB.z + ti2, TUBB.floor, false);
  // the pool floor in strips that follow the slope, then the steps (each tread where it shows)
  for (let x = POOLB.x0; x < POOLB.x1 - 1e-6;) {
    const x1 = x < POOLF.sx0 - 1e-6 ? POOLF.sx0 : x >= POOLF.sx1 - 1e-6 ? POOLB.x1 : Math.min(POOLF.sx1, x + 0.25);
    plat(x, POOLB.z0, x1, POOLB.z1, poolFloorAt((x + x1) / 2), false); x = x1;
  }
  const ps = POOLF.steps;
  ps.tops.forEach((t, k) => plat(ps.x1 - 0.3 * (k + 1), ps.z0, ps.x1 - 0.3 * k, ps.z1, t, false));
  // the tub's cover, folded and lying on the deck beside it: you can step up onto it
  { const cv = TUBB.cover; plat(TUBB.x + cv.x0, TUBB.z - cv.half, TUBB.x + cv.x1, TUBB.z + cv.half, cv.top); }
  // pool walls (you climb out, you don't swim under the deck), the tub's cabinet, the pad, the deck's railing
  const wall = (x0, z0, x1, z1, y0, y1) => { const c = cabinToWorld((x0 + x1) / 2, 0, (z0 + z1) / 2); WALLS.push({ x: c.x, z: c.z, hx: (x1 - x0) / 2, hz: (z1 - z0) / 2, rot: CABIN.yaw, y0: CABIN.floor + y0, y1: CABIN.floor + y1 }); };
  wall(POOLB.x0 - 0.15, POOLB.z0 - 0.15, POOLB.x1 + 0.15, POOLB.z0, -2.1, 0); wall(POOLB.x0 - 0.15, POOLB.z1, POOLB.x1 + 0.15, POOLB.z1 + 0.15, -2.1, 0);
  wall(POOLB.x0 - 0.15, POOLB.z0, POOLB.x0, POOLB.z1, -2.1, 0); wall(POOLB.x1, POOLB.z0, POOLB.x1 + 0.15, POOLB.z1, -2.1, 0);
  const ty0 = TUBB.floor - 0.1, ty1 = TUBB.lip + 0.03;
  wall(TUBB.x - th, TUBB.z - th, TUBB.x + th, TUBB.z - ti2 + 0.02, ty0, ty1); wall(TUBB.x - th, TUBB.z + ti2 - 0.02, TUBB.x + th, TUBB.z + th, ty0, ty1);
  wall(TUBB.x - th, TUBB.z - ti2, TUBB.x - ti2 + 0.02, TUBB.z + ti2, ty0, ty1); wall(TUBB.x + ti2 - 0.02, TUBB.z - ti2, TUBB.x + th, TUBB.z + ti2, ty0, ty1);
  wall(PADB.x - PADB.hx, PADB.z - PADB.hz, PADB.x + PADB.hx, PADB.z + PADB.hz, 0, 0.95);
  wall(-7.1, DECKZ + 0.3, -6.95, DECKZ + 13, 0, 1.05); wall(-7, DECKZ + 12.95, 7, DECKZ + 13.1, 0, 1.05); wall(6.95, DECKZ + 5.6, 7.1, DECKZ + 13, 0, 1.05); wall(6.95, DECKZ + 0.3, 7.1, DECKZ + 3.4, 0, 1.05);
  wall(-7, DECKZ + 0.02, 7, DECKZ + 13, -0.05, -4);   // nothing walks under the deck
  // the four seats in the tub: the eyes of someone sitting in each corner seat, looking across the tub
  const tc = cabinToWorld(TUBB.x, 0, TUBB.z);
  for (let k = 0; k < 4; k++) {
    let e = have.spa && assetAnchorWorld(have.spa, 'seat_' + (k + 1), new THREE.Vector3());
    if (!e) { const a = Math.PI / 4 + k * Math.PI / 2, s = cabinToWorld(TUBB.x + 0.42 * Math.cos(a), 0.57, TUBB.z - 0.42 * Math.sin(a)); e = new THREE.Vector3(s.x, s.y, s.z); }
    const look = Math.atan2(-(tc.x - e.x), -(tc.z - e.z));
    INTERACT.push({ x: e.x, z: e.z, y: CABIN.floor + TUBB.floor, r: 0.9, label: 'Sit in the hot tub', short: 'Sit', eye: e, yaw: look, pitch: -0.12, standX: e.x, standZ: e.z, kind: 'tub', tub: true });
  }
  // the controls: on the tub's topside panel (from the deck by its step) and at the electrical box on the pad
  { const w = cabinToWorld(TUBB.x + 0.5, 0, TUBB.z - th - 0.5); INTERACT.push({ x: w.x, z: w.z, y: CABIN.floor, r: 1.2, label: 'Open the hot tub controls', short: 'Controls', tubPanel: true }); }
  { const a = have.pad && assetAnchor('pool_pad', 'controls'), p = a ? [PADB.x - a.rest.position.x, PADB.z - a.rest.position.z] : [PADB.x + 0.95, PADB.z - 1.0];
    const w = cabinToWorld(p[0], 0, p[1]); INTERACT.push({ x: w.x, z: w.z, y: CABIN.floor, r: 1.3, label: 'Open the pool and hot tub controls', short: 'Controls', tubPanel: true }); }
  // where the lights are (world), for the shells' glow
  const lampAt = (m, name, i, fb) => { const p = m && assetAnchorWorld(m, name, _pl); if (p) POOL_LAMPS[i].set(p.x, p.y, p.z, 0); else { const c = cabinToWorld(fb[0], fb[1], fb[2]); POOL_LAMPS[i].set(c.x, c.y, c.z, 0); } };
  lampAt(have.pool, 'lamp_1', 0, [-3.6, -0.68, POOLB.z0 + 0.1]); lampAt(have.pool, 'lamp_2', 1, [-0.1, -0.68, POOLB.z0 + 0.1]); lampAt(have.spa, 'lamp', 2, [TUBB.x, TUBB.floor + 0.22, TUBB.z - 0.45]);
  // the cabin's back doorway leads out here
  PLACES.deck = { x: cabinToWorld(0, 0, DECKZ + 6).x, z: cabinToWorld(0, 0, DECKZ + 6).z, r: 9, name: 'The Pool Deck', sub: 'A tiled pool and a hot tub' };
  buildPump();
  bindTubPanel();
  drawTubScreen();
}
// ---- the control panel ----
function bindTubPanel() {
  const el = $('tub-panel'); if (!el) return;
  const set = (fn) => () => { fn(); TUB.changed = Date.now(); syncTubPanel(); drawTubScreen(); if (AUDIO.beep) AUDIO.beep(); };
  $('tub-close').onclick = () => closeTubPanel();
  $('tub-power').onclick = set(() => { TUB.power = !TUB.power; });
  $('tub-bubbles').onclick = set(() => { TUB.bubbles = !TUB.bubbles; });
  el.querySelectorAll('#tub-jets button').forEach(b => b.onclick = set(() => { TUB.jets = +b.dataset.j; }));
  $('tub-cooler').onclick = set(() => { TUB.heat = TUB.heat <= 26 ? 0 : TUB.heat - 1; });
  $('tub-warmer').onclick = set(() => { TUB.heat = TUB.heat < 26 ? 26 : Math.min(40, TUB.heat + 1); });
  $('tub-drain').onclick = set(() => { TUB.tubFlow = TUB.tubFlow < 0 ? 0 : -1; });
  $('tub-fill').onclick = set(() => { TUB.tubFlow = TUB.tubFlow > 0 ? 0 : 1; });
  $('pool-drain').onclick = set(() => { TUB.poolFlow = TUB.poolFlow < 0 ? 0 : -1; });
  $('pool-fill').onclick = set(() => { TUB.poolFlow = TUB.poolFlow > 0 ? 0 : 1; });
  $('tub-lights').onclick = set(() => { TUB.lights = !TUB.lights; });
}
function syncTubPanel() {
  if (!$('tub-panel')) return;
  const on = TUB.power;
  $('tub-power').textContent = on ? 'On' : 'Off'; $('tub-power').setAttribute('aria-pressed', String(on));
  $('tub-bubbles').textContent = TUB.bubbles ? 'On' : 'Off'; $('tub-bubbles').setAttribute('aria-pressed', String(TUB.bubbles));
  document.querySelectorAll('#tub-jets button').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.j === TUB.jets)));
  $('tub-temp').textContent = TUB.heat ? TUB.heat + '°C' : 'Heater off';
  $('tub-now').textContent = Math.round(TUB.temp) + '°C · ' + Math.round(TUB.level * 100) + '% full';
  $('pool-now').textContent = Math.round(TUB.poolLevel * 100) + '% full';
  $('tub-drain').textContent = TUB.tubFlow < 0 ? 'Stop draining' : 'Drain'; $('tub-fill').textContent = TUB.tubFlow > 0 ? 'Stop filling' : 'Fill';
  $('pool-drain').textContent = TUB.poolFlow < 0 ? 'Stop draining' : 'Drain'; $('pool-fill').textContent = TUB.poolFlow > 0 ? 'Stop filling' : 'Fill';
  $('tub-lights').textContent = TUB.lights ? 'On' : 'Off'; $('tub-lights').setAttribute('aria-pressed', String(TUB.lights));
  $('tub-panel').classList.toggle('off', !on);
}
function openTubPanel() { TUB.panelOpen = true; panelOpen = true; $('tub-panel').hidden = false; if (document.pointerLockElement) document.exitPointerLock(); syncTubPanel(); }
function closeTubPanel() { TUB.panelOpen = false; panelOpen = false; $('tub-panel').hidden = true; showHint(); }
// the display: water temperature large, then the set point and what is running, as a spa's LCD shows them
function drawTubScreen() {
  const c = TUB.cv; if (!c) return; const g = c.getContext('2d');
  g.fillStyle = TUB.power ? '#0b2a2c' : '#050606'; g.fillRect(0, 0, 128, 64);
  if (TUB.power) {
    g.textAlign = 'center'; g.fillStyle = '#8dfbe0'; g.font = 'bold 30px monospace'; g.fillText(Math.round(TUB.temp) + '°', 46, 33);
    const heating = TUB.heat && TUB.temp < TUB.heat - 0.3;
    g.font = 'bold 11px monospace'; g.fillStyle = heating ? '#ffb46a' : '#4f8f86'; g.fillText(TUB.heat ? 'SET ' + TUB.heat : 'HEAT', 104, 18); g.fillText(TUB.heat ? (heating ? 'HEAT' : 'READY') : 'OFF', 104, 33);
    g.font = '10px monospace';
    const tags = [['JET' + (TUB.jets || ''), TUB.jets > 0], ['AIR', TUB.bubbles], ['LGT', TUB.lights], [TUB.tubFlow ? (TUB.tubFlow > 0 ? 'FILL' : 'DRN') : 'TUB', TUB.tubFlow !== 0]];
    tags.forEach(([t, on], i) => { g.fillStyle = on ? '#9fe4ff' : '#2e5552'; g.fillText(t, 16 + i * 32, 56); });
  }
  TUB.screen.needsUpdate = true;
}
// ---- running it ----
function updateTub(dt) {
  if (!TUB.group) return;
  const on = TUB.power, night = 1 - smoothstep(0.15, 0.5, ENV.daylight);
  // the heater warms the tub slowly; off, it cools toward the air
  const target = on && TUB.heat ? TUB.heat : 26 + 3 * ENV.daylight;
  TUB.temp += (target - TUB.temp) * dt * (target > TUB.temp ? 0.02 : 0.006);
  // drain and fill
  const tubRate = 0.06, poolRate = 0.012;
  if (TUB.tubFlow) { TUB.level = clamp(TUB.level + TUB.tubFlow * tubRate * dt * (on || TUB.tubFlow < 0 ? 1 : 0), 0, 1); if (TUB.level <= 0 || TUB.level >= 1) TUB.tubFlow = 0; }
  if (TUB.poolFlow) { TUB.poolLevel = clamp(TUB.poolLevel + TUB.poolFlow * poolRate * dt, 0, 1); if (TUB.poolLevel <= 0 || TUB.poolLevel >= 1) TUB.poolFlow = 0; }
  TUB.poolWater.position.y = poolLevelY(); TUB.poolWater.visible = TUB.poolLevel > 0.01;
  TUB.tubWater.position.y = tubLevelY(); TUB.tubWater.visible = TUB.level > 0.01;
  const full = TUB.level > 0.85;
  const bub = on && TUB.bubbles && TUB.level > 0.3 ? 1 : 0, jet = on && TUB.level > 0.35 ? TUB.jets / 2 : 0;
  for (const m of [TUB.tubWater, TUB.poolWater]) {
    const u = m.material.uniforms;
    u.uBub.value = damp(u.uBub.value, m === TUB.tubWater ? bub : 0, 3, dt);
    u.uJet.value = damp(u.uJet.value, m === TUB.tubWater ? jet : 0, 3, dt);
    u.uLight.value = damp(u.uLight.value, on && TUB.lights ? night : 0, 3, dt);
    m.getWorldPosition(_pl); u.uC.value.set(_pl.x, _pl.z);
  }
  // the waterfall runs off the circulation pump while the tub is full
  TUB.spill.visible = full && on;
  if (TUB.spill.visible) { TUB.spill.scale.y = Math.max(0.02, TUB.spillTop.y - tubLevelY()); TUB.spill.material.opacity = 0.35 + 0.1 * Math.sin(U.uTime.value * 9); }
  // the lights: lenses glow, the shells round them light up (more as the night comes)
  const lit = TUB.poolWater.material.uniforms.uLight.value, li = on && TUB.lights ? 1 : 0;
  for (let i = 0; i < 3; i++) POOL_LAMPS[i].w = (i < 2 ? 2.6 : 1.4) * lit * (i < 2 ? (TUB.poolLevel > 0.3 ? 1 : 0.4) : (TUB.level > 0.4 ? 1 : 0.4));
  const M = TUB.mats || {};
  if (M.lamp) M.lamp.emissive.setRGB(0.7, 0.9, 1.0).multiplyScalar(li * (0.6 + 2.4 * night));
  if (M.led) M.led.emissive.setRGB(0.35, 0.75, 1.0).multiplyScalar(li * (0.5 + 2.0 * night));
  if (M.spaPower) M.spaPower.emissive.setRGB(0.2, 1.0, 0.3).multiplyScalar(on ? 2.0 : 0);
  const heating = on && TUB.heat && TUB.temp < TUB.heat - 0.3;
  if (M.padLed) M.padLed.emissive.setRGB(heating ? 1.0 : 0.2, heating ? 0.45 : 1.0, heating ? 0.1 : 0.3).multiplyScalar(on ? 2.0 : 0);
  // the equipment pad's moving parts follow the state: the disconnect lever, the multiport valve on WASTE while the
  // pool drains, the ball valves open for whatever is filling or draining, the gauge reads the pump's pressure
  const pad = TUB.models && TUB.models.pad;
  if (pad) {
    pad.getWorldPosition(_pl2);
    const near = Math.hypot(camera.position.x - _pl2.x, camera.position.z - _pl2.z) < 26, nodes = pad.userData.nodes;
    for (const n of ['power_lever', 'mpv_handle', 'gauge_needle', 'valve_pool', 'valve_spa', 'valve_drain']) if (nodes[n]) nodes[n].visible = near;
    if (near) {
      const p = TUB.pose, k = Math.min(1, dt * 6);
      const psi = on ? (TUB.poolFlow < 0 ? 8 : 15 + 3 * (TUB.jets > 0) + 0.4 * Math.sin(U.uTime.value * 7.3)) : 0;
      p.lever += ((on ? 0 : 1) - p.lever) * k; p.mpv += ((TUB.poolFlow < 0 ? 1 : 0) - p.mpv) * k; p.needle += (psi - p.needle) * Math.min(1, dt * 2.5);
      p.vPool += ((TUB.poolFlow > 0 ? 1 : 0) - p.vPool) * k; p.vSpa += ((TUB.tubFlow > 0 ? 1 : 0) - p.vSpa) * k; p.vDrain += ((TUB.tubFlow < 0 ? 1 : 0) - p.vDrain) * k;
      assetPose(pad, 'power_lever', -1.4 * p.lever); assetPose(pad, 'mpv_handle', 0, 0, Math.PI / 2 * p.mpv);
      assetPose(pad, 'gauge_needle', 0, 0, -p.needle / 60 * 1.5 * Math.PI);
      assetPose(pad, 'valve_pool', 0, 0, Math.PI / 2 * p.vPool); assetPose(pad, 'valve_spa', 0, 0, Math.PI / 2 * p.vSpa); assetPose(pad, 'valve_drain', 0, 0, Math.PI / 2 * p.vDrain);
    }
  }
  // steam off hot water, more on a cool night; bubbles rising from the seat jets
  TUB.tubWater.getWorldPosition(_pl);
  const steam = smoothstep(29, 40, TUB.temp) * (0.4 + 0.6 * night) * (TUB.level > 0.2 ? 1 : 0);
  if (FX.spawn && rng() < dt * 10 * steam) FX.spawn(_pl.x + rand(-0.8, 0.8), _pl.y + 0.05, _pl.z + rand(-0.8, 0.8), U.uWindDir.value.x * 0.3, rand(0.2, 0.5), U.uWindDir.value.y * 0.3, rand(2, 3.5), rand(0.5, 1.0), 2, -0.04);
  if ((bub || jet) && FX.spawn && rng() < dt * 25) FX.spawn(_pl.x + rand(-0.85, 0.85), _pl.y + 0.02, _pl.z + rand(-0.85, 0.85), 0, rand(0.3, 0.8), 0, 0.3, 0.03, 0, 4);
  // sound: the bubbling and the jets, louder when you're near
  const d = Math.hypot(camera.position.x - _pl.x, camera.position.z - _pl.z), near = 1 / (1 + (d / 4) ** 2);
  if (AUDIO.bubbles) AUDIO.bubbles((bub * 0.5 + jet) * near, jet);
  // the readout once a second
  TUB.scrT = (TUB.scrT || 0) - dt; if (TUB.scrT <= 0) { TUB.scrT = 1; drawTubScreen(); if (TUB.panelOpen) syncTubPanel(); }
  updatePump(dt);
}

function poolClimbOut() {
  if (P.climb) return;
  const l = worldToCabin(P.pos.x, P.pos.z), w = poolWhere(P.pos.x, P.pos.z);
  let tx, tz;
  if (w === 'tub') {
    // over the nearest side of the cabinet onto the deck (the +x side lands on the folded cover); never over the back
    const dx = l.x - TUBB.x, dz = l.z - TUBB.z, o = TUBB.half + 0.45;
    if (Math.abs(dx) > Math.abs(dz) || dz > 0) { tx = TUBB.x + (dx < 0 ? -o : o); tz = TUBB.z + clamp(dz, -0.6, 0.6); }
    else { tx = TUBB.x + clamp(dx, -0.6, 0.6); tz = TUBB.z - o - TUBB.step.d; }
  } else {
    // the nearest edge of the pool, and a step beyond it onto the deck
    const opts = [[POOLB.x0 - 0.5, clamp(l.z, POOLB.z0 + 0.3, POOLB.z1 - 0.3), l.x - POOLB.x0], [POOLB.x1 + 0.5, clamp(l.z, POOLB.z0 + 0.3, POOLB.z1 - 0.3), POOLB.x1 - l.x], [clamp(l.x, POOLB.x0 + 0.3, POOLB.x1 - 0.3), POOLB.z0 - 0.5, l.z - POOLB.z0], [clamp(l.x, POOLB.x0 + 0.3, POOLB.x1 - 0.3), POOLB.z1 + 0.5, POOLB.z1 - l.z]];
    opts.sort((a, b) => a[2] - b[2]); [tx, tz] = opts[0];
  }
  const t = cabinToWorld(tx, 0, tz);
  P.climb = { from: P.pos.clone(), to: new THREE.Vector3(t.x, CABIN.floor + EYE, t.z), t: 0 };
}
