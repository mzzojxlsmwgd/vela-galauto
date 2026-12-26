# vela-gal-framework

面向 **红米手表 6（432×514，Vela 快应用）** 的可复用视觉小说（galgame）框架：把之前几个移植工程里反复打磨的引擎能力抽成独立的一层，边界清晰、配置集中、可单独测试。

- **核心层零平台依赖**：`src/*.js` 全部是纯 ESM，不引用任何 `@system.*` 模块，Node 与 Vela 都能直接加载；平台能力通过注入的适配器（存储 / 音频 / 屏幕常亮）接入。
- **只算状态与几何，不碰视图**：控制器只输出「白幕该多亮」「画面该偏多少」「视口该放哪」，页面在回调里把值写进样式；不依赖 DOM / CSS 动画 / transform，逐帧 `setTimeout` 推进，Vela 各固件表现一致。
- **事件不落盘**：闪白、抖动是事件，演完即归零，不进存档、不影响剧情状态；快进是临时状态，不持久化。
- **可单独使用**：`node --test test/*.test.js` 46 项单元测试覆盖配置归一化、设置兼容、闪白/抖动帧序列、回退边界、语音状态机、CG 视口与整体集成，不需要手表或快应用运行时。

> 版本：**v1.0.0**（`FRAMEWORK_VERSION`）。许可：MIT（见 `LICENSE`）；来源与致谢见 `NOTICE.md`。

---

## 1. 目录结构

```
vela-gal-framework/
├── src/
│   ├── index.js        统一入口（核心层，平台无关）
│   ├── config.js       DEFAULT_CONFIG / defineConfig / defaultSettings / AXES
│   ├── text.js         wrapText / paginateText / autoDelay
│   ├── settings.js     normalizeSettings / fastLevel / nextFastPatch
│   ├── storage.js      createStorage / createMemoryStorage / fullKey
│   ├── fx.js           createFxController        闪白 + 抖动
│   ├── rollback.js     createRollbackHistory     选项感知的历史栈
│   ├── voice.js        createVoiceController / resolveVoiceSrc
│   ├── cg.js           createCgViewport          16:9 / 放大 / 四向拖动 / 滑块
│   ├── ui.js           createIdleWatcher / readX / readY / readDir
│   └── vela/           Vela 适配层（仅快应用构建可引用）
│       ├── index.js    适配层统一入口
│       ├── storage.js  @system.storage → { get, set }
│       ├── audio.js    @system.audio   → { play, stop, release }
│       └── device.js   @system.brightness → 屏幕常亮
├── tools/
│   ├── install.js      node tools/install.js <快应用工程目录>
│   └── unpack/         解包工具（只读原包，仅标准库）
│       ├── rpk_unpack.py   列出 / 解包 Vela rpk（zip）
│       ├── rpa_unpack.py   Ren'Py .rpa（2.0 / 3.0 / 3.2 / 自定义魔数，安全反序列化）
│       ├── xp3.py          KiriKiri .xp3
│       └── unrpyc/         反编译 .rpyc（上游 v2.0.3，MIT）
├── test/               46 项单元测试（node --test）
├── docs/               文档（见下）
├── LICENSE             MIT
└── NOTICE.md           来源、第三方与致谢
```

### 文档

| 文档 | 内容 |
| --- | --- |
| [docs/API.md](docs/API.md) | 逐模块接口说明（配置、文本、设置、存储、特效、回退、语音、CG、空闲计时） |
| [docs/BUILD.md](docs/BUILD.md) | 环境要求、编译顺序、`build.js` 做了什么、版面检查、安装到手表、常见构建问题 |
| [docs/UNPACK.md](docs/UNPACK.md) | 解包 rpk / RPA / rpyc / xp3，以及解包后怎么归类成内容包 |
| [docs/IMPORT.md](docs/IMPORT.md) | 内容包（`meta.json` + 图片 + 语音）规范、`import_pack.py` 用法、尺寸与校验规则、剧本编译与手改 `story/*.txt` |
| [docs/PITFALLS.md](docs/PITFALLS.md) | 开发中踩过的 44 个坑与对应解决（Vela 运行时 / 框架行为 / 构建 / 素材 / 解包 / 发布） |
| [docs/AI_REPRODUCE.md](docs/AI_REPRODUCE.md) | 给其他 AI 的可执行复现清单与验收标准 |

