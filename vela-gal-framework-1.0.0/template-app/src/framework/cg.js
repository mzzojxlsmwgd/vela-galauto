// vela-gal-framework · CG 视口
// 只算几何：16:9 大图在竖屏上的初始摆放、以屏幕中心为锚点的缩放、四向拖动夹紧、
// 放大滑块映射。不碰 DOM / 定时器，页面把 getState() 的 style 写进 <image> 即可。
//
// 初始状态：宽 = 屏宽，高 = round(宽 × 9 / 16)（432×514 下为 432×243），
// 左右贴边、上下居中。缩放范围 [zoomMin, zoomMax]；小于屏幕的方向自动居中。

import { DEFAULT_CONFIG } from './config.js'

function clampNum(v, lo, hi) { return Math.max(lo, Math.min(hi, v)) }

/**
 * @param {object} [options]
 * @param {object} [options.config] defineConfig() 结果
 * @param {number} [options.width]  屏幕宽（默认 config.screen.width）
 * @param {number} [options.height] 屏幕高（默认 config.screen.height）
 */
export function createCgViewport(options) {
  const opts = options || {}
  const cfg = opts.config || DEFAULT_CONFIG
  const gc = cfg.cg
  const W = Math.max(1, Math.round(opts.width || cfg.screen.width))
  const H = Math.max(1, Math.round(opts.height || cfg.screen.height))
  const BASE_H = Math.round(W * 9 / 16)

  const zMin = gc.zoomMin
  const zMax = gc.zoomMax
  const zEnter = gc.zoomEnter
  const zStep = gc.zoomStep
  const panGain = gc.panGain
  const sliderRange = gc.sliderRange
  const sliderTravel = gc.sliderTravel
  const swipeStep = gc.swipeStep

  let scale = 1
  let left = 0
  let top = Math.round((H - BASE_H) / 2)
  let width = W
  let height = BASE_H
  let zoomed = false

  let touchX = null
  let touchY = null
  let startLeft = 0
  let startTop = 0
  let moved = false
  let sliderX = null
  let sliderScale = 1

  function clampPos(l, t, s) {
    const w = Math.round(W * s)
    const h = Math.round(BASE_H * s)
    let nl
    let nt
    if (w <= W) {
      nl = Math.round((W - w) / 2)
    } else {
      nl = Math.round(l)
      if (nl > 0) nl = 0
      if (nl < W - w) nl = W - w
    }
    if (h <= H) {
      nt = Math.round((H - h) / 2)
    } else {
      nt = Math.round(t)
      if (nt > 0) nt = 0
      if (nt < H - h) nt = H - h
    }
    return { left: nl, top: nt, width: w, height: h }
  }

  function applyPos(l, t, s) {
    const p = clampPos(l, t, s)
    left = p.left
    top = p.top
    width = p.width
    height = p.height
  }

  /** 回到初始状态：1.0×、16:9 铺满宽度、上下居中、退出放大模式 */
  function reset() {
    scale = 1
    zoomed = false
    touchX = null
    touchY = null
    startLeft = 0
    startTop = 0
    moved = false
    sliderX = null
    sliderScale = 1
    applyPos(0, 0, 1)
    return getState()
  }

  /** 设置倍数：以屏幕中心为锚点，缩放前后屏幕中心对着图上的同一点 */
  function setScale(s) {
    const ns = clampNum(Number(s), zMin, zMax)
    if (!isFinite(ns)) return getState()
    if (Math.abs(ns - scale) < 0.0005) return getState()
    const cx = (W / 2 - left) / width
    const cy = (H / 2 - top) / height
    scale = ns
    const nw = W * ns
    const nh = BASE_H * ns
    applyPos(W / 2 - cx * nw, H / 2 - cy * nh, ns)
    return getState()
  }

  function zoomIn() { return setScale(scale + zStep) }
  function zoomOut() { return setScale(scale - zStep) }

  /** 点「放大」→ 进入放大模式并到 zoomEnter；再点「还原」→ 回 1.0× */
  function toggleZoom() {
    if (zoomed) {
      zoomed = false
      setScale(zMin)
    } else {
      zoomed = true
      setScale(zEnter)
    }
    return zoomed
  }

  /** 直接定位（会被夹在屏幕内；小于屏幕的方向居中） */
  function setPos(l, t) {
    applyPos(l, t, scale)
    return getState()
  }

  function panBy(dx, dy) {
    applyPos(left + (Number(dx) || 0), top + (Number(dy) || 0), scale)
    return getState()
  }

  // ---- 画面拖动：放大后上下左右四向都能拖；起点 + 位移×增益，不依赖绝对坐标
  function beginPan(x, y) {
    touchX = (typeof x === 'number') ? x : null
    touchY = (typeof y === 'number') ? y : null
    startLeft = left
    startTop = top
    moved = false
  }

  function movePan(x, y) {
    if (touchX === null || touchY === null || typeof x !== 'number' || typeof y !== 'number') {
      return false
    }
    const dx = x - touchX
    const dy = y - touchY
    if (Math.abs(dx) > 4 || Math.abs(dy) > 4) moved = true
    if (scale > zMin + 0.001) {
      applyPos(startLeft + dx * panGain, startTop + dy * panGain, scale)
    }
    return moved
  }

  function endPan() {
    touchX = null
    touchY = null
  }

  /** touchmove 不派发时的兜底：按方向挪一段 */
  function nudge(dir, step) {
    if (scale <= zMin + 0.001) return false
    const d = (step === undefined ? swipeStep : Number(step)) || 0
    let l = left
    let t = top
    if (dir === 'left') l -= d
    else if (dir === 'right') l += d
    else if (dir === 'up') t -= d
    else if (dir === 'down') t += d
    else return false
    applyPos(l, t, scale)
    return true
  }

  // ---- 放大滑块：相对起手位置拖动，不依赖坐标原点
  function beginSlider(x) {
    sliderX = (typeof x === 'number') ? x : null
    sliderScale = scale
  }

  function moveSlider(x) {
    if (sliderX === null || typeof x !== 'number') return getState()
    const d = (x - sliderX) / sliderTravel * (zMax - zMin)
    return setScale(sliderScale + d)
  }

  function endSlider() { sliderX = null }

  function formatScale(s) {
    const v = Math.round(s * 100) / 100
    return (v % 1 === 0 ? v.toFixed(1) : String(v)) + '×'
  }

  function getState() {
    const ratio = clampNum((scale - zMin) / (zMax - zMin), 0, 1)
    let fw = Math.round(ratio * sliderRange)
    if (fw < 2 && ratio > 0) fw = 2
    const canPanX = width > W
    const canPanY = height > H
    return {
      scale: scale,
      left: left,
      top: top,
      width: width,
      height: height,
      baseHeight: BASE_H,
      zoomed: zoomed,
      canPan: scale > zMin + 0.001,
      canPanX: canPanX,
      canPanY: canPanY,
      moved: moved,
      zoomMin: zMin,
      zoomMax: zMax,
      style: 'left: ' + left + 'px; top: ' + top + 'px; width: ' + width + 'px; height: ' + height + 'px;',
      fillStyle: 'width: ' + fw + 'px;',
      knobStyle: 'left: ' + Math.round(ratio * sliderTravel) + 'px;',
      scaleText: formatScale(scale)
    }
  }

  // 初始化到标准状态
  applyPos(0, 0, 1)

  return {
    reset: reset,
    setScale: setScale,
    zoomIn: zoomIn,
    zoomOut: zoomOut,
    toggleZoom: toggleZoom,
    setPos: setPos,
    panBy: panBy,
    beginPan: beginPan,
    movePan: movePan,
    endPan: endPan,
    nudge: nudge,
    beginSlider: beginSlider,
    moveSlider: moveSlider,
    endSlider: endSlider,
    getState: getState
  }
}
