// node canal/marca/kit.js  → gera avatar, banner e marca d'água
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => {
  const raiz = path.resolve(__dirname, '../..'); const out = __dirname;
  const b = await chromium.launch(); const p = await b.newPage();
  await p.setContent('<canvas id="c"></canvas>');
  await p.addStyleTag({ content: `@font-face{font-family:Oswald;font-weight:700;src:url(data:font/woff2;base64,${fs.readFileSync(raiz + '/assets/fonts/oswald-latin-700-normal.woff2').toString('base64')})}` });
  await p.addScriptTag({ path: out + '/marca.js' });
  await p.evaluate(() => document.fonts.load('700 40px Oswald'));
  const pecas = {
    'avatar.png': [800, 800, `M.fundo(x,W,H);M.olho(x,W/2,H/2,W*.36);`],
    'marca_dagua.png': [150, 150, `M.olho(x,W/2,H/2,W*.42);`],
    'banner.png': [2560, 1440, `M.fundo(x,W,H);
      // área segura (aparece em todos os aparelhos): 1546x423 no centro
      M.olho(x,W/2-560,H/2,150);
      M.nome(x,W/2-360,H/2-18,118,'left');
      x.fillStyle='#fff';x.font='700 44px Oswald';x.textAlign='left';
      x.fillText('O MUNDO É MAIS ESTRANHO',W/2+180,H/2-12);
      x.fillStyle=M.lima;x.fillText('DO QUE TE CONTARAM.',W/2+180,H/2+48);
      x.fillStyle='rgba(255,255,255,.6)';x.font='700 30px Oswald';x.fillText('VÍDEO NOVO TODO DIA',W/2+180,H/2+110);`],
  };
  for (const [nome, [W, H, cod]] of Object.entries(pecas)) {
    const b64 = await p.evaluate(({ W, H, cod }) => {
      const c = document.getElementById('c'); c.width = W; c.height = H;
      const x = c.getContext('2d'); x.clearRect(0, 0, W, H); const M = window.MARCA;
      eval(cod); return c.toDataURL('image/png').split(',')[1];
    }, { W, H, cod });
    fs.writeFileSync(path.join(out, nome), Buffer.from(b64, 'base64')); console.log(nome);
  }
  await b.close();
})();
