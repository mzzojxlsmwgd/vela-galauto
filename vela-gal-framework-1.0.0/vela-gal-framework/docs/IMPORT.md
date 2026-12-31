# 导入指南（IMPORT）

`template-app` 是一个**不带任何素材**的通用 gal 快应用：界面与阅读引擎是在个人私下移植实验中整理出的 7 个页面（标题 / 正篇 / 存档 / 章节 / CG 鉴赏 / 设置 / 关于），并叠加了 `vela-gal-framework` 的**闪白 / 抖动 / 语音**。只差「内容」：把内容整理成一个**内容包（pack）**，用 `tools/import_pack.py` 一条命令导入，就能变成一部可玩的作品。

```
pack/
├── meta.json          作品信息 + 素材表 + 剧本节点（或 story 字段指向单独 json）
├── images/            图片源文件（PNG / JPG / WebP，尺寸不限）
└── voice/<id>.ogg     语音源文件（文件名 = 语音 id；ogg / wav / mp3 / m4a / flac / opus / aac）
```

```bash
cd template-app
python tools/import_pack.py --pack D:/packs/my_game --dry-run   # 只校验并打印，不写工程
python tools/import_pack.py --pack D:/packs/my_game             # 正式导入
npm run layout && npm run build
```

导入会**清空并重建** `src/common/img/{bg,sp,cg,t}/` 与 `src/common/voice/`，并重写：

| 产物 | 说明 |
| --- | --- |
| `src/common/story/index.txt` | 剧本索引：`title / nodeCount / entry / trueEnd / chapters / chunks` |
| `src/common/story/chunk-NNN.txt` | 分块节点流，每块最多 128 个节点（JSON 数组） |
| `src/common/assets.js` | `IMG` 图片索引表（下标即剧本节点里的资源号） |
| `src/common/cglist.js` | `CGG` CG 鉴赏分组 `{ n, th, u, im }` |
| `src/common/home.png` / `logo.png` / `icon.png` | 标题画（432×617）/ LOGO（360×180）/ 图标（192×192） |
| `src/common/img/bg/*.png`、`sp/*.png`、`cg/*.png`、`t/*.png` | 背景 / 立绘 / CG / 缩略图 |
| `src/common/voice/*.mp3` | 语音（单声道 22.05 kHz 24 kbps） |

`credits.js`（关于页正文）不会被改，需要的话自己编辑。

---

## 1. `meta.json` 字段

```json
{
  "title": "作品名",
  "start": "n1",

  "bg": { "room": "images/bg/room.png", "night": "images/bg/night.png" },
  "sprites": {
    "h": { "name": "主角", "expr": { "normal": "images/sp/h_normal.png", "smile": "images/sp/h_smile.png" } }
  },
  "cg": { "cg01": "images/cg/cg01.png" },
  "cgGroups": [
    { "n": "第一组", "im": ["cg01"] },
    { "n": "第二组", "th": "images/cg/group2.png", "im": ["cg02", "cg03"] }
  ],

  "titleBg": "images/bg/title.png",
  "logo": "images/logo.png",
  "icon": "images/icon.png",

  "chapters": [ { "title": "序章", "node": "n1" }, { "title": "终章", "node": "n8" } ],

  "voiceDir": "voice",
  "voices": { "n1": "voice/n1.ogg" },

  "story": "story.json",
  "nodes": { "n1": { "text": "……", "next": "n2" } }
}
```

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `title` | 建议 | 作品名；写进 `story/index.txt` 的 `title`，也用于自动生成的 logo / 图标（缺省 `Gal 模板`） |
| `start` | 否 | 起始节点键；缺省取 `nodes` 的第一个键 |
| `bg` | 否 | 背景键 → 源图；节点用 `bg: 'room'` 引用。输出 **432×514**（cover 裁切） |
| `sprites` | 否 | 立绘：`键 → { name, expr: { 表情: 源图 } }`；节点用 `sp: { l: 'h:smile' }` 引用。输出 **432×514 RGBA**（等比缩放到框内、水平居中、底部对齐、透明底） |
| `cg` | 否 | CG 键 → 源图；输出 **960×540**（16:9，cover 裁切）+ 自动生成 120×68 缩略图 `t/th_<键>.png` |
| `cgGroups` | 否 | CG 图鉴分组：`{ n: 组名, th: 组缩略图（可省，省则用组内第一张 CG 的缩略图）, im: [CG 键…] }` |
| `titleBg` | 否 | 标题页底图 `home.png`；输出 **432×617**（cover）。缺省用深蓝渐变 |
| `logo` | 否 | 标题 LOGO；任意尺寸透明 PNG，等比缩放到 **360×180** 居中。缺省用 `title` 生成一块牌 |
| `icon` | 否 | 应用图标；任意尺寸 PNG，等比缩放到 **192×192** 居中。缺省用 `title` 首字生成 |
| `chapters` | 否 | 章节表 `[{ title, node }]`；写进 `story/index.txt` 的 `chapters`（`start` 为节点在节点流里的下标）。省略时整篇一章「正篇」 |
| `voiceDir` | 否 | 语音目录，默认 `voice` |
| `voices` | 否 | 显式指定「语音 id → 源文件」；不写时按 `voiceDir/<id>.<ogg\|wav\|mp3\|m4a\|flac\|opus\|aac>` 自动找 |
| `story` | 否 | 剧本节点放在单独的 json 文件（路径相对 pack 目录）；与 `nodes` 二选一 |
| `nodes` | 是 | 节点表：`键 → 节点`；也允许写成数组 `[{ "id": "n1", … }]`（没有 `id` 时自动编号 `n1, n2…`） |