> 发行包还附带两个示例工程：`gal-framework-debug/`（7 页调试台，逐项验证框架能力）与 `template-app/`（7 页通用 gal 模板：海蓝星之梦界面 + 闪白 / 抖动 / 语音，含 `tools/import_pack.py`）。两者的素材都已剥离，构建前按 BUILD.md 用脚本生成或导入内容包。

## 2. 边界：谁负责什么

| 层 | 位置 | 职责 | 不做什么 |
| --- | --- | --- | --- |
| 核心层 | `src/*.js` | 配置、文本、设置、存储封装、特效帧序列、回退栈、语音状态机、CG 视口几何、空闲计时 | 不引用 `@system.*`、不碰 DOM、不读全局常量 |
| 适配层 | `src/vela/*.js` | 把 Vela 系统模块包成核心层要求的窄接口 | 不含业务逻辑、不保存状态 |
| 应用层（页面 `.ux`） | 各快应用 | 声明 `<image>/<div>` 布局、把回调值写进样式、把剧情节点转成快照 | 不自己写帧序列、不自己算夹紧 |

核心层对外只认三种注入物：

- **存储适配器** `{ get(key, done), set(key, value, done) }`
- **音频适配器** `{ play(src, { onEnded, onError }) → boolean, stop(), release?() }`
- **定时器**（可选）`setTimer(fn, ms)` / `clearTimer(id)`，默认 `setTimeout` / `clearTimeout`，测试里注入假时钟

## 3. 安装到快应用工程

**方式 A：脚本安装（推荐）**

```bash
cd vela-gal-framework
node tools/install.js ../my-gal-app
# 把 src/*.js 与 src/vela/*.js 复制到 ../my-gal-app/src/framework/，并写入 manifest.json（版本 + 文件清单）
```

**方式 B：手动复制**：把 `src/` 整个目录拷到 `<app>/src/framework/`（保留 `vela/` 子目录）。

页面里按相对路径引用：

```js
import { defineConfig, createFxController, createRollbackHistory } from '../../framework/index.js'
import { createVelaAudio } from '../../framework/vela/audio.js'
```

> 构建提示：框架是 ESM 源码，会被 webpack 打进引用它的页面 bundle，不会单独成为 rpk 条目。引用 `vela/audio.js` 的工程要在 `manifest.json` 的 `features` 里声明 `system.audio`；引用 `vela/device.js` 要声明 `system.brightness`；`vela/storage.js` 对应 `system.storage`。

## 4. 快速上手

### 4.1 配置

```js
import { defineConfig } from '../../framework/index.js'

// 只写要覆盖的字段：深合并、数组整体替换、结果已归一化（越界值会被夹紧）
const CFG = defineConfig({
  fx: {
    flash: { enabled: true, peak: 0.9, frameMs: 45 },
    shake: { enabled: false, axis: 'y', amplitude: 4, frameMs: 32 }
  },
  rollback: { limit: 60, allowChoice: true, swipe: true },
  voice: { dir: '/common/voice/', ext: '.mp3', watchdogMs: 15000 },
  cg: { zoomEnter: 2.5, panGain: 2.0, idleMs: 2000 }
})
```

`defineConfig()` 不会修改入参，也不与 `DEFAULT_CONFIG` 共享引用。`defaultSettings(CFG)` 给出「设置页出厂默认值」（字号 / 语速 / 自动停留 / 快进 / 常亮 / 长按 / 闪白 / 抖动）。

### 4.2 闪白与抖动

```js
const fx = createFxController({
  config: CFG,
  onFlash: (show, opacity) => { this.fxShow = show; this.fxOpacity = opacity },   // 全屏白幕（叶子节点 + opacity）
  onShift: (x, y) => { this.bgLeft = x; this.bgTop = y }                          // 画面层位移
})

fx.play('flash', { fast: false })   // 返回 false 表示被开关或「快进跳过」拦截
fx.play('shake', { fast: false })
fx.playShake({ axis: 'xy', amplitude: 6, frameMs: 24 })   // 单次覆盖参数
fx.stop()                           // 离开页面 / 读档 / 开菜单：归零并作废旧定时器
```

默认帧序列：

| 特效 | 相对序列 | 默认参数 | 结果 |
| --- | --- | --- | --- |
| 闪白 | `[0, 0.5, 1, 1, 0.5, 0.1333, 0]` | peak 0.9，45ms/帧 | opacity `0 → 0.45 → 0.9 → 0.45 → 0.12 → 0`，7 帧 ≈ 315ms |
| 抖动 | `[0, 1, 0.75, 0, -0.75, -1, -0.25, 0]` | amplitude 4px，32ms/帧 | 位移 `0 → 4 → 3 → 0 → -3 → -4 → -1 → 0`，8 帧 = 256ms |

