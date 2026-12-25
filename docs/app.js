// Lightweight Three.js Voxel World Showcase for The Little Red Poppy
// Graceful static cover fallback if WebGL is unavailable or reduced motion is preferred.

const fallbackNote = document.getElementById("fallback-note");
const canvas = document.getElementById("world-canvas");
const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function enableStaticFallback() {
  canvas.style.display = "none";
  fallbackNote.style.display = "block";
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
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdca870);
  scene.fog = new THREE.FogExp2(0xd5a36e, 0.022);

  const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 160);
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

  // Warm sunset lighting (minimal lights for smooth mobile FPS)
  scene.add(new THREE.HemisphereLight(0xffe1b5, 0x3b4d2b, 0.95));
  const sun = new THREE.DirectionalLight(0xffcb88, 1.7);
  sun.position.set(16, 18, -14);
  scene.add(sun);

  const poppyLight = new THREE.PointLight(0xff3355, 1.6, 8);
  poppyLight.position.set(0.75, 2.25, 2.1);
  scene.add(poppyLight);

  // Ground valley
  const groundMat = new THREE.MeshStandardMaterial({ color: 0x5c8c38, roughness: 0.92 });
  const ground = new THREE.Mesh(new THREE.BoxGeometry(90, 1, 90), groundMat);
  ground.position.set(0, -0.5, -18);
  scene.add(ground);

  // Instanced dirt path
  const pathMat = new THREE.MeshStandardMaterial({ color: 0x9b7a4b, roughness: 0.95 });
  const path = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.08, 46), pathMat);
  path.position.set(0, 0.02, -12);
  scene.add(path);

  // Distant snowy mountain peaks
  const rockMat = new THREE.MeshStandardMaterial({ color: 0x7a7d84, roughness: 0.95 });
  const snowMat = new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.85 });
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

  // Simple blocky village houses
  const woodMat = new THREE.MeshStandardMaterial({ color: 0x9c7448, roughness: 0.9 });
  const roofMat = new THREE.MeshStandardMaterial({ color: 0x6b7075, roughness: 0.95 });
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

  // Instanced oak trees for low draw-calls
  const treeCoords = [
    [-14, -4], [-11, 2], [11, -2], [14, -7], [-16, -15], [15, -16], [10, -24], [-11, -25]
  ];
  const trunkGeo = new THREE.BoxGeometry(0.85, 3.4, 0.85);
  const leafGeo = new THREE.BoxGeometry(3.2, 2.4, 3.2);
  const trunks = new THREE.InstancedMesh(trunkGeo, new THREE.MeshStandardMaterial({ color: 0x63452c, roughness: 0.95 }), treeCoords.length);
  const leaves = new THREE.InstancedMesh(leafGeo, new THREE.MeshStandardMaterial({ color: 0x3b7325, roughness: 0.9 }), treeCoords.length);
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

  // Hero Iron Golem offering ONE bright red poppy toward the viewer!
  const golem = new THREE.Group();
  const ironMat = new THREE.MeshStandardMaterial({ color: 0xd6cfc2, roughness: 0.85 });
  const mossMat = new THREE.MeshStandardMaterial({ color: 0x4f7c33, roughness: 0.92 });
  const eyeMat = new THREE.MeshBasicMaterial({ color: 0x7f1d1d });

  const legL = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.5, 0.6), ironMat);
  legL.position.set(-0.52, 0.75, 0);
  const legR = legL.clone(); legR.position.x = 0.52;
  const waist = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.6, 0.75), ironMat);
  waist.position.set(0, 1.8, 0);
  const chest = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.35, 1.2), ironMat);
  chest.position.set(0, 2.75, 0);
  const vine = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.95, 1.24), mossMat);
  vine.position.set(-0.35, 2.7, 0);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.95, 1.15, 0.95), ironMat);
  head.position.set(0, 4.0, 0.15);
  const nose = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.48, 0.28), ironMat);
  nose.position.set(0, 3.72, 0.7);
  const eyeL = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.12, 0.05), eyeMat);
  eyeL.position.set(-0.24, 3.98, 0.63);
  const eyeR = eyeL.clone(); eyeR.position.x = 0.24;

  const armR = new THREE.Mesh(new THREE.BoxGeometry(0.55, 2.45, 0.6), ironMat);
  armR.position.set(-1.35, 2.1, 0.0);

  // Extended left arm holding ONE red poppy directly toward viewer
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
    new THREE.BoxGeometry(0.38, 0.28, 0.38),
    new THREE.MeshStandardMaterial({ color: 0xe11d48, emissive: 0x9f1239, emissiveIntensity: 0.75 })
  );
  flower.position.y = 0.6;
  poppyGroup.add(stem, flower);
  offerPivot.add(poppyGroup);

  golem.add(legL, legR, waist, chest, vine, head, nose, eyeL, eyeR, armR, offerPivot);
  golem.position.set(-0.65, 0, 0.0);
  golem.rotation.y = 0.18;
  scene.add(golem);

  // Navigation & camera transitions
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

  // Update camera based on visible hub section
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
    poppyLight.intensity = 1.45 + Math.sin(t * 2.2) * 0.2;
    camera.position.lerp(targetPos, 0.04);
    curLook.lerp(targetLook, 0.05);
    camera.lookAt(curLook);
    renderer.render(scene, camera);
  }
  animate();
}

initWorld();
