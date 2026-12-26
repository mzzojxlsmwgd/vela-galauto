# 声明与致谢 / NOTICE

本目录是 `vela-gal-framework` 的调试快应用（「框架调试台」，包名 `com.gal.framework.debug`）。**它不包含任何第三方作品的素材**：没有游戏背景、CG、立绘、剧本、角色名或角色语音；所有测试素材都由本工程脚本自行生成，文本全部原创。

## 一、代码

| 部分 | 来源 | 许可 |
| --- | --- | --- |
| `src/framework/` | `../vela-gal-framework`（由 `tools/sync-framework.js` 复制） | MIT，Copyright (c) 2026 mcpotato1123 |
| `src/pages/`、`src/common/demo.js`、`src/app.ux`、`src/manifest.json` | 本调试应用原创 | 仅作个人测试，不发布、不传播、不用于商业用途 |
| `tools/build.js`、`tools/sync-framework.js`、`tools/gen_assets.py`、`tools/gen_voice.py` | 本调试应用原创 | 同上 |
| `tools/check_layout_w6.py`、`tools/uxcss.py` | 版面自检工具（r=96 圆角口径），源自 galgod-band 生态的 `galgod-watch6` | 同 galgod-band 的 MIT 协议 |

框架的设计参考了开源项目 **galgod-band**（MIT，版权归原作者所有）及其红米手表 6 适配工程 `galgod-watch6`；本调试应用不包含 galgod-band 的源码或素材，也不包含任何第三方作品的素材或名称。

## 二、测试图片（程序化生成）

- 生成脚本：`tools/gen_assets.py`（Python + Pillow），不读取任何外部图片或作品素材。
- 产物：`src/common/home.png`、`logo.png`、`icon.png`、`img/bg/*.png`（3 张 432×514）、`img/stage/*.png`（2 张 352×164 + 1 张 120×140 RGBA）、`img/cg/cg0..8.png`（9 张 960×540）、`img/t/g0..2.png`（3 张 120×68 缩略图），共 21 张 PNG，48 色 FASTOCTREE 压缩。
- 画面内容为抽象几何 / 渐变 / 网格与自拟标题「框架调试台」，CG 上的编号水印用于确认翻页与拖动。
- 生成时使用 Windows 自带字体（微软雅黑 / Segoe UI）渲染为位图；**成品中只包含位图，不包含任何字体文件**。若要重新生成，请在装有这些字体的 Windows 机器上运行 `python tools/gen_assets.py`。

## 三、测试语音（TTS 合成）

- 生成脚本：`tools/gen_voice.py`，使用 **Microsoft Edge TTS**（`edge-tts`）合成，音色 `zh-CN-XiaoyiNeural`（小汐）与 `zh-CN-YunxiNeural`（云希），再用 FFmpeg 转码为单声道 22.05 kHz、24 kbps MP3。
- 产物：`src/common/voice/t01.mp3`、`t02.mp3`、`t03.mp3`、`t04.mp3`、`t06.mp3` 共 5 条；`src/common/voice_data.js` 由脚本自动生成（含编号、说话人、文案、时长与自动演示顺序）。`t05` 是无语音句（`vo: ''`），不生成文件。
- 语音文案全部是原创测试句（欢迎语、自动播放、换声对比、连续点击、无语音句），不含任何第三方作品的台词、角色名或剧情内容。
- 语音仅用于本机验证框架的播放 / 停止 / 等待 / 看门狗逻辑，不发布、不再分发。

## 四、工具

| 名称 | 用途 | 说明 |
| --- | --- | --- |
| Vela 快应用 / aiot-toolkit 2.0.5 | 运行时与构建 | 归小米及其权利人所有；本工程只在开发期调用其 CLI |
| Python Pillow | 生成测试图片 | HPND / PIL 许可 |
| edge-tts | 调用 Edge TTS 合成语音 | 开发期工具，不随包分发；合成音频的使用受 Microsoft 服务条款约束，本工程仅作个人测试 |
| FFmpeg | 语音转码 | LGPL / GPL（取决于构建）；开发期工具，不随包分发 |

## 五、致谢与来源说明

- **galgod-band** 与 `galgod-watch6`：432×514 版面适配、`reader.js` 设置与存储模型、版面自检工具的基础（MIT）。
- **个人私下移植实验**：CG 16:9 查看器（放大 1.0×~3.0×、四向拖动、2 秒无触控隐藏 UI、圆角安全边距）、闪白 / 抖动特效事件与快进跳过、语音播放 / 无语音句停上一句 / 自动播放等待与看门狗，都是在个人私下进行的视觉小说移植实验中逐步打磨出来的能力，抽取整理为 `vela-gal-framework` 后按 MIT 协议发布；不包含任何原作品的素材或名称。
- 感谢在真机测试中反馈圆角遮挡、CG 卡顿与语音问题的朋友们。
