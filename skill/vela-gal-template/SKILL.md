---
name: vela-gal-template
description: >
  用红米手表 6（432×514）7 页通用界面模板 + vela-gal-framework（闪白 / 抖动 / 语音）做一部 galgame 快应用（.rpk）。
  触发词：做一部 gal、galgame 模板、红米手表 6 视觉小说、import_pack、
  内容包导入、分块剧本、story/index.txt、闪白、抖动、语音、vela-gal-framework、Gal 模板。
  涵盖：模板工程复用、内容包格式、剧本编译、构建与版面自检、踩坑与硬约束。
agent_created: true
---

# 用 7 页通用界面模板做一部红米手表 6 galgame（Vela 快应用）

## 何时用

用户要在红米手表 6（432×514，Vela 快应用）上**做 / 移植一部 gal**，且希望：
- 界面与阅读引擎**原样沿用模板里定稿的 7 页方案**（标题 / 正篇 / 存档 / 章节 / CG 鉴赏 / 设置 / 关于，不重新设计 UI）；
- 叠加 **闪白 / 抖动 / 语音** 三个能力（来自 `vela-gal-framework`）；
- 把流程做成可复现、可重复使用的模板。

> 用户明确要求「原本什么样就什么样」「不要再做其他没必要的修改」时，**只做接线与内容导入，不改页面布局、文案、交互、不加新页面**。

## 资产位置（工作区 `C:/Users/Administrator/WorkBuddy AI/watchgal/`）

| 路径 | 是什么 |
| --- | --- |
| `vela-gal-framework/` | 框架源码（核心层零平台依赖 + `src/vela/` 适配层 + 46 项 `node --test` + `tools/install.js` + `tools/unpack/` + `docs/`） |
| `template-app/` | **主模板**：7 页通用界面 + 闪白 / 抖动 / 语音 + `tools/import_pack.py` 等（不含素材） |
| `release/vela-gal-framework-1.0.0/` | 发行包（框架 + 调试台 + 模板，零素材，含 `MANIFEST.sha256`） |
| `release/test-packs/` | 编好的测试 rpk + `sample-content-pack.zip` |
| `vela-gal-framework/docs/` | `IMPORT.md`（内容包规范）、`BUILD.md`、`PITFALLS.md`、`AI_REPRODUCE.md`、`API.md`、`UNPACK.md` |

环境：
- Python 用装了 Pillow + edge-tts 的解释器：`/c/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe`（系统 `python3` 是 3.13，没装依赖）。
- FFmpeg：环境变量 `FFMPEG` → `PATH` → 默认 `C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe`。
- Node 22；`template-app/node_modules` 可用 `npm install`（`aiot-toolkit@2.0.5`）或软链到已有依赖的工程。

---

## 一、新建一部 gal（复制模板）

```bash
cd "/c/Users/Administrator/WorkBuddy AI/watchgal"
cp -r template-app my-gal && cd my-gal
rm -rf build dist node_modules src/common/img src/common/voice src/common/home.png src/common/logo.png src/common/icon.png
npm install                                            # 或软链到已有 aiot-toolkit 的 node_modules
node ../vela-gal-framework/tools/install.js .          # 或把 sync-framework.js 里的 fw 路径改成 ../vela-gal-framework
```

必改 3 处（`package.json` 的 `name` 随意）：

1. `src/manifest.json`：`package`（如 `com.mygame.gal`）、`name`（应用名）、`icon` 保持 `/common/icon.png`；**7 条路由与 6 个 features（router/storage/file/prompt/brightness/audio）不要动**。
2. `src/common/credits.js`：`ABOUT_SUB` 与 `CREDITS` 文案；最后一行保留 `框架版本 v1.0.0 · 模板 v<versionName>`（构建 preflight 会核对 `模板 v` + `manifest.versionName`）。
3. `src/common/story/` 与 `src/common/assets.js`、`cglist.js`、`img/`、`voice/`、`home/logo/icon.png` —— 由下面两种方式之一生成。

## 二、内容来源（二选一）

### A. 占位示例（先跑通）

