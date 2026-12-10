# 赛博道士 · 清场 (Taoist Zero)

> 仓库：https://gitee.com/gaming_1/taoist-zero-game （组织 Gaming / gaming_1）
> 说明：Gitee 对已删除仓库的路径有占位期，	aoist-zero 暂被占用，故仓库名为 	aoist-zero-game。

一款赛博道士题材的 2D 像素横版动作游戏。单房间多波次，**一击必杀**，主打「弹反 + 时停 + 二段跳」的爽快节奏。

美术、动画、特效、场景全部为程序化生成的自制资源（Python + Pillow），不依赖任何商业素材。

---

## 快速开始

**直接双击 `taoist_game.html`** —— 单文件、图片全部内嵌，不需要联网、不需要安装任何东西。

| 平台 | 操作 |
| --- | --- |
| 电脑 | 移动 `← →` / `A D`，跳跃 `↑` / `W`（空中再按一次 = 二段跳），攻击 `J`，格挡 `K`（按住），时停 `空格` / `L`，重开 `R` |
| 手机 | 横屏，左下 `◀ ▶`，右下 `跳 / 斩 / 挡 / 停` |

**规则**：你和敌人都是 1 血，挨一下即死；清空三波机器人过关。

- 刀锋可以**弹反**敌方子弹，弹回去直接击杀
- 二段跳时脚下展开**赛博八卦阵**
- 击杀敌人会弹出**「退散」符咒**（毛笔字、波浪漂浮、自燃消失）
- 时停 3 秒，世界减速到 22%，冷却 8 秒

---

## 仓库结构

```
taoist_game.html      构建好的单文件游戏（发朋友 / 部署用）
deploy/index.html     同上，Netlify 等静态托管用（根路径）
game/                 游戏源码
  index.html          页面骨架 + 触屏按钮
  game.js             全部游戏逻辑（约 1000 行）
  assets/             精灵、特效、场景、符咒贴图
  README.md           玩法与移植说明
  test_*.js           无头 Chrome 自动化测试
art/                  美术资源生成脚本（Python）
  gen_hero.py         主角：22 帧（待机/跑/攻击/格挡/跳跃）
  gen_robots.py       4 种机器人各 18 帧
  gen_fx.py           刀光特效
  gen_talisman.py     「退散」符咒贴图（毛笔字）
  gen_tiles.py        16px tile 集
  gen_world.py        赛博神社街道场景
  build_game_single.py 把游戏打成单文件 HTML
tools/                辅助工具
  vidframes.py        视频抽帧（yt-dlp + ffmpeg）
  test_touch.js       触屏自动化测试
share/                发给朋友的压缩包
```

> `tools/fonts/`、`tools/pylib*/`、`tools/vid/` 为本地第三方依赖与大文件，未纳入版本控制。
> 字体为 **MaShanZheng（马善政毛笔楷书，OFL 授权）**，可用 `art/gen_fonts.py` 说明的方式重新下载。

---

## 版本变更记录

### v0.11 — 手机端重开（当前）
- 死亡 / 通关时显示「重来」按钮（仅触屏设备），点击画面空白处也可重开
- 标题页与死亡提示文案按设备自动切换
- 修复：手机端此前只能靠键盘 R / Enter 重开，触屏无入口

### v0.10 — 手机触屏与部署
- 新增手机横屏触屏按键：左下移动、右下 斩/跳/挡/停，按人手布局分区
- 竖屏自动提示「请把手机横过来」
- 构建流程改为复用 `game/index.html` 作为唯一模板
- 新增 `deploy/index.html` 用于静态托管

### v0.9 — 符咒重制
- 「退散」改用真实毛笔字体（MaShanZheng）离线渲染成贴图，不再依赖系统字体
- 尺寸缩至 44×66（与敌人同级），不再遮挡战场
- 生命周期 1.7s → 1.15s，40% 处开始燃烧
- 火焰改为 9 团加色渐变火舌 + 焦黑边缘 + 火星上飘

### v0.8 — 侧身与刀光
- 全部 22 帧改为**侧身视角**，消除「站姿正面 / 跑姿侧面」的跳变
- 跑步改为贴地前冲：躯干前倾约 45°、腿缩短至 18px、膝盖方向修正
- 刀光改为粗弧（黄→橙→红 + 白热芯）
- 「退散」改镂空 + 波浪弯曲 + 手绘边框

### v0.7 — 刀光调整
- 刀光改为细弧 + 白热刀脊（后于 v0.8 依实机参考改回粗弧）

### v0.6 — 跑步重画
- 跑步 6 帧重绘：加入触地/压上/腾空/换腿四拍，道袍改前开衩露出双腿
- 二段跳改为脚底八卦阵（替换原符纸散射）
- 新增敌人受击定格 + 白闪 + 「退散」弹字

