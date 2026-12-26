# vela-gal-framework · API 参考（v1.0.0）

核心层入口：`import { ... } from './framework/index.js'`（包名 `vela-gal-framework`）。
适配层入口：`import { ... } from './framework/vela/index.js'` 或按文件引用 `framework/vela/audio.js`。
核心层不依赖任何 `@system.*`；下文中标注「可选注入」的参数都有默认实现（`setTimeout` / `clearTimeout`）。

---

## 1. 配置：`config.js`

### `FRAMEWORK_VERSION`
`'1.0.0'`。

### `AXES`
`['y', 'x', 'xy']` —— 抖动方向白名单。

### `DEFAULT_CONFIG`
完整默认配置对象，字段见 README 第 5 节。直接读取它得到的是共享引用，不要修改；要改请用 `defineConfig`。

### `defineConfig(overrides?) → config`
- 克隆 `DEFAULT_CONFIG`，把 `overrides` 深合并进去（纯对象逐键合并，数组整体替换，`undefined` 忽略），再归一化。
- 归一化规则：
  - `screen.width/height` 取整且 ≥1。
  - `storage` 各键名必须是非空字符串，否则回退默认；`prefix` 必须字符串。
  - `reader.size / speed / autoMs` 为 `{min,max,value}`：`max ≥ min`，`value` 夹在两者之间；`autoMax ≥ autoMin`；`fastGaps` 每项 ≥10 且至少 2 项；`longpress` 只允许 `'off' | 'hide' | 'fast'`。
  - `fx.flash.peak` 夹到 `[0,1]`，`frameMs ≥ 1`，`frames` 过滤非有限数（为空则用默认序列）；`fx.shake.axis` 不在 `AXES` 则回 `'y'`，`amplitude ≥ 0`，`frameMs ≥ 1`。
  - `rollback.limit` 夹到 `[2, 500]`，`repeatMs` 夹到 `[20, 5000]`，`allowChoice / swipe` 布尔化（`undefined → true`）。
  - `voice.dir` 保证以 `/` 结尾，`voice.ext` 保证以 `.` 开头，`watchdogMs ≥ 100`。
  - `cg.zoomMin ≥ 1`，`zoomMax ≥ zoomMin + 0.01`，`zoomEnter` 夹在两者之间，`zoomStep ≥ 0.01`，`panGain ≥ 0.1`，`sliderTravel` 夹到 `[1, sliderRange]`，`idleMs ≥ 0`，`swipeStep ≥ 0`。
- 不修改入参；返回的对象与 `DEFAULT_CONFIG` 无共享引用。

### `cloneConfig(cfg?) → config`
浅层语义的深拷贝（纯对象 / 数组递归复制）；空参返回 `DEFAULT_CONFIG` 的副本。

### `defaultSettings(config?) → settings`
由配置推导设置页默认值：

```js
{ size, speed, autoMs, fast: false, fastMs: config.reader.fastGaps[0],
  keepOn: true, longpress, fx: !!config.fx.flash.enabled, shake: !!config.fx.shake.enabled }
```

---

## 2. 文本：`text.js`

### `wrapText(text, cpl) → string[]`
按每行最多 `cpl` 个字符硬折行。超过宽度时，在 `[width-8, width]` 区间里从右往左找最近的断点标点（`，。！？；：、）」』】》…—`）并**在其后**断开，找不到才硬切；原文的 `\n` 视为强制换行；空串返回 `['']`。

### `paginateText(text, cpl, lpp) → string[][]`
先 `wrapText(text, cpl)`，再每 `lpp` 行一页；至少返回 `[['']]`。

### `autoDelay(text, autoMs, config?) → number`
自动播放停留毫秒：`clamp(autoBase + 非空白字数 × autoMs, autoMin, autoMax)`，四舍五入。

---

## 3. 设置：`settings.js`

### `normalizeSettings(raw, config?) → settings`
把任意来源（存储 / 旧版本存档 / 手改）的设置规范成当前版本可用的一份：
- 以 `defaultSettings(config)` 为底，`Object.assign` 合并 `raw`。
- `size / speed / autoMs` 按 `config.reader.*` 的 `min/max` 夹紧（非数字回默认）。
- `fast` 一律置 `false`（快进不持久化）。
- `fastMs` 必须是 `config.reader.fastGaps` 中的某一档，否则回默认档。
- `keepOn / fx / shake`：`undefined` 或 `null` 保持默认，其余布尔化。
- `longpress`：`true → 'hide'`，`false → 'off'`；非法值回默认。
- 删除旧字段 `auto / autoSpeed`。

