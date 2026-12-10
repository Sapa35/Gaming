# -*- coding: utf-8 -*-
"""Mobile controls redesign: joystick + 4 action buttons, plus the roll move.

- left: virtual joystick (shifted right)
- right: jump (big) / roll above it / attack left of it / stop between attack & roll
- block button and key removed; K now = roll
- roll: short dash with invincibility frames
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "game", "index.html")
JS = os.path.join(ROOT, "game", "game.js")
VARS = os.path.join(ROOT, "game", "assets", "ui", "ui_vars.css")

css_vars = io.open(VARS, encoding="utf-8").read().strip()
html = io.open(HTML, encoding="utf-8").read()
js = io.open(JS, encoding="utf-8").read()

# ---------------------------------------------------------------- HTML: CSS
start = html.index("  /* ---------------- touch controls ---------------- */")
end = html.index("</style>", start)

new_css = """  /* ---------------- touch controls ---------------- */
""" + "\n".join("  " + line for line in css_vars.splitlines()) + """

  #touch { display: none; }
  body.touch #touch { display: block; position: absolute; inset: 0; pointer-events: none; z-index: 5; }

  /* ---- 虚拟摇杆（八卦底盘 + 太极头），整体右移 ---- */
  body.touch #stick {
    position: absolute;
    left: max(16px, env(safe-area-inset-left));
    bottom: max(10px, env(safe-area-inset-bottom));
    margin-left: 34px;                 /* 整体往右偏移 */
    width: 138px; height: 138px;
    pointer-events: auto; touch-action: none;
    background: var(--stick-base) center / contain no-repeat;
    filter: drop-shadow(0 0 12px rgba(90, 220, 250, .38));
  }
  body.touch #knob {
    position: absolute; left: 50%; top: 50%;
    width: 66px; height: 66px; margin: -33px 0 0 -33px;
    background: var(--stick-knob) center / contain no-repeat;
    filter: drop-shadow(0 0 10px rgba(120, 240, 255, .45));
    will-change: transform;
  }

  /* ---- 右侧按键区 ---- */
  body.touch #pad-right {
    position: absolute;
    right: max(10px, env(safe-area-inset-right));
    bottom: max(10px, env(safe-area-inset-bottom));
    width: 236px; height: 236px;
    pointer-events: none;
  }
  body.touch .btn {
    position: absolute; display: grid; place-items: center;
    padding: 0; margin: 0; border-radius: 50%;
    pointer-events: auto; touch-action: none; user-select: none;
    -webkit-appearance: none; appearance: none;
    background:
      radial-gradient(circle at 50% 34%, rgba(72, 60, 96, .80), rgba(16, 12, 24, .88));
    border: 1.5px solid var(--ring, rgba(140, 230, 250, .5));
    box-shadow: 0 0 16px var(--glow, rgba(90, 210, 240, .25)),
                inset 0 0 14px rgba(120, 200, 230, .12);
    transition: transform .06s ease-out, box-shadow .12s;
  }
  /* 八卦刻度装饰 */
  body.touch .btn::after {
    content: ''; position: absolute; inset: -5px; border-radius: 50%;
    border: 1px dashed rgba(160, 220, 250, .22);
    pointer-events: none;
  }
  /* 毛笔字标签 */
  body.touch .btn::before {
    content: ''; position: absolute; inset: 12%;
    -webkit-mask: var(--lbl) center / 74% no-repeat;
    mask: var(--lbl) center / 74% no-repeat;
    background: var(--ink, #dff3ff);
    filter: drop-shadow(0 0 7px rgba(130, 240, 255, .55));
  }
  body.touch .btn[data-k="jump"]   { --lbl: var(--lbl-jump);   --ink: #ffe6bc;
                                     --ring: rgba(255, 196, 120, .62); --glow: rgba(255, 180, 90, .32); }
  body.touch .btn[data-k="attack"] { --lbl: var(--lbl-attack); --ink: #ffd6e2;
                                     --ring: rgba(255, 120, 170, .58); --glow: rgba(255, 90, 140, .30); }
  body.touch .btn[data-k="roll"]   { --lbl: var(--lbl-roll);   --ink: #d6f6ff;
                                     --ring: rgba(120, 235, 255, .58); --glow: rgba(90, 220, 250, .30); }
  body.touch .btn[data-k="stop"]   { --lbl: var(--lbl-stop);   --ink: #e2e8ff;
                                     --ring: rgba(160, 170, 255, .55); --glow: rgba(120, 130, 255, .28); }
  body.touch .btn.on {
    transform: scale(.93);
    box-shadow: 0 0 26px var(--glow, rgba(140, 240, 255, .5)), inset 0 0 18px rgba(180, 240, 255, .22);
  }
  body.touch #btn-jump   { right: 0;     bottom: 0;     width: 96px; height: 96px; }
  body.touch #btn-attack { right: 104px; bottom: 6px;   width: 82px; height: 82px; }
  body.touch #btn-roll   { right: 2px;   bottom: 104px; width: 74px; height: 74px; }
  body.touch #btn-stop   { right: 88px;  bottom: 96px;  width: 60px; height: 60px; }

  /* restart button (only while dead / win) */
  #restart { display: none; }
  body.touch.can-restart #restart {
    display: grid; place-items: center;
    position: absolute; left: 50%; bottom: 22%; transform: translateX(-50%);
    width: 124px; height: 54px; border-radius: 27px;
    --lbl: var(--lbl-restart); --ink: #fff2f4;
    --ring: rgba(255, 150, 170, .9); --glow: rgba(255, 90, 120, .45);
    pointer-events: auto; z-index: 6;
  }
  body.touch.can-restart #restart.on { transform: translateX(-50%) scale(.95); }
