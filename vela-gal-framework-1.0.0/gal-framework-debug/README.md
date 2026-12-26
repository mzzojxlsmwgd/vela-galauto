# 框架调试台 · gal-framework-debug

`vela-gal-framework` 的**独立调试快应用**（红米手表 6 / 432×514 / Vela）。它不依赖任何 galgame 工程，也不含任何 gal 素材：图片全部程序化生成，语音全部由 TTS 合成，文本全部原创。每个测试页只做一件事——把框架的一项能力摆出来，方便逐项验证、对比参数、看状态。

- 包名：`com.gal.framework.debug`，版本 1.0.0，调试应用名「框架调试台」
- 7 个页面：首页 / 闪白效果 / 抖动选项 / 回退选项 / 语音功能 / CG 鉴赏 / 鸣谢
- 产物：`dist/com.gal.framework.debug.debug.1.0.0.rpk`（约 0.39 MB，56 条目：21 PNG + 5 MP3 + 7 页面 JS + 清单等）

> 本工程只通过 `node tools/sync-framework.js` 从 `../vela-gal-framework` 更新 `src/framework/`，**不要手改** `src/framework/` 里的文件。

---

## 1. 快速开始

```bash
cd gal-framework-debug

# 依赖：node_modules 是指向 ../galgod-watch6/node_modules 的软链（aiot-toolkit 2.0.5）
# 若没有软链：npm install

npm run sync          # 把 ../vela-gal-framework/src 同步到 src/framework/
npm run sync:check    # 只核对是否与框架源码一致
npm run layout        # 版面自检（圆角 r=96 / 越界 / 禁用写法）
npm run build         # 同步 → 构建前检查 → 清理 build/dist → aiot build → rpk 内容核对
npm run check         # sync:check + layout + build
```

- `npm run build` 实际调用 `tools/build.js`：先 `rm -rf build dist`（本机 aiot 的 safe-delete 删旧目录会卡超时、产出旧包），再调 `aiot-toolkit`，最后解析 rpk 中央目录核对条目与框架标记。
- 真机：`dist/` 里的 debug rpk 可直接侧载（例如 Astrobox：探索 → 安装快应用 → 选 rpk），不需要签名证书。
- 重新生成素材（可选）：

```bash
npm run assets        # python tools/gen_assets.py → 21 张 PNG（Pillow）
npm run voice         # python tools/gen_voice.py  → 5 条 MP3 + src/common/voice_data.js（edge-tts + ffmpeg）
```

`gen_voice.py` 默认找 `FFMPEG` 环境变量 → PATH → `C:/tmp/ffdl/.../ffmpeg-win-x86_64-v9.0.2.exe`；`--keep` 只重建 `voice_data.js`。

## 2. 目录结构

```
gal-framework-debug/
├── src/
│   ├── manifest.json         包名 / features（router storage prompt audio brightness）/ 7 条路由 / designWidth 432
│   ├── app.ux                应用入口
│   ├── framework/            由 sync 安装的框架副本（14 模块 + manifest.json）
│   ├── common/
│   │   ├── demo.js           闪白预设 / 抖动档位 / 回退演示剧本 / CG 分组 / 首页入口表
│   │   ├── voice_data.js     由 gen_voice.py 生成：VCLIPS（6 条）+ VOICE_AUTO_ORDER
│   │   ├── home.png logo.png icon.png
│   │   ├── img/bg/           rb_night / rb_cocoa / rb_coffee（432×514）
│   │   ├── img/stage/        flash_stage / shake_bg（352×164）、shake_sp（120×140 RGBA）
│   │   ├── img/cg/           cg0..cg8（960×540，16:9）
│   │   ├── img/t/            g0..g2（120×68 缩略图）
│   │   └── voice/            t01..t04, t06.mp3（22.05 kHz 单声道 24 kbps）
│   └── pages/
│       ├── index/   首页：6 张入口卡片
│       ├── flash/   闪白效果
│       ├── shake/   抖动选项
│       ├── rollback/回退选项
│       ├── voice/   语音功能
│       ├── cg/      CG 鉴赏
│       └── credits/ 鸣谢
├── tools/
│   ├── sync-framework.js     同步 / 核对框架
│   ├── build.js              构建包装 + 构建前检查 + rpk 核对
│   ├── gen_assets.py         程序化生成全部测试图片
│   ├── gen_voice.py          TTS 合成 + 转码 + 生成 voice_data.js
│   ├── check_layout_w6.py    版面自检（r=96 圆角 / r=112 提示）
│   └── uxcss.py              版面检查器的 .ux 样式解析
├── README.md / NOTICE.md / .gitignore
└── package.json
```

