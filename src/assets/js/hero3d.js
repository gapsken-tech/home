// Hero 3D:
// 1. Background: a deep particle field that drifts with the pointer.
// 2. App planets: each app icon is wrapped onto a real lit sphere that slowly spins, with its
//    bright side turned toward the GAPSKEN sun. The orbits themselves are CSS 3D (style.css).
// If Three.js or WebGL is unavailable, the CSS gradient background and the CSS-shaded planet
// icons remain as the fallback.
const canvas = document.getElementById("hero-canvas");
const threeUrl = document.querySelector("script[data-three]")?.dataset.three;
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

start().catch((err) => console.warn("3D hero disabled:", err));

async function start() {
  if (!canvas || !threeUrl) return;
  const THREE = await import(threeUrl);
  const drawStars = initStars(THREE);
  const drawPlanets = await initPlanets(THREE).catch((err) => {
    console.warn("3D planets disabled:", err);
    return () => {};
  });

  let visible = true;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(canvas);

  const clock = new THREE.Clock();
  const frame = () => {
    const t = clock.getElapsedTime();
    drawStars(t);
    drawPlanets(t);
  };
  if (reduceMotion) {
    frame();
    return;
  }
  const loop = () => {
    if (visible && !document.hidden) frame();
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

function initStars(THREE) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  camera.position.set(0, 0, 11);

  const count = innerWidth < 700 ? 900 : 1800;
  const pos = new Float32Array(count * 3);
  const col = new Float32Array(count * 3);
  const palette = [new THREE.Color(0x3b82f6), new THREE.Color(0x22d3ee), new THREE.Color(0xb5f4ff), new THREE.Color(0xffffff)];
  for (let i = 0; i < count; i++) {
    const r = 6 + Math.random() * 18;
    const t = Math.random() * Math.PI * 2;
    const p = Math.acos(2 * Math.random() - 1);
    pos.set([r * Math.sin(p) * Math.cos(t), r * Math.sin(p) * Math.sin(t), r * Math.cos(p)], i * 3);
    col.set(palette[i % palette.length].toArray(), i * 3);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  starGeo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
    size: 0.06, vertexColors: true, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  const world = new THREE.Group();
  world.add(stars);
  scene.add(world);

  const pointer = { x: 0, y: 0 };
  addEventListener("pointermove", (ev) => {
    pointer.x = ev.clientX / innerWidth - 0.5;
    pointer.y = ev.clientY / innerHeight - 0.5;
  }, { passive: true });

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.position.z = w / h < 0.8 ? 19 : 11;
    camera.updateProjectionMatrix();
  }
  addEventListener("resize", resize);
  resize();

  return (t) => {
    stars.rotation.y = t * 0.015;
    world.rotation.y += (pointer.x * 0.6 - world.rotation.y) * 0.05;
    world.rotation.x += (pointer.y * 0.4 - world.rotation.x) * 0.05;
    const scroll = Math.min(scrollY / innerHeight, 1);
    world.position.y = scroll * 2;
    canvas.style.opacity = String(1 - scroll * 0.7);
    renderer.render(scene, camera);
  };
}

// One small offscreen renderer draws every planet in turn and copies the result into that
// planet's own 2D canvas, so any number of apps costs a single WebGL context.
async function initPlanets(THREE) {
  const hosts = [...document.querySelectorAll(".planet")];
  const sun = document.querySelector(".sun-disc");
  if (!hosts.length || !sun) return () => {};

  const SIZE = 160; // render resolution; planets display at up to ~64 CSS px, so this covers 2x screens
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(1);
  renderer.setSize(SIZE, SIZE, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
  camera.position.z = 5;
  scene.add(new THREE.AmbientLight(0x9db8ff, 0.32));
  const sunLight = new THREE.DirectionalLight(0xeaf4ff, 2.6);
  scene.add(sunLight);
  const material = new THREE.MeshStandardMaterial({ roughness: 0.5, metalness: 0.05 });
  const sphere = new THREE.Mesh(new THREE.SphereGeometry(0.97, 64, 48), material);
  sphere.rotation.z = 0.2; // a little axial tilt
  scene.add(sphere);

  const planets = await Promise.all(hosts.map(async (host, i) => {
    const icon = host.querySelector(".app-icon");
    const texture = new THREE.CanvasTexture(await wrapTexture(icon));
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.wrapS = THREE.RepeatWrapping;
    texture.anisotropy = 4;
    const out = document.createElement("canvas");
    out.width = out.height = SIZE;
    out.className = "planet-3d";
    host.append(out);
    return { host, texture, ctx: out.getContext("2d"), spin: 0.14 + (i % 3) * 0.04, phase: -Math.PI / 2 + i * 0.9 };
  }));
  document.documentElement.classList.add("planets-3d");

  const dir = new THREE.Vector3();
  return (t) => {
    const s = sun.getBoundingClientRect();
    const sx = s.left + s.width / 2, sy = s.top + s.height / 2;
    for (const p of planets) {
      const r = p.host.getBoundingClientRect();
      if (!r.width) continue;
      // Light comes from the sun's position on screen, angled a little toward the viewer.
      const dx = sx - (r.left + r.width / 2), dy = sy - (r.top + r.height / 2);
      dir.set(dx, -dy, Math.hypot(dx, dy) * 0.35).normalize();
      sunLight.position.copy(dir).multiplyScalar(5);
      material.map = p.texture;
      material.needsUpdate = true;
      sphere.rotation.y = p.phase + t * p.spin;
      renderer.render(scene, camera);
      p.ctx.clearRect(0, 0, SIZE, SIZE);
      p.ctx.drawImage(renderer.domElement, 0, 0);
    }
  };
}

// Equirectangular texture for a sphere (2:1): two copies of the icon around the equator, each
// set into its half at a size that keeps it undistorted when it faces the viewer. The rest is
// the icon's own edge colour, so the rounded corners and the poles blend in.
async function wrapTexture(icon) {
  const img = await loadIcon(icon);
  const H = 512, W = H * 2;
  const c = document.createElement("canvas");
  c.width = W;
  c.height = H;
  const g = c.getContext("2d");
  g.fillStyle = edgeColour(img);
  g.fillRect(0, 0, W, H);
  const s = H * 0.62, y = (H - s) / 2;
  g.drawImage(img, (H - s) / 2, y, s, s);
  g.drawImage(img, H + (H - s) / 2, y, s, s);
  return c;
}

function loadIcon(icon) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = icon.tagName.toLowerCase() === "img"
      ? icon.currentSrc || icon.src
      // Generated icons are inline SVG.
      : "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(icon));
  });
}

function edgeColour(img) {
  const n = 32;
  const c = document.createElement("canvas");
  c.width = c.height = n;
  const g = c.getContext("2d");
  g.drawImage(img, 0, 0, n, n);
  const d = g.getImageData(0, 0, n, n).data;
  let r = 0, gr = 0, b = 0, k = 0;
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const edge = x < 4 || y < 4 || x >= n - 4 || y >= n - 4;
      const i = (y * n + x) * 4;
      if (!edge || d[i + 3] < 200) continue; // skip the transparent rounded corners
      r += d[i]; gr += d[i + 1]; b += d[i + 2]; k++;
    }
  }
  return k ? `rgb(${r / k | 0},${gr / k | 0},${b / k | 0})` : "#1e3a8a";
}