> 兼容字段：`subtitle`、`who`（说话人颜色）、`prompt`（选项提示）在新界面里**不显示**（标题页没有副标题行、正文说话人没有分色、选项面板没有提示行），写了也不会报错，只是被忽略。

---

## 2. 节点字段

节点都可不写字段——**不写就沿用上一帧**（背景、CG、立绘槽位保持上一句的样子）。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `text` | string | 台词正文；按对话框宽度自动折行分页（`reader.js` 的 `paginateText`，字号与速度在设置页调） |
| `vo` | string | 覆盖语音 id；`vo: ""` 表示**这一句没有语音**（会停掉上一句）；不写则用节点键作为语音 id |
| `mute` | bool | `true` 时这一句不配音（等价于 `vo: ""`） |
| `who` | string | 说话人；空 / 不写 = 旁白（只显示台词，不显示名字） |
| `bg` | string / null | 背景键（`meta.bg` 的键）；`null` 表示黑屏；不写沿用 |
| `sp` | object | `{ l: 'h:smile', r: null }`；`null` 清空该槽；不写的槽位沿用。槽位：`l / c / r` 半身立绘（432×514），`b / d` 左下 / 右下小图，`i / j` 左上 / 右上头像 |
| `cg` | string / null | 显示 CG（`meta.cg` 的键）；`cg: null` 关闭 CG 回到场景 |
| `fx` | string / object / array | 特效，见下节 |
| `next` | string | 下一节点键；不写时编译成该句之后的 `{t:'e'}` 结局节点（弹结算面板） |
| `kind` | `"choice"` / `"end"` | 选项节点 / 结束节点 |

**选项节点**

```json
{ "kind": "choice", "options": [ { "x": "继续", "g": "n7" }, { "x": "直接结算", "g": "end" } ] }
```

- 选项节点本身不配音、不显示对话框；`options[].x` 是按钮文字，`options[].g` 是目标节点键。
- 选择后进入目标节点；正篇里右滑 / 菜单「快退」可回退到选项界面重选。

**结束节点**

```json
{ "kind": "end", "result": "示例结局" }
```

- 编译成 `{t:'e', x:'示例结局'}`，弹出结算面板；`trueEnd` 取节点流里**第一个** `e` 节点，走到它才算通关（标题页出现「章节」）。

### 特效 `fx`

```json
"fx": "flash"
"fx": { "kind": "shake", "axis": "y", "amplitude": 4, "frameMs": 32 }
"fx": [ "flash", { "kind": "shake", "axis": "xy", "amplitude": 5 } ]
```

| 特效 | 参数 | 默认 | 效果 |
| --- | --- | --- | --- |
| `flash` 闪白 | —（可在 `CFG.fx.flash` 调 `peak / frameMs / frames`） | peak 0.9，45ms/帧，7 帧 ≈ 315ms | 全屏白幕逐帧 `opacity`，盖住 HUD 与正文 |
| `shake` 抖动 | `axis`: `'y' \| 'x' \| 'xy'`；`amplitude`: px；`frameMs`: 每帧毫秒 | `'y'`，4px，32ms，8 帧 = 256ms | 画面层（背景 / 立绘 / CG）整体位移；对话框、HUD、选项、菜单**不跟着抖** |

