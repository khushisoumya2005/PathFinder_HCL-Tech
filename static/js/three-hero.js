// LearnPath AI — landing hero (vanilla Three.js)
// A calm, on-theme "skill constellation": drifting nodes linked by lines.
// Tasteful by design: low opacity, slow motion, respects reduced-motion.

import * as THREE from "three";

const canvas = document.getElementById("hero-canvas");
if (canvas) {
  const prefersReduced = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(
    60,
    canvas.clientWidth / canvas.clientHeight,
    0.1,
    100
  );
  camera.position.z = 14;

  const renderer = new THREE.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);

  const group = new THREE.Group();
  scene.add(group);

  // ---- build nodes ----
  const NODE_COUNT = 90;
  const RADIUS = 9;
  const positions = [];
  const nodes = [];

  for (let i = 0; i < NODE_COUNT; i++) {
    const r = RADIUS * Math.cbrt(Math.random());
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    const x = r * Math.sin(phi) * Math.cos(theta);
    const y = r * Math.sin(phi) * Math.sin(theta);
    const z = r * Math.cos(phi);
    nodes.push(new THREE.Vector3(x, y, z));
    positions.push(x, y, z);
  }

  const pointsGeo = new THREE.BufferGeometry();
  pointsGeo.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(positions, 3)
  );

  const pointsMat = new THREE.PointsMaterial({
    color: 0x818cf8,
    size: 0.18,
    transparent: true,
    opacity: 0.9,
    sizeAttenuation: true,
  });
  const points = new THREE.Points(pointsGeo, pointsMat);
  group.add(points);

  // ---- build links between nearby nodes ----
  const linePositions = [];
  const maxDist = 3.4;
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const d = nodes[i].distanceTo(nodes[j]);
      if (d < maxDist) {
        linePositions.push(
          nodes[i].x, nodes[i].y, nodes[i].z,
          nodes[j].x, nodes[j].y, nodes[j].z
        );
      }
    }
  }
  const lineGeo = new THREE.BufferGeometry();
  lineGeo.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(linePositions, 3)
  );
  const lineMat = new THREE.LineBasicMaterial({
    color: 0x6366f1,
    transparent: true,
    opacity: 0.18,
  });
  const lines = new THREE.LineSegments(lineGeo, lineMat);
  group.add(lines);

  // ---- interaction ----
  const target = { x: 0, y: 0 };
  const current = { x: 0, y: 0 };
  window.addEventListener("pointermove", (e) => {
    target.x = (e.clientX / window.innerWidth - 0.5) * 0.6;
    target.y = (e.clientY / window.innerHeight - 0.5) * 0.6;
  });

  function onResize() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  }
  window.addEventListener("resize", onResize);

  const clock = new THREE.Clock();
  let raf = null;

  function render() {
    const t = clock.getElapsedTime();
    group.rotation.y = t * 0.04;
    group.rotation.x = Math.sin(t * 0.12) * 0.08;
    points.material.opacity = 0.7 + Math.sin(t * 0.8) * 0.2;

    current.x += (target.x - current.x) * 0.04;
    current.y += (target.y - current.y) * 0.04;
    group.rotation.y += current.x * 0.01;
    group.rotation.x += current.y * 0.01;

    renderer.render(scene, camera);
    raf = requestAnimationFrame(render);
  }

  function start() {
    if (!prefersReduced && raf === null) render();
  }
  function stop() {
    if (raf !== null) {
      cancelAnimationFrame(raf);
      raf = null;
    }
  }

  if (prefersReduced) {
    renderer.render(scene, camera); // single static frame
  } else {
    start();
  }

  // pause when tab hidden (perf)
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
    else start();
  });
}
