import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig } from '../src/config.js'
import { createCgViewport } from '../src/cg.js'
import { createIdleWatcher, readX, readY, readDir } from '../src/ui.js'
import { createClock } from './helpers.js'

test('CG 初始状态：16:9 铺满宽度、上下居中、1.0×', () => {
  const vp = createCgViewport({ config: defineConfig() })
  const s = vp.getState()
  assert.equal(s.scale, 1)
  assert.equal(s.width, 432)
  assert.equal(s.height, 243)
  assert.equal(s.left, 0)
  assert.equal(s.top, 136)
  assert.equal(s.style, 'left: 0px; top: 136px; width: 432px; height: 243px;')
  assert.equal(s.scaleText, '1.0×')
  assert.equal(s.fillStyle, 'width: 0px;')
  assert.equal(s.knobStyle, 'left: 0px;')
  assert.equal(s.zoomed, false)
  assert.equal(s.canPan, false)
})

test('toggleZoom：进入放大到 2.5×（中心锚点），再点还原', () => {
  const vp = createCgViewport({ config: defineConfig() })
  assert.equal(vp.toggleZoom(), true)
  let s = vp.getState()
  assert.equal(s.scale, 2.5)
  assert.equal(s.zoomed, true)
  assert.equal(s.width, 1080)
  assert.equal(s.height, 608)          // round(243 × 2.5) = 608
  assert.equal(s.left, -324)
  assert.ok(s.top <= 0 && s.top >= 514 - 608)
  assert.equal(s.canPan, true)
  assert.equal(s.canPanX, true)
  assert.equal(s.canPanY, true)

  assert.equal(vp.toggleZoom(), false)
  s = vp.getState()
  assert.equal(s.scale, 1)
  assert.equal(s.left, 0)
  assert.equal(s.top, 136)
  assert.equal(s.zoomed, false)
})

test('缩放范围与步进', () => {
  const vp = createCgViewport({ config: defineConfig() })
  assert.equal(vp.setScale(99).scale, 3)
  assert.equal(vp.setScale(0.1).scale, 1)
  assert.equal(vp.zoomIn().scale, 1.25)
  assert.equal(vp.zoomOut().scale, 1)
  assert.equal(vp.setScale(2).scaleText, '2.0×')
  assert.equal(vp.setScale(2.25).scaleText, '2.25×')
})

test('四向拖动夹紧：边界不露底，拖回反向可到另一边', () => {
  const vp = createCgViewport({ config: defineConfig() })
  vp.setScale(2)
  const base = vp.getState()
  assert.equal(base.width, 864)
  assert.equal(base.height, 486)
  // 486 < 514：纵向不足一屏，自动居中
  assert.equal(base.top, Math.round((514 - 486) / 2))
  assert.equal(base.canPanY, false)

  vp.beginPan(100, 100)
  assert.equal(vp.movePan(120, 90), true)
  let s = vp.getState()
  assert.equal(s.left, Math.min(0, base.left + 40))
  assert.equal(s.top, base.top)               // 高度不足屏幕 → 始终居中
  vp.movePan(-9999, 9999)
  s = vp.getState()
  assert.equal(s.left, 432 - 864)             // 拖到最右仍贴边
  vp.endPan()

  vp.setScale(3)
  vp.panBy(-9999, -9999)
  s = vp.getState()
  assert.equal(s.left, 432 - 1296)
  assert.equal(s.top, 514 - 729)
  vp.panBy(9999, 9999)
  s = vp.getState()
  assert.equal(s.left, 0)
  assert.equal(s.top, 0)
})

test('未放大时拖动无效；放大后 nudge 兜底可用', () => {
  const vp = createCgViewport({ config: defineConfig() })
  vp.beginPan(100, 100)
  vp.movePan(150, 150)                 // moved 标记为 true，但 1.0× 不产生位移
  assert.equal(vp.getState().left, 0)
  assert.equal(vp.getState().top, 136)
  vp.endPan()
  assert.equal(vp.nudge('left'), false)

  vp.setScale(2.5)
  const before = vp.getState()
  assert.equal(vp.nudge('left', 140), true)
  assert.equal(vp.getState().left, Math.max(432 - 1080, before.left - 140))
  assert.equal(vp.nudge('down', 140), true)
  assert.ok(vp.getState().top <= 0)
})

