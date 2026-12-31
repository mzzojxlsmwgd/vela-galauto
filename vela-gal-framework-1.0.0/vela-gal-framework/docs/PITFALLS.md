# 踩坑与解决（PITFALLS）

这份清单是开发 `vela-gal-framework`、调试台、模板工程与三个移植工程时**实际踩到并修掉**的问题，按「现象 → 原因 → 解决」记录，编号固定，供检索与引用。

- 平台：红米手表 6（432×514，Vela 快应用），Windows 11 + Node 22 + aiot-toolkit 2.0.5 + Python 3.12。
- 每条末尾的 `[代码]` 表示对应文件/脚本里有现成的防护或校验，可直接照抄。

---

## 一、Vela 页面与运行时

### 1. `data` 与 `protected / public / private` 不能共存
- **现象**：页面运行异常，或声明块被忽略。
- **原因**：Vela 页面 VM 禁止同时声明 `data` 与 `public/protected/private` 任意一个。
- **解决**：全工程统一只用 `protected` 声明绑定状态，不写 `data`。
- `[代码]` 构建 preflight 会扫每个 `.ux` 的 `<script>`，发现共存直接报错（`tools/build.js`）。

### 2. `protected` 里不要写对象 / 数组字面量
- **现象**：preflight 报「顶层字面量属性」；个别固件上初始化时机不对导致值为空。
- **原因**：`protected: { scene: { bg: 'rain' } }` 这类写法在部分版本不可靠。
- **解决**：`protected` 只放 `null / '' / 0 / false` 之类的初值，对象与数组在 `onInit()` 里显式赋值。
- `[代码]` `game.ux` 的 `this.scene = { ... }`、`this.crRows = buildCreditRows()` 都在 `onInit` 里。

### 3. `<list-item>` 必须带 `type="default"`
- **现象**：列表不渲染或点击错位。
- **原因**：Vela 的 `list-item` 必须指定类型。
- **解决**：所有 `<list-item>` 写 `type="default"`（gallery / about / game 感谢名单 / 调试台各列表页）。
- `[代码]` 版面检查器与构建 preflight 都会检查。

### 4. `<image>` 必须显式 `object-fit`
- **现象**：图片拉伸变形或布局不可预期。
- **解决**：背景 / CG 用 `object-fit: fill`（尺寸已按比例裁好），立绘用 `object-fit: contain`。
- `[代码]` `check_layout_w6.py` 检查缺 `object-fit` 的 `<image>`。

### 5. 不用 CSS `animation` / `transform`：逐帧 `setTimeout` 写 `left / top / width / height / opacity`
- **现象**：动画在手表固件上不生效、掉帧，或动画期间点击 / 布局错乱。
- **解决**：闪白 = 逐帧改白幕 `opacity`；抖动 = 逐帧改各层 `left/top`；CG 缩放拖动 = 逐帧改 `width/height/left/top`。帧序列、令牌、取整都在框架核心层算好，页面只写样式。

### 6. 半透明用 `rgba(...)`，全屏白幕用叶子节点 + `opacity`
- **现象**：整块 `opacity` 会让子节点一起变淡、文字发灰、性能变差。
- **解决**：卡片 / 遮罩背景用 `background-color: rgba(8, 12, 24, 0.72)`；只有全屏白幕 `.fx-flash` 是**叶子节点**（没有子节点），才用 `opacity: {{fxOpacity}}`。

### 7. 全屏白幕要挂 `onclick` 吞掉点击
- **现象**：闪白那 ~300ms 里用户点屏幕，点击穿透到下面的对话框 / 按钮，直接跳到下一句或误触。
- **解决**：白幕元素挂 `onclick="onFlashTap"`（空函数），且渲染顺序在所有可点元素之后（最上层）。
- `[代码]` `game.ux` 的 `.fx-flash`。

### 8. `line-height` 必须写在 `font-size` 之后
- **现象**：版面检查器的 `uxcss.py` 解析样式时把行高算错，误报溢出。
- **原因**：`uxcss.py` 按声明顺序解析，`line-height` 依赖 `font-size` 的上下文。
- **解决**：`.line` 的 style 固定写 `font-size: {{fs}}px; line-height: {{lh}}px; ...`；静态样式里同样顺序。

### 9. 圆角遮挡：按 r=96 内缩（r=112 只提示）
- **现象**：真机上左上角标题、右上角返回键、底部按钮被屏幕圆角切掉。最初检查器按 r=26 估算，完全没发现。
- **原因**：红米手表 6 四角实际圆角半径约 70–100，检查器口径偏小。
- **解决**：检查器 `R_W6 = 96`（`R_W5 = 112` 仅作更圆屏的 INFO 提示）；统一内缩：标题 `left 60 / top 12`、返回键 `left 328 / top 32`、主内容横向 `40..392`（宽 352）；右下角按钮注意 r=112 提示。
- `[代码]` `tools/check_layout_w6.py`。通过标准：`致命/高 0，圆角警告 0`。

