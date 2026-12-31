# Vela Gal Framework 1.0.0 · 发行包

面向 **红米手表 6（432×514，Vela 快应用）** 的可复用视觉小说（galgame）框架发行包：把个人在私下移植实验中沉淀并打磨出的能力——**闪白 / 抖动特效**、**语音（播放 / 等待 / 看门狗）**、**CG 16:9 查看器（放大 / 四向拖动 / 2 秒空闲隐藏 UI）**、回退、设置、存储——抽取成独立框架，并附带一个调试快应用与一个可导入内容的通用模板工程。

> **本发行包不含任何图片 / 音频 / 剧本素材**（`*.png / *.jpg / *.mp3 / *.ogg / *.wav / *.rpk` 已全部剥离），也不包含任何第三方作品的素材、剧本、角色名或美术 / 音频资源。示例素材由脚本程序化生成或 TTS 合成，示例文本原创；构建前按文档生成或导入自己的内容包。

- 版本：v1.0.0（`FRAMEWORK_VERSION` / `package.json`）
- 许可：MIT（见 `LICENSE`）；来源、第三方与致谢见 `NOTICE.md`
- 实测环境：Windows 11 x64 · Node v22.23.4 · aiot-toolkit 2.0.5 · Python 3.12（Pillow 13 / edge-tts）· FFmpeg

---

## 包里有什么

```
vela-gal-framework-1.0.0/
├── README.md              本文件
├── NOTICE.md              来源、第三方与致谢
├── LICENSE                MIT
├── vela-gal-framework/    ① 框架本体（零素材）
│   ├── src/                 核心层（零平台依赖）+ vela/ 适配层
│   ├── test/                46 项 node --test 单元测试
│   ├── tools/install.js     安装到任意快应用工程
│   ├── tools/unpack/        解包：rpk / RPA / rpyc / xp3
│   └── docs/                API · BUILD · UNPACK · IMPORT · PITFALLS · AI_REPRODUCE
├── gal-framework-debug/   ② 调试快应用（7 页，逐项验证框架能力；素材已剥离）
└── template-app/          ③ 通用 gal 模板（7 页，通用界面 + 闪白 / 抖动 / 语音；素材已剥离）
```

| 组件 | 是什么 | 素材状态 |
| --- | --- | --- |
| `vela-gal-framework/` | 可独立使用的框架源码与测试；`node tools/install.js <app>` 装进任何 Vela 快应用 | 本来就不含素材 |
| `gal-framework-debug/` | 「框架调试台」：首页 / 闪白效果 / 抖动选项 / 回退选项 / 语音功能 / CG 鉴赏 / 鸣谢 | 剥离；`tools/gen_assets.py` + `gen_voice.py` 可重新生成 |
| `template-app/` | 通用 gal：**标题 / 正篇 / 存档 / 章节 / CG 鉴赏 / 设置 / 关于**（7 页界面与阅读引擎整理自个人私下移植实验，只叠加闪白 / 抖动 / 语音）；`tools/import_pack.py` 导入内容包 | 剥离；生成占位素材或导入内容包 |

---

## 5 分钟上手

```bash
# 在发行包根目录执行；python 指装了 Pillow / edge-tts 的解释器
# ① 框架自测：46 项全过，不需要手表
cd vela-gal-framework && node --test test/*.test.js && cd ..

# ② 调试台：生成占位素材 → 版面检查 → 构建
cd gal-framework-debug
npm install
python tools/gen_assets.py && python tools/gen_voice.py
python tools/check_layout_w6.py
npm run build            # → dist/com.gal.framework.debug.debug.1.0.0.rpk（约 0.39 MB）
cd ..

# ③ 模板工程：占位示例 或 导入自己的内容包（二选一）
cd template-app
npm install
python tools/gen_assets.py && python tools/gen_voice.py     # 占位示例（9 PNG + 12 节点示例剧本 + 5 MP3）
# python tools/import_pack.py --pack D:/packs/my_game       # 或导入内容包
python tools/check_story.py      # 剧本自检：错误 0、警告 0（导入后必跑）
python tools/check_layout_w6.py
npm run build            # → dist/com.gal.template.debug.1.0.0.rpk（约 0.13 MB）
cd ..
```

安装到手表：用 Astrobox「探索 → 安装快应用」选 `dist/*.rpk`（debug 包自带证书，无需另签）。

---

## 文档索引

所有文档在 `vela-gal-framework/docs/`：