- 特效是**事件**：演完即归零，不进存档；读档 / 开菜单 / 回退 / 离开页面会 `stop()` 归零。
- 快进时跳过（`CFG.fx.skipDuringFast`）；设置页「画面效果」里可分别关掉闪白与抖动。
- 抖动时画面层比屏幕大一圈（`.scene` 440×522，基址 `-4,-4`，在 432×514 的 `.viewport` 内裁切），不会露黑边。
- 同一节点挂数组时**同时开始**（例如 `["flash", {"kind":"shake"}]` 会一边闪白一边抖）；想先后播放请拆成两个连续节点。

---

## 3. 语音规则

- 语音 id 默认 = **节点键**（`"n4": { "text": "…" }` → `/common/voice/n4.mp3`）；选项节点与结束节点不配音；节点上没有 `vo` 就不念。
- 用 `vo` 覆盖：`{ "text": "…", "vo": "n4_alt" }`；`vo: ""` 或 `mute: true` → 这一句静音，并停掉上一句（不会串音）。
- 源文件可以任意格式（`ogg / wav / mp3 / m4a / flac / opus / aac`），`import_pack.py` 统一转成**单声道 22.05 kHz 24 kbps MP3**；缺失的语音只警告、对应台词静音。
- 自动播放时若 `CFG.voice.autoWait` 开启且正在播语音，会 `voice.waitForEnd` 等语音念完再计停留时间；快进时 `skipDuringFast` 静音。
- 想用 TTS 合成语音（而不是找原声）：先有剧本（`story/index.txt` + chunk，节点带 `vo`），用 `template-app/tools/gen_voice.py`，按说话人在 `VOICES` 里配音色即可（默认 `zh-CN-XiaoxiaoNeural`，示例里 `主角` 用 `zh-CN-YunxiNeural`）；`node tools/export_lines.js` 会列出所有需要配音的 `{id, who, text}`。

---

## 4. 图片处理规则（`import_pack.py` 自动完成）

| 素材 | 输出尺寸 | 处理 |
| --- | --- | --- |
| 背景 `bg` | 432×514 | cover 裁切（等比放大到铺满，居中裁掉多余）；64 色 P 模式 PNG |
| 标题画 `titleBg` | 432×617 | cover；64 色；写 `common/home.png` |
| 立绘 `sprites` | 432×514 RGBA | 等比缩放到框内、水平居中、**底部对齐**到透明画布；64 色带透明（Pillow `FASTOCTREE` 量化 RGBA） |
| CG `cg` | 960×540 | cover；48 色（16:9；正文里按 514 高居中裁切铺满，鉴赏页按 16:9 显示、可放大拖动） |
| 缩略图 | 120×68 | 由 CG 等比缩放；分组指定 `th` 时用 `th` 做 cover |
| LOGO | 360×180 RGBA | 等比缩放到框内居中，64 色带透明 |
| 图标 | 192×192 RGBA | 等比缩放到框内居中，64 色带透明 |

- 源图支持 PNG / JPG / WebP；带透明通道的源图用于背景 / CG / 标题画时会先合成到黑底。
- 输出**一律 PNG 8-bit 调色板**（真机 JPEG 解码不可靠；调色板 PNG 体积小、解码快）。
- 不要自己先把图缩到目标尺寸——`import_pack.py` 会按 cover / contain 规则再处理一次；给足分辨率即可。
- 文件名规则：`bg_<键>.png`、`sp_<键>_<表情>.png`、`cg_<键>.png`、`t/th_<键>.png`、`t/g<i>.png`（分组指定 `th` 时）。

---

## 5. 校验规则（`--dry-run` 也会跑）

**报错（中止导入）**：

- 没有 `nodes` / `story`，或 `start` 不在 `nodes` 里；
- 选项节点没有 `options`，选项缺 `x`，或 `g` 指向不存在的节点；
- 普通节点的 `next` 指向不存在的节点；
- 节点引用了不存在的 `bg` / `cg` / 立绘（`sp` 里的 `角色:表情` 未在 `meta.sprites` 定义）；槽位不在 `l/c/r/b/d/i/j`；
- `fx` 不认识（只允许 `flash` / `shake` 及带 `kind` 的对象）；
- `cgGroups` 引用了不存在的 CG；`chapters[].node` 不存在；`bg / cg / sprites / cgGroups[].th / titleBg / logo / icon` 指向的源文件不存在。

