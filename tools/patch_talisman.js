/* v0.8: hollow, wavy, wild-brush "退散" talisman. */
const fs = require('fs');
const p = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace/game/game.js';
let s = fs.readFileSync(p, 'utf8');

const start = s.indexOf('function makeTalisman() {');
const end = s.indexOf('const BAGUA_BARS');
if (start < 0 || end < 0) throw new Error('anchors missing');

const block = `function makeTalisman() {
  // hollow (镂空) talisman: no paper fill, only ink strokes + a rough wavy border
  const TW = 46, TH = 92;
  const c = document.createElement('canvas');
  c.width = TW; c.height = TH;
  const g = c.getContext('2d');
  g.clearRect(0, 0, TW, TH);

  // rough, hand-drawn border (not a straight rectangle)
  g.strokeStyle = 'rgba(150,26,38,0.95)';
  g.lineWidth = 2.2;
  g.lineCap = 'round';
  g.beginPath();
  const wob = (i) => Math.sin(i * 1.7) * 1.4;
  g.moveTo(3 + wob(0), 4);
  for (let x = 3; x <= TW - 3; x += 6) g.lineTo(x + wob(x), 4 + wob(x * 0.3));
  for (let y = 4; y <= TH - 4; y += 6) g.lineTo(TW - 3 + wob(y), y + wob(y * 0.3));
  for (let x = TW - 3; x >= 3; x -= 6) g.lineTo(x + wob(x), TH - 4 + wob(x * 0.4));
  for (let y = TH - 4; y >= 4; y -= 6) g.lineTo(3 + wob(y), y + wob(y * 0.5));
  g.closePath();
  g.stroke();

  // wild brush characters: each glyph leans differently, ink bleeds asymmetrically
  const draw = (ch, x, y, rot, sc) => {
    g.save();
    g.translate(x, y);
    g.rotate(rot);
    g.scale(sc, sc * 1.06);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = '600 34px "STXingkai","KaiTi","楷体",serif';
    g.fillStyle = 'rgba(138,18,30,0.96)';
    g.fillText(ch, 0, 0);
    // bleed: offset copies at low alpha thicken the stroke unevenly
    g.globalAlpha = 0.4;
    g.fillText(ch, 1.2, 0.8);
    g.globalAlpha = 0.25;
    g.fillText(ch, -1.1, 1.1);
    g.restore();
  };
  draw('退', 22, 28, -0.13, 1.0);
  draw('散', 23, 64, -0.05, 1.02);

  // one long sweeping stroke tying the two glyphs together (大笔一挥)
  g.strokeStyle = 'rgba(120,14,26,0.85)';
  g.lineCap = 'round';
  const seg = [[6, 12, 38, 22, 3.2], [30, 20, 10, 50, 2.4], [12, 48, 42, 80, 1.6]];
  for (const [x0, y0, x1, y1, w] of seg) {
    g.lineWidth = w;
    g.beginPath();
    g.moveTo(x0, y0);
    g.quadraticCurveTo((x0 + x1) / 2 + 6, (y0 + y1) / 2 - 4, x1, y1);
    g.stroke();
  }
  // ink splatter
  for (let i = 0; i < 16; i++) {
    g.fillStyle = 'rgba(130,16,28,' + (0.25 + Math.random() * 0.5).toFixed(2) + ')';
    g.beginPath();
    g.arc(2 + Math.random() * (TW - 4), 2 + Math.random() * (TH - 4), Math.random() * 1.4, 0, 7);
    g.fill();
  }
  return c;
}

function drawWords() {
  const SLICES = 10;
  for (const w of words) {
    const k = w.t / w.life;
    if (!w.canvas) w.canvas = makeTalisman();
    if (!w.tmp) {
      w.tmp = document.createElement('canvas');
      w.tmp.width = w.canvas.width;
      w.tmp.height = w.canvas.height;
    }
    const TW = w.canvas.width, TH = w.canvas.height;
    const g = w.tmp.getContext('2d');
    g.clearRect(0, 0, TW, TH);
    g.drawImage(w.canvas, 0, 0);

    const burn = k < 0.5 ? 0 : (k - 0.5) / 0.5;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      g.globalCompositeOperation = 'destination-out';
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 10 - 5);
      for (let x = 0; x < TW; x++) {
        const yy = front + w.nz[x];
        if (yy >= TH) continue;
        g.fillRect(x, Math.max(0, yy), 1, TH - Math.max(0, yy));
      }
      g.globalCompositeOperation = 'source-over';
      g.fillStyle = 'rgba(255,150,60,' + (0.5 * (1 - burn)).toFixed(3) + ')';
      g.fillRect(2, front - 2, TW - 4, 3);
      if (Math.random() < 0.8) {
        particles.push({
          x: w.x + (Math.random() - 0.5) * 34, y: w.y - 34 * k + front * 0.9 - 4,
          vx: (Math.random() - 0.5) * 30, vy: -40 - Math.random() * 60,
          life: 0.5, max: 0.5, col: Math.random() < 0.5 ? '#ff9a3a' : '#ffd27a',
          r: 1 + Math.random(), g: -26
        });
      }
    }

    // float + wave: draw in horizontal slices, each offset by a travelling sine
    const floatY = w.y - 34 * k + Math.sin(w.t * 5.2) * 2.5;
    const sway = Math.sin(w.t * 3.1) * 0.05;
    const sc = 0.92;
    ctx.save();
    ctx.globalAlpha = Math.min(1, k * 7);
    ctx.translate(w.x, floatY);
    ctx.rotate(sway);
    ctx.scale(sc, sc);
    const sh = TH / SLICES;
    for (let i = 0; i < SLICES; i++) {
      const off = Math.sin(w.t * 6.5 - i * 0.55) * (1.6 + i * 0.12);
      ctx.drawImage(w.tmp, 0, i * sh, TW, sh, -TW / 2 + off, -TH / 2 + i * sh, TW, sh);
    }
    ctx.restore();
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}

`;

s = s.slice(0, start) + block + s.slice(end);
fs.writeFileSync(p, s);
console.log('talisman: hollow + wavy + wild brush, size', s.length);
