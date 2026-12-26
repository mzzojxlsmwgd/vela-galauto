# 编译指南（BUILD）

本文说明如何从发行包里的源码构建出可侧载的 `.rpk`。所有命令默认在**发行包根目录**执行（即同时包含 `vela-gal-framework/`、`gal-framework-debug/`、`template-app/` 的那一层）；如果你是在源码仓库里，把根目录换成 `watchgal/` 即可，目录名一致。

> 发行包**不包含任何图片 / 音频素材**：`src/common/img/`、`src/common/voice/`、`*.png`、`*.mp3` 全部被剥离。构建前必须先用脚本生成占位素材（调试台 / 模板），或用 `import_pack.py` 导入内容包。

---

## 1. 环境要求

| 组件 | 实测版本 | 用途 | 说明 |
| --- | --- | --- | --- |
| 操作系统 | Windows 11 x64 | 构建 | `aiot-toolkit` 在 Windows / macOS / Linux 都有 CLI，但本框架只在 Windows 上实测过 |
| Node.js | v22.23.4 | 构建、框架测试、`export_lines.js` | 需自带 `node --test`（Node 18+） |
| npm | 随 Node | 安装 `aiot-toolkit` | |
| Python | 3.12（**实测环境**） | 素材生成、语音合成、导入、版面检查 | 需要 `Pillow`；合成语音需要 `edge-tts`；**3.13 也可以，但要把依赖装进你用的那个 python** |
| FFmpeg | `ffmpeg-win-x86_64`（imageio-ffmpeg 自带） | 语音转码为 24 kbps MP3 | 找法：环境变量 `FFMPEG` → `PATH` → 默认路径 `C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe`（`gen_voice.py` 与 `import_pack.py` 共用同一套查找逻辑） |
| aiot-toolkit | 2.0.5（`devDependencies`） | 把 Vela 工程打成 rpk | 各工程的 `package.json` 已固定版本 |

安装 Python 依赖：

```bash
python -m pip install pillow edge-tts
```

> 实测机器上系统 `python` 是 3.13 且没装依赖，装了依赖的是 `C:/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe`。下文的 `python` 请替换成**你装了 Pillow / edge-tts 的那个解释器**。

安装 Node 依赖（每个快应用各一次）：

```bash
cd gal-framework-debug && npm install && cd ..
cd template-app        && npm install && cd ..
```

（开发时为了省时间，两个工程的 `node_modules` 是指向 `../galgod-watch6/node_modules` 的软链，发行包里已去掉；`npm install` 会装上同样的 `aiot-toolkit@2.0.5` 与 `@aiot-toolkit/jsc`。）

---

## 2. 发行包目录

```
vela-gal-framework-1.0.0/
├── README.md                 总入口
├── NOTICE.md                 来源、第三方与致谢
├── LICENSE                   MIT
├── vela-gal-framework/       框架本体（零素材、零平台依赖核心层 + Vela 适配层）
│   ├── src/                  config / text / settings / storage / fx / rollback / voice / cg / ui + vela/
│   ├── test/                 46 项 node --test 单元测试
│   ├── tools/
│   │   ├── install.js        把框架装进任意快应用工程
│   │   └── unpack/           解包工具：rpk_unpack.py / rpa_unpack.py / xp3.py / unrpyc/
│   └── docs/                 API.md / BUILD.md / UNPACK.md / IMPORT.md / PITFALLS.md / AI_REPRODUCE.md
├── gal-framework-debug/      调试快应用（7 页：首页/闪白/抖动/回退/语音/CG/鸣谢；素材已剥离）
└── template-app/             通用 gal 模板工程（7 页：标题/正篇/存档/章节/CG 鉴赏/设置/关于，通用 7 页界面 + 闪白/抖动/语音；素材已剥离；含 import_pack.py）
```

---

## 3. 编译顺序总览

```bash
# ① 框架自测（不需要手表、不需要快应用运行时）
cd vela-gal-framework && node --test test/*.test.js && cd ..

# ② 调试台：生成占位素材 → 版面检查 → 构建
cd gal-framework-debug
npm run sync          # 把 ../vela-gal-framework/src 同步到 src/framework/（发行包已同步，可跳过）
python tools/gen_assets.py    # 21 张 PNG（Pillow 程序化生成）
python tools/gen_voice.py     # 5 条 MP3 + src/common/voice_data.js（edge-tts + ffmpeg）
npm run layout        # 版面自检（r=96 圆角 / 越界 / 禁用写法）
npm run build         # 同步 → preflight → 清 build/dist → aiot → rpk 核对
cd ..

# ③ 模板工程（二选一：A 占位示例；B 导入内容包）
cd template-app
# A. 占位示例
python tools/gen_assets.py    # 9 张 PNG + 示例剧本（12 节点 / 1 分块）
python tools/gen_voice.py     # 5 条 MP3（v0..v4）
# B. 导入自己的内容包（详见 IMPORT.md）
# python tools/import_pack.py --pack D:/packs/my_game
npm run layout
npm run build
cd ..
```

产物：

