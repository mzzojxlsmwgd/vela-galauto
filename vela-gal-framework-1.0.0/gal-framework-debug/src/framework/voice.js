// vela-gal-framework · 语音适配
// @system.audio 是全局单例，本控制器把它包成「一次只念一句」的状态机：
//   - 每句换语音前先停上一句；没有语音的句子会停掉上一句（不会串音）
//   - 快进时默认不念（skipDuringFast）
//   - 自动播放可以 waitForEnd() 等语音念完再计停留，带看门狗兜底
//   - 令牌机制：旧语音迟到的 onended / onerror 一律忽略，不会误触发下一句
//
// 音频适配器接口（由 vela/audio.js 或测试桩提供）：
//   { play(src, { onEnded, onError }) -> boolean|undefined, stop(), release?() }

import { DEFAULT_CONFIG } from './config.js'

function asText(v) { return v === undefined || v === null ? '' : String(v) }

/**
 * 把语音 id 解析成包内路径。已是绝对路径 / URL 的原样返回。
 */
export function resolveVoiceSrc(id, config) {
  const c = config || DEFAULT_CONFIG
  const s = asText(id)
  if (!s) return ''
  if (s.charAt(0) === '/' || s.indexOf('://') >= 0) return s
  return c.voice.dir + s + c.voice.ext
}

/**
 * @param {object} options
 * @param {object} options.audio            音频适配器（必需）
 * @param {object} [options.config]         defineConfig() 结果
 * @param {boolean} [options.enabled]       覆盖配置里的语音开关
 * @param {boolean} [options.skipDuringFast] 覆盖「快进静音」
 * @param {Function} [options.onState]      状态回调 (event) => void
 * @param {Function} [options.setTimer]     可注入定时器（测试用）
 * @param {Function} [options.clearTimer]
 */
