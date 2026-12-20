// Quiet Ledger Studio — Deterministic Headless Chrome Frame-by-Frame Renderer
// Serves ../ over local HTTP, steps window.__seekTo(t) at 30fps, pipes JPEGs to FFmpeg.
// Usage:
//   node render.mjs stills <videoDir> <ffmpegPath>
//   node render.mjs render <videoDir> <ffmpegPath>

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { chromium } from 'playwright-core';

const mode = process.argv[2] || 'stills';
const videoDir = path.resolve(process.argv[3] || '../video_01');
const ffmpegPath = process.argv[4] || 'ffmpeg';
const rootDir = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const safePath = path.normalize(urlPath).replace(/^(\.\.[/\\])+/, '');
      const fullPath = path.join(rootDir, safePath);
      if (!fullPath.startsWith(rootDir) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
        res.writeHead(404);
        res.end('Not found: ' + urlPath);
        return;
      }
      const ext = path.extname(fullPath).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fullPath).pipe(res);
    });
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port });
    });
  });
}

function findChrome() {
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('Could not find Chrome or Edge executable');
}

async function main() {
  const relVideo = path.relative(rootDir, videoDir).replace(/\\/g, '/');
  const { server, port } = await startServer();
  const chromePath = findChrome();
  console.log(`[render] mode=${mode} | chrome=${chromePath} | serving http://127.0.0.1:${port}/${relVideo}/index.html`);

  const browser = await chromium.launch({
    executablePath: chromePath,
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist',
      '--window-size=1080,1920',
      '--force-device-scale-factor=1',
    ],
  });

  try {
    const context = await browser.newContext({
      viewport: { width: 1080, height: 1920 },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();

    const errors = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });
    page.on('pageerror', (err) => errors.push(String(err)));

    await page.goto(`http://127.0.0.1:${port}/${relVideo}/index.html`, {
      waitUntil: 'domcontentloaded',
      timeout: 30000,
    });
    await page.waitForFunction(() => window.__READY === true, { timeout: 30000 });
    await page.evaluate(() => document.fonts.ready);

    const totalDuration = await page.evaluate(() => window.__DURATION);
    console.log(`[render] Composition ready | duration=${totalDuration.toFixed(2)}s`);

    if (mode === 'stills') {
      const stillsDir = path.join(videoDir, 'stills');
      fs.mkdirSync(stillsDir, { recursive: true });
      const sampleTimes = await page.evaluate(() => window.__SAMPLE_TIMES || []);
      for (const item of sampleTimes) {
        await page.evaluate((t) => window.__seekTo(t), item.t);
        const outFile = path.join(stillsDir, `${item.name}.jpg`);
        await page.screenshot({ path: outFile, type: 'jpeg', quality: 92 });
        console.log(`[still] ${item.name}.jpg @ ${item.t.toFixed(2)}s`);
      }
      if (errors.length) {
        console.warn('[warnings/errors]:', errors);
      }
    } else if (mode === 'render' || mode === 'segment') {
      const fps = 30;
      const startSec = mode === 'segment' ? parseFloat(process.argv[5] || '0') : 0;
      const endSec = mode === 'segment' ? Math.min(totalDuration, parseFloat(process.argv[6] || String(totalDuration))) : totalDuration;
      const startFrame = Math.max(0, Math.floor(startSec * fps));
      const endFrame = Math.min(Math.ceil(totalDuration * fps), Math.ceil(endSec * fps));
      const totalFrames = Math.max(1, endFrame - startFrame);
      const rendersDir = path.join(videoDir, 'renders');
      fs.mkdirSync(rendersDir, { recursive: true });
      const outSilent = path.join(rendersDir, mode === 'segment' ? 'segment_patch.mp4' : 'silent_3d.mp4');

      const ff = spawn(ffmpegPath, [
        '-y',
        '-f', 'image2pipe',
        '-vcodec', 'mjpeg',
        '-framerate', String(fps),
        '-i', '-',
        '-c:v', 'libx264',
        '-preset', 'medium',
        '-crf', '18',
        '-pix_fmt', 'yuv420p',
        '-r', String(fps),
        '-movflags', '+faststart',
        outSilent,
      ], { stdio: ['pipe', 'ignore', 'pipe'] });

      let ffErr = '';
      ff.stderr.on('data', (d) => { ffErr += d.toString(); });

      const t0 = Date.now();
      for (let idx = 0; idx < totalFrames; idx++) {
        const f = startFrame + idx;
        const t = Math.min(totalDuration, f / fps);
        await page.evaluate((ts) => window.__seekTo(ts), t);
        const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
        const ok = ff.stdin.write(buf);
        if (!ok) {
          await new Promise((res) => ff.stdin.once('drain', res));
        }
        if ((idx + 1) % 75 === 0 || idx === totalFrames - 1) {
          const pct = (((idx + 1) / totalFrames) * 100).toFixed(1);
          const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
          const fpsRate = ((idx + 1) / Math.max(0.1, (Date.now() - t0) / 1000)).toFixed(1);
          console.log(`[frame] ${idx + 1}/${totalFrames} (f=${f}, ${pct}%) | ${elapsed}s elapsed | ${fpsRate} fps`);
        }
      }

      ff.stdin.end();
      const exitCode = await new Promise((res) => ff.on('close', res));
      if (exitCode !== 0) {
        console.error(ffErr.slice(-2000));
        throw new Error(`FFmpeg exited with code ${exitCode}`);
      }
      if (errors.length) {
        console.warn('[warnings/errors]:', errors);
      }
      console.log(`[DONE] ${outSilent} | ${totalFrames} frames`);
    }
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
