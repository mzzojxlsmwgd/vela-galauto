# 可测试包（test-packs）

这里放的是**已经编好的 debug 包**，可以直接侧载到手表上试。它们不属于框架发行包本体——`../vela-gal-framework-1.0.0/` 与 `.zip` 仍然保持零素材；本目录的 rpk 都是用发行包里的脚本现生成素材、现编译出来的样例产物。

> 环境：红米手表 6（432×514，Vela 快应用）。全部为 debug 包，侧载不需要证书。

## 一、文件清单

| 文件 | 包名 | 应用名 | 体积 | 页面 | 内容 |
| --- | --- | --- | --- | --- | --- |
| `com.gal.framework.debug.debug.1.0.0.rpk` | `com.gal.framework.debug` | 框架调试台 | 0.39 MB | 7 | 21 PNG + 5 MP3；闪白 / 抖动 / 回退 / 语音 / CG / 鸣谢 六个专项页 |
| `com.gal.template.debug.1.0.0.rpk` | `com.gal.template` | Gal 模板 | 0.13 MB | 7 | 9 PNG + 5 MP3；占位素材 + 模板自带示例剧本（12 节点 / 1 分块） |
| `com.gal.template.demo.debug.1.0.0.rpk` | `com.gal.template.demo` | Gal 模板演示 | 0.15 MB | 7 | 12 PNG + 6 MP3；导入了 `sample-content-pack.zip`（2 背景 / 1 立绘 2 表情 / 2 CG / 6 条语音 / 9 节点 → 10 条节点流） |
| `sample-content-pack.zip` | — | — | 155 KB | — | 给 `template-app/tools/import_pack.py` 用的示例内容包（`meta.json` + `images/` + `voice/`） |

三个包名互不相同，可以同时装在手表上，互不覆盖。

安装：Astrobox →「探索」→「安装快应用」→ 选 rpk 文件。

## 二、每个包怎么测

### 1. 框架调试台 `com.gal.framework.debug`

入口页 6 个卡片，逐项验证框架能力：

| 页 | 测什么 |
| --- | --- |
| 闪白 | 开关切换；三种预设（时长/峰值透明度）；「立即播放」；连续触发；快进中是否跳过 |
| 抖动 | 方向（x / y / xy）；幅度；节奏（帧间隔）；播放中重播是否从零重新开始；关闭后是否完全不动 |
| 回退 | 容量 3 / 5 / 10 条；前进若干句后点「回退」或**从左往右滑**；跨选项回退开关；到最早一句的提示 |
| 语音 | 5 条 TTS（晓晓 / 云扬 / 小汐 / 云希）；播放中切句是否停旧播新；静音；自动等待开关；快进时跳过；15 秒看门狗 |
| CG | 9 张 16:9 CG；点按缩放 2.5×；拖动平移（边界不露黑）；滑条缩放；左右滑翻页；**2 秒无操作隐藏全部 UI**，点一下再出现；双指/点按退出 |
| 鸣谢 | 来源、第三方、声明、版本号 |

另外在任意页看圆角：标题（左上）、返回键（右上）不应被切。

### 2. Gal 模板 `com.gal.template`

7 页完整流程（标题 / 正篇 / 存档 / 章节 / CG 鉴赏 / 设置 / 关于），界面与阅读引擎沿用《海蓝星之梦》红米手表 6 版最后一次修改，只叠加了闪白 / 抖动 / 语音。占位素材是纯色渐变图，语音为 5 条 TTS：

- **标题页**：开始阅读 / 继续阅读 / 存档 / 章节（通关后才出现）/ CG / 设置 / 关于 / 退出；`home.png` 标题画 + `logo.png`
- **正篇**：轻触推进对白 / 翻页；打字机；**下滑**呼出菜单（继续阅读、保存进度、读取存档、自动播放、快进、下一章 / 快退、章节、CG、设置、主页、退出）；**右滑**快退一句；**长按**按设置执行（隐藏界面 / 按住快进 / 关闭）；HUD 章节条
- **示例剧本**：第 1 句旁白 → 第 2 句**闪白** → 第 3 句主角**抖动 + 语音**（左侧立绘）→ 第 4 句显示 **CG**（16:9 居中裁切）→ 第 5 句切背景 → 第 6 句**选项**（好结局 / 坏结局）→ 结局句 → 结算面板
- **设置**：字体大小、播放速度、自动播放速度、屏幕常亮、长按屏幕、**画面效果（闪白 / 抖动 / 语音）**；改完返回正篇应立即生效
- **存档**：6 个手动槽 + 自动存档
- **CG 鉴赏**：分组列表 → 16:9 查看器（放大 1.0×~3.0×、四向拖动、滑块、2 秒无触控隐藏 UI）；未解锁组给出提示
- **关于**：滚动列表（`common/credits.js`）

