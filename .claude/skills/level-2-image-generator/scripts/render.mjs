// Usage: node render.mjs <scene.mjs> <out.png>
// Serves the scene to headless Chrome (WebGL via SwiftShader), captures the frame, downsamples to final size.
import http from 'http';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import puppeteer from 'puppeteer-core';
import sharp from 'sharp';

const here = path.dirname(fileURLToPath(import.meta.url));
const skill = path.resolve(here, '..');
const [, , sceneArg, outArg] = process.argv;
if (!sceneArg || !outArg) { console.error('Usage: node render.mjs <scene.mjs> <out.png>'); process.exit(1); }
const scenePath = path.resolve(sceneArg), outPath = path.resolve(outArg);

function findChrome() {
  const root = path.resolve(skill, '../../../remotion/node_modules/.remotion/chrome-headless-shell');
  const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(path.join(d, e.name)) : /chrome-headless-shell\.exe$/.test(e.name) ? [path.join(d, e.name)] : []);
  const found = fs.existsSync(root) ? walk(root) : [];
  if (!found.length) throw new Error('Remotion Chrome not found - run a Remotion render once first.');
  return found[0];
}

const html = `<!doctype html><html><body style="margin:0"><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/examples/jsm/":"/node_modules/three/examples/jsm/"}}</script>
<script type="module">try{await import('/scene.mjs');window.__done=true}catch(e){window.__error=String(e&&e.stack||e)}</script></body></html>`;

const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]);
  let f = null;
  if (u === '/') { res.setHeader('content-type', 'text/html'); return res.end(html); }
  if (u === '/scene.mjs') f = scenePath;
  else if (u === '/pipeline.mjs') f = path.join(here, 'lib', 'pipeline.mjs');
  else if (u.startsWith('/node_modules/')) f = path.join(skill, u);
  if (!f || !fs.existsSync(f)) { res.statusCode = 404; return res.end('not found'); }
  res.setHeader('content-type', 'text/javascript');
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const browser = await puppeteer.launch({
  executablePath: findChrome(),
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});
try {
  const page = await browser.newPage();
  page.on('console', (m) => console.log('[page]', m.text()));
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(`http://127.0.0.1:${port}/`);
  await page.waitForFunction('window.__done||window.__error', { timeout: 180000 });
  const err = await page.evaluate('window.__error');
  if (err) throw new Error(err);
  const fr = await page.evaluate('window.__frame');
  if (!fr) throw new Error('Scene never called captureFrame().');
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  await sharp(Buffer.from(fr.png.split(',')[1], 'base64')).resize(fr.OUT_W, fr.OUT_H, { kernel: 'lanczos3' }).png().toFile(outPath);
  console.log('DONE', outPath);
} finally {
  await browser.close();
  server.close();
}