```bash
$PY tools/gen_assets.py     # 9 PNG + 示例剧本（12 节点 / 1 分块）
$PY tools/gen_voice.py      # 5 MP3（v0..v4，TTS）
```

### B. 导入自己的内容包（推荐）

内容包目录：`meta.json` + `images/` + `voice/<id>.*`（ogg/wav/mp3/m4a/flac/opus/aac）。

```bash
$PY tools/import_pack.py --pack D:/packs/my_game --dry-run   # 只校验
$PY tools/import_pack.py --pack D:/packs/my_game             # 裁图 / 转码 / 编译分块剧本
$PY tools/check_story.py                                     # 导入后必跑：错误 0
```

`meta.json` 关键字段（完整说明见 `vela-gal-framework/docs/IMPORT.md`）：

```json
{
  "title": "作品名", "start": "n1",
  "bg": { "room": "images/bg/room.png" },
  "sprites": { "h": { "name": "主角", "expr": { "normal": "images/sp/h0.png" } } },
  "cg": { "c1": "images/cg/c1.png" },
  "cgGroups": [ { "n": "第一组", "im": ["c1"] } ],
  "titleBg": "images/title.jpg", "logo": "images/logo.png", "icon": "images/icon.png",
  "chapters": [ { "title": "序章", "node": "n1" } ],
  "nodes": { "n1": { "text": "…", "next": "n2" } }
}
```

节点字段：`text` / `who` / `vo`（语音 id）/ `mute` / `bg`（`null`=黑屏）/ `cg`（`null`=关）/ `sp`（槽位 `l c r b d i j`，值 `'h:smile'` 或 `null` 清空，累计生效）/ `fx` / `next` / `kind:"choice" + options:[{x,g}]` / `kind:"end" + result`。

`fx`：`"flash"`、`{ "kind": "shake", "axis": "y|x|xy", "amplitude": 4, "frameMs": 32 }`、或数组（**同时开始**，想先后就拆两句）。
语音：节点 `vo` 就是 `/common/voice/<vo>.mp3`；不写 `vo` 不念；`vo:""` 或 `mute:true` 静音并停上一句。

导入产物（`import_pack.py` 自动生成，旧素材先清空）：
- `src/common/story/index.txt`（`title / nodeCount / entry / trueEnd / chapters / chunks`）+ `chunk-NNN.txt`（≤128 节点/块）
- `src/common/assets.js`（`IMG` 下标表）、`src/common/cglist.js`（`CGG` 分组 `{n,th,u,im}`）
- `img/bg/*.png` 432×514、`img/sp/*.png` 432×514 RGBA、`img/cg/*.png` 960×540、`img/t/*.png` 120×68
- `home.png` 432×617、`logo.png` 360×180、`icon.png` 192×192、`voice/*.mp3`（22.05 kHz 单声道 24 kbps）

导入后自检：`$PY tools/check_story.py`（**错误必须为 0**；占位示例与合成内容包应为 `合计：错误 0，警告 0 ✔ 通过`），再 `cat src/common/story/index.txt`、`cat src/common/story/chunk-000.txt`（选项 `j` / 跳转 `j` 必须指向真实节点下标，不能指向自己，也不能默认落到结局）。检查项说明见 `vela-gal-framework/docs/IMPORT.md` §10。

## 三、剧本格式（分块节点流）

`chunk-*.txt` 是 JSON 数组，节点类型：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| `s` | `n` 说话人、`x` 文本、`bg`/`cg`（IMG 下标，`-1`=关）、`cs:[{s:槽位,i:IMG下标}]`、`tint`、`img`、`w`、`fx`、`vo` | 对白；`cs` 是当前所有槽位状态 |
| `o` | `o:[{x,j}]` | 选项；`j` 节点下标 |
| `e` | `x` 结局名 | 结算；第一个 `e` 是 `trueEnd` |
| `j` | `j` | 跳转 |
| `c` | `img`、`w` | 尾声名单整屏图（手写才用） |
| `f`/`sf`/`cj` | 标志条件 | 手写才用，`import_pack.py` 不生成 |