### 10. 抖动会露黑边；文字层不要跟着抖
- **现象**：抖到 ±4~6px 时屏幕边缘露出底色；如果整个根容器一起抖，对话框和按钮也在晃，很晕。
- **解决**：把画面层（背景 / 立绘 / CG）整体放进一个比屏幕大一圈的容器，外层再用 `overflow: hidden` 的屏幕大小容器裁掉多余部分，只对画面层做逐帧位移：
  - 模板工程（7 页版）：`.viewport`（432×514 `overflow: hidden`）> `.scene`（440×522，基址 `left/top = -4,-4`），`onShift` 写 `fxX = -4 + x`、`fxY = -4 + y`；背景 `.bg` 440×522，CG `.cgwide` 928×522（`left: -244; top: 0`，16:9 按 514 高居中裁切）；立绘 / 机器人 / 头像坐标各 +4 抵消 `-4` 基址（`.spclip`、`.sph-c`、`.sp-b/.sp-d/.sp-i/.sp-j`）。对话框、HUD、选项、菜单**不动**。
  - 调试台：`.bg` 是 440×522 / -4（历史值），与模板同口径；旧模板的 `444×528 / -6` 已不再使用，不要混用。
- `[代码]` `game.ux` 的 `onShift` 回调、`.viewport` / `.scene` 样式；`import_pack.py` 的背景裁切是屏幕尺寸 432×514，`.bg` 的 440×522 是显示层放大，两者不冲突。

### 11. 闪白 / 抖动是事件：不进存档，`stop()` 要归零并作废旧定时器
- **现象**：回退 / 读档后画面还停在偏移状态；连续触发时两套帧序列互相打架。
- **解决**：框架每次 `play*` 递增令牌，旧定时器回调直接作废；`stop()` 归零并回调一次 `onFlash(false, 0)` / `onShift(0, 0)`；开菜单、回退、离开页面、快进都要 `stop()`。特效不写进快照。

### 12. `@system.audio` 是全局单例：回调统一挂 / 摘
- **现象**：退出语音页再进 CG 页，`onended` 回调还指着已销毁的页面；或换句后上一句的 `onended` 触发下一句。
- **解决**：适配层 `vela/audio.js` 统一 `play/stop/release`，`release()` 把 `onended/onerror` 置空；页面 `onDestroy` 必须 `voice.destroy()`；核心层用令牌忽略迟到回调。

### 13. `onHide / onDestroy` 必须清定时器、停特效 / 语音 / 空闲计时
- **现象**：切到设置页后正篇的自动播放定时器仍在跑，回来发现剧情已经跳了好几句；或回调打到已销毁页面报错。
- **解决**：`onHide` 清所有 `setTimeout`、关自动与快进、`voice.stop('hide')`、`fx.stop()`、`keepOn(false)`、`watcher.stop()`；`onDestroy` 再 `fx.stop()` + `voice.destroy()`。

### 14. 设置页改完返回要立即生效
- **现象**：设置里关了抖动，回到正篇还在抖；或字号改了没重排。
- **解决**：`onShow` 重新 `store.loadSettings(...)`，在回调里 `applySettings()`：`fx.setEnabled('flash' / 'shake')`、`voice.setEnabled`、`history.setAllowChoice`，然后 `renderLine(true)` 重排当前页并重新 `schedule()`。屏幕常亮 `keepOn(true)` 也要放在异步回调里（`onShow` 外层调用时设置还没读回来）。

---

## 二、框架行为与剧本

### 15. 回退栈：`allowChoice` 的两种语义 + 容量裁剪
- **现象**：从分支第一句回退，有时能回到选项界面，有时停在分支里；容量调小后退不回选项前。
- **原因**：`allowChoice: true` 允许跨过已做的选择，目标帧是**选项界面**（应用按快照恢复选项列表可重选）；`false` 时选项是边界，`blockedReason() === 'choice'`。另外 `limit` 是栈容量，容量 3 且已推进到 A3 时 C1 已被挤掉，自然退不回去。
- **解决**：默认 `allowChoice: true, limit: 60`；回退失败按 `blockedReason()` 给出准确提示（`choice` → 「选项之后不能回退（可在设置打开跨选项回退）」，`empty` → 「已经是最早的一句了」）；设置页提供 `allowChoice` 开关。

### 16. 自动播放与语音：等 `waitForEnd`，带看门狗；无语音句停上一句
- **现象**：自动播放时语音还没念完就翻页；无语音的句子一直响着上一句；语音回调丢失导致自动播放卡死。
- **解决**：`autoOn` 时若 `voice.isActive() && CFG.voice.autoWait` → `voice.waitForEnd(cb)`，结束后再 `autoDelay(text, settings.autoMs, CFG)`；`vo: ''` / `mute` 的句子 `voice.play('')` 停掉上一句；看门狗 15s 超时强制回调 `'timeout'`；快进时 `skipDuringFast` 静音。

