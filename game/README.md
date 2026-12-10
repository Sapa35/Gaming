# 赛博道士 · 清场（可玩竖切 v0.1）

用 v0.3 那套像素资源做的**单房间多波次**玩法原型。结构照《武士零》的房间逻辑：进门 → 清场 → 下一波。

**打开方式：双击 `index.html`。** 不需要服务器、不需要构建、不联网。

---

## 操作

| 按键 | 动作 |
| --- | --- |
| `← →` / `A D` | 移动 |
| `空格` | 跳跃 |
| `J` | 挥剑（有前冲，命中会顿帧 + 震屏） |
| `K`（按住） | 格挡：原地站桩，正面伤害全免，只有击退 |
| `Enter` | 开始 |
| `R` | 重开 |

## 玩法

- 三条命，**受击 3 次死亡**，死亡后 `R` 重开。
- 三波机器人，清空即通关：
  1. **巡逻队**：收割者 ×2（近战，抬手 0.34s 后出刀，红圈是预警）
  2. **火力压制**：狙击者（远距离点射）+ 收割者 + 浮游炮（悬浮，双发扇形弹）
  3. **镇压者**：镇压者（高血量液压拳）+ 狙击者 + 浮游炮 ×2
- 空中也能攻击；格挡判定是“瞬时”，挡住有火花和击退。

## 战斗细节

- **弹反**：挥刀瞬间刀锋碰到敌人子弹 → 子弹变色、改向最近的机器人、伤害翻倍；有独立音效与顿帧。
- **击败反应**：机器人先定住 0.14 秒、白闪、向后倒，再爆散；同时弹出**“退散”符纸**（竖排红字）并飘落纸符。
- **二段跳**：脚下迸出一圈旋转的纸符 + 青色光环，不再空翻。
- **跑步**：重画了 6 帧跑动，压低身体、双腿真的迈开（道袍改成前开衩短袍，腿露出来）。

## 已实现

- 玩家状态机：idle / run / jump / attack / block / hurt / dead，全部走 v0.3 的帧
- 一次性攻击判定 + 命中顿帧 60ms + 屏幕震动 + 粒子
- 敌人 AI：近战追击-蓄力-出刀、远程保持距离-瞄准-射击、浮游炮悬浮追踪
- 弹幕、受击闪白、死亡消散、影子、暗角
- WebAudio 合成音效（无音频文件依赖）

## 没做

- 关卡滚动 / 多房间（现在是单屏竞技场）
- 冲刺、二段跳、处决、弹反
- 存档、设置、手柄支持
- 对话与剧情

## 代码结构（`game.js`，约 700 行）

| 段 | 内容 |
| --- | --- |
| assets | 99 张图按命名约定加载 |
| input | 键位映射 + 边沿触发（`pressed`） |
| player | 状态机 + 物理 + 攻击判定 |
| enemies | 4 种类型的 AI（`BOT` 表里改数值） |
| waves | `WAVES` 数组，改这里就能改关卡 |
| render | 背景 → 影子 → 敌人 → 玩家 → 特效 → 粒子 → 暗角 → HUD |

想调手感，先改这几个数：`GRAV`（重力）、`player` 的 `maxsp`（168 移速）、`startAttack` 里的 `0.36`（攻击时长）、`hitEnemy` 里的 `0.06`（顿帧）。

## 验证方式

用无头 Chrome（CDP）实际跑过：加载 99 张图无报错 → Enter 开始 → 三波推进 → 通关 → 死亡 → R 重开，全程截图在 `shots/`。`test_game.js` 是那套自动化脚本，改完游戏可以重跑：

```bash
node test_game.js
```

## 移植到 Unity 的清单

美术资源可以直接导入（PPU 16、Point 过滤、无压缩）。代码侧对应关系：

| 这里 | Unity |
| --- | --- |
| `player` 状态机 | Animator + 参数 `speed / onGround / attack / block`，或用 StateMachineBehaviour |
| `attackT` 判定窗口 | Animation Event 开/关 Hitbox 子物体 |
| `SOLIDS` 数组 | Tilemap + CompositeCollider2D，或 BoxCollider2D |
| 背景 `bg_city.png` | SpriteRenderer（Sorting Layer: Background），视差用 `Parallax2D` 或手写跟随 |
| 暗角 + 雨 | URP 2D：Vignette Volume + ParticleSystem |
| 霓虹发光 | URP 2D Light + Bloom（Sprite 别烤辉光） |
| 顿帧 / 震屏 | `Time.timeScale=0` 一小段 + Cinemachine Impulse |
| WebAudio 音效 | 换成 AudioSource + AudioMixer |

一个注意点：这套精灵是 **64x64、pivot 底边居中**，导入后 Collider 建议 22x54（就是代码里 `player.w/h` 的尺寸），不要直接用精灵边界。

## 素材来源

`assets/` 全部来自 `taoist_pixel_pack_v03`：白袍道士 22 帧、4 种机器人各 18 帧、挥剑特效 3 帧、16px tileset、赛博神社街道背景（无人物版）。