## 3. 页面与验证条目

首页 6 张卡片，每页右上角「返回」。下面每页按「控件 → 操作 → 预期」列出，可直接当验收清单用。

### 3.1 闪白效果（`pages/flash`）

对应接口：`createFxController({ config, onFlash })` → `fx.play('flash', { fast })`、`fx.setEnabled('flash', on)`、`fx.setSkipDuringFast(on)`、`fx.setFlashOptions({ peak, frameMs, frames })`。

界面：舞台示例图（352×164）+ 四行控件 + 两行提示 + 两个按钮；白幕 `.fx-flash` 是最后渲染的全屏叶子节点（`if="{{fxShow}}"` + `opacity: {{fxOpacity}}`，挂 `onclick` 以免闪的 300ms 里点击被吃掉）。

| 验证项 | 操作 | 预期 |
| --- | --- | --- |
| 默认播放 | 点「播放闪白」 | 全屏白幕 0 → 0.45 → 0.9 → 0.45 → 0.12 → 0 逐帧变化后消失，约 315ms；提示行「已播放」+1、「上次 315ms」 |
| 开关拦截 | 闪白切「关」→ 点「播放闪白」 | 画面不闪；提示行「跳过」+1（`fx.play` 返回 `false`） |
| 快进跳过 | 闪白「开」、快进时跳过「开」、模拟快进「开」→ 播放 | 不闪，「跳过」+1 |
| 快进不跳过 | 快进时跳过切「关」、模拟快进「开」→ 播放 | 照常闪；说明拦截只看 `skipDuringFast` |
| 预设对比 | 预设切「短促」→ 播放；再切「柔和」→ 播放 | 短促：峰值 0.9、7 帧 × 28ms ≈ 196ms，更快更硬；柔和：峰值 0.55，白幕最高只到 0.55，更柔；提示行随预设更新 |
| 连播 | 点「连播 3 次」 | 三次闪白间隔 520ms（不重叠），「已播放」+3 |
| 白幕期间点击 | 闪白播放中立即点屏幕 | 白幕挂有 `onclick`，不报错、不穿透到下层按钮 |

### 3.2 抖动选项（`pages/shake`）

对应接口：`createFxController({ config, onShift })` → `fx.play('shake', { fast })`、`fx.setShakeOptions({ axis, amplitude, frameMs })`。

界面：舞台里背景与「小机器人」立绘都按 `onShift(x, y)` 偏移（`bgLeft/bgTop`、`spLeft = 216 + x`、`spTop = 12 + y`），舞台左上角的标签「文字层不抖」保持不动。

| 验证项 | 操作 | 预期 |
| --- | --- | --- |
| 默认播放 | 点「播放抖动」 | 舞台内容整体纵向抖一下（位移 0 → 4 → 3 → 0 → -3 → -4 → -1 → 0），8 帧 × 32ms = 256ms；文字标签不动；提示「已播放」+1、「上次 256ms」 |
| 开关拦截 | 抖动切「关」→ 播放 | 不动；「跳过」+1 |
| 方向对比 | 方向切「横向」/「双向」→ 播放 | 横向：左右晃；双向：x、y 同时偏移（左上 ↔ 右下） |
| 幅度对比 | 幅度 2px / 4px / 6px → 播放 | 摆动幅度逐级增大，提示行同步「幅度 Xpx」 |
| 节奏对比 | 节奏 快 24ms / 标准 32ms / 慢 48ms → 播放 | 总时长 192ms / 256ms / 384ms，提示行同步；快进跳过对抖动同样生效（框架层共用 `skipDuringFast`，本页固定传 `fast:false`，只看开关） |
| 连播 | 点「连播 3 次」 | 三次抖动间隔 420ms（最慢 384ms 也不重叠） |