### `fastLevel(settings, config?) → 0 | 1 | 2`
由 `(fast, fastMs)` 推导档位：`fast` 为假 → `0`；`fastMs` 命中 `fastGaps[i]` → `i+1`（从高到低匹配）；未命中 → `1`。

### `nextFastPatch(settings, config?) → object`
返回下一档补丁，三档循环：`0 → { fast: true, fastMs: gaps[0] }`；`1 → { fast: true, fastMs: gaps[1] }`；最后一档 → `{ fast: false }`。

---

## 4. 存储：`storage.js`

### `fullKey(name, config?) → string`
返回 `config.storage.prefix + name`。

### `createStorage(adapter, config?) → store`
`adapter` 必须提供 `get(key, done)` 与 `set(key, value, done)`，否则抛错 `[vela-gal-framework] createStorage 需要 { get, set } 适配器`。

`store` 的键名在创建时确定（`store.keys = { settings, saves, autoSave, seen, cleared }`，均已带前缀）：

| 方法 | 说明 |
| --- | --- |
| `readJSON(key, fallback, done?)` | 读并 `JSON.parse`；空值 / 解析失败回退 `fallback` |
| `writeJSON(key, value, done?)` | `JSON.stringify` 后写入；序列化失败回调 `false`，否则回调 `ok !== false` |
| `loadSettings(done)` | 读取并 `normalizeSettings(v, config)` |
| `saveSettings(settings, done?)` | 复制一份并删除 `fast` 后写入 |
| `loadSaves(done)` / `saveSaves(list, done?)` | 存档列表，默认 `[]`（非数组回退 `[]`） |
| `loadAutoSave(done)` / `saveAutoSave(data, done?)` | 自动存档，默认 `null` |
| `loadSeen(done)` / `saveSeen(list, done?)` | 已读 CG 列表，默认 `[]` |
| `loadCleared(done)` | 是否通关：读 `{ ok: 1, at }`，回调布尔 |
| `markCleared(done?)` | 写入 `{ ok: 1, at: Date.now() }` |

### `createMemoryStorage(initial?) → adapter`
内存适配器：`get(key, done)`（不存在回调 `''`）、`set(key, value, done)`、`dump()`（返回副本）。用于测试与临时预览。

---

## 5. 特效：`fx.js`

### `createFxController(options?) → fx`

| 选项 | 类型 | 说明 |
| --- | --- | --- |
| `config` | `config` | `defineConfig()` 结果，默认 `DEFAULT_CONFIG` |
| `flashEnabled` | boolean | 覆盖 `config.fx.flash.enabled` |
| `shakeEnabled` | boolean | 覆盖 `config.fx.shake.enabled` |
| `skipDuringFast` | boolean | 覆盖 `config.fx.skipDuringFast` |
| `onFlash(show, opacity)` | function | 白幕显隐 / 不透明度（`opacity` 保留 3 位小数；隐藏时必为 `0`） |
| `onShift(x, y)` | function | 画面层应加的位移（px，整数，对称取整） |
| `setTimer / clearTimer` | function | 可选注入定时器 |

回调去重：值没变不会重复触发；`stopFlash()` 仅在白幕此前可见时回调一次 `onFlash(false, 0)`；`stopShake()` 仅在位移非零时回调一次 `onShift(0, 0)`。

| 方法 | 说明 |
| --- | --- |
| `play(kind, opts?) → boolean` | 统一入口。`kind: 'flash' \| 'shake'`；`opts: { fast, force, ...效果参数 }`。非 `force` 时受开关与「快进跳过」拦截，被拦截返回 `false` |
| `playFlash(opts?) → true` | 立即播放闪白，忽略开关与快进（`opts: { peak, frameMs, frames }` 单次覆盖）。先同步发一次 `onFlash(true, 0)` 再逐帧推进；最后一帧播完发 `onFlash(false, 0)` |
| `playShake(opts?) → true` | 立即播放抖动，忽略开关与快进（`opts: { axis, amplitude, frameMs, frames }`）。逐帧 `onShift(x, y)`，播完归零 |
| `stopFlash() / stopShake() / stop()` | 立即停止并归位；递增令牌作废旧定时器 |
| `setEnabled(kind, on)` | 运行时开关（`kind: 'flash' \| 'shake'`） |
| `setSkipDuringFast(on)` | 运行时切换快进跳过 |
| `setFlashOptions({ peak?, frameMs?, frames? })` | 更新默认闪白参数（非法值忽略 / 夹紧） |
| `setShakeOptions({ axis?, amplitude?, frameMs?, frames? })` | 更新默认抖动参数 |
| `getFlashOptions() / getShakeOptions()` | 返回当前默认参数副本 |
| `isPlaying(kind?) → boolean` | 指定特效或任一特效是否在播 |
| `getState() → object` | `{ flashEnabled, shakeEnabled, skipDuringFast, flashPlaying, flashShow, flashOpacity, shakePlaying, shiftX, shiftY, flash, shake }` |