### 17. 选项 / 结束节点不配音；语音 id 规则要三处一致
- **现象**：构建校验报「rpk 含 `common/voice/s6.mp3`（选项节点不应生成语音）」；或校验里写死 `e05.mp3` 但节点键其实是 `e5`，构建直接失败。
- **解决**：规则统一为——编译后的剧本节点只认 `vo` 字段（`import_pack.py` 在编译时把「节点键 / `vo` 覆盖」落成 `vo` 字符串；`vo` 为空 / `mute: true` / 选项 / 结束节点都不写 `vo`）；`tools/export_lines.js` 收集 `n.t === 's'` 且 `n.vo` 非空的 id，`gen_voice.py` 与 `game.ux` 的 `voiceId(node)` 用同一规则；`build.js` 里写死的样本名必须与实际 `vo` 一致（或干脆不写死）。

### 18. 文本分页公式
- **现象**：长句溢出对话框、最后一页只有一行却提前翻页、带说话人时压到名字。
- **解决**：`cpl = floor(320 / fontSize)`；`top = who ? 34 : 16`；`lpp = floor((136 - top - 8) / (fontSize + 6))`；`paginateText(text, cpl, lpp)`。默认字号 20：有说话人 3 行 × 16 字，旁白 4 行 × 16 字；设置改字号后重新计算并重排当前页。

### 19. 设置项归一化与兼容
- **现象**：旧存档里 `longpress: true` 导致设置页显示错乱；`fast` 被存进设置后下次启动一直在快进。
- **解决**：`normalizeSettings(raw, CFG)` 读回即夹紧并兼容旧布尔值（`true → 'hide'`、`false → 'off'`），丢弃旧字段 `auto / autoSpeed`；`saveSettings` 强制去掉 `fast`；`fast` 只是运行时临时状态。

### 20. `fx` 数组是「同时开始」不是「先后播放」
- **现象**：写 `"fx": ["flash", {"kind":"shake"}]` 以为先闪后抖，实际同时开始。
- **解决**：`playFx` 对数组逐项 `fx.play`，两个特效各有自己的令牌所以能并存；要先后播放就拆成两个连续节点。

---

## 三、构建与工具链

### 21. aiot 的 safe-delete 卡超时，产出旧包
- **现象**：`aiot build` 卡很久后超时，或构建「成功」但 `dist/` 里还是上一次的包。
- **原因**：本机 aiot 用 fs-extra 删旧 `build/`、`dist/` 时被 safe-delete 机制卡住，迁移临时工程失败。
- **解决**：**每次构建前先 `rm -rf build dist`**；`tools/build.js` 已经内置（还会先删 `../.temp_<工程名>`）。手动跑 `aiot build` 时请自己先删。

### 22. `Migrate temporary project EPERM`
- **现象**：aiot 在 `afterCompile: Migrate temporary project` 报 `EPERM`，偶发。
- **解决**：直接重跑 `npm run build`（实测第二次即成功）；`build.js` 在 aiot 退出码非 0 时会提示「若产物存在则忽略」，随后仍会校验 rpk。

### 23. `ModuleNotFoundError: No module named 'PIL'` / `'edge_tts'`
- **现象**：`python tools/gen_assets.py`、`gen_voice.py` 直接报缺模块。
- **原因**：机器上系统 `python` 是 3.13，没装依赖；装了 Pillow 13 + edge-tts 的是另一个 3.12 解释器。
- **解决**：统一用**装了依赖的那个 python**（本机 `C:/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe`），或 `python -m pip install pillow edge-tts`。

### 24. ffmpeg 找不到 / 语音规格不对
- **现象**：语音合成或导入时找不到 ffmpeg；或转出来的 MP3 在手表上不播。
- **解决**：查找顺序 `FFMPEG` 环境变量 → `PATH` → 默认路径 `C:/tmp/ffdl/x/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe`；转码固定 `-ac 1 -ar 22050 -b:a 24k`（单声道 22.05 kHz 24 kbps），三个脚本（调试台 `gen_voice.py`、模板 `gen_voice.py`、`import_pack.py`）一致。

### 25. `MODULE_TYPELESS_PACKAGE_JSON` 警告：忽略，别加 `"type": "module"`
- **现象**：调试台 `node tools/export_lines.js` 打印 `MODULE_TYPELESS_PACKAGE_JSON` 警告（旧模板 `story.js` 时代也有；新模板直接读 `story/*.txt`，没有此警告）。
- **原因**：`src/common/demo.js` 是 ESM（`export const ...`），`package.json` 没有 `"type": "module"`。
- **解决**：**不要**给 `package.json` 加 `"type": "module"`——`tools/*.js`（`build.js`、`sync-framework.js`、`export_lines.js`）是 CommonJS，加了会全部报错。警告无害，忽略。