**警告（继续导入）**：

- 普通节点没有 `text`（会当成空台词）；
- 有语音 id 但 `voice/` 里找不到源文件（对应台词静音）；
- 有节点从 `start` 走不到（不可达）；
- 找不到 ffmpeg（语音跳过转码；可设 `FFMPEG` 环境变量或加 `--no-voice`）。

`--no-voice`：不转码语音、保留 `voice/` 里已有的 mp3（适合只改剧本 / 图片时）。

---

## 6. 剧本编译规则（内容包节点 → 分块节点流）

导入时 `compile_story()` 把 `nodes` 按**键的顺序**线性排成节点流，每 128 个节点切一块：

| 内容包节点 | 编译成 | 说明 |
| --- | --- | --- |
| 普通节点 | `{t:'s', n, x, …}` | `n`=who，`x`=text；`bg`/`cg` 写成 `IMG` 下标（关闭为 `-1`）；`cs`=当前所有槽位的累计状态 `[{s:'l', i:IMG下标}]`；`fx` 原样；`vo`=语音 id |
| 选项节点 | `{t:'o', o:[{x, j}]}` | `j`=目标节点在节点流里的下标 |
| 结束节点 | `{t:'e', x:'result'}` | |
| `next` 不是紧邻的下一个节点 | 额外插 `{t:'j', j:下标}` | 跳转 |
| 没有 `next`（或 `next` 悬空） | 额外插 `{t:'e', x:…}` | 当成结局 |

> **注意下标**：因为普通节点后面可能多插一条 `j` 或 `e`，节点流下标**不等于** `nodes` 的键序号；`compile_story` 先按「每个节点占 1 条 + 是否需要额外 j/e」累计出 `pc_of`，再填选项的 `j`、`next` 的 `j` 与 `chapters[].start`。手改或自己写编译器时务必按实际输出条数算。

分块文件 `story/chunk-NNN.txt` 是纯 JSON 数组；`story/index.txt` 形如：

```json
{"ver":1,"title":"导入测试","nodeCount":10,"chunkSize":128,"entry":0,"trueEnd":9,
 "chapters":[{"id":"ch1","title":"正篇","start":0}],
 "chunks":[{"file":"/common/story/chunk-000.txt","start":0,"count":10}]}
```

`game.ux` 还支持 7 页方案原生的 `{t:'c', img, w}`（尾声名单整屏图）、`{t:'f'/'sf'/'cj'}`（条件标志）节点，`import_pack.py` 不生成它们；要写多结局 / 名单可以手改 chunk 文件。

---

## 7. 手改剧本 / 素材（不用内容包）

导入后所有产物都是纯文本或 PNG，可以直接改：

- `story/index.txt`：改 `title`、`chapters`（`start` 为节点流下标）、`trueEnd`；`chunks` 的 `start/count` 要与分块文件对应。
- `story/chunk-NNN.txt`：节点数组，字段见上表；`bg`/`cg`/`cs[].i`/`c` 的 `img` 都是 `assets.js` 里 `IMG` 的下标。
- `common/assets.js`：`export const IMG = [ '/common/img/...', ... ]`（下标从 0 开始）。
- `common/cglist.js`：`export const CGG = [ { n:'组名', th:'/common/img/t/…', u: 解锁判定用的 IMG 下标, im:[IMG 下标…] } ]`。
- `common/voice/<id>.mp3`：文件名就是节点上的 `vo`；`node tools/export_lines.js` 可列出所有需要的 id 与台词，`python tools/gen_voice.py` 重新合成。
- `common/credits.js`：关于页正文，最后一行 `框架版本 v1.0.0 · 模板 v1.0.0` 里的版本号要与 `manifest.json` 的 `versionName` 一致（构建 preflight 会核对）。
- 改完跑 `npm run layout && npm run build`。

---

## 8. 内容包示例（最小可跑）

```
pack/
├── meta.json
├── images/
│   ├── bg/room.png
│   └── cg/c1.png
└── voice/
    ├── 1.ogg
    └── 2.ogg
```