计算规则：
- 闪白每帧 `opacity = round3(peak × frames[k])`，`peak` 夹到 `[0,1]`；`frameMs` 取整且 ≥1。
- 抖动每帧 `v = roundShift(amplitude × frames[k])`（`roundShift(n) = sign(n) × round(|n|)`）；`axis` 决定 `x = v` / `y = v` / 两者都 `v`。
- 重播会先递增令牌并清掉旧定时器，旧序列的回调直接 return。

---

## 6. 回退：`rollback.js`

### `createRollbackHistory(options?) → history`

| 选项 | 说明 |
| --- | --- |
| `config` | 取 `config.rollback` 的 `limit / allowChoice` 作默认 |
| `limit` | 覆盖容量（夹到 2~500） |
| `allowChoice` | 覆盖是否允许跨选项 |

条目结构：`{ key, kind, snapshot, label }`。`kind` 约定 `'say' | 'choice' | 'end'`，也可自定义；`snapshot` 框架不读不改；`label` 缺省 `''`。

| 方法 | 说明 |
| --- | --- |
| `record({ key, kind?, snapshot?, label? }) → boolean` | 记录一帧。`key` 与栈顶相同则只更新栈顶并返回 `false`；否则入栈（超出 `limit` 丢弃最旧）并返回 `true`；非法入参返回 `false` |
| `peekRewind(opts?) → entry \| null` | 查看退一步会到哪，不弹栈。空栈 / 仅 1 条 / 被选项边界挡住时返回 `null` |
| `rewind(opts?) → entry \| null` | 退一步：弹出栈顶，返回新的栈顶（目标条目，含 `snapshot`）；不可退返回 `null` |
| `rewindMany(count, opts?) → { moved, entry }` | 连续回退，被边界或栈底挡住时提前停；`entry` 为最后到达的条目（一步未退时为 `null`） |
| `canRewind(opts?) → boolean` | `!!peekRewind(opts)` |
| `blockedReason(opts?) → '' \| 'empty' \| 'choice'` | `''` 可回退；`'empty'` 已在最早 / 栈不足；`'choice'` 被选项边界挡住 |
| `setLimit(n) → limit` | 改容量并立即裁剪（夹到 2~500） |
| `getLimit() / setAllowChoice(on) / getAllowChoice()` | 容量与跨选项开关 |
| `size() / top() / list() / labels() / clear()` | 栈大小、栈顶、副本、标签数组（无 `label` 用 `String(key)`）、清空 |

`opts` 可含 `{ allowChoice }` 对单次调用覆盖实例设置。

**选项边界规则**（`cur` 为栈顶，`prev` 为其下一条）：
- `allowChoice` 为真：总是允许退到 `prev`（`prev` 可能是 `kind: 'choice'` 的选项帧）。
- `allowChoice` 为假：当 `cur.kind !== 'choice' && prev.kind === 'choice'` 时视为边界，`peekRewind → null`、`blockedReason → 'choice'`。即「做出选择后不能退回选项前」，但还停在选项界面（栈顶 `kind === 'choice'`）时仍可退回上一句。

---

## 7. 语音：`voice.js`

### `resolveVoiceSrc(id, config?) → string`
`id` 为空 / `null` / `undefined` → `''`；以 `/` 开头或含 `://` 原样返回；否则 `config.voice.dir + id + config.voice.ext`。

### `createVoiceController(options) → voice`

| 选项 | 说明 |
| --- | --- |
| `audio`（必需） | `{ play(src, { onEnded, onError }) → boolean \| undefined, stop(), release?() }`；缺失或缺少 `play / stop` 抛错 |
| `config` | `defineConfig()` 结果 |
| `enabled` | 覆盖 `config.voice.enabled` |
| `skipDuringFast` | 覆盖 `config.voice.skipDuringFast` |
| `onState(ev)` | 事件回调 |
| `setTimer / clearTimer` | 可选注入定时器（看门狗用） |