| 文档 | 内容 |
| --- | --- |
| [API.md](vela-gal-framework/docs/API.md) | 逐模块接口：配置、文本、设置、存储、特效、回退、语音、CG 视口、空闲计时 |
| [BUILD.md](vela-gal-framework/docs/BUILD.md) | **如何编译**：环境要求、编译顺序、`build.js` 做了什么、版面检查、安装到手表、常见构建问题 |
| [UNPACK.md](vela-gal-framework/docs/UNPACK.md) | **如何解包**：rpk / Ren'Py `.rpa`（2.0 / 3.0 / 3.2 / 自定义魔数）/ `.rpyc` / KiriKiri `.xp3`，以及解包后怎么归类 |
| [IMPORT.md](vela-gal-framework/docs/IMPORT.md) | **如何导入解包后的内容**：内容包 `meta.json` 字段、节点字段、特效、图片 / 语音规格、校验规则、分块剧本编译、导入后自检 `check_story.py`（§10） |
| [PITFALLS.md](vela-gal-framework/docs/PITFALLS.md) | **踩过的 57 个坑与解决**：Vela 运行时 / 框架行为 / 构建 / 素材 / 解包 / 发布 / 移植现成作品（§7，#49–#57） |
| [AI_REPRODUCE.md](vela-gal-framework/docs/AI_REPRODUCE.md) | **给其他 AI 的可执行复现清单**：逐步命令 + 每步期望输出 + 验收表 + 硬约束 + 移植现成作品的额外规则（§9） |
| [vela-gal-framework/README.md](vela-gal-framework/README.md) | 框架定位、边界、快速上手、配置项速查、Vela 页面约定、测试说明 |

---

## 三条主线（给赶时间的人）

**只想用框架**：读 `vela-gal-framework/README.md` → `node tools/install.js ../your-app` → 页面里 `import { ... } from '../../framework/index.js'`。

**想把一部 gal 搬上手表**：`UNPACK.md` 解包自己的素材（RPA → 图 / 语音 / rpyc 反编译）→ 整理成内容包 → `template-app` 里 `python tools/import_pack.py --pack <目录>` → `python tools/check_story.py`（错误 0、警告 0）→ `npm run layout && npm run build`；移植宴 / Ren'Py / KiriKiri 现成作品前先读 `AI_REPRODUCE.md` §9 与 `PITFALLS.md` #49–#57。

**想让另一个 AI 复现**：直接把它丢进 `AI_REPRODUCE.md`，按第 0–7 节逐条跑，第 7 节是机器可判定的验收表，第 8 节是「违反会直接坏」的硬约束。

---

## 能力一览

| 能力 | 模块 | 默认行为 |
| --- | --- | --- |
| 闪白 | `fx.js` `createFxController` | 7 帧 × 45ms ≈ 315ms，峰值 0.9，全屏白幕逐帧 `opacity`；快进跳过；可关 |
| 抖动 | `fx.js` | 8 帧 × 32ms = 256ms，`axis: y/x/xy`、`amplitude`、`frameMs` 可配；画面层整体位移，文字层不动 |
| 回退 | `rollback.js` `createRollbackHistory` | 栈容量 60；`allowChoice` 控制能否跨过选项回到选项界面；右滑回退；连退 180ms/步 |
| 语音 | `voice.js` `createVoiceController` | 一次一句；无语音句停上一句；快进静音；自动播放 `waitForEnd` + 15s 看门狗；令牌忽略迟到回调 |
| CG 视口 | `cg.js` `createCgViewport` | 16:9 初始 432×243 居中；以屏幕中心为锚点缩放 1.0×~3.0×；放大后四向拖动并夹紧；滑块；`nudge` 方向兜底 |
| 空闲隐藏 UI | `ui.js` `createIdleWatcher` | 2 秒无触控隐藏查看器 UI；按住 / 拖动时顺延 |
| 设置 | `settings.js` / `storage.js` | 字号 14~30、自动停留、常亮、闪白、抖动、语音、跨选项回退；`normalizeSettings` 兼容旧存档；`fast` 不落盘 |
| 文本 | `text.js` | `wrapText` 按标点优先折行、`paginateText` 分页、`autoDelay` 自动停留公式 |
| 存储 / 音频 / 常亮适配 | `vela/*.js` | `@system.storage` / `@system.audio`（单例回调统一挂摘）/ `@system.brightness` |

---

## 模板工程（template-app）说明