"""

html = html[:start] + new_css + html[end:]

# ---------------------------------------------------------------- HTML: markup
m_start = html.index('<div id="touch">')
m_end = html.index('</div>\n</div>\n</div>', m_start)
new_markup = """<div id="touch">
  <div id="stick"><div id="knob"></div></div>
  <div id="pad-right">
    <button id="btn-roll" class="btn" data-k="roll" aria-label="翻滚"></button>
    <button id="btn-stop" class="btn" data-k="stop" aria-label="时停"></button>
    <button id="btn-attack" class="btn" data-k="attack" aria-label="攻击"></button>
    <button id="btn-jump" class="btn" data-k="jump" aria-label="跳跃"></button>
  </div>
  <button id="restart" class="btn" data-k="restart" aria-label="重来"></button>
"""
html = html[:m_start] + new_markup + html[m_end:]

io.open(HTML, "w", encoding="utf-8").write(html)
print("index.html rewritten, chars:", len(html))

# ---------------------------------------------------------------- JS: keys
js = js.replace("KeyJ: 'attack', KeyK: 'block', Space: 'stop', KeyL: 'stop',",
                "KeyJ: 'attack', KeyK: 'roll', ShiftLeft: 'roll', Space: 'stop', KeyL: 'stop',")

# ---------------------------------------------------------------- JS: roll state
js = js.replace("attackT: 0, hitSet: null, dead: false,",
                "attackT: 0, hitSet: null, dead: false, rollT: 0, rollCd: 0,")

# roll action
if "function tryRoll()" not in js:
    anchor = "function hurtPlayer(from) {"
    roll_fn = """function tryRoll() {
  if (player.dead || player.rollCd > 0 || !player.onGround) return;
  if (player.state === 'attack' || player.state === 'roll') return;
  player.state = 'roll';
  player.rollT = 0.32;
  player.rollCd = 0.55;
  player.iframes = Math.max(player.iframes, 0.34);   // 翻滚期间短暂无敌
  player.vx = player.facing * 430;
  player.lean = 0.22 * player.facing;
  player.squash = 0.86;
  dust(player.x, player.y, 7);
  ring(player.x, player.y - 16, 6, 34, '#8ef4ff', 0.28, 2);
  sfx('jump');
}

