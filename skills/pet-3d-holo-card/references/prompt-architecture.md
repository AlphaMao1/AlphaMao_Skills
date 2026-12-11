# Pet 3D Holo Card — Nano Banana 3 分层提示词与美术架构蓝图

本参考文档沉淀经真机多轮实测验证的 **Nano Banana 3 顺序分层提示词公式**、**可选动作/场景设计菜单**与**防翻车硬护栏**。

---

## 一、语义分层黄金铁律（NB3 必做项）

1. **绝不并发**：每次只顺序调用 1 张生图，等返回并亲眼验收无误后再发下一张，防止限流或 503 连坐。
2. **1:1 像素锁（Pixel-Lock）**：多帧变脸、晴雨同构地标、单只宠物抽离、1:1 法线贴图，必须在提示词中同时写死 `CRITICAL 1:1 PIXEL-LOCK REQUIREMENT: keep EXACT original pixel position, scale, posture without moving, cropping, or resizing` 并传入上一张锚点参考图。
3. **纯色底分流（消除抠图溢色）**：
   - **浅色/纯白毛发宠物、硬边建筑、四角金饰、跨框发光特效**：生成在 **100% 纯平 `#000000` 黑底**；
   - **深灰/黑色/狸花/三花宠物**：生成在 **100% 纯平 `#00FF00` 绿幕底**（本机 `key-green` 执行 `G <= max(R, B)` 无损去溢色，保留每一根白胡须与深灰耳尖）。
4. **高饱和色彩铁律**：若宠物主体为黑/白/灰/银等低饱和中性毛色，中景与远景必须主动采用**高饱和宝石色或强冷暖撞色**（如朱红大漆 + 24K 鎏金 + 翡翠绿、皇室紫晶 + 鎏金 + 极光青、暖金桃霞 ⇄ 暗紫雷暴），禁止用大面积暗灰蓝铁皮衬灰猫。

---

## 二、可选动作与题材设计菜单（不锁死单一预设）

### 模式一（双态多帧动作光栅卡）—— 可选反差状态库
| 预设风格 | 初始静帧（F1） | 爆发终态（F5） | 硬边中景（L2） | 破窗前景（L5） |
|---|---|---|---|---|
| **东方云巅·哈欠惊雷（经典示范）** | 晴日暖霞、乖巧闭嘴睁眼 | 暗紫雷暴、张大嘴喷出红金龙息闪电 | 悬浮鸟居 + 飞檐楼阁（晴/暴 1:1 对齐 + 1:1 法线） | 四角云龙雷纹金包角 + 樱花/浮石 + `16:9` 穿框红金闪电 |
| **午后书房·炸毛觉醒** | 暖阳午睡、眯眼揣手 | 魔法书页翻飞、双目发光竖耳警戒 | 雕花复古书架 + 悬浮魔法阵（暖光/青紫魔光） | 四角西洋卷草金角 + 飘散发光符文书页 |
| **甜品店·贪吃现形** | 乖坐甜品柜前、水汪汪大眼 | 张嘴叼鱼/伸爪扑击、糖果星光四溅 | 复古鎏金法式甜品拱窗 + 旋转糖果架 | 四角奶油金箔雕花 + 破框飞跃小鱼干/马卡龙 |
| **赛博霓虹·超频暴走** | 霓虹雨夜、高冷凝视 | 瞳孔亮起数据流、霓虹能量环展开 | 立体霓虹灯牌廊桥（带高饱和洋红/青金撞色） | 四角发光机械翼 + 穿框霓虹光带 |

### 模式二（单态强景深 + 手电筒法线扫光卡）—— 可选高对比实景库
| 适用拍摄视角 | 推荐题材 | 高饱和配色 | 建筑/器物透空纵深设计 |
|---|---|---|---|
| **90° 俯拍多宠干饭** | 鎏金琉璃御膳长台（`干饭四天王` 标杆） | 朱红大漆 + 24K 鎏金 + 翡翠琉璃 | 顶底镂空雕花栏杆 + 右侧三扇金框玻璃地窗，透见底层翡翠锦鲤池（`L1`） |
| **仰拍/翻肚皮摆烂** | 紫晶鎏金星穹浑仪盘（`星河摆烂大王` 标杆） | 皇室紫晶 + 24K 黄金齿轮 + 极光青 | 全镂空同心鎏金浑仪星环，空隙透见底层黄金紫晶星云与星球（`L1`） |
| **平视端坐/霸总照** | 鎏金红毯剧场 / 翡翠琉璃宝座厅 | 丝绒酒红 + 24K 巴洛克金雕 + 暖金舞台光 | 拱形金雕窗棂与雕花柱廊，窗外透见落日古堡或烟花夜空（`L1`） |

---

## 三、5 类核心标准提示词模板