### 3. Gal 模板演示 `com.gal.template.demo`

内容包导入后的效果，重点测**导入管线**（模板界面同上）：

- 第 1 句旁白（无说话人）→ 第 2 句**闪白** → 第 3 句**抖动（xy 双轴）+ 立绘 + 语音** → 第 4 句**显示 CG** → 第 5 句**无语音**（`vo: ""`）并切背景 / 换 CG / 撤立绘 → 第 6 句**选项**
- 两个分支分别到「测试结局」结算面板
- 6 条语音来自 `voice/` 里的 `mp3 / wav / ogg` 三种源格式，导入时统一转成 22.05 kHz 单声道 24 kbps MP3
- 图片来自 `jpg / png` 混合，导入时统一缩放并量化为 64 色 PNG（立绘保留透明通道，432×514）
- 标题画（432×617）、图标、logo（360×180）、标题底图也由内容包覆盖

## 三、怎么复现这三个包

以下命令都在 `../vela-gal-framework-1.0.0/` 的**干净副本**里跑（发行包不带素材，先跑生成脚本）。

### 调试台

```bash
cd gal-framework-debug
# 链接本机 node_modules（aiot-toolkit 2.0.5），已链接可跳过
ln -s "<你的路径>/node_modules" node_modules
python tools/gen_assets.py        # 21 PNG，约 205 KB
python tools/gen_voice.py         # 5 MP3，约 83 KB（需 edge-tts + FFmpeg）
python tools/check_layout_w6.py   # 版面检查
node tools/build.js               # → dist/com.gal.framework.debug.debug.1.0.0.rpk
```

### 模板占位版

```bash
cd template-app
python tools/gen_assets.py        # 9 PNG + 示例剧本（12 节点 / 1 分块）
python tools/gen_voice.py         # 5 MP3（v0..v4）
node tools/build.js               # → dist/com.gal.template.debug.1.0.0.rpk（47 条目，0.13 MB）
```

### 模板演示版（导入内容包）

```bash
cd template-app
python tools/import_pack.py --pack <解压后的 sample-content-pack 目录>
# 可选：改包名，避免和占位版冲突（演示包就是这么做的）
#   src/manifest.json 里 "package": "com.gal.template.demo"、"name": "Gal 模板演示"
python tools/check_layout_w6.py
node tools/build.js               # → dist/com.gal.template.demo.debug.1.0.0.rpk（51 条目，0.15 MB）
```

`sample-content-pack.zip` 解压后即 `meta.json` + `images/` + `voice/`，可直接作为 `--pack` 的目录参数。想换自己的内容，照 `docs/IMPORT.md` 写一份 `meta.json` 即可。

> 演示版是从占位版工程直接导入的，所以 `dist/` 里会同时留着上一次的 `com.gal.template.debug.1.0.0.rpk`（`build.js` 每次会先清 `dist/`，只会保留本次产物）。要回到占位版：删掉 `src/common/img`、`src/common/voice` 后重跑 `gen_assets.py` + `gen_voice.py`，并把 `manifest.json` 的包名 / 应用名改回 `com.gal.template` / `Gal 模板`。

## 四、注意

- 这三个包只做了静态校验（版面 0 警告、rpk 条目与框架标记核对通过），**真机行为仍需实测**；待确认项见 `../vela-gal-framework-1.0.0/vela-gal-framework/docs/PITFALLS.md` 最后一条（#43）。
- 构建偶尔会碰到 aiot 的 `Migrate temporary project EPERM`；重跑 `node tools/build.js` 即可，产物以 `dist/*.rpk` 为准。
- 不要把本目录的 rpk 加进 `vela-gal-framework-1.0.0.zip`；那是零素材的框架发行包。
