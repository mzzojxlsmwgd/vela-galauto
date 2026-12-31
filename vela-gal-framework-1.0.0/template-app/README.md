# template-app · Vela Gal 模板（7 页通用界面版）

红米手表 6（432×514，Vela 快应用）上的**通用视觉小说工程**：界面与阅读引擎是在个人私下进行的视觉小说移植实验里沉淀出的 7 页方案（标题 / 正篇 / 存档 / 章节 / CG 鉴赏 / 设置 / 关于），并在其上叠加 `../vela-gal-framework` 的**闪白 / 抖动 / 语音**三个能力。

> 本工程不包含任何第三方作品的素材、剧本、角色名、美术或音频资源；示例图片由脚本程序化绘制、示例语音由 TTS 合成、示例文本全部原创。

**本目录不含任何素材**（图片 / 语音 / 图标都已剥离）。构建前二选一：

- 用占位示例：`python tools/gen_assets.py` + `python tools/gen_voice.py`；
- 导入自己的内容包：`python tools/import_pack.py --pack <内容包目录>`。

包名 `com.gal.template`，应用名「Gal 模板」，版本 1.0.0。

---

## 快速开始

```bash
# 依赖：node_modules（npm install，或软链到已有的 aiot-toolkit 2.0.5）
npm run sync            # 把 ../vela-gal-framework/src 同步到 src/framework/
python tools/gen_assets.py    # 9 张占位 PNG + 示例剧本（12 节点 / 1 分块）
python tools/gen_voice.py     # 5 条示例 MP3（edge-tts + ffmpeg）
npm run layout          # 版面自检（r=96 圆角 / 越界 / 禁用写法）
python tools/check_story.py   # 剧本自检（分块 / 下标 / 跳转 / 章节 / 台词 / 素材 / 说话人 / 语音）
npm run build           # 同步 → preflight → 清 build/dist → aiot → rpk 核对
# → dist/com.gal.template.debug.1.0.0.rpk
```

导入内容包（推荐路径）：

```bash
python tools/import_pack.py --pack D:/packs/my_game --dry-run   # 只校验
python tools/import_pack.py --pack D:/packs/my_game             # 裁图 / 转码语音 / 生成分块剧本
python tools/check_story.py                                    # 导入后必跑：错误必须为 0，警告逐条看
npm run layout && npm run build
```

`npm run check` = `sync:check` + `check:story` + `layout` + `build`，一条命令走完全部校验。

`tools/import_pack.py` 的 `meta.json` 字段、节点字段、尺寸规格与校验规则见 `../vela-gal-framework/docs/IMPORT.md`；构建细节与常见问题见 `BUILD.md`，踩坑清单见 `PITFALLS.md`。

## 目录结构

```
template-app/
├── src/
│   ├── manifest.json         包名 / 7 条路由 / features（router storage file prompt brightness audio）/ designWidth 432
│   ├── app.ux
│   ├── framework/            由 sync 安装的框架副本（14 模块 + manifest.json，勿手改）
│   ├── common/
│   │   ├── reader.js         设置 / 存档 / 已读 / 通关（设置与存储模型源自开源项目 galgod-band，另加 3 个开关）
│   │   ├── assets.js         IMG 图片索引表（gen_assets.py / import_pack.py 生成）
│   │   ├── cglist.js         CGG CG 鉴赏分组（同上）
│   │   ├── credits.js        关于页正文（'s' 小节标题 / 'p' 正文 / 'g' 空行）
│   │   ├── story/            index.txt（章节与分块表）+ chunk-*.txt（每块 ≤128 节点）
│   │   ├── home.png logo.png icon.png img/ voice/   ← 素材，由脚本生成或导入，不在发行包里
│   └── pages/
│       ├── index/     标题页：开始阅读 / 继续阅读 / 存档 / 章节（通关后出现）/ CG / 设置 / 关于 / 退出
│       ├── game/      正篇：背景 + 立绘 + CG + 对话框（打字机 / 分页）+ 选项 + HUD 章节条
│       │              + 下滑菜单 + 右滑快退 + 长按 + 自动 / 快进 + 闪白 / 抖动 / 语音 + 结局 + 尾声名单
│       ├── saves/     存档：6 个手动槽 + 自动存档
│       ├── chapters/  章节：读 story/index.txt 的 chapters，未通关时隐藏 need 章节
│       ├── cg/        CG 鉴赏：CGG 分组 → 16:9 查看器（放大 1.0×~3.0×、四向拖动、2 秒无触控隐藏 UI）
│       ├── settings/  设置：字体大小 / 播放速度 / 自动播放速度 / 屏幕常亮 / 长按屏幕 / 画面效果（闪白 / 抖动 / 语音）
│       └── about/     关于页（读 common/credits.js，按 26 字自动折行）
└── tools/
    ├── sync-framework.js     同步 / 核对框架
    ├── build.js              构建包装 + preflight + rpk 核对
    ├── import_pack.py        内容包导入（内容包节点 → 分块节点流）
    ├── gen_assets.py         占位图片 + 示例剧本生成（Pillow）
    ├── gen_voice.py          示例语音合成（edge-tts + ffmpeg）
    ├── export_lines.js       从 story/ 导出需要配音的台词
    ├── check_story.py        剧本自检（纯标准库：分块 / 下标 / 跳转 / 章节 / 台词 / 素材 / 说话人 / 语音）
    ├── check_layout_w6.py    版面自检（r=96）
    └── uxcss.py              版面检查器的 .ux 样式解析
```

