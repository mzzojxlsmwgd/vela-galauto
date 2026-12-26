import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig } from '../src/config.js'
import { createVoiceController, resolveVoiceSrc } from '../src/voice.js'
import { createClock } from './helpers.js'

function makeAudio() {
  const calls = []
  let handlers = null
  return {
    calls: calls,
    play: function (src, h) { calls.push(['play', src]); handlers = h; return true },
    stop: function () { calls.push(['stop']) },
    release: function () { calls.push(['release']); handlers = null },
    fireEnded: function () { if (handlers && handlers.onEnded) handlers.onEnded() },
    fireError: function () { if (handlers && handlers.onError) handlers.onError('boom') },
    handlers: function () { return handlers }
  }
}

function setup(overrides) {
  const clock = createClock()
  const audio = makeAudio()
  const events = []
  const voice = createVoiceController(Object.assign({
    config: defineConfig(),
    audio: audio,
    onState: (e) => events.push(e),
    setTimer: clock.setTimeout,
    clearTimer: clock.clearTimeout
  }, overrides || {}))
  return { clock, audio, events, voice }
}

test('resolveVoiceSrc：目录 + id + 扩展名；绝对路径原样', () => {
  const cfg = defineConfig()
  assert.equal(resolveVoiceSrc('t01', cfg), '/common/voice/t01.mp3')
  assert.equal(resolveVoiceSrc('/other/a.mp3', cfg), '/other/a.mp3')
  assert.equal(resolveVoiceSrc('', cfg), '')
  const cfg2 = defineConfig({ voice: { dir: '/v', ext: 'wav' } })
  assert.equal(resolveVoiceSrc('a', cfg2), '/v/a.wav')
})

test('播放 / onended：状态与事件', () => {
  const { audio, events, voice } = setup()
  assert.equal(voice.play('t01'), true)
  assert.equal(voice.isActive(), true)
  assert.deepEqual(audio.calls[audio.calls.length - 1], ['play', '/common/voice/t01.mp3'])
  assert.equal(events[0].type, 'play')
  assert.equal(events[0].active, true)
  audio.fireEnded()
  assert.equal(voice.isActive(), false)
  assert.equal(events[1].type, 'end')
  assert.equal(events[1].id, 't01')
  assert.equal(voice.getState().stats.ends, 1)
})

test('无语音句：停掉上一句，不串音', () => {
  const { audio, events, voice } = setup()
  voice.play('t01')
  const ok = voice.play('')
  assert.equal(ok, false)
  assert.equal(voice.isActive(), false)
  assert.equal(audio.calls[audio.calls.length - 1][0], 'stop')
  const last = events[events.length - 1]
  assert.equal(last.type, 'stop')
  assert.equal(last.reason, 'no-voice')
})

test('语音关闭 / 快进静音：跳过并停掉当前句', () => {
  const { audio, voice } = setup()
  voice.play('t01')
  voice.setEnabled(false)
  assert.equal(voice.play('t02'), false)
  assert.equal(voice.isActive(), false)
  assert.equal(voice.getState().stats.skips, 1)
  voice.setEnabled(true)
  voice.play('t01')
  assert.equal(voice.play('t02', { fast: true }), false)
  assert.equal(voice.isActive(), false)
  assert.equal(voice.getState().stats.skips, 2)
  voice.setSkipDuringFast(false)
  assert.equal(voice.play('t02', { fast: true }), true)
  assert.equal(voice.isActive(), true)
  assert.equal(audio.calls[audio.calls.length - 1][1], '/common/voice/t02.mp3')
})

test('换句：旧语音迟到的 onended 不会误伤新语音', () => {
  const { audio, events, voice } = setup()
  voice.play('t01')
  const oldHandlers = audio.handlers()
  voice.play('t02')
  assert.equal(voice.isActive(), true)
  oldHandlers.onEnded()                 // 旧句迟到的回调
  assert.equal(voice.isActive(), true)
  assert.equal(voice.getState().id, 't02')
  assert.equal(events.filter((e) => e.type === 'end').length, 0)
  audio.fireEnded()
  assert.equal(voice.isActive(), false)
  assert.equal(events[events.length - 1].id, 't02')
})

test('onerror 也会结束并通知等待者', () => {
  const { audio, events, voice } = setup()
  const seen = []
  voice.play('t01')
  voice.waitForEnd((r) => seen.push(r))
  audio.fireError()
  assert.deepEqual(seen, ['error'])
  assert.equal(voice.isActive(), false)
  assert.equal(events[events.length - 1].type, 'error')
})

test('waitForEnd：空闲时同步回调 idle；播放中等 onended', () => {
  const { audio, voice } = setup()
  const seen = []
  assert.equal(voice.waitForEnd((r) => seen.push(r)), false)
  assert.deepEqual(seen, ['idle'])

  voice.play('t01')
  assert.equal(voice.waitForEnd((r) => seen.push(r)), true)
  audio.fireEnded()
  assert.deepEqual(seen, ['idle', 'ended'])
})

test('看门狗：onended 不来时超时强制结束并继续', () => {
  const { clock, audio, events, voice } = setup()
  const seen = []
  voice.play('t01')
  voice.waitForEnd((r) => seen.push(r), 500)
  clock.advance(499)
  assert.deepEqual(seen, [])
  assert.equal(voice.isActive(), true)
  clock.advance(1)
  assert.deepEqual(seen, ['timeout'])
  assert.equal(voice.isActive(), false)
  assert.equal(events[events.length - 1].type, 'timeout')
  assert.equal(audio.calls[audio.calls.length - 1][0], 'stop')
  // 迟到的 onended 不再触发任何事
  audio.fireEnded()
  assert.deepEqual(seen, ['timeout'])
  assert.equal(events.filter((e) => e.type === 'end').length, 0)
})

test('stop / 换句会静默取消等待；destroy 摘回调', () => {
  const { clock, audio, voice } = setup()
  const seen = []
  voice.play('t01')
  voice.waitForEnd((r) => seen.push(r), 500)
  voice.stop()
  clock.advance(1000)
  assert.deepEqual(seen, [])
  assert.equal(voice.isActive(), false)

  voice.play('t01')
  voice.waitForEnd((r) => seen.push(r), 500)
  voice.play('t02')                     // 换句：旧等待作废
  clock.advance(1000)
  assert.deepEqual(seen, [])
  assert.equal(voice.isActive(), true)

  voice.destroy()
  assert.equal(voice.isActive(), false)
  assert.ok(audio.calls.some((c) => c[0] === 'release'))
})

test('音频适配器抛错：不崩，返回 false', () => {
  const clock = createClock()
  const events = []
  const bad = { play: function () { throw new Error('no audio') }, stop: function () {} }
  const voice = createVoiceController({
    config: defineConfig(), audio: bad, onState: (e) => events.push(e),
    setTimer: clock.setTimeout, clearTimer: clock.clearTimeout
  })
  assert.equal(voice.play('t01'), false)
  assert.equal(voice.isActive(), false)
  assert.equal(events[events.length - 1].type, 'error')
  assert.throws(() => createVoiceController({}), /音频适配器/)
})