**编译下标**：`compile_story()` 先累计 `pc_of`（普通节点 1 条 + 需要额外 `j`/`e` 时 +1），再填选项 `j`、`next` 的 `j`、`chapters[].start`。不要用 `nodes` 的键序号当下标。

## 四、闪白 / 抖动 / 语音接在哪（template-app 已接好，新工程照抄）

`src/pages/game/game.ux` 只改 5 处：

1. import：`defineConfig, createFxController, createVoiceController`（`../../framework/index.js`）+ `createVelaAudio`（`../../framework/vela/audio.js`）。
2. `const CFG = defineConfig({ fx: { skipDuringFast: true, flash: { enabled: true }, shake: { enabled: true } }, voice: { dir: '/common/voice/', ext: '.mp3', enabled: true, skipDuringFast: true, autoWait: true, watchdogMs: 15000 } })`。
3. `onInit`：`this.fx = createFxController({ config: CFG, onFlash: (show, opacity) => { this.fxShow = show; this.fxOpacity = opacity }, onShift: (x, y) => { this.fxX = -4 + x; this.fxY = -4 + y } })`；`this.voice = createVoiceController({ config: CFG, audio: createVelaAudio() })`；`protected` 加 `fxShow:false, fxOpacity:0, fxX:0, fxY:0`。
4. `playSay`：`this.playFx(node.fx)`（数组逐项 `fx.play(kind, { fast })`）+ `this.voice.play(node.vo ? String(node.vo) : '', { fast: !!this.settings.fast })`；`scheduleAuto` 里 `if (CFG.voice.autoWait && this.voice.isActive()) this.voice.waitForEnd(fire); else fire()`。
5. 离开 / 打断：`onHide` → `voice.stop('hide'); fx.stop()`；`onDestroy` → `voice.destroy(); fx.stop()`；开菜单 / 回退 / 切结局 / 开快进时也 `stop()`。

模板层（`<template>`）：背景 / 立绘 / CG 包进 `.viewport`（432×514 `overflow: hidden`）> `.scene`（440×522，基址 `left/top: -4`，`style="left: {{fxX}}px; top: {{fxY}}px;"`）；立绘 / 机器人 / 头像坐标各 `+4` 抵消基址；末尾加 `<div class="fx-flash" if="{{fxShow}}" style="opacity: {{fxOpacity}};" onclick="onTap" onswipe="blockSwipe"></div>`。

设置开关：`src/common/reader.js` 的 `DEFAULT_SETTINGS` 加 `fx: true, shake: true, voice: true`，`normalizeSettings` 兜底布尔；`game.ux` 的 `applyFxSettings(s)` 调 `fx.setEnabled('flash'|'shake')` / `voice.setEnabled`（`onShow` / `loadSettings` 时调）；`settings.ux` 的「画面效果」三药丸切换这三个键并保存。

## 五、校验与构建

```bash
$PY tools/check_story.py        # 必须：错误 0；占位/合成包警告 0（警告逐条看，别当噪音）
$PY tools/check_layout_w6.py    # 必须：致命/高 0，圆角警告 0（7 页）
rm -rf build dist && node tools/build.js
# 验收：dist/<package>.debug.<version>.rpk；打印 体积/条目/PNG/MP3/页面: 7/BG/立绘/CG/剧本块；框架标记在包内；✔ 完成
# 或一条命令：npm run check（sync:check + check:story + layout + build）
```

占位版基线：0.13 MB / 47 条目（9 PNG、5 MP3、7 页面、1 剧本块）。导入示例内容包后：0.15 MB / 51 条目（12 PNG、6 MP3、7 页面）。

## 六、踩坑速查（完整 57 条见 `vela-gal-framework/docs/PITFALLS.md`；第 49–57 条专讲移植现成作品）