### 26. preflight 的「顶层字面量」误报
- **现象**：`export default {` 下一行写 `defineConfig({` 再换行缩进 2 空格，会被 preflight 当成「顶层字面量属性」警告。
- **解决**：`defineConfig({\n    ...` 统一缩进 4 空格（只有 `^ {2}key:` 才被当成页面 VM 属性）；真正的页面状态仍在 `onInit` 里赋值。preflight 的字面量只是警告，`data` 与 `protected` 共存才是错误。

### 27. 框架模块不会单独成为 rpk 条目
- **现象**：解包 rpk 找不到 `framework/fx.js` 之类的独立文件，以为框架没打进去。
- **原因**：webpack 把 ESM 源码内联进引用它的页面 bundle。
- **解决**：核对时解压页面 JS 查框架标记字符串：模板（7 页版）`game.js` 含 `createFxController / createVoiceController`，`settings.js` 含 `normalizeSettings`（CG 查看器是模板页面自带实现，不查 `createCgViewport`）；调试台另查 `flash.js / shake.js / rollback.js / voice.js / cg.js` 里的 `createFxController / createRollbackHistory / createVoiceController / createCgViewport / createIdleWatcher`。
- `[代码]` `tools/build.js` 的 `readEntry` + `marks`。

### 28. `manifest.json` 的路由 / features / 页面必须齐全
- **现象**：真机白屏、跳转失败、语音无声或屏幕常亮不生效。
- **解决**：`router.pages` 的 7 条路由（模板：`pages/index`、`pages/game`、`pages/saves`、`pages/chapters`、`pages/cg`、`pages/settings`、`pages/about`；调试台另 7 条）与 `src/pages/<名>/<名>.ux` 一一对应；`features` 必须声明 `system.router`、`system.storage`、`system.file`（剧本 `story/index.txt` 与分块要用 `@system.file` 读）、`system.prompt`、`system.audio`、`system.brightness`（框架的 `vela/device.js` 引入 `@system.brightness`，漏了常亮功能直接报错）。构建 preflight 全部核对。

### 29. 解包 rpk 时同时看到 `framework/` 目录和页面里的框架代码，是正常的
- **现象**：`rpk_unpack.py tree` 列出 `framework/*.js`，`cat pages/game/game.js` 里又有一份框架代码，包体积也比预期大。
- **原因**：`sync-framework` 把框架复制进了 `src/framework/`，aiot 把 `src` 下所有 `.js` 都收进包；运行时生效的是页面 bundle 里内联的那份，`framework/` 是冗余副本。
- **解决**：不用管；不要在 `src/framework/` 里手改（改 `vela-gal-framework/src/` 再 `sync`）。

---

## 四、素材与语音

### 30. 输出图片一律 PNG 8-bit 调色板，不用 JPEG
- **现象**：JPEG 在手表上解码不可靠（花屏 / 加载慢）；真彩 PNG 体积又太大。
- **解决**：全部用 Pillow `Image.quantize(colors=48或64, method=Image.FASTOCTREE)` 存 P 模式 PNG（`optimize=True`，不加抖动）。实测 960×540 CG 约 10–20 KB，444×528 背景约 5–10 KB，整套 21 张调试素材约 0.2 MB。
- `[代码]` `gen_assets.py` 的 `save_p8`、`import_pack.py` 的 `save_png`。

### 31. 透明立绘的量化
- **现象**：以为 Pillow 的 `quantize` 不支持 RGBA，准备自己写调色板。
- **解决**：Pillow 13 的 `RGBA.quantize(colors=64, method=Image.FASTOCTREE)` 直接可用，透明通道会保留（实测透明像素与不透明像素都正确）。立绘先 `getbbox()` 裁掉透明边，再等比缩放到 200×250 框内，水平居中、**底部对齐**。

### 32. 程序化绘图的具体坑（`gen_assets.py`）
- **极光太暗 / 光斑太显眼**：`draw_aurora` 逐列叠加时 alpha 过低（0.85/0.75/0.55 才够亮）、高度太矮、`blur` 半径太小；`control` 背景左上角暖色 `glow(64,44,110,90)` 太抢眼，改 `glow(40,20,56,40)`。改完要重新出图并目视核对。
- **`int()` 参数是复数**：`draw_aurora` 里 `(y - y0)` 可能为负，`int()` 前要 `ys = int(math.ceil(y0))` 且 `t = max(0.0, min(1.0, (y - y0) / height))`。
- **纯白 CG**：直接 `Image.new('RGB', (960, 540), (255, 255, 255))` 存调色板 PNG，不要叠加任何文字 / 水印。
- 生成脚本会用到 Windows 自带字体（微软雅黑 / Segoe UI）渲染标题，成品只含位图、不含字体文件；非 Windows 机器重跑时字体会回退。