### 3.3 回退选项（`pages/rollback`）

对应接口：`createRollbackHistory({ config })` → `record / rewind / rewindMany / blockedReason / setLimit / setAllowChoice / labels`，`readDir(e)` 读右滑方向。

演示剧本（`common/demo.js` 的 `RB_NODES`，原创文本）：`L1 → L2 → C1`（选项：热可可→分支 A `A1→A2→A3`，冰美式→分支 B `B1→B2→B3`）`→ END`；背景随分支切换（夜蓝 / 可可棕 / 咖啡棕），回退时背景与台词一起还原。

界面：顶部 `hud`（「回退栈 n/limit · 允许跨选项：开/关」）、分支标签（A 粉 / B 青 / 默认灰蓝）与步数（「当前 Lx · 栈 n/limit」或「选择中 · 尚未写入分支」）、对白/选项卡片（选项界面显示提示语 + 两个选项；对白界面显示说话人 + 台词 + 「历史栈（旧 → 新）：L1 › L2 › …」）、选项面板（跨选项回退 关/开；历史容量 3 / 5 / 10 条）、`msg` 一行说明、底部四个按钮（下一句 / 回退 / 连退 / 重开）。右滑（`direction === 'right'`）等同点「回退」。

| 验证项 | 操作 | 预期 |
| --- | --- | --- |
| 正常回退 | 连点「下一句」两次到 L2 → 点「回退」 | 回到 L1，背景/台词/标签一起还原；`msg`「已回退到 L1（背景与台词一起还原）」；栈显示 1/10 |
| 栈底边界 | 在 L1 点「回退」 | 不回退；`msg`「已经是最早的一句了。」（`blockedReason === 'empty'`） |
| 跨选项回退 · 开 | 保持「跨选项回退：开」→ 选「热可可」进入 A1 → 点「回退」 | 回到**选项界面 C1**，`msg`「已回到选项界面：可以重新选择另一条分支。」；此时可选「冰美式」走 B 线 |
| 跨选项回退 · 关 | 切「跨选项回退：关」→ 重开 → 选「热可可」到 A1 → 点「回退」 | 停在 A1 不退；`msg`「已到选项边界：关闭「跨选项回退」时，做出选择后不能退回选项前。」（`blockedReason === 'choice'`） |
| 选项界面未选时可退 | 上一步状态下在 C1 界面点「回退」 | 可退回 L2（栈顶是 `kind: 'choice'`，不算跨选项） |
| 历史容量 3 | 容量切「3」→ 重开 → L1→L2→C1→选热可可→A1→A2→A3 | 栈只保留最近 3 条（A1›A2›A3）；一路回退到 A1 后再点回退 → 提示已到最早（`empty`），**退不回选项前**；容量 5 / 10 时同样操作可退回 C1 |
| 连退 | 推进到 A3 后点「连退」 | 每 180ms 退一步；被选项边界（关跨选项时）或栈底挡住自动停；`onHide/onDestroy` 也会停 |
| 右滑回退 | 在对白界面**从左向右滑** | 等同点「回退」一步（`readDir(e) === 'right'`） |
| 重开 | 点「重开」 | 历史栈清空，回到 L1，`msg`「已重开：回到开场，历史栈清空。」 |
| 选项界面点「下一句」 | 在 C1 点「下一句」 | 不推进，`msg`「请先选择一个选项。」 |

