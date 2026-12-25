// Authentic Reference-Matched Three.js Voxel World for The Little Red Poppy
// Iron Golem proportions match validation/entity_specs/iron_golem.json (v1.1.0, 1 px = 1/16 block)
// All textures are crisp 16x16 NearestFilter procedural pixel noise + graceful WebGL fallback.

const fallbackNote = document.getElementById("fallback-note");
const canvas = document.getElementById("world-canvas");
const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function enableStaticFallback() {
  canvas.style.display = "none";
  fallbackNote.style.display = "block";
}

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makePixelTex(THREE, palette, seed, opts = {}) {
  const size = opts.size || 16;
  const c = document.createElement("canvas");
  c.width = size; c.height = size;
  const ctx = c.getContext("2d");
  const rng = mulberry32(seed);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let col = palette[Math.floor(rng() * palette.length)];
      if (opts.planks && y % 4 === 0) col = opts.seam || "#5d4226";
      if (opts.bark && x % 3 === 0 && rng() > 0.35) col = opts.seam || "#3d2a19";
      if (opts.cobble && ((x % 4 === 0 && rng() > 0.4) || (y % 4 === 0 && rng() > 0.4))) col = opts.seam || "#4b4f56";
      ctx.fillStyle = col;
      ctx.fillRect(x, y, 1, 1);
    }
  }
  if (opts.ironBands) {
    // Subtle authentic weathered horizontal iron seams & tiny rust flecks
    ctx.fillStyle = "#b0a699";
    ctx.fillRect(0, 5, size, 1);
    ctx.fillRect(0, 12, size, 1);
    ctx.fillStyle = "#9c8d7a";
    for (let i = 0; i < 6; i++) ctx.fillRect(Math.floor(rng() * size), Math.floor(rng() * size), 2, 1);
  }
  if (opts.vines) {
    // Signature Minecraft climbing green vines + tiny yellow blossoms
    const vinePaths = [[3,0],[3,1],[4,2],[4,3],[3,4],[3,5],[2,6],[3,7],[4,8],[4,9],[3,10],[11,1],[11,2],[12,3],[11,4],[11,5],[10,6],[11,7]];
    vinePaths.forEach(([vx, vy], i) => {
      ctx.fillStyle = i % 5 === 0 ? "#c8b836" : (i % 2 === 0 ? "#4f7c2b" : "#3f6522");
      ctx.fillRect(vx, vy, 2, 2);
    });
  }
  const tex = new THREE.CanvasTexture(c);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  if (opts.repeat) {
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(opts.repeat[0], opts.repeat[1]);
  }
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeGolemFaceTex(THREE) {
  const c = document.createElement("canvas");
  c.width = 8; c.height = 10;
  const ctx = c.getContext("2d");
  // Base weathered iron
  const base = ["#cfc6b9", "#d9d0c3", "#c4bbb0", "#e0d8cc"];
  const rng = mulberry32(771);
  for (let y = 0; y < 10; y++) {
    for (let x = 0; x < 8; x++) {
      ctx.fillStyle = base[Math.floor(rng() * base.length)];
      ctx.fillRect(x, y, 1, 1);
    }
  }
  // Iconic heavy brow ridge
  ctx.fillStyle = "#5c5349";
  ctx.fillRect(0, 3, 8, 1);
  // Deep-red glowing eyes (left & right)
  ctx.fillStyle = "#2b1616";
  ctx.fillRect(1, 4, 2, 1);
  ctx.fillRect(5, 4, 2, 1);
  ctx.fillStyle = "#a31c28";
  ctx.fillRect(2, 4, 1, 1);
  ctx.fillRect(5, 4, 1, 1);
  // Subtle forehead seam
  ctx.fillStyle = "#9e9386";
  ctx.fillRect(2, 1, 4, 1);
  const tex = new THREE.CanvasTexture(c);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

async function initWorld() {
  if (reducedMotion) {
    enableStaticFallback();
    return;
  }

  let THREE;
  try {
    THREE = await import("https://unpkg.com/three@0.170.0/build/three.module.js");
  } catch (err) {
    enableStaticFallback();
    return;
  }

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: "low-power" });
  } catch (err) {
    enableStaticFallback();
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.06;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xc98b55);
  scene.fog = new THREE.FogExp2(0xd29760, 0.017);

  // === GLSL GOLDEN-HOUR SKY DOME WITH SUN DISC & ATMOSPHERIC SCATTERING ===
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.55, 0.30, -0.78).normalize() },
      uTopColor: { value: new THREE.Color(0x2a3b63) },
      uMidColor: { value: new THREE.Color(0xb86e56) },
      uHorizonColor: { value: new THREE.Color(0xf6c27a) },
      uSunColor: { value: new THREE.Color(0xfff1c4) },
    },
    vertexShader: `
      varying vec3 vWorldDir;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldDir = normalize(position);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 uSunDir, uTopColor, uMidColor, uHorizonColor, uSunColor;
      varying vec3 vWorldDir;
      void main() {
        vec3 d = normalize(vWorldDir);
        float h = clamp(d.y, 0.0, 1.0);
        vec3 col = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.32, h));
        col = mix(col, uTopColor, smoothstep(0.28, 0.92, h));
        float sunAmt = max(dot(d, normalize(uSunDir)), 0.0);
        col += uSunColor * pow(sunAmt, 14.0) * 0.42;
        col += uSunColor * smoothstep(0.9965, 0.9992, sunAmt) * 1.45;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(120, 24, 16), skyMat));

  // === VOLUMETRIC GOD RAYS / SUNLIGHT SHAFTS (Additive GLSL Shaders) ===
  const shaftMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uTime: { value: 0 },
      uColor: { value: new THREE.Color(0xffd792) },
    },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uColor;
      varying vec2 vUv;
      void main() {
        float beam = sin(vUv.x * 3.14159);
        float falloff = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.15, vUv.y);
        float shimmer = 0.78 + 0.22 * sin(uTime * 0.7 + vUv.x * 4.0);
        float alpha = beam * beam * falloff * 0.11 * shimmer;
        gl_FragColor = vec4(uColor, alpha);
      }
    `,
  });
  const shafts = [];
  [
    { x: -3.5, y: 7.5, z: -8.0, w: 6.0, h: 19.0, rz: -0.46 },
    { x:  2.2, y: 8.5, z: -12.0, w: 8.0, h: 22.0, rz: -0.44 },
    { x:  7.8, y: 7.0, z: -9.5, w: 5.5, h: 18.0, rz: -0.48 },
    { x: -9.0, y: 8.0, z: -14.0, w: 7.0, h: 20.0, rz: -0.42 },
  ].forEach((s) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w, s.h), shaftMat);
    m.position.set(s.x, s.y, s.z);
    m.rotation.z = s.rz;
    m.rotation.y = 0.28;
    scene.add(m);
    shafts.push(m);
  });

  // Lower first-person Baby Villager POV matching cover_the_little_red_poppy.png!
  const camera = new THREE.PerspectiveCamera(46, window.innerWidth / window.innerHeight, 0.1, 180);
  const camPresets = {
    hero:       { pos: [2.1, 1.7, 6.9],   look: [-0.35, 2.7, 0.0] },
    village:    { pos: [6.8, 5.2, 13.0],  look: [0.0, 2.2, -5.0] },
    characters: { pos: [-2.8, 2.6, 5.8],  look: [-0.7, 2.7, 0.0] },
    animation:  { pos: [4.0, 2.9, 7.2],   look: [-0.6, 2.5, 0.0] },
    cinema:     { pos: [-8.0, 6.5, 13.5], look: [1.0, 2.2, -6.0] },
    lab:        { pos: [1.6, 3.6, 9.2],   look: [-0.5, 2.6, -1.0] },
    map:        { pos: [0.0, 15.0, 19.0], look: [0.0, 1.0, -7.0] },
    archive:    { pos: [2.1, 1.7, 6.9],   look: [-0.35, 2.7, 0.0] },
  };
  let targetPos = new THREE.Vector3(...camPresets.hero.pos);
  let targetLook = new THREE.Vector3(...camPresets.hero.look);
  const curLook = targetLook.clone();
  camera.position.copy(targetPos);

  // Crisp 16x16 NearestFilter pixel textures
  const grassTex = makePixelTex(THREE, ["#4f7f2b", "#5c8f34", "#689d3a", "#457124"], 101, { repeat: [22, 22] });
  const pathTex  = makePixelTex(THREE, ["#8c6b3e", "#9e7c4c", "#ab8956", "#7d5e35"], 202, { repeat: [1, 14] });
  const woodTex  = makePixelTex(THREE, ["#a67c4a", "#966d3e", "#b58b57", "#8c6438"], 303, { planks: true, seam: "#5d4226" });
  const barkTex  = makePixelTex(THREE, ["#66482e", "#593d26", "#735337", "#4f3622"], 404, { bark: true, seam: "#3a2717" });
  const leafTex  = makePixelTex(THREE, ["#2e5f1e", "#3b7526", "#46892d", "#244d17"], 505);
  const cobbTex  = makePixelTex(THREE, ["#6e7278", "#80858c", "#5d6167", "#8e9299"], 606, { cobble: true, seam: "#45494f" });
  const snowTex  = makePixelTex(THREE, ["#e8edf2", "#f4f7fa", "#dce4ed", "#ffffff"], 707);
  const ironTex  = makePixelTex(THREE, ["#cfc6b9", "#d9d0c3", "#c4bbb0", "#e0d8cc"], 808, { ironBands: true });
  const ironVineTex = makePixelTex(THREE, ["#cfc6b9", "#d9d0c3", "#c4bbb0", "#e0d8cc"], 809, { ironBands: true, vines: true });
  const faceTex  = makeGolemFaceTex(THREE);

  // Golden-hour sunset lighting with soft PCF shadows + poppy glow
  scene.add(new THREE.HemisphereLight(0xffe1b5, 0x3b4d2b, 0.88));
  const sun = new THREE.DirectionalLight(0xffcb88, 2.15);
  sun.position.set(16, 13, -18);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 65;
  sun.shadow.camera.left = -22;
  sun.shadow.camera.right = 22;
  sun.shadow.camera.top = 22;
  sun.shadow.camera.bottom = -16;
  sun.shadow.bias = -0.0008;
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0xfda4af, 0.55);
  rim.position.set(-10, 6, 12);
  scene.add(rim);
  const poppyLight = new THREE.PointLight(0xff2955, 2.6, 11);
  poppyLight.position.set(0.85, 2.55, 2.9);
  scene.add(poppyLight);

  // Subtle warm village window glow spill
  const winGlow = new THREE.PointLight(0xffb85c, 1.4, 14);
  winGlow.position.set(-6.5, 2.2, -7.2);
  scene.add(winGlow);

  // Ground valley & dirt crossroads (with pixel bumpMap + shadows!)
  const ground = new THREE.Mesh(
    new THREE.BoxGeometry(96, 1, 96),
    new THREE.MeshStandardMaterial({ map: grassTex, bumpMap: grassTex, bumpScale: 0.04, roughness: 0.94 })
  );
  ground.position.set(0, -0.5, -18);
  ground.receiveShadow = true;
  scene.add(ground);
  const path = new THREE.Mesh(
    new THREE.BoxGeometry(3.2, 0.08, 48),
    new THREE.MeshStandardMaterial({ map: pathTex, bumpMap: pathTex, bumpScale: 0.03, roughness: 0.96 })
  );
  path.position.set(0, 0.02, -12);
  path.receiveShadow = true;
  scene.add(path);

  // Terraced snowy mountain peaks (snow only on high summits!)
  const rockMat = new THREE.MeshStandardMaterial({ map: cobbTex, bumpMap: cobbTex, bumpScale: 0.08, roughness: 0.95 });
  const snowMat = new THREE.MeshStandardMaterial({ map: snowTex, bumpMap: snowTex, bumpScale: 0.02, roughness: 0.85 });
  [
    [-19, -34, 16, 14, 18], [5, -38, 22, 18, 24], [24, -32, 15, 13, 17], [-34, -30, 14, 12, 16]
  ].forEach(([x, z, w, d, h]) => {
    const t1 = new THREE.Mesh(new THREE.BoxGeometry(w, h * 0.48, d), rockMat);
    t1.position.set(x, h * 0.24, z);
    scene.add(t1);
    const t2 = new THREE.Mesh(new THREE.BoxGeometry(w * 0.72, h * 0.34, d * 0.72), rockMat);
    t2.position.set(x, h * 0.62, z);
    scene.add(t2);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(w * 0.48, h * 0.28, d * 0.48), snowMat);
    cap.position.set(x, h * 0.88, z);
    scene.add(cap);
  });

  // Authentic Minecraft village houses (oak log corner posts, stepped cobblestone gable roof, warm windows!)
  const woodMat = new THREE.MeshStandardMaterial({ map: woodTex, roughness: 0.9 });
  const barkMat = new THREE.MeshStandardMaterial({ map: barkTex, roughness: 0.95 });
  const cobMat  = new THREE.MeshStandardMaterial({ map: cobbTex, roughness: 0.95 });
  const winMat  = new THREE.MeshBasicMaterial({ color: 0xffd27a });
  function addHouse(x, z, rotY = 0) {
    const g = new THREE.Group();
    const base = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.8, 4.2), cobMat);
    base.position.y = 0.4; g.add(base);
    const walls = new THREE.Mesh(new THREE.BoxGeometry(4.0, 2.6, 4.0), woodMat);
    walls.position.y = 2.1; g.add(walls);
    // Corner oak log pillars
    [[-1.95,-1.95],[1.95,-1.95],[-1.95,1.95],[1.95,1.95]].forEach(([px,pz]) => {
      const p = new THREE.Mesh(new THREE.BoxGeometry(0.5, 3.4, 0.5), barkMat);
      p.position.set(px, 1.7, pz); g.add(p);
    });
    // Stepped gable cobblestone roof
    for (let step = 0; step < 3; step++) {
      const rw = 4.9 - step * 1.2;
      const r = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.65, 4.8), cobMat);
      r.position.y = 3.6 + step * 0.62; g.add(r);
    }
    const door = new THREE.Mesh(new THREE.BoxGeometry(0.95, 1.85, 0.14), barkMat);
    door.position.set(0, 0.95, 2.02); g.add(door);
    const w1 = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.75, 0.12), winMat);
    w1.position.set(-1.1, 2.05, 2.02); g.add(w1);
    const w2 = w1.clone(); w2.position.x = 1.1; g.add(w2);
    g.position.set(x, 0, z);
    g.rotation.y = rotY;
    scene.add(g);
  }
  addHouse(-9.2, -9.5, 0.18);
  addHouse(8.4, -11.5, -0.22);
  addHouse(-5.8, -19.5, 0.08);
  addHouse(6.6, -20.0, -0.14);

  // Layered authentic Minecraft oak trees
  const treeCoords = [
    [-14, -4], [-11.5, 3], [11.5, -2.5], [14.5, -7.5], [-16, -15], [15.5, -16], [10.5, -25], [-11.5, -25]
  ];
  const trunkGeo = new THREE.BoxGeometry(0.9, 3.6, 0.9);
  const leafLowGeo = new THREE.BoxGeometry(4.0, 1.6, 4.0);
  const leafTopGeo = new THREE.BoxGeometry(2.4, 1.2, 2.4);
  const trunks = new THREE.InstancedMesh(trunkGeo, barkMat, treeCoords.length);
  const leafMat = new THREE.MeshStandardMaterial({ map: leafTex, roughness: 0.92 });
  const leafLow = new THREE.InstancedMesh(leafLowGeo, leafMat, treeCoords.length);
  const leafTop = new THREE.InstancedMesh(leafTopGeo, leafMat, treeCoords.length);
  const dummy = new THREE.Object3D();
  treeCoords.forEach(([x, z], i) => {
    dummy.position.set(x, 1.8, z); dummy.updateMatrix(); trunks.setMatrixAt(i, dummy.matrix);
    dummy.position.set(x, 3.9, z); dummy.updateMatrix(); leafLow.setMatrixAt(i, dummy.matrix);
    dummy.position.set(x, 5.2, z); dummy.updateMatrix(); leafTop.setMatrixAt(i, dummy.matrix);
  });
  scene.add(trunks, leafLow, leafTop);

  // Drifting blocky sunset clouds & golden pollen particles
  const cloudMat = new THREE.MeshBasicMaterial({ color: 0xffe8cc, transparent: true, opacity: 0.72 });
  const clouds = [];
  for (let i = 0; i < 6; i++) {
    const cl = new THREE.Mesh(new THREE.BoxGeometry(6 + (i % 3) * 3, 1.1, 3.5), cloudMat);
    cl.position.set(-28 + i * 11, 14 + (i % 2) * 3, -18 - (i % 3) * 7);
    scene.add(cl);
    clouds.push(cl);
  }
  const pCount = 40;
  const pGeo = new THREE.BufferGeometry();
  const pPos = new Float32Array(pCount * 3);
  const prng = mulberry32(999);
  for (let i = 0; i < pCount; i++) {
    pPos[i * 3] = (prng() - 0.5) * 20;
    pPos[i * 3 + 1] = 0.6 + prng() * 6.5;
    pPos[i * 3 + 2] = -6 + prng() * 14;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
  const particles = new THREE.Points(pGeo, new THREE.PointsMaterial({ color: 0xffd280, size: 0.12, transparent: true, opacity: 0.75 }));
  scene.add(particles);

  // === EXACT IRON GOLEM v1.1.0 (from validation/entity_specs/iron_golem.json, 1px = 0.0625 * S) ===
  const S = 1.9 / 16.0; // scaled cleanly for heroic Baby Villager POV
  const golem = new THREE.Group();
  const ironMat = new THREE.MeshStandardMaterial({ map: ironTex, bumpMap: ironTex, bumpScale: 0.035, roughness: 0.84, metalness: 0.12 });
  const ironVineMat = new THREE.MeshStandardMaterial({ map: ironVineTex, bumpMap: ironVineTex, bumpScale: 0.04, roughness: 0.84, metalness: 0.12 });
  const headMats = [ironMat, ironMat, ironMat, ironMat, new THREE.MeshStandardMaterial({ map: faceTex, roughness: 0.82 }), ironMat];

  // Legs: 6 x 16 x 5 at pivot [±4.5, 16, 0]
  const legGeo = new THREE.BoxGeometry(6 * S, 16 * S, 5 * S);
  const legR = new THREE.Mesh(legGeo, ironVineMat); legR.position.set(-4.5 * S, 8 * S, 0);
  const legL = new THREE.Mesh(legGeo, ironMat);     legL.position.set( 4.5 * S, 8 * S, 0);

  // Narrow waist: 9 x 6 x 5 at center_px [0, 18.5, 0]
  const waist = new THREE.Mesh(new THREE.BoxGeometry(9 * S, 6 * S, 5 * S), ironVineMat);
  waist.position.set(0, 18.5 * S, 0);

  // Broad chest: 18 x 11 x 12 at center_px [0, 27, 0]
  const chest = new THREE.Mesh(new THREE.BoxGeometry(18 * S, 11 * S, 12 * S), ironVineMat);
  chest.position.set(0, 27 * S, 0);

  // Head pivot at [0, 33, 2], head 8 x 10 x 8, nose 2 x 4 x 2
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 33 * S, 2 * S);
  const head = new THREE.Mesh(new THREE.BoxGeometry(8 * S, 10 * S, 8 * S), headMats);
  head.position.set(0, 5 * S, 0);
  const nose = new THREE.Mesh(new THREE.BoxGeometry(2 * S, 4 * S, 2 * S), ironMat);
  nose.position.set(0, 2 * S, 5 * S);
  headPivot.add(head, nose);
  headPivot.rotation.x = 0.14; // gentle downward gaze toward Baby Villager!

  // Right arm (resting): 4 x 30 x 6 at shoulder [-11, 31, 0]
  const armR = new THREE.Mesh(new THREE.BoxGeometry(4 * S, 30 * S, 6 * S), ironMat);
  armR.position.set(-11 * S, 18 * S, 0);

  // Left arm (OFFERING at -72° forward!): shoulder pivot [11, 31, 0]
  const offerPivot = new THREE.Group();
  offerPivot.position.set(11 * S, 31 * S, 0);
  offerPivot.rotation.x = -1.256; // exact -72° forward offering angle!
  const armL = new THREE.Mesh(new THREE.BoxGeometry(4 * S, 30 * S, 6 * S), ironVineMat);
  armL.position.set(0, -13 * S, 0);
  offerPivot.add(armL);

  // Single bright red poppy resting upright in the Iron Golem's open hand!
  const poppyGroup = new THREE.Group();
  poppyGroup.position.set(0, -27 * S, 3.2 * S);
  poppyGroup.rotation.x = 1.256;
  const stemMat = new THREE.MeshStandardMaterial({ color: 0x2f6f26, roughness: 0.85 });
  const stem = new THREE.Mesh(new THREE.BoxGeometry(1.1 * S, 6.5 * S, 1.1 * S), stemMat);
  stem.position.y = 3.25 * S;
  const leafA = new THREE.Mesh(new THREE.BoxGeometry(2.8 * S, 1.0 * S, 1.0 * S), stemMat);
  leafA.position.set(-1.6 * S, 2.4 * S, 0);
  const leafB = leafA.clone(); leafB.position.set(1.6 * S, 3.4 * S, 0);
  const petalMat = new THREE.MeshStandardMaterial({ color: 0xe11d48, emissive: 0xbe123c, emissiveIntensity: 0.9 });
  const pCross1 = new THREE.Mesh(new THREE.BoxGeometry(5.2 * S, 3.4 * S, 1.4 * S), petalMat);
  pCross1.position.y = 7.4 * S;
  const pCross2 = new THREE.Mesh(new THREE.BoxGeometry(1.4 * S, 3.4 * S, 5.2 * S), petalMat);
  pCross2.position.y = 7.4 * S;
  const core = new THREE.Mesh(new THREE.BoxGeometry(1.8 * S, 1.4 * S, 1.8 * S), new THREE.MeshStandardMaterial({ color: 0x111827 }));
  core.position.y = 7.8 * S;
  poppyGroup.add(stem, leafA, leafB, pCross1, pCross2, core);
  offerPivot.add(poppyGroup);

  golem.add(legR, legL, waist, chest, headPivot, armR, offerPivot);
  golem.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  golem.position.set(-0.85, 0, 0.0);
  golem.rotation.y = 0.22;
  scene.add(golem);

  // Soft additive glow sprite behind the red poppy flower (BSL bloom feel!)
  const gCanvas = document.createElement("canvas");
  gCanvas.width = 64; gCanvas.height = 64;
  const gCtx = gCanvas.getContext("2d");
  const grad = gCtx.createRadialGradient(32, 32, 2, 32, 32, 32);
  grad.addColorStop(0, "rgba(255,60,100,0.85)");
  grad.addColorStop(0.45, "rgba(225,29,72,0.32)");
  grad.addColorStop(1, "rgba(225,29,72,0)");
  gCtx.fillStyle = grad; gCtx.fillRect(0, 0, 64, 64);
  const glowSprite = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(gCanvas),
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    transparent: true,
  }));
  glowSprite.scale.set(1.35, 1.35, 1.0);
  glowSprite.position.set(0, 7.6 * S, 0);
  poppyGroup.add(glowSprite);

  // Scattered ground red poppies across the green valley
  const meadowPoppyGeo = new THREE.BoxGeometry(0.22, 0.34, 0.22);
  const meadowPoppyMat = new THREE.MeshStandardMaterial({ color: 0xe11d48, emissive: 0x9f1239, emissiveIntensity: 0.45 });
  const mpPos = [[-4.2, -3.1], [-2.8, 2.2], [3.4, -2.5], [4.9, 1.6], [-6.1, -4.4], [5.8, -5.2], [-3.2, -8.5], [2.8, -9.2]];
  const mPop = new THREE.InstancedMesh(meadowPoppyGeo, meadowPoppyMat, mpPos.length);
  mpPos.forEach(([px, pz], i) => {
    dummy.position.set(px, 0.17, pz); dummy.updateMatrix(); mPop.setMatrixAt(i, dummy.matrix);
  });
  scene.add(mPop);

  function focusCam(key) {
    const p = camPresets[key] || camPresets.hero;
    targetPos.set(...p.pos);
    targetLook.set(...p.look);
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.target === key));
  }

  document.getElementById("enter-world").addEventListener("click", () => {
    focusCam("village");
    document.getElementById("village").scrollIntoView({ behavior: "smooth" });
  });
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.target;
      focusCam(id);
      document.getElementById(id).scrollIntoView({ behavior: "smooth" });
    });
  });

  const obs = new IntersectionObserver((entries) => {
    const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
    if (vis && vis.target.dataset.cam) focusCam(vis.target.dataset.cam);
  }, { threshold: 0.4 });
  document.querySelectorAll(".hub-card").forEach((el) => obs.observe(el));

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    const t = clock.getElapsedTime();
    shaftMat.uniforms.uTime.value = t;
    golem.position.y = Math.sin(t * 1.1) * 0.03;
    offerPivot.rotation.x = -1.256 + Math.sin(t * 1.2) * 0.035;
    poppyLight.intensity = 2.2 + Math.sin(t * 2.2) * 0.35;
    glowSprite.scale.setScalar(1.3 + Math.sin(t * 2.2) * 0.12);
    clouds.forEach((cl, i) => {
      cl.position.x += 0.008 + i * 0.001;
      if (cl.position.x > 34) cl.position.x = -34;
    });
    particles.rotation.y = t * 0.03;
    camera.position.lerp(targetPos, 0.04);
    curLook.lerp(targetLook, 0.05);
    camera.lookAt(curLook);
    renderer.render(scene, camera);
  }
  animate();
}

initWorld();