### 33. 素材数量与构建校验联动
- **现象**：剧本改了（删了角色 / 背景 / 大量 CG），`build.js` 里写死的预期数量对不上，一直报 ⚠ 或误报失败。
- **解决**：调试台 `build.js` 的预期数量按当前工程固定（21 PNG / 5 MP3 / 9 CG / 3 BG / 3 舞台 / 3 缩略图）；模板 `build.js` 不写死数量，只核对必需条目（7 页 + icon/logo/home + `story/index.txt`）、打印 `剧本块: N`，并按 `export_lines.js` 的 `wantVoice` 打 ⚠ 警告；改剧本后同步改校验。

### 34. TTS 合成语音的注意点
- 音色：调试台用 `XiaoyiNeural` + `YunxiNeural` 做换声对比；模板示例旁白 `zh-CN-XiaoxiaoNeural`、主角 `zh-CN-YunxiNeural`（`tools/gen_voice.py` 顶部 `VOICES` 按说话人配）；英文 `test` 直接合成即可，会读成英文单词。
- 模板新版 `gen_voice.py` 不再生成 `voice_data.js`，语音 id 直接取自节点 `vo`；调试台 `--keep` 只按已有 mp3 重建 `voice_data.js`；`gen_voice.py v0 v1` 只重做指定 id；默认重做全部并**清理已不存在的旧 mp3**。
- 每条语音都会打一行「id / 说话人 / 时长 / 字节 / 文本」。
- 合成依赖网络（Edge TTS），离线时只能 `--keep`。

---

## 五、解包与导入

### 35. RPA 里的偏移是绝对偏移
- **现象**：自建合成归档测试时，解出的字节错位。
- **原因**：`index_offset` 与每个条目的 `offset` 都从**文件开头**算，不是从数据区算；写测试归档时要先算好文件头长度再写偏移。
- **解决**：`rpa_unpack.py` 直接 `f.seek(offset)` 读；`verify` 子命令逐条核对长度。

### 36. 读 RPA 索引不要直接 `pickle.loads`
- **风险**：索引是 pickle，恶意归档可以在反序列化时执行任意代码。
- **解决**：`SafeUnpickler` 只放行基础容器与标量类型，兼容 Python 2 的 `__builtin__.unicode/long` 写法，其它类一律抛错。
- `[代码]` `tools/unpack/rpa_unpack.py`。

### 37. 归档条目名可能带 `../`
- **风险**：解包时写出到输出目录之外。
- **解决**：`rpa_unpack.py` 的 `safe_join`、`rpk_unpack.py` 的 `safe_name` 都做规范化并拒绝越界路径。

### 38. `import_pack.py` 的行为
- 导入前会**清空** `img/{bg,sp,cg,t}` 与 `voice/` 里的旧 png/mp3/jpg，不会残留上一次的素材；`story/index.txt` + `chunk-*.txt`、`assets.js`、`cglist.js`、`home.png`、`logo.png`、`icon.png` 会被重写。
- 缺语音只警告不中止（对应台词静音）；找不到 ffmpeg 时语音跳过并警告（可设 `FFMPEG` 或 `--no-voice`）。
- `--dry-run` 会跑完校验并打印统计，但不写任何文件。
- 修改 `meta.json` 后直接重跑即可；`credits.js` 不会被覆盖。
- 旧版模板产物（`story.js` / `voice_data.js` / `img/bg/title.png`）不再生成；内容包里的 `subtitle` / `who` / `prompt` 字段被忽略但不报错。

### 39. 版本号校验的读取位置
- **现象**：把鸣谢正文从 `about.ux` 抽到 `credits.js` 后，构建 preflight 报「about.ux 的版本号与 manifest 不一致」。
- **解决**：校验改为同时读 `about.ux` 与 `credits.js`（starport），模板工程读 `credits.js` 里的 `模板 v<versionName>`；升级 `manifest.json` 的 `versionName` 时同步改 `credits.js` 最后一行。

### 40. 背景尺寸与抖动基址必须三处一致
- 模板（7 页版）：`import_pack.py` 的背景裁切是屏幕尺寸 `432×514`；`game.ux` 的 `.scene` 是 `440×522`、`left/top: -4`，`onShift` 写 `-4 + x / -4 + y`，`.bg` 铺满 `.scene`（440×522），`.cgwide` 928×522（`left: -244`）。立绘 / 机器人 / 头像坐标里的 `+4` 是抵消 `-4` 基址的，改基址要一起改。
- 调试台：`.bg` 440×522 / -4（同口径）。
- 旧模板的 `444×528 / -6` 已弃用；改任何一处都要同步另外几处，并重跑版面检查。

---

## 六、流程与发布

### 41. 发行包剥离素材后，先跑生成器或导入再构建
- 发行包不含任何 PNG / MP3；模板工程直接 `npm run build` 会被 preflight 拦下并提示「缺少 common/icon.png（先跑 npm run assets，或用 tools/import_pack.py 导入内容包）」。
- 调试台先 `python tools/gen_assets.py && python tools/gen_voice.py`；模板工程跑同样两条（占位示例）或 `python tools/import_pack.py --pack <内容包>`。

