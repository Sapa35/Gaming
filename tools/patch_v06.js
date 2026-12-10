/* Patch v0.6: bagua double-jump FX + brush-calligraphy talisman that floats and burns. */
const fs = require('fs');
const p = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace/game/game.js';
let s = fs.readFileSync(p, 'utf8');

function must(from, to) {
  if (!s.includes(from)) throw new Error('anchor missing: ' + from.slice(0, 60));
  s = s.replace(from, to);
}

/* ---- 1. new pools ---- */
must("const particles = [], slashes = [], rings = [], charms = [], words = [];",
     "const particles = [], slashes = [], rings = [], charms = [], words = [], bagua = [];");

/* ---- 2. double jump -> bagua array ---- */
must(`  if (!first) {
    // second jump: a ring of paper charms bursting from under the feet
    ring(player.x, player.y - 4, 3, 26, '#bfe9ff', 0.35, 2);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      charms.push({
        x: player.x + Math.cos(a) * 6, y: player.y - 3,
        vx: Math.cos(a) * 46, vy: -40 + Math.sin(a) * 10,
        rot: a, vr: (Math.random() - 0.5) * 8, life: 0.75, max: 0.75, w: 5, h: 8
      });
    }
    sfx('dbljump');
  } else sfx('jump');`,
`  if (!first) {
    // second jump: a cyber bagua array blooms under the feet
    bagua.push({ x: player.x, y: player.y - 2, t: 0, life: 0.8, spin: player.facing });
    ring(player.x, player.y - 4, 3, 42, '#8ef4ff', 0.4, 2);
    puff(player.x, player.y - 6, 10, '#9ef0ff', 80, 0.55, -60);
    sfx('dbljump');
  } else sfx('jump');`);

/* ---- 3. reset pools ---- */
must("slashes.length = 0; rings.length = 0; charms.length = 0; words.length = 0;",
     "slashes.length = 0; rings.length = 0; charms.length = 0; words.length = 0; bagua.length = 0;");

/* ---- 4. word life ---- */
must("words.push({ x, y, t: 0, life: 1.0 });", "words.push({ x, y, t: 0, life: 1.7 });");

