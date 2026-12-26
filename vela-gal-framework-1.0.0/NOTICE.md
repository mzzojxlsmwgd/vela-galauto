# 来源与致谢 / NOTICE

本发行包（`vela-gal-framework-1.0.0/`）**不含任何第三方作品的素材**：没有游戏背景、立绘、CG、剧本、角色名、角色语音或字体文件；所有示例图片由脚本程序化生成、示例语音由 TTS 合成、示例文本原创。包内只有代码、脚本与文档。框架能力来自个人在私下进行的视觉小说移植实验中沉淀、打磨并重新划界的实现。

## 一、代码来源

| 部分 | 来源 | 许可 |
| --- | --- | --- |
| `vela-gal-framework/src/`（核心层 + Vela 适配层）、`test/`、`tools/install.js`、`docs/`、`README.md` | 原创；能力整理自个人私下移植实验，重新划界为「核心层零平台依赖 + Vela 适配层」 | MIT，Copyright (c) 2026 mcpotato1123 |
| `vela-gal-framework/tools/unpack/rpa_unpack.py`、`rpk_unpack.py`、`xp3.py` | 原创（只读归档，安全反序列化，路径保护） | MIT（同框架） |
| `vela-gal-framework/tools/unpack/unrpyc/` | 上游 [unrpyc](https://github.com/CensoredUsername/unrpyc) **v2.0.3**（`unrpyc.py`、`deobfuscate.py`、`decompiler/` 原样收录） | MIT，Copyright (c) 2012-2024 Yuri K. Schlesner, CensoredUsername, Jackmcbarn（各文件头保留原声明） |
| `gal-framework-debug/`（7 页调试快应用） | 原创 | 代码 MIT；示例文本原创；示例素材由脚本生成（见下） |
| `template-app/`（7 页通用模板 + `import_pack.py`） | 7 页界面与阅读引擎（`pages/*`、`common/reader.js`、`app.ux`）整理自个人私下移植实验中定下的方案；闪白 / 抖动 / 语音的接线、设置开关、导入脚本与文档为本工程新写 | 设置与存储模型源自 galgod-band（MIT）；仅作个人学习与开发用途 |
| `tools/check_layout_w6.py`、`tools/uxcss.py`（两个示例工程内各一份） | 版面自检工具（r=96 圆角口径），源自 galgod-band 生态的 `galgod-watch6` | 同 galgod-band 的 MIT 协议 |

**能力来源**（框架是把个人私下移植实验中反复打磨的引擎能力抽取、重新划界后的独立版本，不包含任何原作品的素材或名称）：

| 能力方向 | 内容 |
| --- | --- |
| CG 查看器方向 | CG 16:9 查看器几何：1.0×~3.0× 以屏幕中心为锚点缩放、四向拖动夹紧、放大滑块、2 秒无触控隐藏 UI、方向滑动兜底、圆角安全边距约定 |
| 画面特效方向 | 闪白 / 抖动特效事件（帧序列、峰值、帧长、方向）、设置项开关与快进跳过、快进档位循环 |
| 语音方向 | 语音适配：`@system.audio` 单例包装、换句停上一句、无语音句停上一句、快进静音、自动播放等语音结束 + 看门狗、页面销毁摘回调 |
| 版面与存储方向 | 432×514 的版面适配经验、`reader.js` 的设置与存储模型、文本换行分页思路、构建校验工具（`check_layout_w6.py` / `uxcss.py`）；参考开源项目 galgod-band 及其适配工程 `galgod-watch6`（MIT） |

## 二、示例素材（不在发行包内，由脚本生成）

| 工程 | 脚本 | 产物 | 说明 |
| --- | --- | --- | --- |
| `gal-framework-debug` | `tools/gen_assets.py`（Pillow） | 21 张 PNG：首页图 / logo / icon、3 背景 432×514、3 舞台图、9 张 CG 960×540、3 张缩略图 120×68 | 抽象几何 / 渐变 / 网格 + 自拟标题「框架调试台」；48 色 FASTOCTREE；不读取任何外部图片 |
| `gal-framework-debug` | `tools/gen_voice.py`（Edge TTS + FFmpeg） | 5 条 MP3（`t01..t04, t06`，22.05 kHz 单声道 24 kbps）+ `voice_data.js` | 音色 `zh-CN-XiaoyiNeural`（小汐）/ `zh-CN-YunxiNeural`（云希）；文案为原创测试句 |
| `template-app` | `tools/gen_assets.py`（Pillow） | 9 张 PNG（`home.png` 432×617 / `logo.png` 360×180 / `icon.png` 192 / 2 背景 432×514 / 1 立绘 432×514 RGBA / 2 CG 960×540 / 1 缩略图 120×68）+ `assets.js` / `cglist.js` + 示例剧本 12 节点（1 分块） | 占位图，文案为原创演示句；剧本演示旁白 / 闪白 / 抖动 + 语音 / CG / 选项 / 两个结局 |
| `template-app` | `tools/gen_voice.py`（Edge TTS + FFmpeg） | 5 条 MP3（`v0..v4`） | 旁白 `zh-CN-XiaoxiaoNeural`、主角 `zh-CN-YunxiNeural`；无 `voice_data.js`，语音 id 即节点上的 `vo` |

- 图片生成时用 Windows 自带字体（微软雅黑 / Segoe UI）渲染为位图，成品只含位图，不包含字体文件。
- 示例图片、示例语音、示例剧本全部为程序生成 / TTS 合成 / 原创文本，不含任何第三方作品的素材、角色名、台词或美术 / 音频资源。
- TTS 合成音频的使用受 Microsoft 服务条款约束；这里只作框架示例，不对外分发音频文件。

## 三、第三方工具

| 名称 | 用途 | 许可 / 说明 |
| --- | --- | --- |
| **galgod-band** | 开源视觉小说引擎；框架的若干设计（设置项命名、换行分页、版面坐标）参考了它及其红米手表 6 适配工程 | MIT，版权归原作者所有（见其仓库 LICENSE）；本发行包**不包含** galgod-band 的源码或素材 |
| **Vela 快应用 / aiot-toolkit 2.0.5** | 应用运行时与构建工具（`devDependencies`） | 归小米 / 其各自权利人所有；只在开发期调用 CLI，不随包分发 |
| **Node.js** | 构建、测试（`node --test`）、`export_lines.js` | Node.js 许可；仅开发期 |
| **Python 3 + Pillow** | 图片生成 / 导入裁切量化、版面检查 | Pillow：HPND / PIL 许可；仅开发期 |
| **edge-tts** | 调用 Microsoft Edge TTS 合成示例语音 | 开发期工具，不随包分发 |
| **FFmpeg** | 语音转码为单声道 22.05 kHz 24 kbps MP3 | LGPL / GPL（取决于构建）；开发期工具，不随包分发 |
| **unrpyc v2.0.3** | Ren'Py `.rpyc` 反编译（已收录在 `tools/unpack/unrpyc/`） | MIT，版权归原作者所有 |

框架与两个示例工程没有运行时 npm 依赖；`devDependencies` 只有 `aiot-toolkit` 与 `@aiot-toolkit/jsc`。

## 四、导入内容与版权

- `template-app/tools/import_pack.py` 只做格式转换（裁切 / 缩放 / 量化 / 转码 / 编译成分块剧本 `story/index.txt` + `chunk-*.txt`、`assets.js`、`cglist.js`），不改变素材的版权归属。
- 通过解包工具从其它作品取得的图片、语音、剧本，其版权归原作品作者所有；请只在合法授权范围内用于个人学习与测试，**不要随任何发行包分发**。
- 本发行包自身不包含任何此类内容；框架与模板仅提供通用能力，使用者自行对其导入的内容负责。

## 五、致谢

- 感谢 galgod-band 的作者与社区，以及 `galgod-watch6` 适配工程打下的版面与工具基础。
- 感谢个人私下移植实验过程中积累的经验，以及真机测试中反馈圆角遮挡、CG 卡顿、语音串音等问题的朋友们——框架里的「圆角 r≈96 安全边距」「叶子节点白幕」「无语音句停上一句」「看门狗」都是这些实践的产物。