> 说明：`limit` 是「栈里最多保留几帧」；从 A1 退回 C1 需要栈里同时有 C1 与 A1 两帧，当容量为 3 且已推进到 A3 时，C1 已被挤掉，所以回退在 A1 停住。这是容量裁剪的正常表现，不是 bug。

### 3.4 语音功能（`pages/voice`）

对应接口：`createVoiceController({ config, audio: createVelaAudio(), onState })` → `play(id, { fast })`、`stop(reason)`、`waitForEnd(cb)`、`cancelWait()`、`destroy()`、`setEnabled / setSkipDuringFast`；`resolveVoiceSrc`。

界面：顶部「当前句」卡片（说话人 / 状态 / 编号 · 时长 · 规格 / 台词），两行开关（语音 关/开、快进静音 关/开、自动连播 关/开、模拟快进 关/开），自动连播提示，6 条语音卡片（2 列 × 3 行），`msg` 一行事件说明，底部三按钮（停止 / 无语音句 / 从头演示）。

语音清单（`src/common/voice_data.js`，TTS 合成，全部原创测试句）：

| 卡片 | 说话人 | 内容 | 时长 |
| --- | --- | --- | --- |
| T01 | 小汐 | 欢迎语 | 7.61s |
| T02 | 小汐 | 自动播放（念完再停留才翻句） | 7.18s |
| T03 | 小汐 | 换声对比 · 小汐 | 3.91s |
| T04 | 云希 | 换声对比 · 云希（同一句台词） | 3.65s |
| 静音（t05） | 旁白 | 无语音句（`vo: ''`） | — |
| T06 | 小汐 | 连续点击（不应重叠、不卡住） | 5.42s |

| 验证项 | 操作 | 预期 |
| --- | --- | --- |
| 基本播放 | 点 T01 | 出声；状态「播放中」，`msg`「正在播放 T01（小汐）· 7.6s」；播完 `onState: end（onended 正常回来）`，状态「已结束」 |
| 换句不重叠 | T01 播放中点 T03 | 立刻切到 T03，不会两句叠音；T01 迟到的 `onended` 被令牌作废，不会误触发后续 |
| 无语音句停上一句 | 点 T02，念到一半点「无语音句」（或点静音卡片） | 上一句**立刻停**，保持安静；`msg`「无语音句：已停掉上一句，保持安静。」状态「安静」 |
| 语音开关 | 语音切「关」→ 点 T01 | 不出声；状态「已跳过」，`msg`「已跳过：语音开关为「关」。」若正在播会被立即停止 |
| 快进静音 | 语音开、快进静音开、模拟快进开 → 点 T01 | 不出声；`msg`「已跳过：模拟快进中，且「快进静音」为开。」 |
| 快进不静音 | 快进静音切「关」、模拟快进开 → 点 T01 | 照常出声（`play(id, { fast: true })` 但 `skipDuringFast` 为假） |
| 自动连播 | 自动连播开 → 点 T01（或点「从头演示」） | T01 念完才停留 1.2s 再走 T02 → T03 → T04 → 静音句（停掉上一句）→ T06 → 结束；`msg` 显示「语音结束（ended）→ 停留 1.2 秒后下一句」；全程不叠音 |
| 自动连播 + 模拟快进 | 自动连播开、快进静音开、模拟快进开 → 从头演示 | 每句都被跳过，按 1.2s 间隔走完流程（验证跳过时也会调度下一句，不卡住） |
| 停止 | 播放中点「停止」 | 立刻停；自动连播关闭；状态「已停止」，`msg`「已停止：当前语音停止，自动连播关闭。」 |
| 手动点选 | 自动连播关，依次点 T01 → T03 → T04 | 点哪条念哪条，念完即停，不自动翻句；T03/T04 可听出两个 TTS 音色的区别 |
| 离开页面 | 播放中按右上角「返回」 | `back()` 先 `haltAll('user')` 停语音；`onDestroy` 再 `voice.destroy()` 调 `audio.release()` 摘掉 `@system.audio` 单例回调，回首页后不会串音 |