/* ---- 5. replace drawWords with brush talisman + burn ---- */
const start = s.indexOf('function drawWords() {');
const end = s.indexOf('function drawPlayer() {');
if (start < 0 || end < 0) throw new Error('drawWords not found');
const newFns = `function makeTalisman() {
  const c = document.createElement('canvas');
  c.width = 72; c.height = 120;
  const g = c.getContext('2d');
  g.fillStyle = '#efe3c2';
  g.fillRect(0, 0, 72, 120);
  // aged paper specks
  for (let i = 0; i < 90; i++) {
    g.fillStyle = 'rgba(190,170,130,' + (Math.random() * 0.25).toFixed(2) + ')';
    g.fillRect(Math.random() * 72, Math.random() * 120, 2, 2);
  }
  // torn edge shading
  const grad = g.createLinearGradient(0, 0, 0, 120);
  grad.addColorStop(0, 'rgba(160,130,90,0.25)');
  grad.addColorStop(0.5, 'rgba(160,130,90,0)');
  grad.addColorStop(1, 'rgba(120,90,60,0.35)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 72, 120);
  // red border
  g.strokeStyle = '#a81f2e';
  g.lineWidth = 4;
  g.strokeRect(5, 5, 62, 110);
  // brush characters
  g.fillStyle = '#8e1622';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.font = '46px "STXingkai","KaiTi","楷体","SimSun",serif';
  g.fillText('退', 36, 40);
  g.fillText('散', 36, 84);
  // ink bleed
  g.globalAlpha = 0.35;
  g.fillText('退', 37, 41);
  g.fillText('散', 37, 85);
  g.globalAlpha = 1;
  // seal
  g.fillStyle = '#a81f2e';
  g.fillRect(44, 98, 18, 15);
  g.fillStyle = '#efe3c2';
  g.font = '10px "KaiTi","楷体",serif';
  g.fillText('馗', 53, 106);
  return c;
}

function drawWords() {
  for (const w of words) {
    const k = w.t / w.life;
    if (!w.canvas) w.canvas = makeTalisman();
    if (!w.tmp) { w.tmp = document.createElement('canvas'); w.tmp.width = 72; w.tmp.height = 120; }
    const g = w.tmp.getContext('2d');
    g.clearRect(0, 0, 72, 120);
    g.drawImage(w.canvas, 0, 0);

    const burn = k < 0.5 ? 0 : (k - 0.5) / 0.5;
    let front = 120;
    if (burn > 0) {
      front = 120 * (1 - burn);
      g.globalCompositeOperation = 'destination-out';
      for (let i = 0; i < 300; i++) {
        const yy = front + Math.random() * 14 - 3;
        g.fillRect(Math.random() * 72, yy, 2 + Math.random() * 7, 3 + Math.random() * 9);
      }
      g.globalCompositeOperation = 'source-over';
      // glowing burn line
      g.fillStyle = 'rgba(255,150,60,' + (0.55 * (1 - burn)).toFixed(3) + ')';
      g.fillRect(2, front - 2, 68, 3);
      g.fillStyle = 'rgba(255,220,150,' + (0.35 * (1 - burn)).toFixed(3) + ')';
      g.fillRect(4, front - 1, 64, 1);
      // embers rising from the burn line
      if (Math.random() < 0.75) {
        particles.push({
          x: w.x + (Math.random() - 0.5) * 52, y: w.y - 46 * k + front - 4,
          vx: (Math.random() - 0.5) * 34, vy: -40 - Math.random() * 70,
          life: 0.55, max: 0.55, col: Math.random() < 0.5 ? '#ff9a3a' : '#ffd27a',
          r: 1 + Math.random() * 1.6, g: -26
        });
      }
    }

    const floatY = w.y - 42 * k + Math.sin(w.t * 5.2) * 3.5;
    const sway = Math.sin(w.t * 3.1) * 0.06;
    ctx.save();
    ctx.globalAlpha = Math.min(1, k * 7);
    ctx.translate(w.x, floatY);
    ctx.rotate(sway);
    ctx.drawImage(w.tmp, -36, -60);
    ctx.restore();
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}

const BAGUA_BARS = [[1,1,1],[0,1,1],[1,0,1],[0,0,1],[1,1,0],[0,1,0],[1,0,0],[0,0,0]];
function drawBagua(b) {
  const k = b.t / b.life;
  if (k >= 1) return;
  const s = 0.62 + k * 1.05;
  const a = Math.sin(Math.min(1, k * 1.25) * Math.PI) * 0.95;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.translate(b.x, b.y);
  ctx.scale(1, 0.42);          // lying flat on the ground -> elliptical
  ctx.rotate(b.spin * k * 2.6);
  ctx.globalAlpha = a;
  ctx.strokeStyle = 'rgba(120,235,255,0.95)';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(0, 0, 36 * s, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(0, 0, 27 * s, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 8; i++) {
    ctx.save();
    ctx.rotate(i * Math.PI / 4);
    const bars = BAGUA_BARS[i];
    for (let q = 0; q < 3; q++) {
      const rr = (27 + q * 2.6) * s;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      if (bars[q]) { ctx.moveTo(-4.5, -rr); ctx.lineTo(4.5, -rr); }
      else {
        ctx.moveTo(-4.5, -rr); ctx.lineTo(-1.4, -rr);
        ctx.moveTo(1.4, -rr); ctx.lineTo(4.5, -rr);
      }
      ctx.stroke();
    }
    ctx.restore();
  }
  // taiji core
  ctx.fillStyle = 'rgba(205,250,255,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, 7.5 * s, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(8,18,38,0.92)';
  ctx.beginPath(); ctx.arc(0, 0, 7.5 * s, 0, Math.PI); ctx.fill();
  ctx.beginPath(); ctx.arc(-3.7 * s, 0, 3.7 * s, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(205,250,255,0.95)';
  ctx.beginPath(); ctx.arc(3.7 * s, 0, 3.7 * s, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

`;
s = s.slice(0, start) + newFns + s.slice(end);

/* ---- 6. update + render hooks ---- */
must(`  for (let i = words.length - 1; i >= 0; i--) {
    words[i].t += dt;
    if (words[i].t >= words[i].life) words.splice(i, 1);
  }`,
`  for (let i = words.length - 1; i >= 0; i--) {
    words[i].t += dt;
    if (words[i].t >= words[i].life) words.splice(i, 1);
  }
  for (let i = bagua.length - 1; i >= 0; i--) {
    bagua[i].t += dt;
    if (bagua[i].t >= bagua[i].life) bagua.splice(i, 1);
  }`);

must(`  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }`,
`  for (const b of bagua) drawBagua(b);
  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }`);

fs.writeFileSync(p, s);
console.log('patched game.js:', s.length, 'bytes');