| 工程 | 产物 | 实测大小 | 实测条目（zip 条目数 = 文件 + 目录项） |
| --- | --- | --- | --- |
| `gal-framework-debug` | `dist/com.gal.framework.debug.debug.1.0.0.rpk` | 0.39 MB | 56 条 = 39 文件 + 17 目录（21 PNG + 5 MP3 + 7 页面 JS + app.js / manifest / META-INF 等） |
| `template-app`（占位素材） | `dist/com.gal.template.debug.1.0.0.rpk` | 0.13 MB | 47 条 = 29 文件 + 18 目录（9 PNG + 5 MP3 + 7 页面 JS + 剧本 txt + 清单等） |
| `template-app`（导入示例内容包后） | 同上（包名改为 `com.gal.template.demo` 时为 `com.gal.template.demo.debug.1.0.0.rpk`） | 0.15 MB | 51 条（12 PNG + 6 MP3 + 7 页面 JS + 清单等） |

---

## 4. 框架自测

```bash
cd vela-gal-framework
node --test test/*.test.js     # 46 项，全过
# 或 npm test / npm run check（语法检查 + 测试）
```

覆盖：`defineConfig` 深合并与归一化、`normalizeSettings` 旧存档兼容、闪白/抖动逐帧值与令牌作废、回退栈与 `allowChoice` 两种语义、语音状态机与看门狗、CG 视口几何、整体集成（假时钟 + 内存存储 + 桩音频）。**测试不需要 `@system.*` 模块**，因为核心层不引用任何平台 API。

---

## 5. 把框架装进新工程

```bash
# 在发行包根目录：把框架复制到 <app>/src/framework/ 并写 manifest.json
node vela-gal-framework/tools/install.js template-app
# 或在 vela-gal-framework 目录里：
node tools/install.js ../my-gal-app
```

安装后页面这样引用（路径取决于页面深度，`src/pages/game/game.ux` 是三层）：

```js
import { defineConfig, createFxController } from '../../framework/index.js'
import { createVelaAudio } from '../../framework/vela/audio.js'
```

调试台与模板工程用各自的 `tools/sync-framework.js`（等价于 `install.js --quiet` + 一致性检查）：

```bash
node tools/sync-framework.js           # 同步
node tools/sync-framework.js --check   # 只核对，不一致退出码 1
```

---

## 6. 构建脚本 `tools/build.js` 做了什么

`npm run build` 实际执行 `node tools/build.js`：

1. **同步框架**（调 `sync-framework.js`）。
2. **preflight 静态检查**：`manifest.json` 路由与页面文件一一对应、`features` 含 `system.router/storage/file/prompt/brightness/audio`、`about.ux` 或 `credits.js` 含 `v<versionName>`、`story/index.txt` 与素材清单存在、`export default` 顶层不写字面量、`protected` 无声明冲突等。
3. **收集语音清单**：`node tools/export_lines.js` 得到「需要配音的节点 id」，用于核对 mp3 数量。
4. **清理旧目录**：`rm -rf build dist`（必须；见 PITFALLS 第 21 条）。
5. **调用 `aiot-toolkit`**：`aiot build`（debug 包，无需证书）。
6. **核对 rpk**：
   - 必需条目存在（页面 JS、语音样本、关键素材）；
   - 不应存在的条目（如选项节点的语音 id）；
   - mp3 数量 == 需要配音的句数；PNG/背景/立绘/CG 数量符合预期；
   - 解压指定页面 JS，检查框架标记（`createFxController` / `createRollbackHistory` / `createVoiceController` / `createCgViewport` / `createIdleWatcher` / `normalizeSettings`）确实被打进了 bundle——**框架模块被 webpack 内联，不会单独成为 rpk 条目**。

`template-app/tools/build.js` 与调试台的差异：

- preflight 额外检查 `common/icon.png`、`common/logo.png`、`common/home.png`、`common/assets.js`、`common/cglist.js`、`common/story/index.txt` 是否存在——发行包刚解压时这几项不存在，会直接提示「先跑 npm run assets，或用 tools/import_pack.py 导入内容包」；版本号核对读 `credits.js` 里的 `模板 v<versionName>`；页面固定 7 个（`index / game / saves / chapters / cg / settings / about`）。
- rpk 核对不写死素材数量，按实际条目统计（并打印 `剧本块: N`）；`wantVoice`（剧本里需要配音的句数）来自 `export_lines.js`（读 `story/index.txt` + 各 chunk 的 `vo` 字段），mp3 数量对不上只打 `⚠` 警告（缺的句子会静音），不中止构建。
- 框架标记检查 3 处：`game.js` 的 `createFxController / createVoiceController`，`settings.js` 的 `normalizeSettings`（模板页面的 CG 查看器是页面自带实现，不走框架的 `createCgViewport`）。

退出码 0 且看到 `✔ 完成` 才算成功；任何 `✖` 都会中止并打印原因。

---

## 7. 版面自检

```bash
python tools/check_layout_w6.py
```