> 看门狗（`watchdogMs: 15000`）在调试页不会主动触发（除非固件 `onended` 不回）；若真机上某句状态一直停在「播放中」超过 15 秒，会看到 `onState: timeout（onended 没回来，看门狗兜底）` 并自动走下一句——这本身就是看门狗在起作用，请记录该机型/该文件。

### 3.5 CG 鉴赏（`pages/cg`）

对应接口：`createCgViewport({ config })` → `reset / toggleZoom / zoomIn / zoomOut / beginPan / movePan / endPan / nudge / beginSlider / moveSlider / endSlider / getState`；`createIdleWatcher({ idleMs, onChange })` → `touch / setTouching / stop`；`readX / readY / readDir`。

界面：列表 3 组（星港夜色 / 午后窗边 / 雨夜霓虹，各 3 张 960×540，共 9 张）+ 大图查看器：顶部组名与 `页码/总数`、右上「关闭」、底部「‹ / 放大|还原 / ›」、放大后出现缩放面板（− / 滑轨 / + / 倍数）。

| 验证项 | 操作 | 预期 |
| --- | --- | --- |
| 初始版面 | 打开任一组 | 大图以 16:9 铺满屏宽：432×243，上下居中（`top 136`），左右贴边无黑边 |
| 放大 | 点「放大」 | 直接到 2.5×（1080×608，`left -324`），按钮变「还原」，出现缩放面板，倍数显示「2.5×」 |
| 滑块缩放 | 拖动滑轨上的滑块，或点 − / + | 1.0×~3.0× 连续变化；滑块位置 / 进度条 / 倍数同步；− / + 步进 0.25× |
| 中心锚点 | 先拖到某个位置再改倍数 | 屏幕中心对着图上同一点（不会跳回中心） |
| 四向拖动 | 放大后上 / 下 / 左 / 右拖 | 画面跟手移动（位移 = 手指位移 × 2.0）；拖到边缘被夹紧，不会拖出空白 |
| 未放大不能拖 | 1.0× 时拖动 | 画面不动（宽 = 屏宽，无横向余量；高 243 < 514，纵向居中） |
| 空闲隐藏 | 查看器中连续 2 秒不碰屏幕 | 顶部信息、关闭、缩放面板、底栏全部隐藏；只剩大图 |
| 触控唤醒 | 隐藏后点一下屏幕 | 全部 UI 回来，并重新计 2 秒 |
| 按住不顺延隐藏 | 按住 / 拖动超过 2 秒不松手 | UI 保持显示（`setTouching(true)` 顺延），松手 2 秒后才隐藏 |
| 翻页复位 | 放大 / 拖动后点 ‹ 或 › | 换图并复位到 1.0×、退出放大模式、居中；页码更新 |
| 关闭 | 点「关闭」 | 回列表，查看器状态清零，计时器停止 |
| 兜底滑动 | 真机上若 `touchmove` 不派发，放大后左右 / 上下滑 | 每次滑动按 `swipeStep 140` 平移一段（`nudge`），同样被夹紧 |

### 3.6 鸣谢（`pages/credits`）

可上下滑动的 `<list>`（`<list-item type="default">`），`wrapText(text, 24)` 自动折行，四节：

1. **框架来源**：抽取自 blueplanet-watch6（CG 查看器 / 放大 / 拖动 / 空闲隐藏 / 圆角安全边距）、wintertree-watch6（闪白 / 抖动 / 设置开关 / 快进跳过）、tinyshadows-watch6（语音 / 无语音句停上一句 / 自动等待 / 看门狗），以及 galgod-band 与 galgod-watch6 的版面适配。
2. **开源与工具**：galgod-band（MIT）、Vela 快应用 / aiot-toolkit、Python Pillow、Microsoft Edge TTS（小汐 `zh-CN-XiaoyiNeural` / 云希 `zh-CN-YunxiNeural`）、FFmpeg。
3. **测试素材声明**：不含任何 galgame 素材；图片由 `tools/gen_assets.py` 程序化生成，语音由 `tools/gen_voice.py` TTS 合成，文本原创。
4. **许可与致谢**：框架代码 MIT；调试应用仅作个人测试，不发布、不传播、不商用。末尾标注「框架版本 v1.0.0 · 调试应用 v1.0.0」。