export function createVoiceController(options) {
  const opts = options || {}
  const cfg = opts.config || DEFAULT_CONFIG
  const audio = opts.audio
  if (!audio || typeof audio.play !== 'function' || typeof audio.stop !== 'function') {
    throw new Error('[vela-gal-framework] createVoiceController 需要 { play, stop } 音频适配器')
  }
  const onState = typeof opts.onState === 'function' ? opts.onState : function () {}
  const setTimer = typeof opts.setTimer === 'function'
    ? opts.setTimer : function (fn, ms) { return setTimeout(fn, ms) }
  const clearTimer = typeof opts.clearTimer === 'function'
    ? opts.clearTimer : function (id) { clearTimeout(id) }

  let enabled = opts.enabled !== undefined ? !!opts.enabled : !!cfg.voice.enabled
  let skipDuringFast = opts.skipDuringFast !== undefined ? !!opts.skipDuringFast : !!cfg.voice.skipDuringFast
  let watchdogMs = cfg.voice.watchdogMs

  let token = 0
  let active = false
  let currentId = ''
  let currentSrc = ''
  let waitCb = null
  let watchTimer = null
  const stats = { plays: 0, ends: 0, errors: 0, timeouts: 0, stops: 0, skips: 0 }

  function clearWatchTimer() {
    if (watchTimer !== null) { clearTimer(watchTimer); watchTimer = null }
  }

  function clearWait() {
    waitCb = null
    clearWatchTimer()
  }

  function emit(type, id, src, reason) {
    onState({ type: type, active: active, id: id || '', src: src || '', reason: reason || '' })
  }

  // 停掉当前播放并让令牌作废；返回之前是否真的在播
  function halt(reason, notifyStop) {
    const wasActive = active
    const oldId = currentId
    const oldSrc = currentSrc
    token++
    clearWait()
    active = false
    currentId = ''
    currentSrc = ''
    try { audio.stop() } catch (e) {}
    if (notifyStop && wasActive) {
      stats.stops++
      emit('stop', oldId, oldSrc, reason || 'stop')
    }
    return wasActive
  }

  function finish(myToken, reason) {
    if (myToken !== token || !active) return
    const id = currentId
    const src = currentSrc
    active = false
    currentId = ''
    currentSrc = ''
    const cb = waitCb
    waitCb = null
    clearWatchTimer()
    if (reason === 'error') stats.errors++
    else stats.ends++
    emit(reason === 'error' ? 'error' : 'end', id, src, reason)
    if (cb) cb(reason)
  }

  /**
   * 播放一句的语音。id 为空 → 只停上一句；被开关/快进拦截 → 停上一句并返回 false。
   * @param {string} id 语音 id（或 / 开头的完整路径）
   * @param {object} [o] { fast:boolean }
   * @returns {boolean} 是否开始播放
   */
  function play(id, o) {
    const p = o || {}
    if (!enabled) {
      halt('disabled', true)
      stats.skips++
      return false
    }
    if (p.fast && skipDuringFast) {
      halt('fast', true)
      stats.skips++
      return false
    }
    const voiceId = asText(id)
    if (!voiceId) {
      // 没有语音的句子：停掉上一句，保持安静
      halt('no-voice', true)
      return false
    }

    const src = resolveVoiceSrc(voiceId, cfg)
    halt('switch', false)          // 先停上一句，再起新的
    const my = ++token
    active = true
    currentId = voiceId
    currentSrc = src

    let ok = false
    try {
      ok = audio.play(src, {
        onEnded: function () { finish(my, 'ended') },
        onError: function () { finish(my, 'error') }
      }) !== false
    } catch (e) {
      ok = false
    }
    if (!ok) {
      if (my === token) {
        active = false
        currentId = ''
        currentSrc = ''
        stats.errors++
        emit('error', voiceId, src, 'play-failed')
      }
      return false
    }
    stats.plays++
    emit('play', voiceId, src, '')
    return true
  }

  /** 停止当前语音（不触发 waitForEnd 回调） */
  function stop(reason) {
    return halt(reason || 'stop', true)
  }

  /**
   * 等当前语音念完再执行 cb。
   *   - 当前没有在念：立即同步执行 cb('idle') 并返回 false
   *   - 正在念：等 onended / onerror，或看门狗超时（强制停止并回调 'timeout'）
   * 新的 play / stop 会让旧的等待静默失效；重复调用会替换旧回调。
   * @param {Function} cb (reason) => void，reason: 'ended' | 'error' | 'timeout' | 'idle'
   * @param {number} [timeoutMs]
   */
  function waitForEnd(cb, timeoutMs) {
    if (typeof cb !== 'function') return false
    if (!active) {
      cb('idle')
      return false
    }
    clearWatchTimer()
    waitCb = cb
    const ms = Math.max(1, Number(timeoutMs) || watchdogMs)
    watchTimer = setTimer(function () {
      watchTimer = null
      if (!active || !waitCb) return
      const fn = waitCb
      waitCb = null
      const id = currentId
      const src = currentSrc
      token++                      // 作废这条语音迟到的 onended
      active = false
      currentId = ''
      currentSrc = ''
      try { audio.stop() } catch (e) {}
      stats.timeouts++
      emit('timeout', id, src, 'watchdog')
      fn('timeout')
    }, ms)
    return true
  }

  function cancelWait() { clearWait() }

  /** 页面销毁时调用：停语音、清等待、摘掉单例回调 */
  function destroy() {
    token++
    clearWait()
    active = false
    currentId = ''
    currentSrc = ''
    try { audio.stop() } catch (e) {}
    if (typeof audio.release === 'function') {
      try { audio.release() } catch (e) {}
    }
  }

  function setEnabled(on) { enabled = !!on }
  function setSkipDuringFast(on) { skipDuringFast = !!on }
  function setWatchdogMs(ms) { watchdogMs = Math.max(100, Math.round(Number(ms) || watchdogMs)) }
  function isActive() { return active }

  function getState() {
    return {
      enabled: enabled,
      skipDuringFast: skipDuringFast,
      active: active,
      id: currentId,
      src: currentSrc,
      watchdogMs: watchdogMs,
      stats: Object.assign({}, stats)
    }
  }

  return {
    play: play,
    stop: stop,
    waitForEnd: waitForEnd,
    cancelWait: cancelWait,
    destroy: destroy,
    setEnabled: setEnabled,
    setSkipDuringFast: setSkipDuringFast,
    setWatchdogMs: setWatchdogMs,
    isActive: isActive,
    resolveSrc: function (id) { return resolveVoiceSrc(id, cfg) },
    getState: getState
  }
}
