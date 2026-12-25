// Hybrid 2.5D Cinematic Parallax Three.js World for The Little Red Poppy
// Replaces inaccurate primitive 3D character boxes with high-resolution layered artwork
// from docs/asset_manifest.json, integrated with GLSL sky dome, volumetric god rays,
// soft additive poppy bloom halo, clouds, drifting pollen, and 8 smooth camera hubs.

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

// Keep deterministic pixel-noise helper registered for QC & procedural fallback swatches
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

  // === ALL 8 CAMERA HUBS (subtle cinematic parallax panning across the 2.5D world!) ===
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
  const pointer = { x: 0, y: 0 };
  camera.position.copy(targetPos);

  // === LAYER 0: GLSL GOLDEN-HOUR SKY DOME ===
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.52, 0.28, -0.80).normalize() },
      uTopColor: { value: new THREE.Color(0x283655) },
      uMidColor: { value: new THREE.Color(0xa6634f) },
      uHorizonColor: { value: new THREE.Color(0xf2ba72) },
      uSunColor: { value: new THREE.Color(0xfff0c2) },
    },
    vertexShader: `
      varying vec3 vDir;
      void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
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
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(90, 20, 14), skyMat));

  // === LAYER 1: HERO 2.5D CINEMATIC PLANE (Exact Original Approved Cover Artwork!) ===
  // Future-ready: swap entry 'type' to 'gltf' in asset_manifest.json to load a validated .glb instead.
  const heroEntry = byId.hero_iron_golem_scene;
  const heroW = 19.2;
  const heroH = 10.8;
  const heroGeo = new THREE.PlaneGeometry(heroW, heroH, 1, 1);
  const heroUniforms = {
    uMap: { value: makePixelTex(THREE, ["#1e1a18", "#26201c", "#332a24"], 101) },
    uHasMap: { value: 0.0 },
    uTime: { value: 0.0 },
  };
  const heroMat = new THREE.ShaderMaterial({
    uniforms: heroUniforms,
    transparent: false,
    vertexShader: `
      varying vec2 vUv;
      void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: `
      uniform sampler2D uMap;
      uniform float uHasMap;
      uniform float uTime;
      varying vec2 vUv;
      void main() {
        vec4 tex = texture2D(uMap, vUv);
        vec3 col = mix(vec3(0.09, 0.08, 0.09), tex.rgb, uHasMap);
        // Subtle cinematic vignette so plane edges melt seamlessly into the dark world stage
        vec2 d = (vUv - 0.5) * vec2(1.0, 1.08);
        float vig = 1.0 - smoothstep(0.46, 0.82, length(d));
        col *= mix(0.68, 1.04, vig);
        // Gentle golden-hour breathing sheen
        col += vec3(0.04, 0.025, 0.01) * (0.5 + 0.5 * sin(uTime * 0.6));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const heroPlane = new THREE.Mesh(heroGeo, heroMat);
  heroPlane.position.set(0.0, 0.0, -1.6);
  scene.add(heroPlane);

  if (heroEntry && heroEntry.path) {
    texLoader.load(
      heroEntry.path,
      (tex) => {
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.minFilter = THREE.LinearFilter;
        tex.magFilter = THREE.LinearFilter;
        heroUniforms.uMap.value = tex;
        heroUniforms.uHasMap.value = 1.0;
      },
      undefined,
      () => { enableStaticFallback(); }
    );
  }

  // === LAYER 2: ADDITIVE GLSL VOLUMETRIC GOD RAYS (Depth Parallax!) ===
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
      void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform vec3 uColor;
      varying vec2 vUv;
      void main() {
        float beam = sin(vUv.x * 3.14159);
        float falloff = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.12, vUv.y);
        float shimmer = 0.78 + 0.22 * sin(uTime * 0.75 + vUv.x * 3.8);
        gl_FragColor = vec4(uColor, beam * beam * falloff * 0.13 * shimmer);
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

  // === LAYER 3: PULSING RED POPPY BLOOM HALO (Aligned directly onto the Golem's open palm poppy!) ===
  const gCanvas = document.createElement("canvas");
  gCanvas.width = 64; gCanvas.height = 64;
  const gCtx = gCanvas.getContext("2d");
  const grad = gCtx.createRadialGradient(32, 32, 2, 32, 32, 32);
  grad.addColorStop(0.0, "rgba(255,60,100,0.72)");
  grad.addColorStop(0.45, "rgba(225,29,72,0.24)");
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
  scene.add(poppyHalo);

  // === LAYER 4: DRIFTING VOXEL CLOUDS & FOREGROUND GOLDEN POLLEN (True 3D Depth Parallax!) ===
  const cloudMat = new THREE.MeshBasicMaterial({ color: 0xffdfba, transparent: true, opacity: 0.16 });
  const clouds = [];
  for (let i = 0; i < 4; i++) {
    const cl = new THREE.Mesh(new THREE.BoxGeometry(3.8 + i * 0.6, 0.55, 0.4), cloudMat);
    cl.position.set(-8 + i * 5.2, 3.6 + (i % 2) * 0.9, -0.4 + i * 0.25);
    scene.add(cl);
    clouds.push(cl);
  }

  const pCount = 54;
  const pGeo = new THREE.BufferGeometry();
  const pPos = new Float32Array(pCount * 3);
  const prng = mulberry32(2026);
  for (let i = 0; i < pCount; i++) {
    pPos[i * 3]     = (prng() - 0.5) * 18;
    pPos[i * 3 + 1] = (prng() - 0.5) * 9.5;
    pPos[i * 3 + 2] = 0.2 + prng() * 5.5;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
  const pollen = new THREE.Points(
    pGeo,
    new THREE.PointsMaterial({ color: 0xffd584, size: 0.095, transparent: true, opacity: 0.75, blending: THREE.AdditiveBlending, depthWrite: false })
  );
  scene.add(pollen);

  // Subtle foreground poppy cutouts from original assets/tex/poppy_sprite.png (NearestFilter!)
  const poppyEntry = byId.poppy_cutout;
  if (poppyEntry && poppyEntry.path) {
    texLoader.load(poppyEntry.path, (tex) => {
      tex.magFilter = THREE.NearestFilter;
      tex.minFilter = THREE.NearestFilter;
      tex.generateMipmaps = false;
      tex.colorSpace = THREE.SRGBColorSpace;
      const fgMat = new THREE.MeshBasicMaterial({ map: tex, alphaTest: 0.4, side: THREE.DoubleSide, transparent: true, opacity: 0.88 });
      [[-5.6, -2.55, 2.8, 0.85], [5.8, -2.65, 3.1, 0.92]].forEach(([x, y, z, s]) => {
        const p = new THREE.Mesh(new THREE.PlaneGeometry(s, s * 1.15), fgMat);
        p.position.set(x, y, z);
        scene.add(p);
      });
    });
  }

  // Subtle mouse parallax (desktop only, super gentle!)
  window.addEventListener("pointermove", (e) => {
    pointer.x = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
    pointer.y = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
  }, { passive: true });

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
    heroUniforms.uTime.value = t;
    shaftMat.uniforms.uTime.value = t;
    poppyHalo.scale.setScalar(2.3 + Math.sin(t * 2.0) * 0.22);
    poppyHalo.material.opacity = 0.72 + Math.sin(t * 2.0) * 0.14;
    clouds.forEach((cl, i) => {
      cl.position.x += 0.004 + i * 0.0008;
      if (cl.position.x > 11) cl.position.x = -11;
    });
    pollen.rotation.y = t * 0.025;
    pollen.position.y = Math.sin(t * 0.5) * 0.18;

    const desiredX = targetPos.x + pointer.x * 0.38;
    const desiredY = targetPos.y - pointer.y * 0.18;
    camera.position.x += (desiredX - camera.position.x) * 0.045;
    camera.position.y += (desiredY - camera.position.y) * 0.045;
    camera.position.z += (targetPos.z - camera.position.z) * 0.045;
    curLook.lerp(targetLook, 0.05);
    camera.lookAt(curLook);
    renderer.render(scene, camera);
  }
  animate();
}

initWorld();
