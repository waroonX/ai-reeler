// pipeline.mjs (browser version) - same API as the original headless-gl pipeline.
// Runs inside headless Chrome (real WebGL), driven by scripts/render.mjs. Scenes import ONLY from here.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

export const ASPECTS = {
  '1:1': { width: 1080, height: 1080 },
  '16:9': { width: 1920, height: 1080 },
  '9:16': { width: 1080, height: 1920 },
};

export const seededRandom = (seed) => {
  const x = Math.sin(seed * 9999) * 10000;
  return x - Math.floor(x);
};

export function createRenderer(aspect, { ss = 2, exposure = 1.15 } = {}) {
  const preset = ASPECTS[aspect];
  if (!preset) throw new Error(`Unknown aspect "${aspect}". Use 1:1, 16:9, or 9:16.`);
  const OUT_W = preset.width, OUT_H = preset.height, W = OUT_W * ss, H = OUT_H * ss;
  const canvas = document.createElement('canvas');
  canvas.width = W; canvas.height = H;
  document.body.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  return { renderer, glContext: renderer.getContext(), W, H, OUT_W, OUT_H };
}

export function addStudioEnvironment(renderer, scene, blur = 0.04) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), blur).texture;
}

// Renders one frame and hands the pixels to render.mjs (which downsamples with Lanczos and saves the PNG).
export async function captureFrame({ renderer, scene, camera, OUT_W, OUT_H }) {
  renderer.render(scene, camera);
  window.__frame = { png: renderer.domElement.toDataURL('image/png'), OUT_W, OUT_H };
}

export function visibleHeightAt(camera, distance) {
  return 2 * Math.tan((camera.fov * Math.PI) / 180 / 2) * distance;
}

export { THREE };