### v0.5 — 战斗系统
- 新增**弹反**：刀锋命中敌方子弹后子弹改向、直击敌人
- 新增「退散」符咒特效与符纸粒子
- 移除移动残影

### v0.4 — 核心手感
- 一击必杀（玩家与敌人同为 1 血）
- 二段跳、时停（3s / 冷却 8s，含蓝调与时间环特效）
- 跳跃键由空格改为 `↑` / `W`

### v0.3 — Q 版重制
- 男主改为 Q 版（约 3.6 头身）、白袍 + 钟馗面具
- 敌人全部改为 4 种机器人（收割者/镇压者/狙击者/浮游炮）
- 动作补全为 5 组 × 逐帧（主角 22 帧、敌人 72 帧）
- 每帧输出中文标注图与《逐帧说明表.md》
- 场景重绘：赛博神社街道、五层视差、纹理与光效

### v0.2 — 赛博道士
- 男主改为赛博道士：道袍、太极、发髻、飘带、符纸
- 新增挥刀特效（弧形光刃）
- 敌人改为机器人（3 种），场景加质感

### v0.1 — 初版
- 主角 / 敌人 / 道具 / 场景资源包
- 320×240 单房间原型

---

## 自动同步（无需手动推送）

**提交由改动决定，不由定时器决定**：只有真正完成一次改动时才会产生提交。

| 机制 | 触发 | 行为 |
| --- | --- | --- |
| 开发流程 | 每次改完代码 | 由助手执行 uto_push.ps1：pull → commit（写清变更）→ push |
| post-commit 钩子 | 任意一次 git commit | 立即后台推送（绝不产生新提交） |
| 计划任务 TaoistZero-PushOnly | 每 30 分钟 | **只推送**已有提交；无提交时什么都不做 |

**刻意不做的事**：定时任务不会 git add / git commit，所以改到一半的代码永远不会被自动记进历史。

**凭据**：Gitee 私人令牌经 Windows DPAPI 加密存于 .git\dsh_cred.dpapi，只有本机本账户能解密，且不会被提交。

`powershell
# 首次或更换令牌
powershell -ExecutionPolicy Bypass -File tools\remember_token.ps1

# 手动同步一次（pull + commit + push）
powershell -ExecutionPolicy Bypass -File tools\auto_push.ps1

# 只推送，不提交
powershell -ExecutionPolicy Bypass -File tools\auto_push.ps1 -PushOnly

# 查看 / 移除计划任务
schtasks /query /tn TaoistZero-PushOnly
schtasks /delete /tn TaoistZero-PushOnly /f
`

> 撤销自动化：删除 Gitee 上的私人令牌即可，推送会失败并提示重新配置。

## 后续更新工作流

**每次改动都按这个顺序，不允许跳过第 1 步。**

```bash
# 1) 先同步远程，避免分叉
git pull origin master

# 2) 如有冲突：逐个文件解决，删除冲突标记（<<<<<<< ======= >>>>>>>）后再继续
git status
git add <冲突文件>
git rebase --continue   # 若 pull 走了 rebase

# 3) 改动 + 本地验证（游戏内自测 / 跑 test_*.js）

# 4) 更新根目录 README.md 的「版本变更记录」
#    写清楚：新增功能 / 修复的问题 / 版本号调整

# 5) 提交并推送
git add -A
git commit -m "feat: 一句话说明本次改动"
git push origin master
```

**提交信息约定**（Conventional Commits 简版）：

| 前缀 | 用途 |
| --- | --- |
| `feat:` | 新功能 |
| `fix:` | 修 bug |
| `art:` | 美术资源调整 |
| `balance:` | 数值/手感调整 |
| `docs:` | 文档 |
| `chore:` | 构建、依赖、杂项 |

**每次推送必须同时更新 README 的变更记录**，保证任何一个版本都能在文档里追溯。

---

## 开发脚本

```bash
# 重新生成主角所有帧
python art/gen_hero.py

# 重新生成刀光 / 符咒贴图
python art/gen_fx.py
python art/gen_talisman.py

# 打成单文件 HTML（输出 taoist_game.html）
python art/build_game_single.py

# 自动化测试（需要本机 Chrome）
node game/test_v05.js      # 战斗 / 弹反 / 二段跳
node tools/test_touch.js   # 触屏布局与按键
```

---

## 素材与授权

- **游戏美术**：本项目自行程序化生成（Python + Pillow），未使用《武士零》或任何商业游戏的素材。
- **风格参考**：《武士零》(Katana ZERO) 的霓虹像素语言，仅作风格研究。
- **字体**：MaShanZheng（马善政毛笔楷书），SIL Open Font License 1.1，可商用。
- **音效**：WebAudio 实时合成，无音频文件。

## 已知限制

- 单屏战斗，无关卡滚动
- 无受击/死亡/冲刺帧，敌人无走路循环（用移动帧替代）
- 仅横屏触屏，竖屏提示旋转
- 移动端未做性能适配（低端机可能掉帧）
