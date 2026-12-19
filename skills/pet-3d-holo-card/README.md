# Pet 3D Holo Card（宠物真 3D 立体全息闪卡）

**简体中文** | [English](README.en.md)

**只需 1–2 张日常宠物实拍照片，结合 Nano Banana 3 的语义分层、多帧一致性与 1:1 法线贴图能力，生成博物馆级 4×MSAA WebGL2 真 3D 宝可梦级全息交互闪卡——支持双态多帧变脸与跨框破窗特效、实时手持手电筒法线扫光、多宠逐只独立景深分层，以及实体感 3D 皮革翻页电子卡册。**

> **[点此在线试玩 3D 交互闪卡](https://alphamao1.github.io/AlphaMao_Skills/)** *（单卡《哈欠惊雷》在线 WebGL2 体验版——拖动或倾转卡面即可触发乖萌晴日 ⇄ 喷雷破窗 5 帧丝滑切换，并支持一键装入 `GEM MT 10` 磁吸保护盒！）*

![《哈欠惊雷》3D 倾转变脸与磁吸保护盒实机演示](./assets/demo_holo_card.gif)

![三张宠物 3D 立体全息闪卡展示](./assets/showcase_trio.jpg)

---

## 能做出什么效果

将 **Nano Banana 3** 的原生语义拆层与 1:1 法线贴图能力，与零框架 Three.js WebGL2 4×MSAA 渲染管线结合，提供两大通用模式：

| 模式 | 适用照片 | 核心交互与视觉亮点 |
| :--- | :--- | :--- |
| **模式一：双态多帧动作光栅卡**<br>*（前后动作与场景完全可选定制）* | 1–2 张有戏剧反差的照片（如乖萌正面照 + 打哈欠 / 扑咬 / 惊恐 / 睡颜） | 倾角左右摆动驱动 **5 帧真实身份关键帧步进**，同步切换昼夜/晴雨环境、1:1 法线浮雕光影，并在爆发帧射出**穿出 24K 金框的无截断破窗特效**。 |
| **模式二：单态强景深 + 手电筒法线扫光**<br>*（多宠自动按只语义分拆）* | 经典单张定格（翻肚皮摆烂、俯拍多猫干饭、端坐霸总照等） | 鼠标即**实时手持手电筒光源**，扫过 NB3 生成的 1:1 法线贴图时，每一道漆面雕纹、浑仪齿轮和金框斜边逐面滚亮金属高光与彩虹折射；多宠由 NB3 按只独立分层并排入多个 Z 轴平面，毛发保留真实摄影质感与柔光轮廓、零塑料反光。 |

### 3D 皮革翻页卡册与磁吸评级盒

每张卡共享统一系列视觉基因（45° 菱格全息织纹 + 宇宙炫光彩环与十字星芒 + 干净掠过宠物毛发的宝可梦覆膜扫光 + 主题定制四角 24K 鎏金破窗包角），收纳进 **3D 皮革翻页卡册** 后支持点击抽出 360° 翻转放大、一键装入 **`GEM MT 10` 磁吸亚克力保护盒**（破窗饰件与跨框特效自动平整内收）。

![3D 皮革翻页宠物闪卡册](./assets/showcase_binder.jpg)

---

## 快速安装

支持 Claude Code、OpenAI Codex、Cursor、Kiro 等任意兼容 `SKILL.md` 的 Agent：

```bash
npx skills add AlphaMao1/AlphaMao_Skills --skill pet-3d-holo-card
```

或把 `skills/pet-3d-holo-card/` 放进你的 Agent skills 目录，直接丢给它 1–2 张自家宠物照片：

```text
用这几张我家猫的照片，帮我做一张 3D 立体全息闪卡。
```

---

## For AI Agents & Developers

### 架构与职责边界（NB3 语义优先，本机零硬切）

- **100% 由 Nano Banana 3 完成语义分层**：多宠逐只独立抽离（浅毛 `#000000` 纯黑底、灰/深色毛 `#00FF00` 纯绿幕并自然补全贴身遮挡毛发）、高饱和无宠镂空中景（`L2`）、1:1 像素锁 OpenGL 切线空间法线贴图（`#8080FF`）、四角精雕破窗金饰（`L5`）与 `16:9` 无截断跨框特效。
- **确定性像素工具链（`scripts/matting_utils.py`）**：零溢色绿幕抠图（`G <= max(R, B)`）、四边洪泛黑底转透明、边缘归零平滑枕形深度图、软投影、`phaseCorrelate` 亚像素对齐校验、200% 黑白双底审计拼图与 WebP（`q=92`）打包（单卡仅 `~1.3 MB` 极速秒开）。
- **可复用双引擎 WebGL2 模板（`templates/binder-3d/`）**：
  - `card2-webgl.js`：模式一 5 帧光栅 + 6 层 Stencil 门洞 + 中景 1:1 法线 + 跨框破窗特效 + 宝可梦双态全息引擎；
  - `card3-orbital-webgl.js`：模式二统一引擎，通过 `binder-config.json` 的 `cats: [...]` 兼容 1 只单宠或 `N` 只多宠独立 Z 栈 + 手电筒法线 PBR + 宝可梦多花纹全息；
  - `index.html` / `style.css` / `app.js`：3D 皮革翻页卡册宿主。

### 隐私保护规范

部署在线可玩版或公开分享卡片时，仅打包成品 WebP 图层与模板代码，**严禁将含家庭室内隐私背景的原始宠物照片推送至公开仓库**。

### 致谢与灵感来源（Open-Source Credits）

本 Skill 站在以下 3 个优秀开源项目的肩膀上：
- [simeydotme/pokemon-cards-css](https://github.com/simeydotme/pokemon-cards-css)（[poke-holo.simey.me](https://poke-holo.simey.me/)）— 宝可梦高级闪卡多花纹全息、斜向覆膜扫光与抽出 360° 翻转放大动效灵感
- [everettfish/holo-card-studio](https://github.com/everettfish/holo-card-studio) — 有机液态彩虹流光与细碎四角钻石星芒着色器灵感
- [nolimits4web/atropos](https://github.com/nolimits4web/atropos)（[atroposjs.com](https://atroposjs.com/)）— 硬边多层 Z 轴真视差景深架构灵感

---

*采用 [MIT License](../../LICENSE) 开源 · 隶属 [AlphaMao_Skills](../../)。*