**`onState(ev)` 事件对象**：`{ type, active, id, src, reason }`
- `type: 'play'`：开始播放，`reason: ''`
- `type: 'end'`：正常结束（`onended`），`reason: 'ended'`
- `type: 'error'`：`onerror`（`reason: 'error'`）或 `audio.play` 抛错 / 返回 `false`（`reason: 'play-failed'`）
- `type: 'timeout'`：看门狗到点强制停止，`reason: 'watchdog'`
- `type: 'stop'`：此前确实在播而被停下，`reason` 为 `'switch' | 'no-voice' | 'fast' | 'disabled' | 'user' | 'stop'` 等（`play` 内部的 `switch` 静默停止不通知）

| 方法 | 说明 |
| --- | --- |
| `play(id, { fast }?) → boolean` | 播一句。`enabled` 为假 → 停上一句、`stats.skips++`、返回 `false`；`fast && skipDuringFast` → 同上；`id` 为空 → 停上一句（`reason: 'no-voice'`）返回 `false`；否则先静默停上一句（`switch`）再起新的。`audio.play` 返回 `false` 或抛错 → 记 `errors`、发 `error(play-failed)`、返回 `false` |
| `stop(reason?) → boolean` | 停止当前语音（`reason` 默认 `'stop'`），不触发 `waitForEnd` 回调；返回此前是否在播 |
| `waitForEnd(cb, timeoutMs?) → boolean` | 当前没在念：同步执行 `cb('idle')` 并返回 `false`。正在念：登记回调并启动看门狗（默认 `config.voice.watchdogMs`），在 `end / error` 时回调 `'ended' / 'error'`，看门狗到点则强制 `audio.stop()`、作废迟到回调、`stats.timeouts++`、发 `timeout` 事件并回调 `'timeout'`。新的 `play / stop / cancelWait` 会让旧等待静默失效；重复调用替换旧回调 |
| `cancelWait()` | 清掉等待回调与看门狗（不改播放状态） |
| `destroy()` | 页面销毁：作废令牌、清等待、停音频、调用 `audio.release?.()` |
| `setEnabled(on) / setSkipDuringFast(on) / setWatchdogMs(ms)` | 运行时设置（`watchdogMs ≥ 100`） |
| `isActive() → boolean` | 当前是否在念 |
| `resolveSrc(id) → string` | 用当前配置解析路径 |
| `getState() → object` | `{ enabled, skipDuringFast, active, id, src, watchdogMs, stats: { plays, ends, errors, timeouts, stops, skips } }` |

令牌规则：`play` 成功时 `token` 递增并绑定本次回调；`halt / 看门狗 / destroy` 也会递增。`onEnded / onError` 到达时若令牌已变或已不活跃，直接忽略。

---

## 8. CG 视口：`cg.js`

### `createCgViewport({ config?, width?, height? }) → vp`
屏幕宽高默认取 `config.screen.width / height`。基准高度 `baseHeight = round(W × 9 / 16)`（432 → 243）。

| 方法 | 说明 |
| --- | --- |
| `reset() → state` | 回到 1.0×、16:9 铺满宽度、上下居中，退出放大模式，清掉拖动 / 滑块起手点 |
| `setScale(s) → state` | 设倍数（夹到 `[zoomMin, zoomMax]`，非数字忽略，与当前差 <0.0005 忽略）。以**屏幕中心为锚点**：缩放前后屏幕中心对着图上同一点 |
| `zoomIn() / zoomOut() → state` | 按 `zoomStep` 增减 |
| `toggleZoom() → boolean` | 未放大 → `zoomed = true` 并到 `zoomEnter`；已放大 → `zoomed = false` 并回 `zoomMin`。返回切换后的 `zoomed` |
| `setPos(left, top) → state` | 定位并按当前倍数夹紧 |
| `panBy(dx, dy) → state` | 相对位移并按当前倍数夹紧 |
| `beginPan(x, y)` | 拖动开始：记起手坐标与起手 `left/top`，`moved = false`。坐标非 number 记为 `null` |
| `movePan(x, y) → boolean` | 位移超过 4px 置 `moved = true`；仅当 `scale > zoomMin + 0.001` 时应用 `起手位置 + (手指位移 × panGain)` 并夹紧；返回 `moved` |
| `endPan()` | 清起手点 |
| `nudge(dir, step?) → boolean` | `dir: 'left' \| 'right' \| 'up' \| 'down'`；未放大返回 `false`；按 `step`（默认 `swipeStep`）平移并夹紧 |
| `beginSlider(x) / moveSlider(x) / endSlider()` | 放大滑块：以起手位置与起手倍数为基准，`Δscale = (x - 起手x) / sliderTravel × (zoomMax - zoomMin)`，交给 `setScale` |
| `getState() → state` | 见下 |