### 42. 素材版权
- 调试台与模板的示例素材**全部**由脚本程序化生成（Pillow）或 TTS 合成（Edge TTS），文本原创，不含任何 gal 作品素材、角色名或台词。
- 通过 `import_pack.py` 导入的素材版权归原作者所有，只限合法授权范围内自用；不要随发行包分发。

### 43. 尚未真机验证的部分（诚实声明）
以下行为只在代码、单元测试与静态检查层面验证过，**没有在手表上实测**，首次真机部署时请重点确认：
1. `@system.audio` 播放 24 kbps MP3、`onended` 回调与看门狗超时；
2. 全屏白幕 `opacity` 逐帧变化与点击拦截；
3. 抖动逐帧 `left/top` 是否流畅、是否露边；
4. CG 放大 / 拖动 / 滑块 / 2 秒空闲隐藏 UI 的手感；
5. 自动播放等待语音结束再翻页；
6. 标题页「继续」在选项 / CG / 结算各状态的恢复；
7. 设置修改后返回正篇是否立即生效；
8. 圆角（r≈96）处标题、返回键、底栏与面板是否被切；
9. 内容包导入后的图片清晰度与调色板量化观感（48/64 色是否够用）。

### 44. 发布前的机械核对
- 发行目录内**零二进制素材**：`find release -type f \( -name '*.png' -o -name '*.mp3' -o -name '*.jpg' -o -name '*.rpk' \)` 应为空。
- 生成 `MANIFEST.sha256`（`sha256sum` 格式），解压后可用 `sha256sum -c MANIFEST.sha256` 校验。
- 框架测试 46 项全过；从发行包复制一份到干净目录，按 [AI_REPRODUCE.md](AI_REPRODUCE.md) 跑一遍「生成素材 → 版面检查 → 构建 → 核对 rpk」。

### 45. 剧本编译器下标不能按 `nodes` 的键序号算
- **现象**：导入示例包后，坏结局的 `{t:'j'}` 指向了自己（`j:8`），点进坏结局后死循环；`chapters[].start` 也偏小。
- **原因**：`compile_story()` 里 `pc_of = {k: i for i, k in enumerate(keys)}` 假设「一个内容包节点 = 节点流一条」。但普通节点在 `next` 不是紧邻下一个节点、或没有 `next` 时，会在后面**多插一条** `{t:'j'}` 或 `{t:'e'}`，于是后面所有节点在节点流里的真实下标都后移了。
- **解决**：先按实际输出条数累计出 `pc_of`（普通节点占 1 条 + 需要额外 j/e 时再 +1；choice / end 占 1 条），再按同一顺序输出并填 `j` / `chapters[].start`。修复后示例包编译成 10 条：`… 好结局 j9 → 坏结局 vo8 → e(9)`。
- `[代码]` `template-app/tools/import_pack.py` 的 `compile_story()`。

### 46. 版面检查器的 `parse_template` 遇闭标签误弹栈
- **现象**：模板改成 7 页版后，`check_layout_w6.py` 对 `cg.ux` 报 `HIGH cgclip 超出屏幕 x=-4 y=-4 w=440 h=522`，但页面在真机 / 预览里并没有问题。
- **原因**：`uxcss.py` 的 `parse_template` 把 `<image>`、`<input>`、`<slider>` 当普通容器入栈，遇到 `</image>` 之类的闭标签时又把外层容器（`.viewport` / `.bgclip`）弹掉了，`overflow: hidden` 的裁切传递失效，于是「比屏幕大一圈」的抖动画面层被判成越界。
- **解决**：`parse_template` 里遇到闭标签且 `tag in ('image', 'input', 'slider')` 时直接 `continue`（这些标签不入栈）；修复后 7 页「致命/高 0，圆角警告 0」。
- `[代码]` `template-app/tools/uxcss.py`、`tools/check_layout_w6.py`。

### 47. 模板 UI 要「原样沿用既有 7 页方案」，只叠加能力
- **需求**：把「做 gal 的方式」做成可复现的模板时，**不要重新设计 UI**——页面、阅读引擎、设置项布局全部沿用个人私下移植实验中定下的 7 页方案；框架只负责把闪白 / 抖动 / 语音接进去。
- **做法**：
  1. 直接复制既有移植工程的 `src/pages/*`（7 页）、`src/common/reader.js`、`src/app.ux`、`tools/check_layout_w6.py`、`tools/uxcss.py` 作为模板基底；
  2. `reader.js` 只在 `DEFAULT_SETTINGS` / `normalizeSettings` 增加 `fx / shake / voice` 三个开关；
  3. `game.ux` 只改 5 处：import 框架、`CFG = defineConfig(...)`、`onInit` 建 `fx` / `voice` 控制器、`playSay` 里 `playFx(node.fx)` + `voice.play(voiceId(node))`、`scheduleAuto` 里 `voice.waitForEnd(fire)`；另外 `onHide` / `onDestroy` / 开菜单 / 回退 / 快进时 `stop()`；
  4. 模板层把背景 / 立绘 / CG 包进 `.viewport > .scene` 并加 `.fx-flash`，其余样式不动；
  5. `settings.ux` 把原来的实时预览块换成「画面效果」三个药丸（闪白 / 抖动 / 语音），读写上面三个开关；
  6. `about.ux` 改为 7 页方案的样式并读 `common/credits.js`（`'s'/'p'/'g'` 行，按 26 字折行），去掉彩蛋。