- 用 `tools/uxcss.py` 解析每个 `.ux` 的 `<style>`，检查：元素是否超出 432×514、绝对定位元素在圆角 r=96 下是否会被切、`<image>` 是否缺 `object-fit`、`<list-item>` 是否缺 `type="default"`、`line-height` 是否写在 `font-size` 之前等。
- 通过标准：`致命/高 0，圆角警告 0`；末尾的 7 条 `INFO ... r=112 下会被切` 是更圆屏的提示信息，不算失败（r=96 是红米手表 6 的口径）。
- 改了任何 `.ux` 样式后都要重跑；它和构建脚本是独立的。

---

## 8. 安装到手表

1. 用数据线 / 无线调试把 rpk 传到手机或电脑，通过 **Astrobox**（或小米「快应用」调试工具）安装：
   Astrobox →「探索」→「安装快应用」→ 选择 `dist/*.rpk`。
2. `debug` 包自带开发证书，**不需要额外签名**；`npm run release` 也只是文件名不同（见下），真正上架需要小米官方的正式签名流程，不在本框架范围内。
3. 手表上打开「框架调试台」或「Vela Gal 模板」即可。首次启动若提示权限（存储 / 音频），按提示允许。

> 调试台首页 6 张卡片逐页验证；模板工程进入标题页后点「开始阅读」。

---

## 9. 常见构建问题

| 现象 | 原因 | 解决 |
| --- | --- | --- |
| `aiot` 构建在 `afterCompile: Migrate temporary project` 报 `EPERM` | aiot 把工程临时复制到 `../.temp_<工程名>` 再迁移回来，偶发文件占用 | 直接重跑 `npm run build`（实测重跑一次即成功） |
| 构建很慢后超时、或产出旧包 | aiot 的 safe-delete 在 Windows 上删旧 `build/` / `dist/` 会卡住 | `build.js` 已先 `rm -rf build dist`；若你手动跑 `aiot build`，请先自己删掉这两个目录 |
| `ModuleNotFoundError: No module named 'PIL'` / `edge_tts` | 用了没装依赖的 python（本机系统 python 3.13） | 换成装了依赖的解释器，或 `python -m pip install pillow edge-tts` |
| `gen_voice.py` 报找不到 ffmpeg | 默认路径不存在且 `PATH` 里没有 | 设 `FFMPEG=<ffmpeg 可执行文件>`，或改脚本里的 `DEFAULT_FFMPEG` |
| `node tools/export_lines.js` 打印 `MODULE_TYPELESS_PACKAGE_JSON` 警告（仅调试台 / 旧版模板） | `src/common/demo.js` 是 ESM 而 `package.json` 没写 `"type":"module"` | **忽略即可**；不要加 `"type":"module"`，否则 `tools/*.js`（CommonJS）会全部报错。模板工程新版 `export_lines.js` 直接读 `story/*.txt`，没有此警告 |
| 构建报「框架未打进包」 | 页面没有真正 import 框架（被 tree-shake 掉），或 `src/framework/` 没同步 | 先 `node tools/sync-framework.js`，确认页面 `import ... from '../../framework/index.js'` |
| 解压 rpk 发现 `framework/` 目录也在包里 | `sync` 把框架复制进了 `src/framework/`，aiot 把 `src` 下所有 js 都收进包 | 正常现象；运行时用的是 webpack 打进页面 bundle 的那份，`framework/` 只是冗余副本，不影响功能 |
| `npm run layout` 报致命 | 改了样式导致越界 / 圆角遮挡 / 缺 `object-fit` | 按报错里的元素名和坐标改 `.ux`；见 PITFALLS 的圆角与布局条目 |

---

## 10. 素材再生成（可选）

| 工程 | 命令 | 产物 |
| --- | --- | --- |
| 调试台 | `python tools/gen_assets.py` | 21 张 PNG（首页图 / logo / icon / 3 背景 / 3 舞台 / 9 CG / 3 缩略图），约 48 色 FASTOCTREE，总计约 0.2 MB |
| 调试台 | `python tools/gen_voice.py` | 5 条 MP3（`t01..t04, t06`，22.05 kHz 单声道 24 kbps）+ `src/common/voice_data.js` |
| 模板工程 | `python tools/gen_assets.py` | 9 张 PNG（`home.png` 432×617 / `logo.png` 360×180 / `icon.png` 192 / 2 背景 432×514 / 1 立绘 432×514 RGBA / 2 CG 960×540 / 1 缩略图 120×68）+ `assets.js` / `cglist.js` + 示例剧本 12 节点（1 分块） |
| 模板工程 | `python tools/gen_voice.py` | 5 条 MP3（`v0..v4`，22.05 kHz 单声道 24 kbps；无 `voice_data.js`，语音 id 就是节点上的 `vo`） |

`gen_voice.py` 支持只重做指定 id（调试台 `gen_voice.py n2 n3`；模板 `gen_voice.py v0 v1`）；调试台的 `--keep` 只按已有 mp3 重建 `voice_data.js`，不重新联网合成。调试台 / 模板的素材全部由脚本程序化生成或 TTS 合成，不含任何外部作品素材。