位移用对称取整（`-4.5 → -5`），左右振幅一致；每次 `play*` 递增令牌，旧定时器回调自动作废，不会两套序列打架；`stop()` 归零并回调一次 `onFlash(false, 0)` / `onShift(0, 0)`。

### 4.3 回退（历史栈）

```js
const history = createRollbackHistory({ config: CFG })

// 进入每个节点时记录「当前帧」：栈顶永远是当前状态
history.record({ key: 'L1', kind: 'say', snapshot: snapshotOf(state), label: 'L1' })
history.record({ key: 'C1', kind: 'choice', snapshot: snapshotOf(state), label: 'C1' })

const target = history.rewind()          // 成功返回目标条目（含 snapshot），失败返回 null
const why = history.blockedReason()      // '' 可回退 / 'empty' 已到最早 / 'choice' 被选项边界挡住
const { moved } = history.rewindMany(3)  // 连退（步进间隔由应用自己定，如 rollback.repeatMs）
```

- 同 `key` 连续 `record` 只更新栈顶快照，不算新的一步。
- `rollback.allowChoice: true`：允许跨过已做的选择——从分支第一句回退会回到**选项界面**那一帧，应用按快照恢复选项列表重选。
- `rollback.allowChoice: false`：选项是回退边界——做出选择后回退会在分支第一句停住（`blockedReason() === 'choice'`）；但还停在选项界面、尚未选择时仍可退回上一句。
- 容量 `limit`（2~500，默认 60）：超出时丢弃最旧帧；可用 `setLimit / setAllowChoice` 运行时调整。

### 4.4 语音

```js
import { createVoiceController } from '../../framework/index.js'
import { createVelaAudio } from '../../framework/vela/audio.js'

const voice = createVoiceController({
  config: CFG,
  audio: createVelaAudio(),
  onState: (ev) => { /* ev.type: play / end / error / timeout / stop；ev.reason 见下 */ }
})

voice.play('t01', { fast: false })   // 空 id：停掉上一句并保持安静；被开关/快进拦截：停上一句并返回 false
voice.waitForEnd((reason) => {       // reason: 'ended' | 'error' | 'timeout' | 'idle'
  scheduleNext(autoDelay(text, settings.autoMs, CFG))
})
voice.stop('user')                   // 不触发 waitForEnd 回调
voice.destroy()                      // 页面 onDestroy：停语音、清等待、audio.release() 摘掉单例回调
```

- 一次只念一句：换句先停上一句；无语音句（`vo` 为空）会停上一句，不会串音。
- 快进静音（`voice.skipDuringFast`）：`play(id, { fast: true })` 被跳过并停上一句。
- 自动播放：`waitForEnd(cb, timeoutMs)` 等 `onended / onerror`，带看门狗（默认 15s）兜底；到点强制停并回调 `'timeout'`。
- 令牌机制：旧语音迟到的 `onended / onerror` 一律忽略，不会误触发下一句。
- 语音 id 经 `resolveVoiceSrc(id, CFG)` 解析：`/` 开头或含 `://` 原样使用，否则拼成 `dir + id + ext`（默认 `/common/voice/t01.mp3`）。
- `onState` 的 `stop.reason`：`switch`（换句）/ `no-voice` / `fast` / `disabled` / `user` / `hide` 等由应用传入；`getState().stats` 统计 `plays / ends / errors / timeouts / stops / skips`。

### 4.5 CG 视口

```js
const vp = createCgViewport({ config: CFG })       // 默认 432×514；可传 width / height

// 触摸
vp.beginPan(readX(e), readY(e))                    // touchstart
vp.movePan(readX(e), readY(e)); vp.getState().style // touchmove → 写进 <image style>
vp.endPan()
vp.nudge(readDir(e))                               // touchmove 不派发时的方向兜底（swipeStep）
vp.toggleZoom(); vp.zoomIn(); vp.zoomOut()         // 「放大」到 zoomEnter 2.5× / 「还原」回 1.0×
vp.beginSlider(readX(e)); vp.moveSlider(readX(e)); vp.endSlider()   // 放大滑块（相对起手位置）
vp.reset()                                         // 换图 / 关闭时复位
```

