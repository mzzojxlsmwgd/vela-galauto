// vela-gal-framework · 配置
// 所有可调项集中在这里：应用只负责传入覆盖项，框架内部不再读任何全局常量。
// 约定：本文件不依赖任何 @system.* 模块，Node 与 Vela 都能直接加载。

export const FRAMEWORK_VERSION = '1.0.0'

export const AXES = ['y', 'x', 'xy']

export const DEFAULT_CONFIG = {
  screen: {
    width: 432,
    height: 514
  },
  storage: {
    prefix: '',
    settings: 'settings',
    saves: 'saves',
    autoSave: 'autoSave',
    seen: 'cgSeen',
    cleared: 'cleared'
  },
  reader: {
    size: { min: 14, max: 30, value: 20 },
    speed: { min: 0, max: 120, value: 28 },
    autoMs: { min: 0, max: 200, value: 0 },
    autoBase: 700,
    autoMin: 1200,
    autoMax: 12000,
    fastGaps: [220, 60],       // 快进档位：220ms/句（快）、60ms/句（极快）
    longpress: 'off'           // 'off' | 'hide' | 'fast'
  },
  fx: {
    skipDuringFast: true,
    flash: {
      enabled: false,
      peak: 0.9,               // 峰值不透明度
      frameMs: 45,
      // 相对强度序列；实际 opacity = round3(peak × frame)
      frames: [0, 0.5, 1, 1, 0.5, 0.1333, 0]
    },
    shake: {
      enabled: false,
      axis: 'y',               // 'y' 纵向 vpunch（原版）/ 'x' 横向 hpunch / 'xy' 双向
      amplitude: 4,            // 峰值位移 px（1080p 的 10px 换算到 514 高 ≈ 4.8）
      frameMs: 32,
      // 相对位移序列；实际位移 = round(amplitude × frame)
      frames: [0, 1, 0.75, 0, -0.75, -1, -0.25, 0]
    }
  },
  rollback: {
    limit: 60,                 // 历史栈容量（条）
    repeatMs: 180,             // 连续快退的步进间隔
    allowChoice: true,         // 是否允许跨过已做的选择、回到选项界面重选
    swipe: true                // 右滑是否触发回退一句
  },
  voice: {
    dir: '/common/voice/',     // 语音目录（必须以 / 结尾）
    ext: '.mp3',
    enabled: true,
    skipDuringFast: true,      // 快进时不念
    autoWait: true,            // 自动播放时等语音念完再计停留
    watchdogMs: 15000          // onended 不回来时的兜底超时
  },
  cg: {
    zoomMin: 1.0,
    zoomMax: 3.0,
    zoomEnter: 2.5,            // 点「放大」后先到的倍数
    zoomStep: 0.25,
    panGain: 2.0,              // 手指拖动 → 画面位移的增益
    sliderRange: 164,          // 滑轨宽（与样式 .zrail 一致）
    sliderTravel: 142,         // 滑轨宽 − 滑块直径
    idleMs: 2000,              // 连续无触控自动隐藏 UI
    swipeStep: 140             // touchmove 不派发时的方向滑动兜底步长
  }
}

function isPlainObject(v) {
  return !!v && typeof v === 'object' && !Array.isArray(v)
}

function clone(v) {
  if (Array.isArray(v)) {
    const out = []
    for (let i = 0; i < v.length; i++) out.push(clone(v[i]))
    return out
  }
  if (isPlainObject(v)) {
    const out = {}
    const keys = Object.keys(v)
    for (let i = 0; i < keys.length; i++) out[keys[i]] = clone(v[keys[i]])
    return out
  }
  return v
}

function merge(base, over) {
  if (!isPlainObject(over)) return base
  const keys = Object.keys(over)
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i]
    if (over[k] === undefined) continue
    if (isPlainObject(over[k]) && isPlainObject(base[k])) merge(base[k], over[k])
    else base[k] = clone(over[k])
  }
  return base
}

function num(v, dflt) {
  const n = Number(v)
  return isFinite(n) ? n : dflt
}

function int(v, dflt) {
  return Math.round(num(v, dflt))
}

function clamp(n, lo, hi) {
  return Math.max(lo, Math.min(hi, n))
}

function clampRange(r, dfltMin, dfltMax, fallbackValue) {
  const min = int(r && r.min, dfltMin)
  let max = int(r && r.max, dfltMax)
  if (max < min) max = min
  let value = int(r && r.value, fallbackValue)
  if (value < min) value = min
  if (value > max) value = max
  return { min: min, max: max, value: value }
}

function normFrames(frames, dflt) {
  if (!Array.isArray(frames) || !frames.length) return dflt.slice()
  const out = []
  for (let i = 0; i < frames.length; i++) {
    const n = Number(frames[i])
    if (isFinite(n)) out.push(n)
  }
  return out.length ? out : dflt.slice()
}