1. **不要**给 `package.json` 加 `"type": "module"`（`tools/*.js` 是 CommonJS）。
2. 构建前**必须**清 `build` / `dist`；aiot 的 `Migrate temporary project EPERM` 重跑即可。
3. 用装了 Pillow / edge-tts 的 python；ffmpeg 用 `FFMPEG` 指定。
4. `protected` 只放 `null/''/0/false`，对象数组在 `onInit` 赋值；`<list-item type="default">`；`<image>` 带 `object-fit`；不用 CSS animation/transform。
5. 圆角按 r=96 内缩（标题 `left 60`、关闭 `328,32`、正文横向 `40..392`）；改 `.ux` 后必跑 `check_layout_w6.py`。
6. 抖动只位移画面层（`.scene` 440×522 / -4），对话框 / HUD / 选项不抖；背景 / 立绘 / CG 比屏幕大一圈，不露黑边。
7. 闪白层放模板最末尾（盖住 HUD 与正文），必须挂 `onclick` 与 `onswipe="blockSwipe"`，否则会吃掉 / 截断手势。
8. `compile_story` 下标按输出条数累计，不能按键序号（否则选项 / 跳转 / 章节起点错位、死循环）。
9. `check_layout_w6.py` 的 `parse_template` 对 `image/input/slider` 闭标签不能弹栈（否则外层 `.viewport` 被提前弹出、裁切失效、误报越界）。
10. 框架模块被 webpack 内联，rpk 里没有独立 `framework/*.js` 是正常的；构建用页面 JS 里的标记核对（`game.js` 的 `createFxController / createVoiceController`，`settings.js` 的 `normalizeSettings`）。
11. 真机行为（`@system.audio`、白幕 opacity、逐帧位移、CG 拖动、空闲隐藏、圆角）**未实测**，对外要诚实说明。
12. 导入素材版权归原作者；示例素材必须程序化生成 / TTS 自拟文案；发行包不得含 PNG/MP3/RPK，也不得包含任何第三方作品的素材、剧本、角色名或美术 / 音频资源。
13. **移植现成作品（宴 / Utage、Ren'Py、KiriKiri 等）先读 `AI_REPRODUCE.md` §9 与 `PITFALLS.md` #49–#57**：优先结构化解析（宴的 `AdvCommand`），不要 `walk_strings()` 拍平后猜字段边界；每个 `Jump` / 选项目标标签找不到就抛错，禁止默认落到结局；标签前的 `//` 注释与标签后紧跟的 `Jump` 都要处理；章节用真实标签，禁止均分节点、禁止用背景名当标题；说话人以语音文件名为真值（`01_xxx` → 角色表），别名归一化（平假名 `ねこ` → 片假名 `ネコ`），处理 `CharacterOff` / `[角色, <Off>]`，缺译文跳过不要造垃圾台词；语音要么全量接入并核对文件，要么明说无语音；标题图 / `logo.png`（文字别触边）/ `home.png` / 关于页版本号都要肉眼检查。
14. `check_story.py` 的 5 类警告在移植现成作品时必须为 0：长距离跳结局、章节近似等距 / 标题像背景名、带名台词 < 35%、整组立绘未使用、立绘长期不清空。别只看「构建成功」，构建成功但玩起来全坏正是典型翻车方式。
15. 交付时如实说明「没接的能力」（语音、大立绘、视频过场等）与「只做了静态校验、真机未验证」。

## 七、交付前检查

- [ ] `check_story.py` 错误 0（占位/合成包警告 0；移植包 5 类警告 0），`check_layout_w6.py` 7 页 `致命/高 0，圆角警告 0`
- [ ] `node tools/build.js` → `✔ 完成`，页面 7、剧本块 ≥1、框架标记在包内
- [ ] 若走内容包：`index.txt` 的 `entry / trueEnd / chapters.start` 与 `chunk` 实际下标一致，无自环 `j`
- [ ] 移植现成作品：人工抽查开头 5 句、每个选项的两三条分支、结局前 10 句；标题页截图看 logo
- [ ] `credits.js` 版本行与 `manifest.versionName` 一致
- [ ] 没有改动模板原版页面布局 / 文案（除非用户明确要求）
- [ ] 发行目录零二进制素材；`MANIFEST.sha256` 用 `sha256sum -c` 全过