```json
{
  "title": "导入测试",
  "start": "1",
  "bg": { "room": "images/bg/room.png" },
  "cg": { "c1": "images/cg/c1.png" },
  "cgGroups": [ { "n": "第一组", "im": ["c1"] } ],
  "nodes": {
    "1": { "text": "第一句。", "next": "2" },
    "2": { "who": "主角", "bg": "room", "text": "第二句带闪白。", "fx": "flash", "next": "3" },
    "3": { "cg": "c1", "text": "第三句显示 CG。", "next": "4" },
    "4": { "kind": "choice", "options": [ { "x": "好结局", "g": "5" }, { "x": "坏结局", "g": "6" } ] },
    "5": { "cg": null, "text": "好结局。", "next": "end" },
    "6": { "cg": null, "text": "坏结局。", "next": "end" },
    "end": { "kind": "end", "result": "测试结局" }
  }
}
```

这个最小包导入后：`10 个节点 / 1 个分块，18 个素材（PNG/MP3），共 0.09 MB`（含自动生成的缩略图、标题画、logo、图标），版面检查 0 警告，构建出 51 条目的 rpk。

更完整、带立绘 / 多表情 / 抖动 / 无语音句 / 多分组图鉴的示例包见发行包 `release/test-packs/sample-content-pack.zip`（`meta.json` + `images/` + `voice/`），解压后直接 `--pack` 指向它即可。

---

## 9. 已知限制

- 剧本是**节点流 + 跳转**：没有变量、条件分支（`import_pack.py` 不生成 `f/sf/cj` 条件节点）、循环计数。
- 存档只有 6 个手动槽 + 自动存档（`reader.js` 的 `MAX_SLOTS=6`），没有已读文本回顾。
- 立绘槽位固定 7 个（`l/c/r` 半身 + `b/d` 小图 + `i/j` 头像），每个槽位一张图；没有表情差分叠层；没有背景淡入淡出转场。
- 导入不处理图集切分、不处理加密 xp3、不处理带版权的字体文件。
- `subtitle`、`who` 颜色、选项 `prompt` 在新界面不显示。

---

## 10. 导入后自检：`check_story.py`

`import_pack.py --dry-run` 校验的是**内容包**；`check_story.py` 校验的是**编译后的剧本**——能构建、能安装、但一玩就坏的问题大多出在这一层。

```bash
cd template-app
python tools/check_story.py        # 或 npm run check:story
```

**它会查**：

| 类别 | 具体检查 |
| --- | --- |
| 分块 / 下标 | `index.txt` 的 `nodeCount / chunks / start / count` 与实际文件一致；`entry / trueEnd` 合法且 `trueEnd` 是 `e` 节点 |
| 跳转 / 分支 | 选项与 `j` 目标越界或自环；**`j` 跨 > 64 个节点直接落到 `e` 节点**（分支被吞的典型信号）；从入口不可达的死节点 |
| 章节 | 起点越界 / 不递增；**起点近似等距**（按节点数均分的典型信号）；标题重复；**标题与背景图同名** |
| 台词 | 空文本；台词等于命令名（如 `BgEventOff`）；混入 `Assets/`；`//` 开头；残留 `<dash=…>` 等标记；全假名（疑似角色名）；日文假名占比高（未翻译）；纯 ASCII |
| 素材 | `bg / cg / cs` 下标越界或类型不对（背景位放了 CG 等）；`IMG` 指向的文件不存在；`CGG` 的 `im / u / th` 合法；**某个角色的立绘整组未使用**（别名没归一化）；**同一组立绘连续 > 250 个节点且换过背景**（`CharacterOff` 没处理） |
| 说话人 | 带说话人的台词比例 < 35% 时告警（解析失败信号）；说话人字段过长（把台词当人名） |
| 语音 | `voice/` 有文件但 `vo` 全空（语音没接）；`vo` 指向的 mp3 不存在 |

**判据**：`错误 0`；警告逐条确认。占位示例与合成示例包都应当是 `错误 0，警告 0`。错误非 0 时退出码为 1，可直接挂到 CI / `npm run check`。

> 静态检查查不出「说话人安错人」「表情映射错位」这类语义错误；发布前再抽 10~20 句对照原剧本，移植外部引擎时按 `PITFALLS.md` 第 49–57 条逐项过一遍。