function normalize(c) {
  // ---- screen
  c.screen.width = Math.max(1, int(c.screen.width, 432))
  c.screen.height = Math.max(1, int(c.screen.height, 514))

  // ---- storage
  const st = c.storage
  st.prefix = typeof st.prefix === 'string' ? st.prefix : ''
  const keys = ['settings', 'saves', 'autoSave', 'seen', 'cleared']
  for (let i = 0; i < keys.length; i++) {
    if (typeof st[keys[i]] !== 'string' || !st[keys[i]]) st[keys[i]] = DEFAULT_CONFIG.storage[keys[i]]
  }

  // ---- reader
  const r = c.reader
  r.size = clampRange(r.size, 14, 30, 20)
  r.speed = clampRange(r.speed, 0, 120, 28)
  r.autoMs = clampRange(r.autoMs, 0, 200, 0)
  r.autoBase = Math.max(0, num(r.autoBase, 700))
  r.autoMin = Math.max(0, num(r.autoMin, 1200))
  r.autoMax = Math.max(r.autoMin, num(r.autoMax, 12000))
  let gaps = Array.isArray(r.fastGaps) ? r.fastGaps : DEFAULT_CONFIG.reader.fastGaps
  gaps = gaps.map(function (v) { return Math.max(10, int(v, 220)) })
  if (gaps.length < 2) gaps = DEFAULT_CONFIG.reader.fastGaps.slice()
  r.fastGaps = gaps
  if (r.longpress !== 'hide' && r.longpress !== 'fast' && r.longpress !== 'off') r.longpress = 'off'

  // ---- fx
  const fx = c.fx
  fx.skipDuringFast = fx.skipDuringFast === undefined ? true : !!fx.skipDuringFast
  const fl = fx.flash
  fl.enabled = !!fl.enabled
  fl.peak = clamp(num(fl.peak, 0.9), 0, 1)
  fl.frameMs = Math.max(1, int(fl.frameMs, 45))
  fl.frames = normFrames(fl.frames, DEFAULT_CONFIG.fx.flash.frames)
  const sh = fx.shake
  sh.enabled = !!sh.enabled
  if (AXES.indexOf(sh.axis) < 0) sh.axis = 'y'
  sh.amplitude = Math.max(0, num(sh.amplitude, 4))
  sh.frameMs = Math.max(1, int(sh.frameMs, 32))
  sh.frames = normFrames(sh.frames, DEFAULT_CONFIG.fx.shake.frames)

  // ---- rollback
  const rb = c.rollback
  rb.limit = clamp(int(rb.limit, 60), 2, 500)
  rb.repeatMs = clamp(int(rb.repeatMs, 180), 20, 5000)
  rb.allowChoice = rb.allowChoice === undefined ? true : !!rb.allowChoice
  rb.swipe = rb.swipe === undefined ? true : !!rb.swipe

  // ---- voice
  const v = c.voice
  v.dir = typeof v.dir === 'string' && v.dir ? v.dir : '/common/voice/'
  if (v.dir.charAt(v.dir.length - 1) !== '/') v.dir += '/'
  v.ext = typeof v.ext === 'string' && v.ext ? v.ext : '.mp3'
  if (v.ext.charAt(0) !== '.') v.ext = '.' + v.ext
  v.enabled = v.enabled === undefined ? true : !!v.enabled
  v.skipDuringFast = v.skipDuringFast === undefined ? true : !!v.skipDuringFast
  v.autoWait = v.autoWait === undefined ? true : !!v.autoWait
  v.watchdogMs = Math.max(100, int(v.watchdogMs, 15000))

  // ---- cg
  const g = c.cg
  g.zoomMin = Math.max(1, num(g.zoomMin, 1))
  g.zoomMax = Math.max(g.zoomMin + 0.01, num(g.zoomMax, 3))
  g.zoomEnter = clamp(num(g.zoomEnter, 2.5), g.zoomMin, g.zoomMax)
  g.zoomStep = Math.max(0.01, num(g.zoomStep, 0.25))
  g.panGain = Math.max(0.1, num(g.panGain, 2))
  g.sliderRange = Math.max(10, num(g.sliderRange, 164))
  g.sliderTravel = clamp(num(g.sliderTravel, 142), 1, g.sliderRange)
  g.idleMs = Math.max(0, int(g.idleMs, 2000))
  g.swipeStep = Math.max(0, num(g.swipeStep, 140))

  return c
}

/**
 * 生成一份完整、已归一化的配置。不会修改入参，也不会与 DEFAULT_CONFIG 共享引用。
 * @param {object} [overrides] 只写要覆盖的字段（深合并，数组整体替换）
 */
export function defineConfig(overrides) {
  const cfg = clone(DEFAULT_CONFIG)
  if (isPlainObject(overrides)) merge(cfg, overrides)
  return normalize(cfg)
}

export function cloneConfig(cfg) {
  return clone(cfg || DEFAULT_CONFIG)
}

/**
 * 由配置推导「设置页默认值」。设置项是用户偏好，配置是应用出厂值。
 */
export function defaultSettings(config) {
  const c = config || DEFAULT_CONFIG
  return {
    size: c.reader.size.value,
    speed: c.reader.speed.value,
    autoMs: c.reader.autoMs.value,
    fast: false,
    fastMs: c.reader.fastGaps[0],
    keepOn: true,
    longpress: c.reader.longpress,
    fx: !!c.fx.flash.enabled,
    shake: !!c.fx.shake.enabled
  }
}
