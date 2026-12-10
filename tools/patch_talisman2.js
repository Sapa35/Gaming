/* v0.9: talisman from a real brush-font texture, smaller, faster, better fire. */
const fs = require('fs');
const p = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace/game/game.js';
let s = fs.readFileSync(p, 'utf8');
const must = (a, b) => { if (!s.includes(a)) throw new Error('missing: ' + a.slice(0, 50)); s = s.replace(a, b); };

/* load the baked texture */
must("loadImg('fg', 'assets/fg_near.png');",
     "loadImg('fg', 'assets/fg_near.png');\nloadImg('talisman', 'assets/talisman.png');");

/* shorter life */
must("words.push({ x, y, t: 0, life: 1.7 });", "words.push({ x, y, t: 0, life: 1.15 });");

/* replace drawWords entirely */
const start = s.indexOf('function drawWords() {');
const end = s.indexOf('const BAGUA_BARS');
if (start < 0 || end < 0) throw new Error('drawWords anchors');

const block = `function drawWords() {
  const tex = IMG.talisman;
  if (!tex || !tex.complete) return;
  const TW = tex.width, TH = tex.height;    // 88 x 132
  const sc = 0.5;                           // -> 44 x 66 world px, enemy-sized
  const SLICES = 10;

  for (const w of words) {
    const k = w.t / w.life;
    if (!w.tmp) {
      w.tmp = document.createElement('canvas');
      w.tmp.width = TW; w.tmp.height = TH;
    }
    const g = w.tmp.getContext('2d');
    g.clearRect(0, 0, TW, TH);
    g.drawImage(tex, 0, 0);

    const burn = k < 0.4 ? 0 : (k - 0.4) / 0.6;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      g.globalCompositeOperation = 'destination-out';
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 12 - 6);
      for (let x = 0; x < TW; x++) {
        const yy = front + w.nz[x];
        if (yy >= TH) continue;
        g.fillRect(x, Math.max(0, yy), 1, TH - Math.max(0, yy));
      }
      g.globalCompositeOperation = 'source-over';
      // charred edge just above the flame front
      g.fillStyle = 'rgba(36,18,10,0.9)';
      g.fillRect(2, Math.max(0, front - 3), TW - 4, 3);
    }

    const floatY = w.y - 26 * k + Math.sin(w.t * 6) * 2;
    const sway = Math.sin(w.t * 3.4) * 0.05;
    ctx.save();
    ctx.globalAlpha = Math.min(1, k * 8);
    ctx.translate(w.x, floatY);
    ctx.rotate(sway);
    ctx.scale(sc, sc);
    const sh = TH / SLICES;
    for (let i = 0; i < SLICES; i++) {
      const off = Math.sin(w.t * 7 - i * 0.6) * (2.0 + i * 0.2);
      ctx.drawImage(w.tmp, 0, i * sh, TW, sh, -TW / 2 + off, -TH / 2 + i * sh, TW, sh);
    }
    ctx.restore();

    // ---- fire: additive flame tongues along the burn front
    if (burn > 0 && burn < 1) {
      const fy = floatY + (front - TH / 2) * sc;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const n = 9;
      for (let i = 0; i < n; i++) {
        const fx = w.x - (TW * sc) / 2 + (i + 0.5) * ((TW * sc) / n) + (Math.random() - 0.5) * 3;
        const h = 3 + Math.random() * 7 * (1 - burn * 0.5);
        const r = 2.5 + Math.random() * 3;
        const grd = ctx.createRadialGradient(fx, fy - h * 0.3, 0.5, fx, fy - h * 0.3, r + h);
        grd.addColorStop(0, 'rgba(255,246,190,' + (0.85 * (1 - burn)).toFixed(2) + ')');
        grd.addColorStop(0.45, 'rgba(255,150,40,' + (0.65 * (1 - burn)).toFixed(2) + ')');
        grd.addColorStop(1, 'rgba(120,20,0,0)');
        ctx.fillStyle = grd;
        ctx.beginPath();
        ctx.ellipse(fx, fy - h * 0.35, r * 0.8, h * 1.5, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      // embers
      for (let i = 0; i < 2; i++) {
        if (Math.random() > 0.8) continue;
        particles.push({
          x: w.x + (Math.random() - 0.5) * TW * sc, y: fy,
          vx: (Math.random() - 0.5) * 26, vy: -30 - Math.random() * 70,
          life: 0.45 + Math.random() * 0.35, max: 0.8, col: Math.random() < 0.6 ? '#ff9a3a' : '#ffd67a',
          r: 0.8 + Math.random() * 1.4, g: -20
        });
      }
    }
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}

`;
s = s.slice(0, start) + block + s.slice(end);
fs.writeFileSync(p, s);
console.log('patched drawWords:', s.length);