`getState()` 返回 `{ scale, left, top, width, height, baseHeight, zoomed, canPan, canPanX, canPanY, moved, zoomMin, zoomMax, style, fillStyle, knobStyle, scaleText }`：

- 初始：宽 = 屏宽、高 = `round(宽 × 9 / 16)`（432×514 下 432×243），左右贴边、上下居中。
- 缩放以**屏幕中心**为锚点：缩放前后屏幕中心对着图上同一点；范围 `zoomMin 1.0 ~ zoomMax 3.0`，步进 `zoomStep 0.25`。
- 夹紧：小于屏幕的方向自动居中，大于屏幕的方向限制在 `[屏宽-图宽, 0]`；只有放大后（`canPan`）才能拖动，位移 = 手指位移 × `panGain 2.0`。
- `sliderRange 164 / sliderTravel 142` 必须与页面滑轨样式一致；`fillStyle` 写进度条宽度，`knobStyle` 写滑块 `left`。

### 4.6 空闲隐藏 UI

```js
const watcher = createIdleWatcher({
  idleMs: CFG.cg.idleMs,                 // 默认 2000ms
  onChange: (shown) => { this.uiShown = shown }
})
watcher.touch()                          // 任何触控：唤醒 UI 并重新计时
watcher.setTouching(true)                // 按住 / 拖动中：到点也顺延，松手后重新计 2 秒
watcher.stop()                           // onHide / onDestroy
```

### 4.7 存储与设置

```js
import { createStorage } from '../../framework/index.js'
import { createVelaStorage } from '../../framework/vela/storage.js'

const store = createStorage(createVelaStorage(), CFG)   // 键名 = storage.prefix + 各 key
store.loadSettings((s) => { this.settings = s })        // 读回即 normalizeSettings：旧存档兼容 + 非法值夹紧 + fast 强制关
store.saveSettings(this.settings)                       // 写入时去掉 fast（快进不持久化）
store.loadSaves((list) => {}); store.saveSaves(list)
store.loadAutoSave((data) => {}); store.saveAutoSave(data)
store.loadSeen((list) => {}); store.saveSeen(list)
store.loadCleared((ok) => {}); store.markCleared()
```

- 默认键名：`settings / saves / autoSave / cgSeen / cleared`，`prefix` 用于多作品共用存储时隔离。
- `normalizeSettings(raw, CFG)`：字号 / 语速 / 自动停留夹在配置范围内；`longpress` 兼容旧布尔值（`true → 'hide'`、`false → 'off'`）；`keepOn / fx / shake` 缺键保持配置默认；丢弃旧字段 `auto / autoSpeed`。
- 快进档位：`fastLevel(settings, CFG)` → `0 关 / 1 快 / 2 极快`；`nextFastPatch(settings, CFG)` → 循环补丁（关 → 快 → 极快 → 关），对应 `reader.fastGaps = [220, 60]`。

### 4.8 文本

```js
wrapText('很长的一句话……', 24)          // 按每行 cpl 字硬折行，优先在标点后断开；保留 \n
paginateText(text, 24, 6)                // 切页 → string[][]
autoDelay(text, settings.autoMs, CFG)    // clamp(autoBase + 字数 × autoMs, autoMin, autoMax)
```

## 5. 配置项速查（`DEFAULT_CONFIG`）

