// Lightweight Procedural-Noise Three.js Voxel World for The Little Red Poppy
// 100% authentic NearestFilter 16x16 pixelated textures + graceful static cover fallback.

const fallbackNote = document.getElementById("fallback-note");
const canvas = document.getElementById("world-canvas");
const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function enableStaticFallback() {
  canvas.style.display = "none";
  fallbackNote.style.display = "block";
}

// Deterministic seeded PRNG for consistent procedural pixel textures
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
  c.width = size;
  c.height = size;
  const ctx = c.getContext("2d");
  const rng = mulberry32(seed);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let col = palette[Math.floor(rng() * palette.length)];
      if (opts.planks && (y % 4 === 0)) col = opts.seam || "#5d4226";
      if (opts.bark && (x % 3 === 0) && rng() > 0.35) col = opts.seam || "#3d2a19";
      if (opts.cobble && ((x % 4 === 0 && rng() > 0.4) || (y % 4 === 0 && rng() > 0.4))) col = opts.seam || "#4b4f56";
      ctx.fillStyle = col;
      ctx.fillRect(x, y, 1, 1);
    }
  }
  if (opts.moss) {
    ctx.fillStyle = "#4d7c2f";
    for (let i = 0; i < 28; i++) {
      const mx = Math.floor(rng() * size);
      const my = Math.floor(rng() * size);
      ctx.fillRect(mx, my, 1, 2);
    }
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
  renderer.toneMappingExposure = 1.08;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xd9a168);
  scene.fog = new THREE.FogExp2(0xd59f69, 0.020);

  const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 180);
  const camPresets = {
    hero:       { pos: [2.2, 1.85, 6.2],  look: [-0.4, 2.15, 0.0] },
    village:    { pos: [6.5, 4.8, 12.5],  look: [0.0, 2.0, -4.0] },
    characters: { pos: [-3.2, 2.3, 5.2],  look: [-0.6, 2.0, 0.0] },
    animation:  { pos: [4.2, 2.6, 6.8],   look: [-0.5, 1.9, 0.0] },
    cinema:     { pos: [-7.5, 6.2, 13.0], look: [1.0, 1.8, -5.0] },
    lab:        { pos: [1.2, 3.4, 8.8],   look: [-0.4, 2.2, -1.0] },
    map:        { pos: [0.0, 14.0, 18.0], look: [0.0, 1.0, -6.0] },
    archive:    { pos: [2.2, 1.85, 6.2],  look: [-0.4, 2.15, 0.0] },
  };
  let targetPos = new THREE.Vector3(...camPresets.hero.pos);
  let targetLook = new THREE.Vector3(...camPresets.hero.look);
  const curLook = targetLook.clone();
  camera.position.copy(targetPos);

  // Authentic crisp NearestFilter procedural pixel textures
  const grassTex = makePixelTex(THREE, ["#4f7f2b", "#5c8f34", "#689d3a", "#457124"], 101, { repeat: [22, 22] });
  const pathTex  = makePixelTex(THREE, ["#8c6b3e", "#9e7c4c", "#ab8956", "#7d5e35"], 202, { repeat: [1, 14] });
  const woodTex  = makePixelTex(THREE, ["#a67c4a", "#966d3e", "#b58b57", "#8c6438"], 303, { planks: true, seam: "#5d4226" });
  const barkTex  = makePixelTex(THREE, ["#66482e", "#593d26", "#735337", "#4f3622"], 404, { bark: true, seam: "#3a2717" });
  const leafTex  = makePixelTex(THREE, ["#2e5f1e", "#3b7526", "#46892d", "#244d17"], 505);
  const cobbTex  = makePixelTex(THREE, ["#6e7278", "#80858c", "#5d6167", "#8e9299"], 606, { cobble: true, seam: "#45494f" });
  const snowTex  = makePixelTex(THREE, ["#e8edf2", "#f4f7fa", "#dce4ed", "#ffffff"], 707);
  const ironTex  = makePixelTex(THREE, ["#d2cabd", "#ddd6ca", "#c6beb1", "#e6dfd4"], 808, { moss: true });

  // Warm sunset lighting + subtle poppy glow
  scene.add(new THREE.HemisphereLight(0xffe1b5, 0x3b4d2b, 0.98));
  const sun = new THREE.DirectionalLight(0xffcb88, 1.85);
  sun.position.set(16, 18, -14);
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0xfda4af, 0.45);
  rim.position.set(-10, 6, 12);
  scene.add(rim);

  const poppyLight = new THREE.PointLight(0xff3355, 1.8, 9);
  poppyLight.position.set(0.75, 2.25, 2.1);
  scene.add(poppyLight);

  // Textured pixel valley ground & dirt path
  const ground = new THREE.Mesh(new THREE.BoxGeometry(92, 1, 92), new THREE.MeshStandardMaterial({ map: grassTex, roughness: 0.95 }));
  ground.position.set(0, -0.5, -18);
  scene.add(ground);

  const path = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.08, 48), new THREE.MeshStandardMaterial({ map: pathTex, roughness: 0.96 }));
  path.position.set(0, 0.02, -12);
  scene.add(path);

  // Distant snowy mountain peaks
  const rockMat = new THREE.MeshStandardMaterial({ map: cobbTex, roughness: 0.96 });
  const snowMat = new THREE.MeshStandardMaterial({ map: snowTex, roughness: 0.85 });
  [
    [-18, -32, 16, 18], [4, -36, 20, 23], [22, -30, 15, 16], [-32, -28, 14, 15]
  ].forEach(([x, z, w, h]) => {
    const base = new THREE.Mesh(new THREE.BoxGeometry(w, h * 0.72, w * 0.8), rockMat);
    base.position.set(x, h * 0.36, z);
    scene.add(base);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(w * 0.68, h * 0.35, w * 0.58), snowMat);
    cap.position.set(x, h * 0.82, z);
    scene.add(cap);
  });

  // Pixel-textured village houses
  const woodMat = new THREE.MeshStandardMaterial({ map: woodTex, roughness: 0.9 });
  const roofMat = new THREE.MeshStandardMaterial({ map: cobbTex, roughness: 0.95 });
  const winMat = new THREE.MeshBasicMaterial({ color: 0xffd27a });
  function addHouse(x, z) {
    const g = new THREE.Group();
    const walls = new THREE.Mesh(new THREE.BoxGeometry(4, 3.2, 4), woodMat);
    walls.position.y = 1.6;
    g.add(walls);
    const roof = new THREE.Mesh(new THREE.BoxGeometry(4.6, 1.4, 4.6), roofMat);
    roof.position.y = 3.8;
    g.add(roof);
    const win = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.7, 0.1), winMat);
    win.position.set(0.9, 1.7, 2.02);
    g.add(win);
    g.position.set(x, 0, z);
    scene.add(g);
  }
  addHouse(-8.5, -9);
  addHouse(8.0, -11);
  addHouse(-5.5, -18);
  addHouse(6.2, -19);

  // Instanced oak trees with pixel bark & leaf noise
  const treeCoords = [
    [-14, -4], [-11, 2], [11, -2], [14, -7], [-16, -15], [15, -16], [10, -24], [-11, -25]
  ];
  const trunkGeo = new THREE.BoxGeometry(0.85, 3.4, 0.85);
  const leafGeo = new THREE.BoxGeometry(3.2, 2.4, 3.2);
  const trunks = new THREE.InstancedMesh(trunkGeo, new THREE.MeshStandardMaterial({ map: barkTex, roughness: 0.95 }), treeCoords.length);
  const leaves = new THREE.InstancedMesh(leafGeo, new THREE.MeshStandardMaterial({ map: leafTex, roughness: 0.92 }), treeCoords.length);
  const dummy = new THREE.Object3D();
  treeCoords.forEach(([x, z], i) => {
    dummy.position.set(x, 1.7, z);
    dummy.updateMatrix();
    trunks.setMatrixAt(i, dummy.matrix);
    dummy.position.set(x, 4.2, z);
    dummy.updateMatrix();
    leaves.setMatrixAt(i, dummy.matrix);
  });
  scene.add(trunks, leaves);

  // Drifting blocky sunset clouds (low poly)
  const cloudMat = new THREE.MeshBasicMaterial({ color: 0xffe8cc, transparent: true, opacity: 0.72 });
  const clouds = [];
  for (let i = 0; i < 6; i++) {
    const cl = new THREE.Mesh(new THREE.BoxGeometry(6 + (i % 3) * 3, 1.1, 3.5), cloudMat);
    cl.position.set(-28 + i * 11, 14 + (i % 2) * 3, -18 - (i % 3) * 7);
    scene.add(cl);
    clouds.push(cl);
  }

  // Subtle floating golden embers / poppy pollen
  const pCount = 36;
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

  // Hero Iron Golem with procedural mossy iron pixel texture offering ONE bright red poppy
  const golem = new THREE.Group();
  const ironMat = new THREE.MeshStandardMaterial({ map: ironTex, roughness: 0.85 });
  const eyeMat = new THREE.MeshBasicMaterial({ color: 0x7f1d1d });

  const legL = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.5, 0.6), ironMat);
  legL.position.set(-0.52, 0.75, 0);
  const legR = legL.clone(); legR.position.x = 0.52;
  const waist = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.6, 0.75), ironMat);
  waist.position.set(0, 1.8, 0);
  const chest = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.35, 1.2), ironMat);
  chest.position.set(0, 2.75, 0);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.95, 1.15, 0.95), ironMat);
  head.position.set(0, 4.0, 0.15);
  const nose = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.48, 0.28), ironMat);
  nose.position.set(0, 3.72, 0.7);
  const eyeL = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.12, 0.05), eyeMat);
  eyeL.position.set(-0.24, 3.98, 0.63);
  const eyeR = eyeL.clone(); eyeR.position.x = 0.24;

  const armR = new THREE.Mesh(new THREE.BoxGeometry(0.55, 2.45, 0.6), ironMat);
  armR.position.set(-1.35, 2.1, 0.0);

  const offerPivot = new THREE.Group();
  offerPivot.position.set(1.35, 3.15, 0.0);
  offerPivot.rotation.x = -1.18;
  const armL = new THREE.Mesh(new THREE.BoxGeometry(0.55, 2.35, 0.6), ironMat);
  armL.position.set(0, -1.05, 0);
  offerPivot.add(armL);

  const poppyGroup = new THREE.Group();
  poppyGroup.position.set(0, -2.2, 0.4);
  poppyGroup.rotation.x = 1.18;
  const stem = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.55, 0.08), new THREE.MeshStandardMaterial({ color: 0x2f6f26 }));
  stem.position.y = 0.26;
  const flower = new THREE.Mesh(
    new THREE.BoxGeometry(0.4, 0.3, 0.4),
    new THREE.MeshStandardMaterial({ color: 0xe11d48, emissive: 0x9f1239, emissiveIntensity: 0.85 })
  );
  flower.position.y = 0.6;
  poppyGroup.add(stem, flower);
  offerPivot.add(poppyGroup);

  golem.add(legL, legR, waist, chest, head, nose, eyeL, eyeR, armR, offerPivot);
  golem.position.set(-0.65, 0, 0.0);
  golem.rotation.y = 0.18;
  scene.add(golem);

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
    golem.position.y = Math.sin(t * 1.1) * 0.03;
    offerPivot.rotation.x = -1.18 + Math.sin(t * 1.3) * 0.04;
    poppyLight.intensity = 1.65 + Math.sin(t * 2.2) * 0.25;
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
