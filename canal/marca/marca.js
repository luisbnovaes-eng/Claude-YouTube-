// Desenho da marca "Fato Estranho" (usado no kit e nos vídeos).
window.MARCA = {
  roxo: '#17102b', roxo2: '#2b1a52', lima: '#d4ff3a', rosa: '#ff4fa3', branco: '#ffffff',
  fundo(ctx, W, H, t = 0) {
    const g = ctx.createRadialGradient(W * .5, H * .42, 10, W * .5, H * .5, Math.max(W, H) * .75);
    g.addColorStop(0, this.roxo2); g.addColorStop(1, this.roxo);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // pontinhos flutuando
    ctx.fillStyle = 'rgba(212,255,58,0.10)';
    for (let i = 0; i < 40; i++) {
      const x = (Math.sin(i * 91.7) * .5 + .5) * W, y = ((Math.cos(i * 37.3) * .5 + .5) * H - t * 12 * (1 + i % 3)) % H;
      ctx.beginPath(); ctx.arc(x, y < 0 ? y + H : y, 3 + (i % 4) * 2, 0, 7); ctx.fill();
    }
  },
  // olho com pupila "?" — o símbolo do canal
  olho(ctx, cx, cy, r, piscar = 0, olhar = 0) {
    ctx.save(); ctx.translate(cx, cy);
    const ab = 1 - piscar;
    ctx.beginPath();
    ctx.moveTo(-r, 0);
    ctx.quadraticCurveTo(0, -r * 1.05 * ab, r, 0);
    ctx.quadraticCurveTo(0, r * 1.05 * ab, -r, 0);
    ctx.closePath();
    ctx.fillStyle = this.branco; ctx.fill();
    ctx.lineWidth = r * .13; ctx.strokeStyle = this.lima; ctx.stroke();
    ctx.save(); ctx.clip();
    ctx.fillStyle = this.roxo; ctx.beginPath(); ctx.arc(olhar * r * .25, 0, r * .52, 0, 7); ctx.fill();
    ctx.fillStyle = this.lima; ctx.font = `700 ${r * .78}px Oswald`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('?', olhar * r * .25, r * .04);
    ctx.restore(); ctx.restore();
  },
  nome(ctx, cx, cy, tam, alinhar = 'center') {
    ctx.save(); ctx.textAlign = alinhar; ctx.textBaseline = 'alphabetic';
    ctx.font = `700 ${tam}px Oswald`; ctx.lineJoin = 'round';
    ctx.lineWidth = tam * .12; ctx.strokeStyle = '#000';
    ctx.strokeText('FATO', cx, cy); ctx.fillStyle = this.branco; ctx.fillText('FATO', cx, cy);
    ctx.translate(cx, cy + tam * 1.02); ctx.rotate(-0.035);
    ctx.strokeText('ESTRANHO', 0, 0); ctx.fillStyle = this.lima; ctx.fillText('ESTRANHO', 0, 0);
    ctx.restore();
  }
};