**夹紧规则** `clampPos(l, t, s)`：`w = round(W × s)`、`h = round(baseHeight × s)`；`w ≤ W` 时 `left = round((W - w)/2)`（居中），否则 `left ∈ [W - w, 0]`；`top` 同理按 `h` 与 `H` 比较。

**`state` 字段**：

| 字段 | 说明 |
| --- | --- |
| `scale` | 当前倍数 |
| `left / top / width / height` | 视口几何（px，整数） |
| `baseHeight` | 1.0× 时的高度（`round(W×9/16)`） |
| `zoomed` | 是否处于放大模式（`toggleZoom` 的开关状态） |
| `canPan` | `scale > zoomMin + 0.001` |
| `canPanX / canPanY` | `width > W` / `height > H`（该方向是否真的能拖） |
| `moved` | 本次拖动是否超过阈值 |
| `zoomMin / zoomMax` | 缩放范围 |
| `style` | `'left: …px; top: …px; width: …px; height: …px;'` 直接写进 `<image style>` |
| `fillStyle` | `'width: …px;'` 进度条宽 = `round(ratio × sliderRange)`（`ratio > 0` 时至少 2px） |
| `knobStyle` | `'left: …px;'` 滑块位置 = `round(ratio × sliderTravel)` |
| `scaleText` | 如 `'1.0×'`、`'2.5×'`、`'1.25×'`（整数倍保留一位小数） |

其中 `ratio = clamp((scale - zoomMin) / (zoomMax - zoomMin), 0, 1)`。

---

## 9. 交互工具：`ui.js`

### `readX(e) / readY(e) → number | null`
依次尝试 `e.touches[0]` → `e.changedTouches[0]` → `e` 本身，再依次取 `clientX/Y`、`pageX/Y`、`x/y`、`offsetX/Y`；都取不到返回 `null`。

### `readDir(e) → string`
依次取 `e.direction`、`e.detail.direction`、`e.target.direction`；取不到返回 `''`（Vela `onswipe` 的常见方向值：`'left' | 'right' | 'up' | 'down'`）。

### `createIdleWatcher({ idleMs?, onChange?, setTimer?, clearTimer? }) → watcher`
`idleMs` 默认 `DEFAULT_CONFIG.cg.idleMs`（2000）。

| 方法 | 说明 |
| --- | --- |
| `touch()` | 唤醒 UI（`onChange(true)`，值变化才触发）并重新计时 |
| `setTouching(v)` | 按住 / 拖动中：`touching = true` 时到点会顺延一个周期，松手后重新计满 `idleMs` |
| `hide()` | 立即隐藏并清计时 |
| `stop()` | 清计时并复位 `touching`（`onHide / onDestroy`） |
| `isShown() / isTouching() → boolean` | 当前状态 |

初始 `shown = false`（调用 `touch()` 后才显示）。

---

## 10. Vela 适配层：`vela/*.js`

> 这些文件 `import` 了 `@system.*`，只能在 Vela 快应用构建中引用；核心层与单元测试不引用它们。

### `createVelaStorage() → { get, set }`（`vela/storage.js`）
包装 `@system.storage`：`get` 以 `default: ''` 读取，成功回 `v || ''`，失败回 `''`；`set` 成功回调 `true`，失败回调 `false`。需要 `manifest.json` 声明 `system.storage`。

### `createVelaAudio() → { play, stop, release }`（`vela/audio.js`）
包装全局单例 `@system.audio`：
- `play(src, { onEnded, onError })`：把回调挂到 `audio.onended / audio.onerror`，设 `audio.src` 后 `audio.play()`；任何异常返回 `false`。
- `stop()`：`audio.stop()`（吞异常）。
- `release()`：`audio.onended = null; audio.onerror = null`（由 `voice.destroy()` 调用，避免单例回调打到已销毁页面）。

需要 `manifest.json` 声明 `system.audio`。

### `createKeepScreenOn() → (on) => void`（`vela/device.js`）
包装 `@system.brightness.setKeepScreenOn({ keepScreenOn: !!on })`；固件不支持时静默忽略。需要 `manifest.json` 声明 `system.brightness`。

### `vela/index.js`
统一导出以上三个工厂。

---

## 11. 安装脚本：`tools/install.js`

```bash
node tools/install.js <快应用工程目录> [--quiet]
```

- 把 `src/` 下所有 `.js`（含 `vela/`）复制到 `<app>/src/framework/`（先清空旧目录）。
- 写入 `<app>/src/framework/manifest.json`：`{ name, version, files }`，供工程构建脚本核对「装进去的就是当前框架」。
- 目标目录没有 `src/` 时报错退出；`--quiet` 不打印成功信息。
