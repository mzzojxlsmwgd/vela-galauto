import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig, DEFAULT_CONFIG, defaultSettings, FRAMEWORK_VERSION, cloneConfig } from '../src/config.js'

test('默认配置：432×514，闪白/抖动默认关，语音默认开', () => {
  const c = defineConfig()
  assert.equal(FRAMEWORK_VERSION, '1.0.0')
  assert.equal(c.screen.width, 432)
  assert.equal(c.screen.height, 514)
  assert.equal(c.fx.flash.enabled, false)
  assert.equal(c.fx.shake.enabled, false)
  assert.equal(c.fx.shake.axis, 'y')
  assert.equal(c.fx.shake.amplitude, 4)
  assert.equal(c.voice.enabled, true)
  assert.equal(c.voice.skipDuringFast, true)
  assert.equal(c.rollback.allowChoice, true)
  assert.equal(c.rollback.limit, 60)
  assert.equal(c.cg.zoomEnter, 2.5)
  assert.equal(c.cg.idleMs, 2000)
})

test('defineConfig 深合并且不污染默认配置', () => {
  const a = defineConfig({ fx: { flash: { enabled: true, peak: 0.6 } }, screen: { width: 336 } })
  assert.equal(a.fx.flash.enabled, true)
  assert.equal(a.fx.flash.peak, 0.6)
  assert.equal(a.fx.flash.frameMs, 45)          // 未覆盖的字段保留
  assert.equal(a.fx.shake.enabled, false)
  assert.equal(a.screen.width, 336)
  assert.equal(a.screen.height, 514)
  assert.equal(DEFAULT_CONFIG.fx.flash.enabled, false)
  assert.equal(DEFAULT_CONFIG.screen.width, 432)
  const b = defineConfig()
  assert.equal(b.fx.flash.enabled, false)
  assert.equal(b.fx.flash.peak, 0.9)
})

test('defineConfig 归一化非法值', () => {
  const c = defineConfig({
    fx: { flash: { peak: 5, frameMs: 0, frames: [] }, shake: { axis: 'z', amplitude: -3, frames: 'x' } },
    rollback: { limit: 0, repeatMs: 1, allowChoice: 'yes' },
    voice: { dir: '/v', ext: 'mp3', watchdogMs: 1 },
    cg: { zoomMin: 0.2, zoomMax: 0.3, zoomEnter: 9, zoomStep: 0, sliderRange: 100, sliderTravel: 200 },
    reader: { size: { min: 20, max: 10, value: 99 }, longpress: 'weird', fastGaps: [60] }
  })
  assert.equal(c.fx.flash.peak, 1)
  assert.equal(c.fx.flash.frameMs, 1)
  assert.equal(c.fx.flash.frames.length, 7)
  assert.equal(c.fx.shake.axis, 'y')
  assert.equal(c.fx.shake.amplitude, 0)
  assert.equal(c.fx.shake.frames.length, 8)
  assert.equal(c.rollback.limit, 2)
  assert.equal(c.rollback.repeatMs, 20)
  assert.equal(c.rollback.allowChoice, true)
  assert.equal(c.voice.dir, '/v/')
  assert.equal(c.voice.ext, '.mp3')
  assert.equal(c.voice.watchdogMs, 100)
  assert.equal(c.cg.zoomMin, 1)
  assert.ok(c.cg.zoomMax > c.cg.zoomMin)
  assert.ok(c.cg.zoomEnter >= c.cg.zoomMin && c.cg.zoomEnter <= c.cg.zoomMax)
  assert.ok(c.cg.zoomStep > 0)
  assert.ok(c.cg.sliderTravel <= c.cg.sliderRange)
  assert.equal(c.reader.size.max, c.reader.size.min)
  assert.equal(c.reader.size.value, 20)
  assert.equal(c.reader.longpress, 'off')
  assert.equal(c.reader.fastGaps.length, 2)
})

test('defaultSettings 由配置推导', () => {
  const c = defineConfig({ reader: { size: { value: 22 }, fastGaps: [180, 50], longpress: 'fast' }, fx: { flash: { enabled: true }, shake: { enabled: true } } })
  const s = defaultSettings(c)
  assert.equal(s.size, 22)
  assert.equal(s.fast, false)
  assert.equal(s.fastMs, 180)
  assert.equal(s.longpress, 'fast')
  assert.equal(s.fx, true)
  assert.equal(s.shake, true)
  assert.equal(s.keepOn, true)
})

test('cloneConfig 返回独立副本', () => {
  const c = defineConfig()
  const d = cloneConfig(c)
  d.fx.flash.frames.push(1)
  assert.equal(c.fx.flash.frames.length, 7)
})
