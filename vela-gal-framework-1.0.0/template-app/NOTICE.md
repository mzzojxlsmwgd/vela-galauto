# 声明与致谢 / NOTICE

本目录是 `vela-gal-framework` 的通用 gal 模板工程（包名 `com.gal.template`）。**它不包含任何 galgame 素材**：没有游戏背景、CG、立绘、剧本或角色语音；所有示例素材都由本工程脚本自行生成，文本全部原创。

## 一、代码

| 部分 | 来源 | 许可 |
| --- | --- | --- |
| `src/framework/` | `../vela-gal-framework`（由 `tools/sync-framework.js` 复制） | MIT，Copyright (c) 2026 mcpotato1123 |
| `src/pages/*`、`src/common/reader.js`、`src/app.ux`、`src/manifest.json` | 沿用 `blueplanet-watch6`（《海蓝星之梦》红米手表 6 版）最后一次修改的界面与阅读引擎；本工程只加闪白 / 抖动 / 语音的接线与设置开关 | 界面与阅读引擎源自 galgod-band（MIT）及其红米手表 6 适配；仅作个人学习与开发用途 |
| `src/common/credits.js`、`tools/import_pack.py`、`tools/gen_assets.py`、`tools/gen_voice.py`、`tools/export_lines.js`、`tools/build.js`、`tools/sync-framework.js` | 本模板工程原创 | 仅作个人学习与开发用途 |
| `tools/check_layout_w6.py`、`tools/uxcss.py` | 来自 `galgod-watch6` / `blueplanet-watch6` 的版面自检工具（r=96 圆角口径） | 同 galgod-band 的 MIT 协议 |

框架的设计参考了开源项目 **galgod-band**（MIT，版权归原作者所有）及其红米手表 6 移植工程 `galgod-watch6`；本模板不包含 galgod-band 的素材，也不包含《海蓝星之梦》的任何素材。

## 二、示例图片（程序化生成）

- 生成脚本：`tools/gen_assets.py`（Python + Pillow），不读取任何外部图片或作品素材。
- 产物：`src/common/home.png`（432×617 标题画）、`logo.png`（360×180 RGBA）、`icon.png`（192×192 RGBA）、`img/bg/000.png` 与 `001.png`（432×514）、`img/sp/000.png`（432×514 RGBA 半身占位）、`img/cg/000.png` 与 `001.png`（960×540）、`img/t/g0.png`（120×68 缩略图），共 9 张 PNG；同时生成 `assets.js`、`cglist.js` 与示例剧本 `story/index.txt` + `story/chunk-000.txt`（12 节点：旁白 / 闪白 / 抖动 + 语音 / CG / 选项 / 两个结局）。
- 画面内容为抽象渐变与自拟标题「Gal 模板」；生成时使用系统自带字体渲染为位图，**成品中只包含位图，不包含任何字体文件**。

## 三、示例语音（TTS 合成）

- 生成脚本：`tools/gen_voice.py`，使用 **Microsoft Edge TTS**（`edge-tts`）合成，音色 `zh-CN-XiaoxiaoNeural`（旁白）与 `zh-CN-YunxiNeural`（主角），再用 FFmpeg 转码为单声道 22.05 kHz、24 kbps MP3。
- 产物：`src/common/voice/v0.mp3` ~ `v4.mp3` 共 5 条（对应示例剧本里带 `vo` 的 5 句台词）。
- 语音文案全部是原创示例句，不含任何 gal 台词、角色名或作品内容；仅用于本机验证语音播放 / 停止 / 等待逻辑，不发布、不再分发。

## 四、工具

| 名称 | 用途 | 说明 |
| --- | --- | --- |
| Vela 快应用 / aiot-toolkit 2.0.5 | 运行时与构建 | 归小米及其权利人所有；本工程只在开发期调用其 CLI |
| Python Pillow | 生成占位图片 / 处理导入素材 | HPND / PIL 许可 |
| edge-tts | 调用 Edge TTS 合成示例语音 | 开发期工具，不随包分发；合成音频的使用受 Microsoft 服务条款约束 |
| FFmpeg | 语音转码 | LGPL / GPL（取决于构建）；开发期工具，不随包分发 |

## 五、致谢

- **galgod-band** 与 `galgod-watch6`：432×514 版面适配、`reader.js` 设置与存储模型、版面自检工具的基础。
- **blueplanet-watch6（《海蓝星之梦》红米手表 6 版）**：本模板的界面与阅读引擎原型——7 页结构、分块剧本、CG 16:9 查看器与放大拖动、2 秒无触控隐藏 UI、圆角安全边距。
- **wintertree-watch6（《冬日树》红米手表 6 版）**：闪白 / 抖动特效事件与快进跳过。
- **tinyshadows-watch6（《小小的身影》红米手表 6 版）**：语音播放、无语音句停上一句、自动播放等待与看门狗。
- 感谢在真机测试中反馈圆角遮挡、CG 卡顿与语音问题的朋友们。
