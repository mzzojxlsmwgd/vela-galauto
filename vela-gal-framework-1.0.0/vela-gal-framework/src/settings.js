// vela-gal-framework · 设置项
// 负责：默认值、旧版本存档兼容、非法值夹紧。纯函数，不读写存储。

import { DEFAULT_CONFIG, defaultSettings } from './config.js'

function clampInt(v, lo, hi, dflt) {
  const n = Math.round(Number(v))
  if (!isFinite(n)) return dflt
  return Math.max(lo, Math.min(hi, n))
}

/**
 * 把任意来源（存储 / 旧存档 / 手改）的设置对象规范成当前版本可用的一份。
 * 兼容：fast 不持久化；longpress 旧布尔值；auto/autoSpeed 旧字段丢弃。
 */
export function normalizeSettings(raw, config) {
  const c = config || DEFAULT_CONFIG
  const base = defaultSettings(c)
  const src = (raw && typeof raw === 'object') ? raw : {}
  const s = Object.assign({}, base, src)

  s.size = clampInt(s.size, c.reader.size.min, c.reader.size.max, base.size)
  s.speed = clampInt(s.speed, c.reader.speed.min, c.reader.speed.max, base.speed)
  s.autoMs = clampInt(s.autoMs, c.reader.autoMs.min, c.reader.autoMs.max, base.autoMs)

  // 快进是阅读时的临时状态，不持久化；读回来一律关
  s.fast = false

  // 快进档位只认配置里的档位值
  let fastMsOk = false
  for (let i = 0; i < c.reader.fastGaps.length; i++) {
    if (s.fastMs === c.reader.fastGaps[i]) { fastMsOk = true; break }
  }
  if (!fastMsOk) s.fastMs = base.fastMs

  // keepOn 默认 true：缺键不能压成 false
  s.keepOn = (src.keepOn === undefined || src.keepOn === null) ? base.keepOn : !!src.keepOn

  // longpress 三选一，兼容旧布尔值
  if (s.longpress === true) s.longpress = 'hide'
  else if (s.longpress === false) s.longpress = 'off'
  else if (s.longpress !== 'hide' && s.longpress !== 'fast' && s.longpress !== 'off') {
    s.longpress = base.longpress
  }

  // fx / shake 默认值来自配置，缺键时保持默认
  s.fx = (src.fx === undefined || src.fx === null) ? base.fx : !!src.fx
  s.shake = (src.shake === undefined || src.shake === null) ? base.shake : !!src.shake

  delete s.auto
  delete s.autoSpeed
  return s
}

/** 快进档位 → 档位序号（0 关 / 1 快 / 2 极快）；从 (fast, fastMs) 推出来，不单独存 */
export function fastLevel(settings, config) {
  const c = config || DEFAULT_CONFIG
  const s = settings || {}
  if (!s.fast) return 0
  const gaps = c.reader.fastGaps
  for (let i = gaps.length - 1; i >= 0; i--) {
    if (s.fastMs === gaps[i]) return i + 1
  }
  return 1
}

/** 档位序号 → 下一档设置补丁；循环：关 → 快 → 极快 → 关 */
export function nextFastPatch(settings, config) {
  const c = config || DEFAULT_CONFIG
  const lv = fastLevel(settings, c)
  const gaps = c.reader.fastGaps
  if (lv === 0) return { fast: true, fastMs: gaps[0] }
  if (lv < gaps.length) return { fast: true, fastMs: gaps[lv] }
  return { fast: false }
}
