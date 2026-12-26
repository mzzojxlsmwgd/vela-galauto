// vela-gal-framework · 交互小工具
// 触摸坐标读取（各固件字段不统一，挨个试）与「无触控自动隐藏 UI」计时器。

import { DEFAULT_CONFIG } from './config.js'

export function readX(e) {
  if (!e) return null
  let p = null
  if (e.touches && e.touches.length) p = e.touches[0]
  else if (e.changedTouches && e.changedTouches.length) p = e.changedTouches[0]
  else p = e
  if (!p) return null
  if (typeof p.clientX === 'number') return p.clientX
  if (typeof p.pageX === 'number') return p.pageX
  if (typeof p.x === 'number') return p.x
  if (typeof p.offsetX === 'number') return p.offsetX
  return null
}

export function readY(e) {
  if (!e) return null
  let p = null
  if (e.touches && e.touches.length) p = e.touches[0]
  else if (e.changedTouches && e.changedTouches.length) p = e.changedTouches[0]
  else p = e
  if (!p) return null
  if (typeof p.clientY === 'number') return p.clientY
  if (typeof p.pageY === 'number') return p.pageY
  if (typeof p.y === 'number') return p.y
  if (typeof p.offsetY === 'number') return p.offsetY
  return null
}

export function readDir(e) {
  if (!e) return ''
  if (typeof e.direction === 'string') return e.direction
  if (e.detail && typeof e.detail.direction === 'string') return e.detail.direction
  if (e.target && typeof e.target.direction === 'string') return e.target.direction
  return ''
}

/**
 * 空闲隐藏 UI：
 *   - touch()：任何触控都唤醒 UI 并重新计时
 *   - setTouching(true/false)：按住 / 拖动期间即使超时也保持显示，松手后重新计 2 秒
 *   - 到点后 onChange(false) 隐藏；stop() 清计时（页面 onHide / onDestroy）
 *
 * @param {object} options { idleMs, onChange(shown), setTimer, clearTimer }
 */
export function createIdleWatcher(options) {
  const opts = options || {}
  const idleMs = opts.idleMs !== undefined ? Math.max(0, Number(opts.idleMs) || 0) : DEFAULT_CONFIG.cg.idleMs
  const onChange = typeof opts.onChange === 'function' ? opts.onChange : function () {}
  const setTimer = typeof opts.setTimer === 'function'
    ? opts.setTimer : function (fn, ms) { return setTimeout(fn, ms) }
  const clearTimer = typeof opts.clearTimer === 'function'
    ? opts.clearTimer : function (id) { clearTimeout(id) }

  let shown = false
  let touching = false
  let timer = null

  function clear() {
    if (timer !== null) { clearTimer(timer); timer = null }
  }

  function setShown(v) {
    const next = !!v
    if (shown === next) return
    shown = next
    onChange(shown)
  }

  function schedule() {
    clear()
    timer = setTimer(function () {
      timer = null
      if (touching) { schedule(); return }   // 手指还按着：顺延
      setShown(false)
    }, idleMs)
  }

  /** 唤醒 UI 并重新计时 */
  function touch() {
    clear()
    setShown(true)
    schedule()
  }

  function setTouching(v) {
    touching = !!v
    touch()
  }

  function hide() {
    clear()
    setShown(false)
  }

  function stop() {
    clear()
    touching = false
  }

  function isShown() { return shown }
  function isTouching() { return touching }

  return {
    touch: touch,
    setTouching: setTouching,
    hide: hide,
    stop: stop,
    isShown: isShown,
    isTouching: isTouching
  }
}