test('滑块相对拖动：行程对应缩放范围', () => {
  const vp = createCgViewport({ config: defineConfig() })
  vp.beginSlider(100)
  vp.moveSlider(171)                 // +71 / 142 × 2.0 = +1.0
  assert.equal(vp.getState().scale, 2)
  let s = vp.getState()
  assert.equal(s.fillStyle, 'width: 82px;')
  assert.equal(s.knobStyle, 'left: 71px;')
  vp.moveSlider(100 - 142)           // 1.0 - 2.0 → 夹到 1.0
  assert.equal(vp.getState().scale, 1)
  vp.endSlider()
  vp.moveSlider(500)                 // 松手后无效
  assert.equal(vp.getState().scale, 1)
})

test('自定义屏幕尺寸与缩放配置', () => {
  const cfg = defineConfig({ screen: { width: 336, height: 480 }, cg: { zoomMin: 1, zoomMax: 2, zoomEnter: 2, zoomStep: 0.5, sliderRange: 100, sliderTravel: 80 } })
  const vp = createCgViewport({ config: cfg })
  const s = vp.getState()
  assert.equal(s.width, 336)
  assert.equal(s.height, 189)        // 336 × 9 / 16 = 189
  assert.equal(s.top, Math.round((480 - 189) / 2))
  vp.toggleZoom()
  assert.equal(vp.getState().scale, 2)
  vp.setScale(1)
  vp.beginSlider(10)
  vp.moveSlider(50)                  // +40/80 × 1 = +0.5
  assert.equal(vp.getState().scale, 1.5)
  assert.equal(vp.getState().fillStyle, 'width: 50px;')
  assert.equal(vp.getState().knobStyle, 'left: 40px;')
})

test('空闲隐藏 UI：2 秒无触控隐藏，按住期间顺延，松手重新计时', () => {
  const clock = createClock()
  const log = []
  const w = createIdleWatcher({
    idleMs: 2000,
    onChange: (v) => log.push(v),
    setTimer: clock.setTimeout,
    clearTimer: clock.clearTimeout
  })
  assert.equal(w.isShown(), false)
  w.touch()
  assert.equal(w.isShown(), true)
  assert.deepEqual(log, [true])
  clock.advance(1999)
  assert.equal(w.isShown(), true)
  clock.advance(1)
  assert.equal(w.isShown(), false)
  assert.deepEqual(log, [true, false])

  w.setTouching(true)
  assert.equal(w.isShown(), true)
  clock.advance(5000)                // 按住 5 秒也不隐藏
  assert.equal(w.isShown(), true)
  assert.equal(w.isTouching(), true)
  w.setTouching(false)               // 松手后重新计 2 秒
  clock.advance(1999)
  assert.equal(w.isShown(), true)
  clock.advance(1)
  assert.equal(w.isShown(), false)
  assert.deepEqual(log, [true, false, true, false])

  w.touch()
  w.stop()
  clock.advance(5000)
  assert.equal(w.isShown(), true)    // stop 只清计时，不改显隐
  assert.equal(clock.pending(), 0)
})

test('触摸坐标读取兼容多种事件字段', () => {
  assert.equal(readX({ touches: [{ clientX: 12, clientY: 34 }] }), 12)
  assert.equal(readY({ changedTouches: [{ pageX: 1, pageY: 56 }] }), 56)
  assert.equal(readX({ offsetX: 7 }), 7)
  assert.equal(readY({ y: 9 }), 9)
  assert.equal(readX(null), null)
  assert.equal(readDir({ direction: 'left' }), 'left')
  assert.equal(readDir({ detail: { direction: 'up' } }), 'up')
  assert.equal(readDir(null), '')
})