"""
    js = js.replace(anchor, roll_fn + anchor)

# roll update inside updatePlayer
if "player.rollCd = Math.max(0, player.rollCd - dt);" not in js:
    js = js.replace("  player.attackT = Math.max(0, player.attackT - dt);",
                    "  player.attackT = Math.max(0, player.attackT - dt);\n"
                    "  player.rollCd = Math.max(0, player.rollCd - dt);")

if "player.state === 'roll'" not in js.split("function updatePlayer")[1][:900]:
    js = js.replace("""  if (player.state === 'attack') {
    player.vx *= Math.pow(0.02, dt);
    if (player.attackT <= 0) player.state = 'idle';
  } else {""",
                    """  if (player.state === 'roll') {
    player.rollT -= dt;
    player.vx *= Math.pow(0.06, dt);
    if (player.rollT <= 0) { player.state = player.onGround ? 'idle' : 'air'; }
  } else if (player.state === 'attack') {
    player.vx *= Math.pow(0.02, dt);
    if (player.attackT <= 0) player.state = 'idle';
  } else {""")

# input: roll
js = js.replace("    if (pressed('jump')) tryJump();\n    if (pressed('attack')) startAttack();",
                "    if (pressed('jump')) tryJump();\n    if (pressed('attack')) startAttack();\n    if (pressed('roll')) tryRoll();")

# allow roll while running (the else-branch above handles it because state!=='roll')

# ---------------------------------------------------------------- JS: joystick
old_touch_tail = """    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', up);
    el.addEventListener('contextmenu', e => e.preventDefault());
  }
}"""
new_touch_tail = """    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', up);
    el.addEventListener('contextmenu', e => e.preventDefault());
  }

  // ---- 虚拟摇杆 ----
  const stick = document.getElementById('stick');
  const knob = document.getElementById('knob');
  let stickId = null;
  const DEAD = 0.30;
  const setStick = (e) => {
    const r = stick.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let dx = e.clientX - cx, dy = e.clientY - cy;
    const max = r.width * 0.34;
    const len = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, len / max);
    knob.style.transform = `translate(${(dx / len) * max * k}px, ${(dy / len) * max * k}px)`;
    const nx = dx / max;
    if (nx < -DEAD && !keys.left) { keys.left = true; keys.leftPressed = true; }
    else if (nx >= -DEAD) keys.left = false;
    if (nx > DEAD && !keys.right) { keys.right = true; keys.rightPressed = true; }
    else if (nx <= DEAD) keys.right = false;
  };
  const releaseStick = () => {
    stickId = null;
    knob.style.transform = 'translate(0px, 0px)';
    keys.left = false; keys.right = false;
  };
  stick.addEventListener('pointerdown', e => {
    e.preventDefault(); stickId = e.pointerId;
    stick.setPointerCapture(e.pointerId);
    audioInit();
    if (gameState === 'title') startGame();
    setStick(e);
  });
  stick.addEventListener('pointermove', e => {
    if (stickId === e.pointerId) { e.preventDefault(); setStick(e); }
  });
  for (const ev of ['pointerup', 'pointercancel']) {
    stick.addEventListener(ev, e => { if (stickId === e.pointerId) { e.preventDefault(); releaseStick(); } });
  }
  stick.addEventListener('contextmenu', e => e.preventDefault());
}"""
if old_touch_tail in js:
    js = js.replace(old_touch_tail, new_touch_tail)
else:
    sys.exit("touch tail anchor missing")

# hero frames during roll
js = js.replace("  if (p.state === 'block') return `hero_block_${Math.floor(p.animT * 8) % 3}`;",
                "  if (p.state === 'block') return `hero_block_${Math.floor(p.animT * 8) % 3}`;\n"
                "  if (p.state === 'roll') return `hero_run_${Math.floor(p.animT * 16) % 6}`;")

io.open(JS, "w", encoding="utf-8").write(js)
print("game.js patched, chars:", len(js))
