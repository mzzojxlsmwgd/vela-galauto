// vela-gal-framework · 画面特效（闪白 / 抖动）
// fx 是「事件」不是状态：演完即归零，不进存档、不影响剧情状态。
// 控制器只计算「白幕该多亮、画面该偏多少」，不碰 DOM；页面在回调里把值写进样式。
//
// 之所以不用 CSS animation / transform：Vela 各固件支持情况不稳，工程里所有定位
// 都靠 top / left，逐帧 setTimeout 推进最稳（与原版移植一致）。

import { DEFAULT_CONFIG, AXES } from './config.js'

function round3(n) { return Math.round(n * 1000) / 1000 }

// 对称取整：-4.5 → -5（Math.round(-4.5) 会得到 -4，位移序列左右不对称）
function roundShift(n) {
  const r = Math.round(Math.abs(n))
  return n < 0 ? -r : r
}

function normalizeAxis(axis, fallback) {
  return AXES.indexOf(axis) >= 0 ? axis : fallback
}

function posNum(v, fallback) {
  const n = Number(v)
  return (isFinite(n) && n >= 0) ? n : fallback
}

/**
 * @param {object} [options]
 * @param {object} [options.config]          defineConfig() 结果
 * @param {boolean} [options.flashEnabled]   覆盖配置里的闪白开关
 * @param {boolean} [options.shakeEnabled]   覆盖配置里的抖动开关
 * @param {boolean} [options.skipDuringFast] 覆盖「快进时跳过」
 * @param {Function} [options.onFlash]       (show, opacity) 白幕显隐 / 不透明度
 * @param {Function} [options.onShift]       (x, y) 画面层应加的位移（px）
 * @param {Function} [options.setTimer]      可注入定时器（测试用）
 * @param {Function} [options.clearTimer]
 */