- **7 页界面不重做**：`index / game / saves / chapters / cg / settings / about` 七个页面、`common/reader.js`、分块剧本（`story/index.txt` + 每块 ≤128 节点的 `chunk-*.txt`）、`assets.js` / `cglist.js`、CG 16:9 查看器（放大 1.0×~3.0×、四向拖动、2 秒隐藏 UI）——这套界面与阅读引擎是个人在私下移植实验中定下并反复打磨的 7 页方案，模板原样保留，只在其上叠加能力。
- **只叠加三个能力**：`game.ux` 里接 `createFxController`（闪白 / 抖动）与 `createVoiceController`（语音，节点 `vo` 字段 = `/common/voice/<vo>.mp3`）；抖动只位移 `.viewport > .scene` 画面层（440×522，基址 `-4,-4`），对话框 / HUD / 选项 / 菜单不抖；闪白层 `.fx-flash` 在模板末尾盖住 HUD 与正文。
- **设置页**：字体大小 / 播放速度 / 自动播放速度 / 屏幕常亮 / 长按屏幕 / **画面效果（闪白 / 抖动 / 语音）**；`reader.js` 只多了 `fx / shake / voice` 三个设置键。
- **操作**：轻触推进 / 下滑开菜单（保存、读档、自动、快进、快退、章节、CG、设置、主页、退出）/ 右滑快退一句 / 长按按设置执行；通关（走到 `trueEnd`）后标题页出现「章节」。
- **内容包**：`python tools/import_pack.py --pack <目录>` 把 `meta.json` + 图片 + 语音编译成分块剧本与素材；规格见 `IMPORT.md`。示例内容包见仓库 `test-packs/sample-content-pack.zip`（不在本 zip 内）。

---

## 验证状态（诚实声明）

已验证（本机实测）：

- 框架单元测试 46 项全过；三个工程的版面检查 `致命/高 0，圆角警告 0`。
- 调试台从「无素材」状态经 `gen_assets.py` + `gen_voice.py` 构建出 0.39 MB rpk（56 条目 = 39 文件 + 17 目录项：21 PNG / 5 MP3 / 7 页面），框架标记在页面 bundle 内。
- 模板工程从「无素材」状态经占位脚本构建出 0.13 MB rpk（47 条目：9 PNG / 5 MP3 / 7 页面 / 1 剧本块）；导入一个合成内容包（2 背景 / 1 立绘 2 表情 / 2 CG / 6 条多格式语音 / 9 节点）后构建出 0.15 MB rpk（51 条目：12 PNG / 6 MP3 / 7 页面）。
- 剧本自检 `check_story.py`：占位示例与合成内容包均为 `合计：错误 0，警告 0 ✔ 通过`；对一份已知有缺陷的移植包报出 1 个错误（垃圾台词）与 12 条警告（跳转落到结局、章节均分、立绘未使用、带名台词比例过低等）。
- 解包工具：`rpk_unpack.py` 对本包 rpk 实测；`rpa_unpack.py` 对自建合成归档（自定义魔数 `ZiX-12A` 与 RPA-2.0）实测字节一致；`xp3.py` 与 `unrpyc` 需真实归档，发行包不带样本。

**未验证**：所有真机行为（`@system.audio` 播放 24 kbps MP3 与 `onended`、白幕 `opacity`、逐帧位移手感、CG 拖动缩放、空闲隐藏、圆角实机效果、设置生效时机）。首次部署请按 `PITFALLS.md` 第 43 条逐项确认。

---

## 许可与声明

- 框架与文档：MIT，Copyright (c) 2026 mcpotato1123。
- 调试台与模板工程：示例代码与文本原创；示例素材由脚本程序化生成 / TTS 合成，**不含任何第三方作品的素材、剧本、角色名或美术 / 音频资源**。
- 设置与存储模型、版面自检工具参考了开源项目 galgod-band（MIT，版权归原作者所有）；详见 `NOTICE.md`。
- `tools/unpack/unrpyc/`：上游 unrpyc v2.0.3，MIT（文件头保留原版权声明）。
- 通过 `import_pack.py` 导入的素材版权归原作者所有，请只在合法授权范围内使用，不要随包分发。
- 本框架只是把个人在私下移植实验中积累的通用能力（闪白 / 抖动 / 语音 / CG 查看器 / 回退 / 设置 / 存储）整理成可复用的工具；使用者自行对其导入的内容负责。
