# 给另一个 AI 的复现提示词

把下面整段复制给另一个能执行命令的 AI（需要 Node 18+、Python 3 + Pillow / edge-tts、FFmpeg、可联网装 npm 包）：

---

你是一个要**复现一个红米手表 6（432×514，Vela 快应用）galgame 框架与模板**的工程师。仓库：`https://github.com/mzzojxlsmwgd/vela-galauto`（如果你拿到的仓库名不同，以实际为准）。

请严格按下面步骤做，**不要自由发挥、不要改页面布局或文案**，遇到失败先看 `vela-gal-framework-1.0.0/vela-gal-framework/docs/PITFALLS.md` 对应条目再决定：

1. `git clone` 仓库并 `cd` 进去；确认 `vela-gal-framework-1.0.0/MANIFEST.sha256` 用 `sha256sum -c MANIFEST.sha256` 全部 OK，且 `vela-gal-framework-1.0.0/` 里没有任何 `*.png / *.jpg / *.mp3 / *.ogg / *.wav / *.rpk`。
2. 通读 `vela-gal-framework-1.0.0/vela-gal-framework/docs/AI_REPRODUCE.md`（这是你的主清单），再浏览 `docs/BUILD.md`、`docs/IMPORT.md`、`docs/PITFALLS.md`。
3. 按 `AI_REPRODUCE.md` 第 0–6 节依次执行：
   - 第 0 节：确认 `node -v` ≥ 18、`python -c "import PIL, edge_tts"`、`ffmpeg` 可用（没有就设 `FFMPEG` 环境变量；`python` 要换成装了依赖的那个解释器）。
   - 第 2 节：`cd vela-gal-framework-1.0.0/vela-gal-framework && node --test test/*.test.js`，期望 46 pass / 0 fail。
   - 第 3 节：构建 `gal-framework-debug`（期望 0.39 MB / 56 条目 / 21 PNG / 5 MP3 / 7 页面）。
   - 第 4 节：构建 `template-app` 占位版（`gen_assets.py` → 9 PNG + 12 节点示例剧本；`gen_voice.py` → 5 条 MP3 `v0..v4`；`check_layout_w6.py` 7 页 0 警告；`build.js` 期望 0.13 MB / 47 条目 / 9 PNG / 5 MP3 / 7 页面 / 1 剧本块 / `✔ 完成`）。
   - 第 5 节：按其中脚本生成合成内容包 `/c/tmp/pack_test`（或你系统的等价路径），跑 `import_pack.py --dry-run` 与正式导入，期望 `10 个节点 / 1 个分块，18 个素材（PNG/MP3），共 0.09 MB`，`chunk-000.txt` 末尾是 `…好结局 vo7 → {"t":"j","j":9} → 坏结局 vo8 → {"t":"e","x":"测试结局"}`（选项 `j` 不能指向自己）；再 `check_layout_w6.py` + `build.js`，期望 0.15 MB / 51 条目 / 12 PNG / 6 MP3 / 7 页面。
   - 第 6 节：解包工具自检（`rpk_unpack.py list/cat/extract`、`rpa_unpack.py` 对自建归档 list/verify/extract 字节一致）。
4. 若需要从零做一部新的 gal，读 `skill/vela-gal-template/SKILL.md`（复用模板、内容包字段、分块剧本格式、闪白/抖动/语音的 5 处接线点、构建与交付检查）。
5. 完成后按 `AI_REPRODUCE.md` 第 7 节总验收表逐项给出「通过 / 失败 + 实际输出」，并附上：
   - 每个工程的 rpk 体积、条目数、PNG/MP3/页面/剧本块统计；
   - 遇到的所有报错与你的解决办法（如果 PITFALLS 里没有，请单独列出）；
   - 明确说明「真机行为未验证」的边界（见 PITFALLS #43）。

硬约束（违反会直接坏）：不要给任何 `package.json` 加 `"type": "module"`；不要手改 `src/framework/`（用 `sync-framework.js` / `install.js`）；构建前必须清 `build/` 与 `dist/`；用装了 Pillow / edge-tts 的 Python；不要往仓库里提交任何 png / mp3 / rpk 素材；不要重新设计模板 UI（界面原样沿用模板的 7 页方案）；不要引入任何第三方作品的素材、剧本、角色名或美术 / 音频资源。
