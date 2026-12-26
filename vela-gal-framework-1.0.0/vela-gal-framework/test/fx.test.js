import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig } from '../src/config.js'
import { createFxController } from '../src/fx.js'
import { createClock } from './helpers.js'

function setup(overrides) {
  const clock = createClock()
  const flashes = []
  const shifts = []
  const fx = createFxController(Object.assign({
    config: defineConfig(),
    setTimer: clock.setTimeout,
    clearTimer: clock.clearTimeout,
    onFlash: (show, opacity) => flashes.push([show, opacity]),
    onShift: (x, y) => shifts.push([x, y])
  }, overrides || {}))
  return { clock, fx, flashes, shifts }
}

test('闪白：默认 0.9 峰值、7 帧 × 45ms ≈ 315ms，与原版序列一致', () => {
  const { clock, fx, flashes } = setup()
  fx.setEnabled('flash', true)
  const ok = fx.play('flash')
  assert.equal(ok, true)
  assert.equal(fx.isPlaying('flash'), true)
  clock.advance(314)
  assert.deepEqual(flashes, [
    [true, 0], [true, 0.45], [true, 0.9], [true, 0.45], [true, 0.12], [true, 0], [false, 0]
  ].slice(0, 6))
  assert.equal(fx.isPlaying('flash'), true)
  clock.advance(1)
  assert.deepEqual(flashes[flashes.length - 1], [false, 0])
  assert.equal(fx.isPlaying('flash'), false)
  assert.equal(clock.pending(), 0)
  assert.equal(fx.getState().flashShow, false)
  assert.equal(fx.getState().flashOpacity, 0)
})

test('闪白：关闭 / 快进时跳过；force 可强制播放', () => {
  const { fx, clock, flashes } = setup()
  assert.equal(fx.play('flash'), false)                 // 默认关
  fx.setEnabled('flash', true)
  assert.equal(fx.play('flash', { fast: true }), false) // 快进跳过
  assert.equal(flashes.length, 0)
  assert.equal(fx.play('flash', { fast: true, force: true }), true)
  fx.stop()
  fx.setSkipDuringFast(false)
  assert.equal(fx.play('flash', { fast: true }), true)
  clock.advance(400)
  assert.ok(flashes.length > 0)
})

test('闪白：自定义峰值 / 帧长 / 帧序列', () => {
  const { fx, clock, flashes } = setup()
  fx.setEnabled('flash', true)
  fx.playFlash({ peak: 0.6, frameMs: 30, frames: [0, 1, 0] })
  clock.advance(90)
  assert.deepEqual(flashes, [[true, 0], [true, 0.6], [true, 0], [false, 0]])
  assert.equal(fx.isPlaying('flash'), false)
})

test('抖动：默认纵向 8 帧 × 32ms = 256ms，位移 [0,4,3,0,-3,-4,-1,0]', () => {
  const { clock, fx, shifts } = setup()
  fx.setEnabled('shake', true)
  assert.equal(fx.play('shake'), true)
  clock.advance(255)
  assert.deepEqual(shifts, [[0, 4], [0, 3], [0, 0], [0, -3], [0, -4], [0, -1], [0, 0]])
  assert.equal(fx.isPlaying('shake'), true)
  clock.advance(1)
  assert.equal(fx.isPlaying('shake'), false)
  assert.equal(fx.getState().shiftY, 0)
  assert.equal(clock.pending(), 0)
})

test('抖动选项：横向 / 双向 / 幅度 / 帧长', () => {
  const { fx, clock, shifts } = setup()
  fx.setEnabled('shake', true)
  fx.setShakeOptions({ axis: 'x', amplitude: 6, frameMs: 20 })
  fx.play('shake')
  clock.advance(160)
  assert.deepEqual(shifts, [[6, 0], [5, 0], [0, 0], [-5, 0], [-6, 0], [-2, 0], [0, 0]])

  const s2 = []
  const fx2 = createFxController({
    config: defineConfig({ fx: { shake: { enabled: true, axis: 'xy', amplitude: 2, frameMs: 10 } } }),
    setTimer: clock.setTimeout, clearTimer: clock.clearTimeout,
    onShift: (x, y) => s2.push([x, y])
  })
  fx2.play('shake')
  clock.advance(80)
  assert.deepEqual(s2, [[2, 2], [0, 0], [-2, -2], [-1, -1], [0, 0]])
})

test('抖动：关闭时跳过，不产生任何位移', () => {
  const { clock, fx, shifts } = setup()
  assert.equal(fx.play('shake'), false)
  assert.equal(fx.play('shake', { force: true }), true)
  clock.advance(40)
  assert.deepEqual(shifts[0], [0, 4])
  const r = setup()
  assert.equal(r.fx.play('shake'), false)
  assert.equal(r.shifts.length, 0)
})

test('stop：演到一半停止，画面归位、白幕熄灭、定时器清空', () => {
  const { clock, fx, flashes, shifts } = setup()
  fx.setEnabled('flash', true)
  fx.setEnabled('shake', true)
  fx.playFlash()
  fx.playShake()
  clock.advance(90)
  assert.ok(fx.isPlaying())
  fx.stop()
  assert.equal(fx.isPlaying(), false)
  assert.deepEqual(flashes[flashes.length - 1], [false, 0])
  assert.deepEqual(shifts[shifts.length - 1], [0, 0])
  assert.equal(fx.getState().shiftX, 0)
  assert.equal(fx.getState().shiftY, 0)
  assert.equal(clock.pending(), 0)
  const nf = flashes.length
  const ns = shifts.length
  clock.advance(1000)
  assert.equal(flashes.length, nf)
  assert.equal(shifts.length, ns)
})

test('重播：旧定时器不会和新一轮打架', () => {
  const { clock, fx, shifts } = setup()
  fx.setEnabled('shake', true)
  fx.playShake()
  clock.advance(32)
  fx.playShake()             // 重播：先归零，再从头开始，旧令牌作废
  clock.advance(32)
  assert.deepEqual(shifts, [[0, 4], [0, 0], [0, 4]])
  clock.advance(256)
  assert.equal(fx.isPlaying('shake'), false)
  assert.equal(clock.pending(), 0)
})

test('未知 fx 名直接忽略', () => {
  const { fx } = setup()
  fx.setEnabled('flash', true)
  fx.setEnabled('shake', true)
  assert.equal(fx.play('dissolve'), false)
  assert.equal(fx.isPlaying(), false)
})