### 1. NB3 单只宠物语义独立抽离（多宠逐只必跑，单宠亦强烈推荐）
```text
Semantic single-subject layer isolation of ONLY [DESCRIBE EXACT PET #k: fur color, markings, collar, tail shape, ear shape, whiskers] from the reference image.
CRITICAL 1:1 PIXEL-LOCK REQUIREMENT: keep this pet in its EXACT original pixel position, scale, posture, facial markings, whiskers, and natural fur texture without moving, cropping, resizing, or restyling.
Completely REMOVE [other pets / floor / sofa / bowls / cluttered home background], naturally completing any small occluded fur edge along the silhouette.
Place ONLY this real photographic pet alone against a completely uniform flat solid [pure jet-black (#000000) for white/light fur | bright chroma-key green (#00FF00) for grey/dark/tabby fur] background with zero floor, zero shadows, zero text, and zero color cast on the fur.
```

### 2. 高饱和硬质中景主层（`L2`，支持透空景深与 1:1 法线）
```text
Strictly [90-degree flat orthographic top-down | eye-level architectural] view of an opulent, high-saturation [SCENE THEME, e.g., Imperial Vermilion Lacquer & 24K Carved Gold Terrace / Sculpted 24K Gold & Royal Amethyst Celestial Astrolabe] — COMPLETELY EMPTY WITH ZERO PETS, ZERO ANIMALS, ZERO TEXT, AND ZERO NUMBERS.
[If anchor guide exists: Use the reference layout guide ONLY to lock the exact 1:1 pixel positions of the 4 bowls / resting throne.]
Rich jewel-tone saturation with deep carved bas-relief moldings, metallic gold bevels, and inlaid gemstones ideal for 3D tangent-space normal-map lighting (NO dull flat grey or muted dark slate).
CRITICAL OPENWORK DEPTH: leave clear openwork architectural cutouts ([top/bottom carved balustrades + right-side glass viewing windows | pure #000000 black gaps between concentric astrolabe rings]) revealing a separate deep background layer beneath.
```

### 3. 1:1 像素锁 OpenGL 切线空间法线贴图（`L2_NORMAL`，以 `L2` 为参考图）
```text
Strictly 1:1 pixel-aligned OpenGL tangent-space normal map (standard neutral periwinkle-lavender base color #8080FF, RGB-encoded XYZ surface normals: right-facing bevels bright cyan-pink, top-facing bevels bright mint-green, bottom-facing bevels magenta-purple) computed directly from the exact 3D carved relief geometry of the reference image without shifting, resizing, cropping, or altering a single detail.
Capture ultra-crisp 3D bevel normals for every raised gold relief, architectural groove, rim, gear tooth, roof tile, and frame molding. Flat background voids and water/sky areas MUST stay completely smooth uniform #8080FF.
Pure technical OpenGL normal map texture ONLY — zero diffuse color bleed, zero text, zero baked shadows.
```

### 4. 四角 24K 鎏金主题破窗包角（`L5_CORNERS`，纯黑底 `3:4`）
```text
Isolated foreground collector-card corner filigree mounts ONLY, floating on a 100% pure flat solid jet-black background (#000000) with ZERO background scene, ZERO pet, and ZERO text.
Place heavily sculpted 3D museum-grade 24K burnished gold [THEME MOTIF: Imperial Cloud-Scroll / Cloud-Dragon Thunder-Fret / Celestial Crescent-Moon & Star-Astrolabe] filigree corner brackets strictly hugging ONLY the 4 outer corners of the 3:4 frame (occupying ONLY the outer 20% of each corner), inlaid with luminous [emerald-jade / ruby-amethyst / sapphire] cabochon gems and 1–2 tiny matching hanging charms.
CRITICAL EMPTY-CENTER REQUIREMENT: the ENTIRE central 75% of the canvas (including the top-center title band and center pet area) MUST be 100% pure empty solid flat #000000 black with zero connecting side bars, zero hazy glow, and zero dust.
```

### 5. 无截断跨框爆发特效（`L5_POPOUT_VFX`，纯黑底 `16:9`，可选用于模式一 F5 终态）
```text
Pure isolated anime fantasy VFX overlay ONLY on a 100% pure flat solid jet-black background (#000000) with ZERO pet, ZERO sky, ZERO frame, and ZERO text.
Starting from a blazing concentrated star-flare energy core positioned on the LEFT side at (x=18%, y=50%), erupt a fiercely crackling torrent of [crimson-red, 24K gold, and electric violet-cyan forked lightning / sparkling starlight petals] blasting powerfully toward the right (x=18% to x=88%).
CRITICAL UNCLIPPED-EDGE REQUIREMENT: EVERY bolt tip, glow trail, and spark MUST taper naturally to 100% pure #000000 black well inside all 4 outer margins (leaving at least 8% pure #000000 border on all 4 sides so zero straight edge cutoff ever occurs when breaking outside the card frame).
```