export function createFxController(options) {
  const opts = options || {}
  const cfg = opts.config || DEFAULT_CONFIG
  const fc = cfg.fx.flash
  const sc = cfg.fx.shake

  const onFlash = typeof opts.onFlash === 'function' ? opts.onFlash : function () {}
  const onShift = typeof opts.onShift === 'function' ? opts.onShift : function () {}
  const setTimer = typeof opts.setTimer === 'function'
    ? opts.setTimer : function (fn, ms) { return setTimeout(fn, ms) }
  const clearTimer = typeof opts.clearTimer === 'function'
    ? opts.clearTimer : function (id) { clearTimeout(id) }

  const state = {
    flashEnabled: opts.flashEnabled !== undefined ? !!opts.flashEnabled : !!fc.enabled,
    shakeEnabled: opts.shakeEnabled !== undefined ? !!opts.shakeEnabled : !!sc.enabled,
    skipDuringFast: opts.skipDuringFast !== undefined ? !!opts.skipDuringFast : !!cfg.fx.skipDuringFast,

    flash: { peak: fc.peak, frameMs: fc.frameMs, frames: fc.frames.slice() },
    shake: { axis: normalizeAxis(sc.axis, 'y'), amplitude: sc.amplitude, frameMs: sc.frameMs, frames: sc.frames.slice() },

    flashPlaying: false,
    flashShow: false,
    flashOpacity: 0,
    shakePlaying: false,
    shiftX: 0,
    shiftY: 0
  }

  // 两个独立令牌：重播 / 停止都会让旧定时器回调作废，不会出现两套帧序列打架
  let flashToken = 0
  let shakeToken = 0
  let flashTimer = null
  let shakeTimer = null

  function emitFlash(show, opacity) {
    const s = !!show
    const o = s ? round3(opacity) : 0
    if (state.flashShow === s && state.flashOpacity === o) return
    state.flashShow = s
    state.flashOpacity = o
    onFlash(s, o)
  }

  function emitShift(x, y) {
    const nx = roundShift(Number(x) || 0)
    const ny = roundShift(Number(y) || 0)
    if (state.shiftX === nx && state.shiftY === ny) return
    state.shiftX = nx
    state.shiftY = ny
    onShift(nx, ny)
  }

  function clearFlashTimer() {
    if (flashTimer !== null) { clearTimer(flashTimer); flashTimer = null }
  }

  function clearShakeTimer() {
    if (shakeTimer !== null) { clearTimer(shakeTimer); shakeTimer = null }
  }

  function stopFlash() {
    flashToken++
    clearFlashTimer()
    state.flashPlaying = false
    const was = state.flashShow
    state.flashShow = false
    state.flashOpacity = 0
    if (was) onFlash(false, 0)
  }

  function stopShake() {
    shakeToken++
    clearShakeTimer()
    state.shakePlaying = false
    if (state.shiftX !== 0 || state.shiftY !== 0) emitShift(0, 0)
  }

  /**
   * 播放闪白：逐帧推进 opacity，最后一帧播完隐藏。
   * @param {object} [o] { peak, frameMs, frames } 覆盖当前闪白参数
   */
  function playFlash(o) {
    const p = o || {}
    const peak = Math.max(0, Math.min(1, posNum(p.peak, state.flash.peak)))
    const frameMs = Math.max(1, Math.round(posNum(p.frameMs, state.flash.frameMs)))
    const frames = (Array.isArray(p.frames) && p.frames.length) ? p.frames : state.flash.frames

    flashToken++
    const my = flashToken
    clearFlashTimer()
    state.flashPlaying = true
    let k = 0

    function step() {
      if (my !== flashToken) return
      if (k >= frames.length) {
        flashTimer = null
        state.flashPlaying = false
        emitFlash(false, 0)
        return
      }
      const f = Number(frames[k])
      k++
      emitFlash(true, peak * (isFinite(f) ? f : 0))
      flashTimer = setTimer(step, frameMs)
    }

    emitFlash(true, 0)
    step()
    return true
  }

  /**
   * 播放抖动：整屏（由页面把 x/y 加到背景 / 立绘 / CG 的 top、left 上）按序列偏移。
   * @param {object} [o] { axis:'y'|'x'|'xy', amplitude, frameMs, frames }
   */
  function playShake(o) {
    const p = o || {}
    const axis = normalizeAxis(p.axis, state.shake.axis)
    const amplitude = posNum(p.amplitude, state.shake.amplitude)
    const frameMs = Math.max(1, Math.round(posNum(p.frameMs, state.shake.frameMs)))
    const frames = (Array.isArray(p.frames) && p.frames.length) ? p.frames : state.shake.frames

    shakeToken++
    const my = shakeToken
    clearShakeTimer()
    state.shakePlaying = true
    let k = 0

    function step() {
      if (my !== shakeToken) return
      if (k >= frames.length) {
        shakeTimer = null
        state.shakePlaying = false
        emitShift(0, 0)
        return
      }
      const f = Number(frames[k])
      k++
      const v = roundShift(amplitude * (isFinite(f) ? f : 0))
      let x = 0
      let y = 0
      if (axis === 'x') x = v
      else if (axis === 'xy') { x = v; y = v }
      else y = v
      emitShift(x, y)
      shakeTimer = setTimer(step, frameMs)
    }

    step()
    return true
  }

  /**
   * 统一入口：按节点上的 fx 名触发。
   * @param {'flash'|'shake'} kind
   * @param {object} [o] { fast, force, ...效果参数 }
   * @returns {boolean} 是否真的开始播放（被开关或快进拦截时返回 false）
   */
  function play(kind, o) {
    const p = o || {}
    const force = !!p.force
    if (kind === 'flash') {
      if (!force && !state.flashEnabled) return false
      if (!force && state.skipDuringFast && p.fast) return false
      return playFlash(p)
    }
    if (kind === 'shake') {
      if (!force && !state.shakeEnabled) return false
      if (!force && state.skipDuringFast && p.fast) return false
      return playShake(p)
    }
    return false
  }

  /** 立即停掉所有特效并归位（离开页面 / 读档 / 打开菜单时调用） */
  function stop() {
    stopFlash()
    stopShake()
  }

  function setEnabled(kind, on) {
    if (kind === 'flash') state.flashEnabled = !!on
    else if (kind === 'shake') state.shakeEnabled = !!on
  }

  function setSkipDuringFast(on) { state.skipDuringFast = !!on }

  function setFlashOptions(o) {
    const p = o || {}
    if (p.peak !== undefined) state.flash.peak = Math.max(0, Math.min(1, posNum(p.peak, state.flash.peak)))
    if (p.frameMs !== undefined) state.flash.frameMs = Math.max(1, Math.round(posNum(p.frameMs, state.flash.frameMs)))
    if (Array.isArray(p.frames) && p.frames.length) state.flash.frames = p.frames.slice()
  }

  function setShakeOptions(o) {
    const p = o || {}
    if (p.axis !== undefined) state.shake.axis = normalizeAxis(p.axis, state.shake.axis)
    if (p.amplitude !== undefined) state.shake.amplitude = posNum(p.amplitude, state.shake.amplitude)
    if (p.frameMs !== undefined) state.shake.frameMs = Math.max(1, Math.round(posNum(p.frameMs, state.shake.frameMs)))
    if (Array.isArray(p.frames) && p.frames.length) state.shake.frames = p.frames.slice()
  }

  function getFlashOptions() {
    return { peak: state.flash.peak, frameMs: state.flash.frameMs, frames: state.flash.frames.slice() }
  }

  function getShakeOptions() {
    return { axis: state.shake.axis, amplitude: state.shake.amplitude, frameMs: state.shake.frameMs, frames: state.shake.frames.slice() }
  }

  function isPlaying(kind) {
    if (kind === 'flash') return state.flashPlaying
    if (kind === 'shake') return state.shakePlaying
    return state.flashPlaying || state.shakePlaying
  }

  function getState() {
    return {
      flashEnabled: state.flashEnabled,
      shakeEnabled: state.shakeEnabled,
      skipDuringFast: state.skipDuringFast,
      flashPlaying: state.flashPlaying,
      flashShow: state.flashShow,
      flashOpacity: state.flashOpacity,
      shakePlaying: state.shakePlaying,
      shiftX: state.shiftX,
      shiftY: state.shiftY,
      flash: getFlashOptions(),
      shake: getShakeOptions()
    }
  }

  return {
    play: play,
    playFlash: playFlash,
    playShake: playShake,
    stopFlash: stopFlash,
    stopShake: stopShake,
    stop: stop,
    setEnabled: setEnabled,
    setSkipDuringFast: setSkipDuringFast,
    setFlashOptions: setFlashOptions,
    setShakeOptions: setShakeOptions,
    getFlashOptions: getFlashOptions,
    getShakeOptions: getShakeOptions,
    isPlaying: isPlaying,
    getState: getState
  }
}