## 4. 素材说明（全部原创）

| 类别 | 生成脚本 | 产物 | 规格 |
| --- | --- | --- | --- |
| 图片 | `tools/gen_assets.py`（Pillow） | 21 张 PNG，共约 205 KB | 48 色 FASTOCTREE；`home.png` 432×514 星空网格、`logo.png` 360×96、`icon.png` 192×192；背景 3 张 432×514；舞台图 2 张 352×164 + 小机器人 120×140 RGBA；CG 9 张 960×540（带编号水印，便于确认翻页与拖动）；缩略图 3 张 120×68 |
| 语音 | `tools/gen_voice.py`（edge-tts + ffmpeg） | 5 条 MP3（t01~t04、t06），共约 83 KB；`src/common/voice_data.js` | 单声道 22.05 kHz、24 kbps MP3（与手表语音移植同规格）；t05 为无语音句（`vo: ''`），不生成文件 |

图片脚本不读取任何外部素材；语音文本全部写在 `gen_voice.py` 的 `CLIPS` 里，改文案后重跑即可。

## 5. 构建脚本做了什么

`node tools/build.js`（`npm run build`）：

1. 调 `tools/sync-framework.js` 把框架源码同步进 `src/framework/`。
2. 构建前检查（preflight）：扫描每个 `.ux` 的 `<script>`——`data` 不能与 `public/protected/private` 共存；`export default` 顶层不能写字面量属性（提示）；`manifest.json` 必须有 7 条路由与对应页面文件、必须有 `system.audio`；`credits.ux` 里的版本号必须与 `manifest.json` 的 `versionName` 一致。
3. 删除旧 `build/`、`dist/` 与 `../.temp_gal-framework-debug`。
4. 调 `aiot-toolkit build`。
5. 解析 rpk：打印体积 / 条目数 / PNG / MP3 / 页面数 / CG 数；检查必需条目（7 个页面 JS、`t01/t06.mp3`）；解压页面 JS 核对框架标记（`createFxController`、`createRollbackHistory`、`createVoiceController`、`createCgViewport`）；确认没有 `story/` 目录、没有 JPEG、MP3 恰好 5 条、CG 恰好 9 张。

`python tools/check_layout_w6.py`：逐元素检查 `position`、禁用写法（`background` 简写 / `vw` / `vh` / `calc()` / 后代选择器）、越界、四角圆角（r=96 致命，r=112 仅提示；满宽背景与居中文字不参与）。

## 6. 待真机确认

以下项目依赖真机固件，单元测试与静态检查覆盖不到：

- `@system.audio` 播放 22.05 kHz / 24 kbps MP3 是否正常、`onended` 是否稳定回调（语音页每句状态与 `msg` 会直接显示）。
- 闪白白幕 `opacity` 逐帧变化与全屏叶子节点在真机上的渲染；闪白期间点击是否被正确吞掉。
- 抖动逐帧 `left / top` 偏移在舞台 `<image>` 上的跟手程度。
- 放大后的四向拖动（`touchmove` 坐标字段 `clientX/Y` 或 `pageX/Y`）、滑块拖动、2 秒空闲隐藏与「按住不顺延隐藏」。
- `@system.brightness` 是否可用（本调试应用未直接调用，但 manifest 已声明以兼容框架 `vela/device.js`）。

## 7. 许可

框架代码 MIT（`../vela-gal-framework/LICENSE`）；本调试应用的代码与生成素材仅作个人测试，不发布、不传播、不用于商业用途。素材与第三方说明见 `NOTICE.md`。
