/* Extract bilibili cookies from the controlled Chrome window into cookies.txt. */
'use strict';
const fs = require('fs');
const path = require('path');

const PORT = 9223;
const OUT = path.resolve(__dirname, 'cookies.txt');

async function main() {
  const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
  const page = list.find(t => t.type === 'page');
  if (!page) throw new Error('no page target');

  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });

  let id = 0;
  const pending = new Map();
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  };
  const send = (method, params = {}) => new Promise(res => {
    const i = ++id; pending.set(i, res);
    ws.send(JSON.stringify({ id: i, method, params }));
  });

  await send('Network.enable');

  // poll until a logged-in bilibili cookie appears
  const deadline = Date.now() + 180000;
  let cookies = [];
  while (Date.now() < deadline) {
    const r = await send('Network.getAllCookies');
    cookies = (r.result.cookies || []).filter(c => c.domain.includes('bilibili.com'));
    const names = new Set(cookies.map(c => c.name));
    const logged = names.has('SESSDATA') && names.has('bili_jct');
    const left = Math.round((deadline - Date.now()) / 1000);
    if (logged) break;
    if (left % 15 === 0) console.log(`waiting for login... (${left}s left, ${cookies.length} cookies)`);
    await new Promise(r => setTimeout(r, 3000));
  }

  const names = new Set(cookies.map(c => c.name));
  const logged = names.has('SESSDATA') && names.has('bili_jct');
  if (!logged) {
    console.log('NOT_LOGGED_IN', cookies.length, 'cookies, missing SESSDATA/bili_jct');
    ws.close();
    process.exit(2);
  }

  const lines = ['# Netscape HTTP Cookie File', '# generated from the DSH login window', ''];
  for (const c of cookies) {
    const domain = c.domain.startsWith('.') ? c.domain : '.' + c.domain;
    const includeSub = domain.startsWith('.') ? 'TRUE' : 'FALSE';
    const expiry = c.expires && c.expires > 0 ? Math.floor(c.expires) : 0;
    lines.push([domain, includeSub, c.path || '/', c.secure ? 'TRUE' : 'FALSE',
      expiry, c.name, c.value].join('\t'));
  }
  fs.writeFileSync(OUT, lines.join('\n') + '\n', 'utf8');
  console.log('SAVED', OUT, cookies.length, 'cookies; SESSDATA len',
    (cookies.find(c => c.name === 'SESSDATA') || {}).value?.length);
  ws.close();
  process.exit(0);
}

main().catch(e => { console.log('FAIL', e.message); process.exit(1); });
