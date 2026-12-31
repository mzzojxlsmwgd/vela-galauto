# Vela Gal Framework · 红米手表 6 galgame 框架

面向 **红米手表 6（432×514，Vela 快应用）** 的可复用视觉小说（galgame）框架与模板：把个人在私下移植实验中沉淀并打磨出的能力——**闪白 / 抖动特效**、**语音（播放 / 等待 / 看门狗）**、**CG 16:9 查看器**、回退、设置、存储——抽取成独立框架，配一套定稿的 7 页通用界面模板与内容包导入管线。

> 发行包 `vela-gal-framework-1.0.0/` **不含任何游戏素材**（无 `*.png / *.jpg / *.mp3 / *.ogg / *.wav / *.rpk`），也**不包含任何第三方作品的素材、剧本、角色名或美术 / 音频资源**。示例素材由脚本程序化生成或 TTS 合成，示例文本原创；构建前按文档生成或导入自己的内容包。
> 仓库里的 `test-packs/` 是另外编好的 4 个 debug 测试包（3 个 `.rpk` + `sample-content-pack.zip`，素材全为程序生成 / TTS），方便直接侧载到手表试玩，不属于发行包本体。

## 仓库结构

```
.
├── AI_PROMPT.md                              给另一个 AI 的复现提示词（直接复制粘贴）
├── skill/vela-gal-template/SKILL.md           可复用 Skill：用这套模板做一部 gal 的完整流程
├── test-packs/                               预编译测试包（3 个 debug rpk + sample-content-pack.zip + 说明）
└── vela-gal-framework-1.0.0/                 发行包（零素材，MIT）
    ├── README.md                             总入口：包里有什么、5 分钟上手、能力一览、验证状态
    ├── NOTICE.md / LICENSE / MANIFEST.sha256
    ├── vela-gal-framework/                   ① 框架本体：src/ + test/（46 项 node --test）+ tools/ + docs/
    │   └── docs/                             AI_REPRODUCE · BUILD · UNPACK · IMPORT · PITFALLS · API
    ├── gal-framework-debug/                  ② 调试快应用（7 页，逐项验证框架能力）
    └── template-app/                         ③ 通用 gal 模板（7 页通用界面 + 闪白/抖动/语音 + import_pack.py + check_story.py）
```

## 快速开始

```bash
# 在 vela-gal-framework-1.0.0/ 下执行；python 指装了 Pillow / edge-tts 的解释器
sha256sum -c MANIFEST.sha256 2>&1 | grep -v ': OK$'   # 期望：无输出

# ① 框架自测：46 项全过，不需要手表
cd vela-gal-framework && node --test test/*.test.js && cd ..

# ② 模板工程：占位示例（9 PNG + 12 节点示例剧本 + 5 MP3）→ 版面检查 → 构建
cd template-app
npm install
python tools/gen_assets.py && python tools/gen_voice.py
python tools/check_story.py           # 剧本自检：期望「合计：错误 0，警告 0 ✔ 通过」
python tools/check_layout_w6.py       # 7 页：致命/高 0，圆角警告 0
npm run build                         # → dist/com.gal.template.debug.1.0.0.rpk（0.13 MB / 47 条目）
cd ..

# ③ 或导入自己的内容包（详见 vela-gal-framework/docs/IMPORT.md 与 §10 导入后自检）
# cd template-app && python tools/import_pack.py --pack D:/packs/my_game
# python tools/check_story.py && npm run layout && npm run build
```

## 让另一个 AI 复现

把 [`AI_PROMPT.md`](AI_PROMPT.md) 的全文丢给另一个 AI（能执行命令的 Agent），它会按 `vela-gal-framework/docs/AI_REPRODUCE.md` 逐条执行并用验收表回报。验收基线：

| 项 | 通过标准 |
| --- | --- |
| 框架单测 | 46 tests / 46 pass / 0 fail |
| 模板占位版构建 | 0.13 MB，47 条目（9 PNG / 5 MP3 / 7 页面 / 1 剧本块），`✔ 完成` |
| 模板导入示例内容包 | 10 节点 / 1 分块、18 素材 0.09 MB；构建 0.15 MB / 51 条目（12 PNG / 6 MP3 / 7 页面） |
| 剧本自检 `check_story.py` | 占位版与合成内容包均为 `合计：错误 0，警告 0 ✔ 通过`；移植现成作品时「长距离跳结局 / 章节近似等距 / 标题像背景名 / 带名台词 < 35% / 整组立绘未使用 / 立绘长期不清空」必须为 0 |
| 版面检查 | 所有页面 `致命/高 0，圆角警告 0` |
| 发行包零素材 | `vela-gal-framework-1.0.0/` 下 `find` 不到任何 png/jpg/mp3/ogg/wav/rpk |

> `test-packs/` 里的 rpk 可直接侧载（Astrobox →「探索」→「安装快应用」）；也可按 `AI_REPRODUCE.md` 第 3–5 节从零重建。

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [vela-gal-framework-1.0.0/README.md](vela-gal-framework-1.0.0/README.md) | 发行包总入口 |
| [docs/AI_REPRODUCE.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/AI_REPRODUCE.md) | 给 AI 的可执行复现清单（逐步命令 + 期望输出 + 验收表 + 硬约束） |
| [docs/BUILD.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/BUILD.md) | 如何编译：环境、顺序、`build.js` 做了什么、版面检查、安装到手表 |
| [docs/IMPORT.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/IMPORT.md) | 内容包 `meta.json` / 节点 / 特效 / 图片语音规格 / 校验 / 分块剧本编译 / 导入后自检 `check_story.py`（§10） |
| [docs/UNPACK.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/UNPACK.md) | 如何解包：rpk / RPA / rpyc / xp3 |
| [docs/PITFALLS.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/PITFALLS.md) | 57 个踩过的坑与解决（§7 #49–#57 专讲移植现成作品：转换器、标签跳转、说话人、立绘、章节、标题图、语音） |
| [docs/API.md](vela-gal-framework-1.0.0/vela-gal-framework/docs/API.md) | 逐模块接口 |
| [skill/vela-gal-template/SKILL.md](skill/vela-gal-template/SKILL.md) | 用模板新建一部 gal 的 Skill（可放到 `~/.workbuddy-ai/skills/vela-gal-template/SKILL.md`） |

## 许可

- 框架与文档：MIT，Copyright (c) 2026 mcpotato1123（见 `vela-gal-framework-1.0.0/LICENSE`）。
- 模板的 7 页界面与阅读引擎、闪白 / 抖动 / 语音等能力均整理自个人私下的视觉小说移植实验；设置与存储模型、版面自检工具参考了开源项目 galgod-band（MIT）。来源与致谢见 `vela-gal-framework-1.0.0/NOTICE.md`。
- 通过 `import_pack.py` 导入的素材版权归原作者所有，请只在合法授权范围内使用。
