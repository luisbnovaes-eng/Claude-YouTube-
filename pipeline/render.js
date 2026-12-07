#!/usr/bin/env node
// Renderiza o vídeo (sem áudio) de um episódio a partir de anim.html.
//
// Uso:  node pipeline/render.js episodios/<serie>/<ep>
//
// Contrato do anim.html (escrito a cada episódio):
//   <canvas id="c"></canvas>
//   function cena(ctx, t, TL, W, H)  desenha o quadro no tempo t (s)
//   function capa(ctx, W, H)         (opcional) desenha a thumbnail
//   window.OPCOES_LEGENDA = {...}    (opcional) ver legendas.js
// TL = timeline.json (falas com tempos de cada palavra), útil para
// sincronizar bocas, cortes e sustos com as falas.
// As legendas são desenhadas automaticamente por cima de cena().
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

(async () => {
  const dir = path.resolve(process.argv[2]);
  const ep = JSON.parse(fs.readFileSync(path.join(dir, 'episodio.json'), 'utf8'));
  const TL = JSON.parse(fs.readFileSync(path.join(dir, 'timeline.json'), 'utf8'));
  const longo = ep.formato === 'longo';
  const W = longo ? 1920 : 1080, H = longo ? 1080 : 1920;
  const FPS = ep.fps || 30;
  const raiz = path.resolve(__dirname, '..');
  const fonte = 'file://' + path.join(raiz, 'assets/fonts/oswald-latin-700-normal.woff2');

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on('pageerror', e => { console.error('Erro no anim.html:', e.message); process.exit(1); });
  await page.goto('file://' + path.join(dir, 'anim.html'));
  await page.addStyleTag({ content: `@font-face{font-family:Oswald;font-weight:700;src:url(${fonte})}
    html,body{margin:0;background:#000} #c{display:block}` });
  await page.addScriptTag({ path: path.join(__dirname, 'legendas.js') });
  await page.evaluate(async ({ W, H, TL, destaques }) => {
    const c = document.getElementById('c'); c.width = W; c.height = H;
    window.__ctx = c.getContext('2d'); window.__TL = TL;
    window.__opcLeg = Object.assign({ destaques }, window.OPCOES_LEGENDA || {});
    await document.fonts.load('700 40px Oswald');
    if (window.preparar) await window.preparar(TL, W, H);
  }, { W, H, TL, destaques: ep.destaques || [] });

  const saida = path.join(dir, 'video_mudo.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg',
    '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-pix_fmt', 'yuv420p', saida], { stdio: ['pipe', 'inherit', 'inherit'] });

  const nq = Math.ceil(TL.duracao * FPS);
  for (let i = 0; i < nq; i++) {
    const b64 = await page.evaluate(({ t, W, H }) => {
      const ctx = window.__ctx;
      ctx.save(); cena(ctx, t, window.__TL, W, H); ctx.restore();
      Legendas.desenhar(ctx, t, window.__TL, W, H, window.__opcLeg);
      return ctx.canvas.toDataURL('image/jpeg', 0.93).split(',')[1];
    }, { t: i / FPS, W, H });
    if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (i % (FPS * 5) === 0) process.stdout.write(`\rquadro ${i}/${nq}`);
  }
  ff.stdin.end();
  await new Promise((ok, erro) => ff.on('close', c => c === 0 ? ok() : erro(new Error('ffmpeg ' + c))));

  // thumbnail: 1280x720 (vídeo longo) ou 1080x1920 (Shorts)
  const temCapa = await page.evaluate(() => typeof capa === 'function');
  if (temCapa) {
    const [cw, ch] = longo ? [1280, 720] : [1080, 1920];
    await page.setViewportSize({ width: cw, height: ch });
    const b64 = await page.evaluate(({ cw, ch }) => {
      const c = document.getElementById('c'); c.width = cw; c.height = ch;
      const ctx = c.getContext('2d'); capa(ctx, cw, ch);
      return c.toDataURL('image/jpeg', 0.9).split(',')[1];
    }, { cw, ch });
    fs.writeFileSync(path.join(dir, 'capa.jpg'), Buffer.from(b64, 'base64'));
  }
  await browser.close();
  console.log(`\nvideo_mudo.mp4 pronto (${nq} quadros)` + (temCapa ? ' + capa.jpg' : ''));
})();