- **不要**顺手改页面布局、文案、交互或加新页面；用户明确说过「不要再做其他没必要的修改了」。

### 48. 闪白层盖住 HUD 与正文后，点击 / 滑动会被它截走
- **现象**：`.fx-flash` 是 432×514 的顶层叶子节点，闪白 ~315ms 内它挡在对话框与 HUD 上面：如果它不接 `onclick`，这段时间里的点击会被「吃掉」（点屏幕没反应）；而滑动 / 长按手势也会被它截断。
- **解决**：`.fx-flash` 放在模板**最末尾**（渲染在最上层，盖住 HUD 与正文），`if="{{fxShow}}"` + `style="opacity: {{fxOpacity}}"`；`onclick="onTap"` 让它和平时一样走翻页 / 推进逻辑（不改变原有的点击语义），`onswipe="blockSwipe"`（空函数）拦住右滑 / 下滑手势；`opacity` 逐帧由框架 `fx` 控制器推，不用 CSS animation。
- `[代码]` `template-app/src/pages/game/game.ux` 的 `.fx-flash` 与 `onTap` / `blockSwipe`。

---

## 七、移植现成作品（宴 / Utage、Unity 资源等）

以下 9 条来自一次《宴》（Utage，Unity IL2CPP）作品的完整移植复盘：构建、版面、下标校验全过，但一上手玩全是 bug——根源几乎都在「把 Unity 资源里的字符串拍平成一条流、再靠固定窗口猜字段边界」的转换器写法。移植任何现成作品前先读这一节。

### 49. 标签被注释 / 紧跟的 Jump 吃掉，未知跳转默认落到结局
- **现象**：第一个三选项里，选其中两个分支走完直接显示「完」并记通关；`index.txt` 的 `trueEnd` 是最后一个节点，检查发现 `{"t":"j","j":13772}` 跨了 11,000+ 个节点。
- **原因**：跳转标签 `*合流へ_s02` 前面有 `//…` 注释、后面紧跟 `CharacterOff` + `Jump *03`。解析器只在「下一条 emit」时登记标签，又把 `Jump` 后的 `*label` 排除在标签定义之外，结果 `labels` 缺这个键；而 `next = labels.get(lab, end_key)` 找不到就默认落到最后一个节点（= 结局）。
- **解决**：① 先过滤 `//` 注释 token；② 标签后面若是 `Jump`，把标签登记为「该 Jump 的目标」（可多跳解析），且不要覆盖上一个节点的 `next`；③ 未解析的标签 / 跳转直接抛错并打印标签名与位置，**禁止**默认落结局；④ 导入后看 `check_story.py` 的「长距离跳结局」告警。
- `[代码]` `template-app/tools/check_story.py`（长距离跳结局告警）；外部转换器里不要写 `labels.get(lab, end_key)`。

### 50. 把 Unity / 宴 的字符串拍平后猜字段边界，说话人必然错位
- **现象**：主角与旁白大量没有名字，部分旁白被安到别的角色头上；全剧 13,762 句里带说话人的只有 4,005 句（29%），开头 3 句其实是诺瓦的带语音台词却显示成旁白。
- **原因**：宴的 Text 命令记录形如 `[角色名?, 表情?, 日文, 语音?, MessageWindow, 中文]`，相邻记录之间没有命令 token。转换器从 `MessageWindow` 往前盲抓 6 个 token、要求 `fields[0]` 是角色名，于是把上一条的中文 / 角色展示命令（如 `カルハ 微笑`）一起卷了进来。
- **解决**：优先按 Unity 序列化对象解析 `AdvCommand`（字段边界是确定的）；退而求其次：用**语音文件名**当说话人真值（`01_noir/…`→诺瓦、`02_karuha/…`→狩叶、`03_neri/…`→涅莉、`04_jibie/…`→野鸟、`05_hanae/…`→花江、`06_takase/…`→鹰世、`07_mashiro/…`→真白），无语音时只有 `[角色名, <Off>, 日文]` 或 `[角色名, 日文]` 才算说话，其余一律旁白。按语音真值校验：修正前 4,775 条可对齐语音台词里 1,463 条缺名、96 条错人；用该规则可恢复到约 7,700 句带名。
- `[代码]` `check_story.py` 的「带说话人的台词 < 35%」告警。

