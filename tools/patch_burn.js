const fs = require('fs');
const p = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace/game/game.js';
let s = fs.readFileSync(p, 'utf8');
const from = `      g.globalCompositeOperation = 'destination-out';
      for (let i = 0; i < 300; i++) {
        const yy = front + Math.random() * 14 - 3;
        g.fillRect(Math.random() * 72, yy, 2 + Math.random() * 7, 3 + Math.random() * 9);
      }
      g.globalCompositeOperation = 'source-over';`;
const to = `      g.globalCompositeOperation = 'destination-out';
      if (!w.nz) w.nz = Array.from({ length: 72 }, () => Math.random() * 16 - 8);
      for (let x = 0; x < 72; x += 1) {
        const yy = front + w.nz[x];
        if (yy >= 120) continue;
        g.fillRect(x, Math.max(0, yy), 1, 120 - Math.max(0, yy));
      }
      g.globalCompositeOperation = 'source-over';`;
if (!s.includes(from)) throw new Error('burn anchor missing');
s = s.replace(from, to);
fs.writeFileSync(p, s);
console.log('burn edge: per-column jagged');