## 操作说明（正篇）

| 操作 | 效果 |
| --- | --- |
| 轻触屏幕 | 推进对白 / 翻页 / 选项 |
| **下滑** | 打开阅读菜单：保存进度、读取存档、自动播放、快进、快退、章节、CG、设置、主页、退出 |
| **右滑** | 快退一句 |
| **长按** | 按设置执行：关闭 / 隐藏界面 / 按住快进 |
| 自动播放 | 有语音且 `CFG.voice.autoWait` 开启时，等语音念完再按自动停留时间翻页 |
| 快进 | 快进时跳过闪白 / 抖动 / 语音（`skipDuringFast`） |
| 结局 | 走到 `trueEnd` 记通关并解锁章节；结局页轻触返回标题；尾声名单（`c` 节点）轻触翻页或自动翻 |

## 闪白 / 抖动 / 语音是怎么接进来的

只改了 `pages/game/game.ux` 的几处，其余页面与 `reader.js` 保持原有 7 页方案原样（`reader.js` 只在 `DEFAULT_SETTINGS` / `normalizeSettings` 里加了 `fx / shake / voice` 三个开关）：

- 配置：`defineConfig({ fx: { skipDuringFast: true, flash: { enabled: true }, shake: { enabled: true } }, voice: { dir: '/common/voice/', ext: '.mp3', enabled: true, skipDuringFast: true, autoWait: true, watchdogMs: 15000 } })`。
- 控制器：`onInit` 里 `createFxController({ config, onFlash, onShift })` 与 `createVoiceController({ config, audio: createVelaAudio() })`。
- 剧本节点：`fx`（`'flash'` / `{ kind: 'shake', axis, amplitude, frameMs }` / 数组）与 `vo`（语音 id，对应 `/common/voice/<vo>.mp3`）由 `playSay` 触发；无 `vo` 不念。
- 抖动只位移画面层：`.viewport`（432×514 `overflow: hidden`）内套 `.scene`（440×522，基址 `-4,-4`），`onShift` 写 `fxX = -4 + x`、`fxY = -4 + y`；对话框、HUD、选项、菜单不跟着抖。
- 闪白层：模板末尾 `.fx-flash`（432×514 白色，`opacity` 绑定 `fxOpacity`），盖住 HUD 与正文。
- 设置页「画面效果」三个药丸（闪白 / 抖动 / 语音）读写 `reader.js` 的三个开关，`onShow` / `loadSettings` 时 `applyFxSettings(s)` 同步到控制器。

## 素材与许可

- 占位素材由 `tools/gen_assets.py` 程序化生成、`tools/gen_voice.py` 用 Edge TTS 合成，文本原创；不含任何第三方作品的素材。
- 设置与存储模型、版面自检工具源自开源项目 galgod-band（MIT）；本模板的界面与阅读引擎是在个人私下移植实验基础上整理的 7 页方案。详见 `NOTICE.md`。
- 通过 `import_pack.py` 导入的素材版权归原作者所有，仅限合法授权范围内使用，请勿随包分发。