| 分组 | 字段 | 默认 | 说明 |
| --- | --- | --- | --- |
| `screen` | `width / height` | 432 / 514 | 逻辑分辨率；CG 视口默认尺寸 |
| `storage` | `prefix` | `''` | 存储键前缀 |
| | `settings / saves / autoSave / seen / cleared` | 同名 | 各存储键名 |
| `reader` | `size` | `{14, 30, 20}` | 字号 min / max / 默认 |
| | `speed` | `{0, 120, 28}` | 语速（字/秒 × 10 或应用自定义） |
| | `autoMs` | `{0, 200, 0}` | 自动停留每字增量 |
| | `autoBase / autoMin / autoMax` | 700 / 1200 / 12000 | 自动停留公式与上下限 |
| | `fastGaps` | `[220, 60]` | 快进两档每句毫秒数 |
| | `longpress` | `'off'` | `'off' \| 'hide' \| 'fast'` |
| `fx` | `skipDuringFast` | `true` | 快进时跳过闪白 / 抖动 |
| `fx.flash` | `enabled / peak / frameMs / frames` | false / 0.9 / 45 / 7 帧 | 闪白开关与参数 |
| `fx.shake` | `enabled / axis / amplitude / frameMs / frames` | false / `'y'` / 4 / 32 / 8 帧 | 抖动开关与参数；`axis: 'y' \| 'x' \| 'xy'` |
| `rollback` | `limit / repeatMs / allowChoice / swipe` | 60 / 180 / true / true | 栈容量、连退间隔、跨选项、右滑回退 |
| `voice` | `dir / ext` | `'/common/voice/'` / `'.mp3'` | 语音路径规则 |
| | `enabled / skipDuringFast / autoWait / watchdogMs` | true / true / true / 15000 | 语音开关、快进静音、自动等待、看门狗 |
| `cg` | `zoomMin / zoomMax / zoomEnter / zoomStep` | 1.0 / 3.0 / 2.5 / 0.25 | 缩放范围、进入放大倍数、步进 |
| | `panGain / sliderRange / sliderTravel` | 2.0 / 164 / 142 | 拖动增益、滑轨宽、滑轨有效行程 |
| | `idleMs / swipeStep` | 2000 / 140 | 空闲隐藏毫秒、方向兜底步长 |

完整逐项接口见 [`docs/API.md`](docs/API.md)。

## 6. Vela 页面约定（踩过的坑）

- 页面用 `<template> / <style> / <script>`，`export default { protected: {...} }`；**不能同时声明 `data` 与 `protected/public/private`**；`protected` 里不要写对象 / 数组字面量，统一在 `onInit` 里赋值。
- 所有元素绝对定位（432×514），`<image>` 必须显式 `object-fit`；`<list-item>` 必须带 `type="default"`。
- 半透明用 `rgba(...)` 背景色，不要用 `opacity` 做整体半透明（全屏白幕这种叶子节点除外：白幕只放 `opacity`，不放子节点）。
- 不用 CSS animation / transform：特效与拖动都靠逐帧写 `left / top / width / height / opacity`。
- 圆角：红米手表 6 四角圆角半径按 r≈96 估算（另有 r=112 提示），标题、返回键等贴角元素要内缩；顶部标题建议 `left 60 / top 12`，返回键 `left 328 / top 32`。
- 页面 `onHide / onDestroy` 里停掉定时器、`fx.stop()`、`voice.destroy()`、`watcher.stop()`，避免回调打到已销毁的页面。
- `@system.audio` 是全局单例：回调统一在 `vela/audio.js` 挂 / 摘，页面销毁必须 `voice.destroy()` 触发 `release()`。

## 7. 测试

```bash
cd vela-gal-framework
npm test          # node --test test/*.test.js
npm run check     # 语法检查 + 全部测试
```

| 测试文件 | 覆盖内容 |
| --- | --- |
| `config.test.js` | `defineConfig` 深合并 / 数组替换 / 不污染默认值 / 越界归一化 / `defaultSettings` |
| `settings.test.js` | `normalizeSettings` 旧存档兼容、夹紧、`fast` 不持久化；`fastLevel / nextFastPatch` 三档循环 |
| `fx.test.js` | 闪白 / 抖动逐帧值、峰值与帧长覆盖、令牌作废旧定时器、`stop()` 归零、开关与快进拦截、对称取整 |
| `rollback.test.js` | 同 key 合并、容量裁剪、`allowChoice` 两种语义、`blockedReason`、`rewindMany`、`peekRewind` |
| `voice.test.js` | 换句停上一句、无语音句停上一句、快进静音、迟到回调忽略、`waitForEnd` 四种 reason、看门狗、`destroy` 摘回调、统计 |
| `cg.test.js` | 初始 16:9 居中、中心锚点缩放、四向拖动夹紧、小方向居中、滑块映射、`nudge`、`toggleZoom`、状态样式串 |
| `integration.test.js` | 最小剧情循环（假时钟 + 内存存储 + 桩音频）：闪白 / 抖动 / 选项回退 / 语音自动等待互不干扰 |

`test/helpers.js` 提供 `createClock()` 假时钟（`advance(ms)` 精确推进 `setTimer`）。

## 8. 来源与许可

框架抽取自红米手表 6 上的三个移植工程（`blueplanet-watch6`、`wintertree-watch6`、`tinyshadows-watch6`）以及开源引擎 galgod-band 的版面适配经验。代码以 MIT 协议发布，详见 `LICENSE` 与 `NOTICE.md`。
