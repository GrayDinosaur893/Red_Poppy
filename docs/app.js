// Award-Winning Hybrid 2.5D Interactive Experience — The Little Red Poppy
// Experience Mode (default) + Creator Mode (live object, lighting, weather, asset swap, save/reset)
// Preserves all 8 hubs, GLSL sky dome, god rays, poppy glow, clouds, pollen, fallback & reduced motion.

const fallbackNote = document.getElementById("fallback-note");
const canvas = document.getElementById("world-canvas");
const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const STORAGE_KEY = "red_poppy_scene_v1";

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

// Deterministic pixel-noise texture generator (NearestFilter for authentic Minecraft pixels)
function makePixelTex(THREE, palette, seed) {
  const c = document.createElement("canvas");
  c.width = 16; c.height = 16;
  const ctx = c.getContext("2d");
  const rng = mulberry32(seed);
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 16; x++) {
      ctx.fillStyle = palette[Math.floor(rng() * palette.length)];
      ctx.fillRect(x, y, 1, 1);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

async function loadManifest() {
  try {
    const res = await fetch("asset_manifest.json", { cache: "no-cache" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    return { assets: [] };
  }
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

  const manifest = await loadManifest();
  const byId = Object.fromEntries((manifest.assets || []).map((a) => [a.id, a]));
  const texLoader = new THREE.TextureLoader();

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x131015);
  scene.fog = new THREE.FogExp2(0x9b6e4e, 0.015);

  const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 160);
  const camPresets = {
    hero:       { pos: [ 0.0,  0.0,  9.2], look: [ 0.0,  0.0,  0.0] },
    village:    { pos: [ 1.8,  0.5, 10.6], look: [ 1.0,  0.1,  0.0] },
    characters: { pos: [-1.4,  0.2,  8.3], look: [-0.8,  0.2,  0.0] },
    animation:  { pos: [ 0.9, -0.1,  8.8], look: [ 0.3, -0.1,  0.0] },
    cinema:     { pos: [ 2.2,  0.7, 11.2], look: [ 0.5,  0.2,  0.0] },
    lab:        { pos: [-0.6,  0.4,  9.8], look: [-0.2,  0.0,  0.0] },
    map:        { pos: [ 0.0,  1.2, 12.2], look: [ 0.0,  0.0,  0.0] },
    archive:    { pos: [ 0.0,  0.0,  9.2], look: [ 0.0,  0.0,  0.0] },
  };
  let targetPos = new THREE.Vector3(...camPresets.hero.pos);
  let targetLook = new THREE.Vector3(...camPresets.hero.look);
  const curLook = targetLook.clone();
  const dragOffset = { x: 0, y: 0, zoom: 0 };
  const pointer = { x: 0, y: 0, down: false, lx: 0, ly: 0 };
  camera.position.copy(targetPos);

  // === GLSL GOLDEN-HOUR SKY DOME ===
  const skyUniforms = {
    uSunDir: { value: new THREE.Vector3(0.52, 0.28, -0.80).normalize() },
    uTopColor: { value: new THREE.Color(0x283655) },
    uMidColor: { value: new THREE.Color(0xa6634f) },
    uHorizonColor: { value: new THREE.Color(0xf2ba72) },
    uSunColor: { value: new THREE.Color(0xfff0c2) },
  };
  scene.add(new THREE.Mesh(
    new THREE.SphereGeometry(90, 20, 14),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: skyUniforms,
      vertexShader: `varying vec3 vDir; void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform vec3 uSunDir, uTopColor, uMidColor, uHorizonColor, uSunColor;
        varying vec3 vDir;
        void main() {
          float h = clamp(vDir.y, 0.0, 1.0);
          vec3 col = mix(uHorizonColor, uMidColor, smoothstep(0.0, 0.34, h));
          col = mix(col, uTopColor, smoothstep(0.3, 0.9, h));
          float s = max(dot(normalize(vDir), normalize(uSunDir)), 0.0);
          col += uSunColor * pow(s, 12.0) * 0.38;
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    })
  ));

  // === HERO 2.5D CINEMATIC PLANE ===
  const heroUniforms = {
    uMap: { value: makePixelTex(THREE, ["#1e1a18", "#26201c", "#332a24"], 101) },
    uHasMap: { value: 0.0 },
    uTime: { value: 0.0 },
    uTint: { value: new THREE.Color(0xffffff) },
  };
  const heroPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(19.2, 10.8),
    new THREE.ShaderMaterial({
      uniforms: heroUniforms,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `
        uniform sampler2D uMap;
        uniform float uHasMap, uTime;
        uniform vec3 uTint;
        varying vec2 vUv;
        void main() {
          vec4 tex = texture2D(uMap, vUv);
          vec3 col = mix(vec3(0.09, 0.08, 0.09), tex.rgb * uTint, uHasMap);
          vec2 d = (vUv - 0.5) * vec2(1.0, 1.08);
          float vig = 1.0 - smoothstep(0.46, 0.82, length(d));
          col *= mix(0.66, 1.04, vig);
          col += vec3(0.03, 0.02, 0.01) * (0.5 + 0.5 * sin(uTime * 0.6));
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    })
  );
  heroPlane.position.set(0.0, 0.0, -1.6);
  heroPlane.userData.id = "hero";
  scene.add(heroPlane);

  function applyHeroAsset(assetId) {
    const entry = byId[assetId];
    if (!entry || !entry.path) return;
    texLoader.load(entry.path, (tex) => {
      tex.colorSpace = THREE.SRGBColorSpace;
      tex.minFilter = THREE.LinearFilter;
      tex.magFilter = THREE.LinearFilter;
      heroUniforms.uMap.value = tex;
      heroUniforms.uHasMap.value = 1.0;
    });
  }
  applyHeroAsset("hero_iron_golem_scene");

  // === VOLUMETRIC GOD RAYS ===
  const shaftMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(0xffd792) }, uOpacity: { value: 0.13 } },
    vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      uniform float uTime, uOpacity;
      uniform vec3 uColor;
      varying vec2 vUv;
      void main() {
        float beam = sin(vUv.x * 3.14159);
        float falloff = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.12, vUv.y);
        float shimmer = 0.78 + 0.22 * sin(uTime * 0.75 + vUv.x * 3.8);
        gl_FragColor = vec4(uColor, beam * beam * falloff * uOpacity * shimmer);
      }
    `,
  });
  [
    { x: -3.8, y: 2.2, z: -0.2, w: 3.4, h: 11.5, rz: -0.44 },
    { x:  1.8, y: 2.5, z:  0.4, w: 4.2, h: 12.0, rz: -0.42 },
    { x:  5.4, y: 2.0, z:  0.1, w: 3.2, h: 11.0, rz: -0.46 },
  ].forEach((s) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w, s.h), shaftMat);
    m.position.set(s.x, s.y, s.z);
    m.rotation.z = s.rz;
    scene.add(m);
  });

  // === PULSING RED POPPY GLOW HALO ===
  const gCanvas = document.createElement("canvas");
  gCanvas.width = 64; gCanvas.height = 64;
  const gCtx = gCanvas.getContext("2d");
  const grad = gCtx.createRadialGradient(32, 32, 2, 32, 32, 32);
  grad.addColorStop(0.0, "rgba(255,60,100,0.78)");
  grad.addColorStop(0.45, "rgba(225,29,72,0.28)");
  grad.addColorStop(1.0, "rgba(225,29,72,0.0)");
  gCtx.fillStyle = grad; gCtx.fillRect(0, 0, 64, 64);
  const poppyHalo = new THREE.Sprite(new THREE.SpriteMaterial({
    map: new THREE.CanvasTexture(gCanvas),
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    transparent: true,
    opacity: 0.78,
  }));
  poppyHalo.position.set(1.85, -0.52, -0.6);
  poppyHalo.scale.set(2.4, 2.4, 1.0);
  poppyHalo.userData.id = "poppy_halo";
  scene.add(poppyHalo);

  // === CLOUDS & POLLEN ===
  const cloudMat = new THREE.MeshBasicMaterial({ color: 0xffdfba, transparent: true, opacity: 0.16 });
  const clouds = [];
  for (let i = 0; i < 4; i++) {
    const cl = new THREE.Mesh(new THREE.BoxGeometry(3.8 + i * 0.6, 0.55, 0.4), cloudMat);
    cl.position.set(-8 + i * 5.2, 3.6 + (i % 2) * 0.9, -0.4 + i * 0.25);
    scene.add(cl);
    clouds.push(cl);
  }
  const pGeo = new THREE.BufferGeometry();
  const pPos = new Float32Array(54 * 3);
  const prng = mulberry32(2026);
  for (let i = 0; i < 54; i++) {
    pPos[i * 3] = (prng() - 0.5) * 18;
    pPos[i * 3 + 1] = (prng() - 0.5) * 9.5;
    pPos[i * 3 + 2] = 0.2 + prng() * 5.5;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
  const pollen = new THREE.Points(
    pGeo,
    new THREE.PointsMaterial({ color: 0xffd584, size: 0.095, transparent: true, opacity: 0.75, blending: THREE.AdditiveBlending, depthWrite: false })
  );
  scene.add(pollen);

  // === INTERACTIVE FOREGROUND POPPY CUTOUTS (original assets/tex/poppy_sprite.png) ===
  const fgLeft = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 1.05), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0 }));
  fgLeft.position.set(-5.6, -2.55, 2.8);
  fgLeft.userData.id = "fg_poppy_l";
  const fgRight = fgLeft.clone();
  fgRight.position.set(5.8, -2.65, 3.1);
  fgRight.userData.id = "fg_poppy_r";
  scene.add(fgLeft, fgRight);

  if (byId.poppy_cutout && byId.poppy_cutout.path) {
    texLoader.load(byId.poppy_cutout.path, (tex) => {
      tex.magFilter = THREE.NearestFilter;
      tex.minFilter = THREE.NearestFilter;
      tex.generateMipmaps = false;
      tex.colorSpace = THREE.SRGBColorSpace;
      const fm = new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.4, side: THREE.DoubleSide, transparent: true, opacity: 0.9 });
      fgLeft.material = fm;
      fgRight.material = fm;
    });
  }

  // Canonical state registry for Creator Mode Save / Restore / Reset
  const objects = {
    hero:       { obj: heroPlane, defPos: [0, 0, -1.6], defScale: 1.0 },
    poppy_halo: { obj: poppyHalo, defPos: [1.85, -0.52, -0.6], defScale: 2.4 },
    fg_poppy_l: { obj: fgLeft,    defPos: [-5.6, -2.55, 2.8], defScale: 1.0 },
    fg_poppy_r: { obj: fgRight,   defPos: [5.8, -2.65, 3.1], defScale: 1.0 },
  };
  let selectedId = "hero";
  let glowStrength = 0.78;
  let cloudSpeed = 1.0;
  let tod = 0.32;

  function applyTimeOfDay(v) {
    tod = v;
    const lbl = v < 0.22 ? "Morning" : v < 0.5 ? "Golden" : v < 0.76 ? "Dusk" : "Night";
    document.getElementById("val-tod").textContent = lbl;
    if (v < 0.22) {
      skyUniforms.uTopColor.value.set(0x4a7bb5);
      skyUniforms.uHorizonColor.value.set(0xfde6b8);
      heroUniforms.uTint.value.set(0xfff6e8);
      shaftMat.uniforms.uColor.value.set(0xfff1c9);
      shaftMat.uniforms.uOpacity.value = 0.14;
    } else if (v < 0.5) {
      skyUniforms.uTopColor.value.set(0x283655);
      skyUniforms.uHorizonColor.value.set(0xf2ba72);
      heroUniforms.uTint.value.set(0xffffff);
      shaftMat.uniforms.uColor.value.set(0xffd792);
      shaftMat.uniforms.uOpacity.value = 0.13;
    } else if (v < 0.76) {
      skyUniforms.uTopColor.value.set(0x1f1938);
      skyUniforms.uHorizonColor.value.set(0xd96e59);
      heroUniforms.uTint.value.set(0xebbfa8);
      shaftMat.uniforms.uColor.value.set(0xff9b78);
      shaftMat.uniforms.uOpacity.value = 0.08;
    } else {
      skyUniforms.uTopColor.value.set(0x090d1a);
      skyUniforms.uHorizonColor.value.set(0x1e2c4a);
      heroUniforms.uTint.value.set(0x8899c4);
      shaftMat.uniforms.uColor.value.set(0x9fb8ff);
      shaftMat.uniforms.uOpacity.value = 0.05;
    }
  }

  // === NAVIGATION & HOTBAR ===
  function focusCam(key) {
    const p = camPresets[key] || camPresets.hero;
    targetPos.set(...p.pos);
    targetLook.set(...p.look);
    document.querySelectorAll(".hot-slot").forEach((b) => b.classList.toggle("active", b.dataset.cam === key));
  }
  document.getElementById("enter-world").addEventListener("click", () => {
    focusCam("village");
    document.getElementById("village").scrollIntoView({ behavior: "smooth" });
  });
  document.getElementById("reset-cam-btn").addEventListener("click", () => {
    dragOffset.x = 0; dragOffset.y = 0; dragOffset.zoom = 0;
    focusCam("hero");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  document.querySelectorAll(".hot-slot").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.target;
      focusCam(btn.dataset.cam);
      const el = document.getElementById(id);
      if (el) el.scrollIntoView({ behavior: "smooth" });
    });
  });

  // === DIRECT DRAG-TO-EXPLORE, SCROLL-TO-ZOOM & CLICK-TO-SELECT ===
  const raycaster = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  canvas.addEventListener("pointerdown", (e) => {
    pointer.down = true; pointer.lx = e.clientX; pointer.ly = e.clientY;
    ndc.x = (e.clientX / window.innerWidth) * 2 - 1;
    ndc.y = -(e.clientY / window.innerHeight) * 2 + 1;
    raycaster.setFromCamera(ndc, camera);
    const hits = raycaster.intersectObjects([poppyHalo, fgLeft, fgRight, heroPlane], false);
    if (hits.length > 0 && hits[0].object.userData.id) {
      selectedId = hits[0].object.userData.id;
      syncInspector();
    }
  });
  window.addEventListener("pointerup", () => { pointer.down = false; });
  window.addEventListener("pointermove", (e) => {
    pointer.x = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
    pointer.y = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
    if (pointer.down) {
      dragOffset.x = THREE.MathUtils.clamp(dragOffset.x - (e.clientX - pointer.lx) * 0.008, -2.5, 2.5);
      dragOffset.y = THREE.MathUtils.clamp(dragOffset.y + (e.clientY - pointer.ly) * 0.006, -1.5, 1.5);
      pointer.lx = e.clientX; pointer.ly = e.clientY;
    }
  }, { passive: true });
  canvas.addEventListener("wheel", (e) => {
    if (e.ctrlKey || document.getElementById("creator-panel").classList.contains("open")) {
      dragOffset.zoom = THREE.MathUtils.clamp(dragOffset.zoom + e.deltaY * 0.004, -2.5, 3.0);
    }
  }, { passive: true });

  // === CREATOR MODE INSPECTOR WIRING ===
  const panel = document.getElementById("creator-panel");
  const toggleBtn = document.getElementById("creator-toggle");
  const statusEl = document.getElementById("cp-status");
  const setStatus = (msg) => { statusEl.textContent = msg; setTimeout(() => { if (statusEl.textContent === msg) statusEl.textContent = ""; }, 2600); };

  toggleBtn.addEventListener("click", () => {
    const open = panel.classList.toggle("open");
    toggleBtn.classList.toggle("active", open);
    toggleBtn.setAttribute("aria-expanded", String(open));
  });

  const selObj = document.getElementById("cp-object-select");
  const rPx = document.getElementById("ctrl-px");
  const rPy = document.getElementById("ctrl-py");
  const rSc = document.getElementById("ctrl-sc");
  function syncInspector() {
    const entry = objects[selectedId];
    if (!entry) return;
    selObj.value = selectedId;
    document.getElementById("cp-sel-name").textContent = selectedId;
    rPx.value = entry.obj.position.x.toFixed(1);
    rPy.value = entry.obj.position.y.toFixed(1);
    const sVal = selectedId === "poppy_halo" ? entry.obj.scale.x / 2.4 : entry.obj.scale.x;
    rSc.value = sVal.toFixed(2);
    document.getElementById("val-px").textContent = rPx.value;
    document.getElementById("val-py").textContent = rPy.value;
    document.getElementById("val-sc").textContent = rSc.value;
  }
  selObj.addEventListener("change", () => { selectedId = selObj.value; syncInspector(); });
  rPx.addEventListener("input", () => { objects[selectedId].obj.position.x = parseFloat(rPx.value); document.getElementById("val-px").textContent = rPx.value; });
  rPy.addEventListener("input", () => { objects[selectedId].obj.position.y = parseFloat(rPy.value); document.getElementById("val-py").textContent = rPy.value; });
  rSc.addEventListener("input", () => {
    const v = parseFloat(rSc.value);
    const mult = selectedId === "poppy_halo" ? 2.4 * v : v;
    objects[selectedId].obj.scale.setScalar(mult);
    document.getElementById("val-sc").textContent = v.toFixed(2);
  });

  document.getElementById("cp-asset-swap").addEventListener("change", (e) => { applyHeroAsset(e.target.value); setStatus(`Swapped -> ${e.target.value}`); });
  document.getElementById("ctrl-tod").addEventListener("input", (e) => applyTimeOfDay(parseFloat(e.target.value)));
  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const map = { golden: 0.32, morning: 0.12, dusk: 0.62, night: 0.88 };
      const v = map[btn.dataset.preset] ?? 0.32;
      document.getElementById("ctrl-tod").value = v;
      applyTimeOfDay(v);
      setStatus(`Preset: ${btn.dataset.preset}`);
    });
  });
  document.getElementById("ctrl-fog").addEventListener("input", (e) => { scene.fog.density = parseFloat(e.target.value); document.getElementById("val-fog").textContent = e.target.value; });
  document.getElementById("ctrl-glow").addEventListener("input", (e) => { glowStrength = parseFloat(e.target.value); document.getElementById("val-glow").textContent = glowStrength.toFixed(2); });
  document.getElementById("ctrl-cloud").addEventListener("input", (e) => { cloudSpeed = parseFloat(e.target.value); document.getElementById("val-cloud").textContent = cloudSpeed.toFixed(1); });
  document.getElementById("ctrl-pollen").addEventListener("change", (e) => { pollen.visible = e.target.checked; });

  document.getElementById("btn-save").addEventListener("click", () => {
    const snap = {
      tod, fog: scene.fog.density, glow: glowStrength, cloud: cloudSpeed, pollen: pollen.visible,
      asset: document.getElementById("cp-asset-swap").value,
      objs: Object.fromEntries(Object.entries(objects).map(([k, v]) => [k, { pos: v.obj.position.toArray(), scale: v.obj.scale.x }])),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(snap));
    setStatus("Saved locally ✓");
  });
  document.getElementById("btn-restore").addEventListener("click", () => {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) { setStatus("No saved scene yet"); return; }
    const s = JSON.parse(raw);
    applyTimeOfDay(s.tod); document.getElementById("ctrl-tod").value = s.tod;
    scene.fog.density = s.fog; document.getElementById("ctrl-fog").value = s.fog;
    glowStrength = s.glow; document.getElementById("ctrl-glow").value = s.glow;
    cloudSpeed = s.cloud; document.getElementById("ctrl-cloud").value = s.cloud;
    pollen.visible = s.pollen; document.getElementById("ctrl-pollen").checked = s.pollen;
    document.getElementById("cp-asset-swap").value = s.asset; applyHeroAsset(s.asset);
    Object.entries(s.objs || {}).forEach(([k, v]) => {
      if (objects[k]) { objects[k].obj.position.set(...v.pos); objects[k].obj.scale.setScalar(v.scale); }
    });
    syncInspector();
    setStatus("Restored saved scene");
  });
  document.getElementById("btn-reset-obj").addEventListener("click", () => {
    const e = objects[selectedId];
    e.obj.position.set(...e.defPos); e.obj.scale.setScalar(e.defScale);
    syncInspector(); setStatus(`Reset ${selectedId}`);
  });
  document.getElementById("btn-reset-all").addEventListener("click", () => {
    Object.values(objects).forEach((e) => { e.obj.position.set(...e.defPos); e.obj.scale.setScalar(e.defScale); });
    applyTimeOfDay(0.32); document.getElementById("ctrl-tod").value = 0.32;
    scene.fog.density = 0.015; document.getElementById("ctrl-fog").value = 0.015;
    glowStrength = 0.78; document.getElementById("ctrl-glow").value = 0.78;
    cloudSpeed = 1.0; document.getElementById("ctrl-cloud").value = 1.0;
    pollen.visible = true; document.getElementById("ctrl-pollen").checked = true;
    document.getElementById("cp-asset-swap").value = "hero_iron_golem_scene"; applyHeroAsset("hero_iron_golem_scene");
    syncInspector(); setStatus("Restored canonical scene");
  });

  // Update active hotbar slot on scroll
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
    heroUniforms.uTime.value = t;
    shaftMat.uniforms.uTime.value = t;
    const pulse = 1.0 + Math.sin(t * 2.0) * 0.08;
    poppyHalo.material.opacity = Math.min(1.0, glowStrength * (0.9 + Math.sin(t * 2.0) * 0.14));
    if (selectedId !== "poppy_halo") poppyHalo.scale.setScalar(2.35 * pulse);
    clouds.forEach((cl, i) => {
      cl.position.x += (0.004 + i * 0.0008) * cloudSpeed;
      if (cl.position.x > 11) cl.position.x = -11;
    });
    pollen.rotation.y = t * 0.025;
    pollen.position.y = Math.sin(t * 0.5) * 0.18;

    const dx = targetPos.x + pointer.x * 0.32 + dragOffset.x;
    const dy = targetPos.y - pointer.y * 0.16 + dragOffset.y;
    const dz = targetPos.z + dragOffset.zoom;
    camera.position.x += (dx - camera.position.x) * 0.045;
    camera.position.y += (dy - camera.position.y) * 0.045;
    camera.position.z += (dz - camera.position.z) * 0.045;
    curLook.lerp(targetLook, 0.05);
    camera.lookAt(curLook);
    renderer.render(scene, camera);
  }
  animate();
}

initWorld();
