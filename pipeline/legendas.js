// Legendas palavra a palavra, desenhadas no canvas por cima da cena.
// Fonte Oswald, branca com contorno; palavras em episodio.json
// "destaques" (ex.: ["Rafa","sozinho"]) saem em vermelho.
// A palavra falada no momento cresce um pouco ("pop").
window.Legendas = {
  desenhar(ctx, t, TL, W, H, opc = {}) {
    const fala = TL.falas.find(f => f.legenda !== false && t >= f.inicio - 0.05 && t <= f.fim + 0.25);
    if (!fala || !fala.palavras.length) return;
    // blocos de até N palavras, trocando juntos
    const N = opc.porBloco || 3;
    const ws = fala.palavras;
    // última palavra que já começou a ser falada
    let k = -1;
    for (let j = 0; j < ws.length; j++) if (ws[j].i - 0.02 <= t) k = j;
    if (k < 0) return;
    const b0 = Math.floor(k / N) * N;
    const bloco = ws.slice(b0, b0 + N);
    const dest = (opc.destaques || []).map(s => s.toLowerCase());
    const tam = opc.tamanho || Math.round(W * 0.085);
    const y = opc.y != null ? opc.y : H * 0.68;
    ctx.save();
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    const partes = bloco.map(w => {
      const ativo = t >= w.i && t < w.f + 0.05;
      const s = ativo ? 1.12 : 1;
      ctx.font = `700 ${Math.round(tam * s)}px Oswald, Impact, sans-serif`;
      const txt = w.p.toUpperCase();
      return { txt, s, larg: ctx.measureText(txt).width, ativo,
               cor: dest.includes(w.p.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')) ? (opc.corDestaque || '#ff2a2a') : '#ffffff',
               visivel: t >= w.i - 0.02 };
    });
    const esp = tam * 0.28;
    const vis = partes.filter(p => p.visivel);
    const totalL = vis.reduce((a, p) => a + p.larg, 0) + esp * (vis.length - 1);
    let x = (W - totalL) / 2;
    for (const p of vis) {
      {
        ctx.font = `700 ${Math.round(tam * p.s)}px Oswald, Impact, sans-serif`;
        ctx.lineWidth = tam * 0.16;
        ctx.strokeStyle = 'rgba(0,0,0,0.92)';
        ctx.strokeText(p.txt, x, y);
        ctx.fillStyle = p.cor;
        ctx.fillText(p.txt, x, y);
      }
      x += p.larg + esp;
    }
    ctx.restore();
  }
};