### 51. 角色别名没归一化，整个角色（名字 + 立绘）消失
- **现象**：某角色 389 条语音台词全部没有名字，17 张立绘一张没出现。
- **原因**：台词里的角色名是平假名 `ねり`，转换器的角色表与立绘查找表写的是片假名 `ネリ`；`ねり|表情` 查不到 → 说话人判定失败、Character 命令被丢弃。
- **解决**：维护「原文名 → 规范名」映射（`ねり` / `ねり大` → `ネリ`），查表前先归一化；`check_story.py` 的「角色立绘整组未使用」会直接点名 `neri（17 张）`。
- `[代码]` `check_story.py` 的 `sp_<char>_` 分组统计。

### 52. `CharacterOff` 不处理，立绘永远留在屏幕上
- **现象**：换场景后上一幕的角色还站着；全剧立绘状态连续 13,593 个节点没清空过。
- **原因**：宴的 `CharacterOff`（无参数，清空全部角色）被转换器直接 `k += 1` 跳过，只有 `[角色, <Off>]` 才清同角色槽位；1,648 次 `CharacterOff` 里 529 次到下一句之间没有任何新角色命令，但剧本立绘仍非空。
- **解决**：遇到 `CharacterOff` 就给下一节点写 `{l:null, c:null, r:null}`（清空全部槽位）；`check_story.py` 的「同一组立绘连续保持 > 250 个节点且换过背景」会报出来。
- `[代码]` `check_story.py` 的立绘连续性统计。

### 53. 缺少译文时把下一条命令 / 角色名当台词
- **现象**：游戏里出现台词「BgEventOff」「カルハ」和未翻译的「あの耳は？」；另有 3 条记录被静默丢弃。
- **原因**：`cn = tok[k+1]` 无条件取 `MessageWindow` 的下一个 token；该条没有中文时，下一个 token 就是下一条命令名或角色名。
- **解决**：只有下一个 token 不是命令名 / 角色名 / `*标签` / `レイヤー…` / 纯 ASCII 时才建节点，否则跳过并记日志；`check_story.py` 把命令名台词判为错误，把全假名 / 日文比例高的判为警告。

### 54. 章节按节点数均分、标题取背景名
- **现象**：章节页 10 章是「列車内 / 駅列車_昼 / 列車内 / …」，起点 0/1378/2756/… 全落在场景中间，HUD 左上角一直显示「列車内」。
- **原因**：转换器用 `round(n*i/10)` 均分节点、标题取该段出现最多的背景名；原作真正的 17 个 scenario 标签 `*01`…`*17` 被忽略了。
- **解决**：章节必须来自原作真实标签（`*01`…`*17` → 17 章，标题用「第 N 章」或原作章节名）；`check_story.py` 对「起点近似等距」「标题重复」「标题与背景图同名」分别告警。

### 55. 标题图与关于页：素材生成后要肉眼看
- **现象**：`logo.png`（360×180）里 10 个字字号过大，左右各裁掉半个字（alpha 墨迹 x=0..359 触边）；`home.png` 只是 432×617 的深蓝渐变，注释却说取自某张 CG；`about` 页仍是模板通用文案，`ABOUT_SUB` 写 v1.0.0 而 manifest 是 1.0.2。
- **解决**：文字 logo 按画布宽度自适应字号并留 ≥ 8px 边距，生成后用 `getbbox()` / alpha 列检查是否触边；标题底图要么用真实素材、要么删掉不实注释；`credits.js` 的 `ABOUT_SUB` 与 `manifest.versionName` 保持一致（`CREDITS` 末行 `模板 v…` 会被 build preflight 核对，但 `ABOUT_SUB` 不会）。

### 56. 语音没接就不要假装有
- **现象**：设置里有「语音」开关，实际全剧 5,034 条语音一条没打包、`vo` 全空，自动播放等待 / 看门狗空转。
- **解决**：要么按章裁剪接入（`--with-voice` + 转 22.05 kHz 单声道 24 kbps mp3，注意手表存储与 rpk 体积），要么在 README 与关于页明确写「无语音」；`check_story.py` 会在 voice 目录有文件但 `vo` 全空时告警。

### 57. 每次导入后跑 `check_story.py`
- 命令：`cd template-app && python tools/check_story.py`（或 `npm run check:story`，`npm run check` 已串上）。
- 判据：**错误必须为 0**；警告逐条看，至少「长距离跳结局」「章节近似等距 / 标题像背景名」「带名台词 < 35%」「整组立绘未使用」「立绘长期不清空」这几类不能留。
- 它只做静态检查，查不出「说话人安错人」「表情映射错位」这类语义问题——但能把这些问题的**信号**（比例异常、立绘不用、长期不清）逼出来；发布前再抽样 10~20 句对照原剧本。
- `[代码]` `template-app/tools/check_story.py`（只用标准库）。
