// 集成场景：用框架模块拼一个最小剧情循环（闪白 / 抖动 / 选项回退 / 语音 / 自动等待）
import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig } from '../src/config.js'
import { createFxController } from '../src/fx.js'
import { createRollbackHistory } from '../src/rollback.js'
import { createVoiceController } from '../src/voice.js'
import { createClock } from './helpers.js'

const NEXT = { L1: 'L2', L2: 'C', A1: 'A2', B1: '' }

const STORY = {
  L1: { kind: 'say', speaker: '旁白', text: '开场', bg: 'night', vo: 't01' },
  L2: { kind: 'say', speaker: '林澈', text: '闪光来了', bg: 'night', fx: 'flash', vo: 't02' },
  C: { kind: 'choice', prompt: '选一杯', options: [{ x: '热可可', g: 'A1' }, { x: '冰美式', g: 'B1' }] },
  A1: { kind: 'say', speaker: '林澈', text: '热可可线', bg: 'cocoa', fx: 'shake', vo: 't03' },
  A2: { kind: 'say', speaker: '林澈', text: '热可可线二', bg: 'cocoa', vo: '' },
  B1: { kind: 'say', speaker: '林澈', text: '冰美式线', bg: 'coffee', fx: 'shake', vo: 't04' }
}

test('最小剧情循环：闪白 / 抖动 / 选项回退 / 语音互不干扰', () => {
  const clock = createClock()
  const cfg = defineConfig({
    fx: { flash: { enabled: true }, shake: { enabled: true } },
    rollback: { limit: 5, allowChoice: false },
    voice: { enabled: true, skipDuringFast: true, watchdogMs: 1000 }
  })

  const flashes = []
  const shifts = []
  const fx = createFxController({
    config: cfg,
    setTimer: clock.setTimeout, clearTimer: clock.clearTimeout,
    onFlash: (s, o) => flashes.push([s, o]),
    onShift: (x, y) => shifts.push([x, y])
  })

  let handlers = null
  const audioCalls = []
  const audio = {
    play: function (src, h) { audioCalls.push(['play', src]); handlers = h; return true },
    stop: function () { audioCalls.push(['stop']) },
    release: function () { handlers = null }
  }
  const voiceEvents = []
  const voice = createVoiceController({
    config: cfg, audio: audio, onState: (e) => voiceEvents.push(e),
    setTimer: clock.setTimeout, clearTimer: clock.clearTimeout
  })

  const history = createRollbackHistory({ config: cfg })
  let state = null
  const autoLog = []

  function snapshot(key) {
    return { key: key, state: Object.assign({}, state) }
  }

  function go(key, fast) {
    const node = STORY[key]
    if (!node) throw new Error('bad node ' + key)
    if (node.kind === 'choice') {
      voice.play('', { fast: fast })                       // 选项界面保持安静
      state = { key: key, kind: 'choice', prompt: node.prompt, options: node.options, bg: state ? state.bg : 'night', fx: '' }
      history.record({ key: key, kind: 'choice', snapshot: snapshot(key), label: key })
      return
    }
    state = {
      key: key, kind: 'say', speaker: node.speaker, text: node.text, bg: node.bg,
      choices: [], fx: node.fx || ''
    }
    history.record({ key: key, kind: 'say', snapshot: snapshot(key), label: key })
    if (node.fx) fx.play(node.fx, { fast: !!fast })
    voice.play(node.vo, { fast: !!fast })
    if (voice.isActive()) {
      voice.waitForEnd(function (reason) {
        autoLog.push(key + ':' + reason)
        // 自动播放：语音结束后再停留 500ms 才走下一句
        const nxt = NEXT[key]
        if (nxt) clock.setTimeout(function () { go(nxt, fast) }, 500)
      })
    }
  }

  function rewind() {
    const target = history.rewind({ allowChoice: false })
    if (!target) return null
    state = Object.assign({}, target.snapshot.state)
    voice.play('', { fast: false })                        // 回退后先安静，等应用决定重听
    return state
  }

  // L1 → 语音开始
  go('L1')
  assert.equal(voice.isActive(), true)
  assert.equal(voice.getState().src, '/common/voice/t01.mp3')
  // 语音念完 → 停留 500ms → L2（闪白 + 语音）
  handlers.onEnded()
  clock.advance(499)
  assert.equal(state.key, 'L1')
  clock.advance(1)
  assert.equal(state.key, 'L2')
  assert.deepEqual(flashes[0], [true, 0])
  assert.equal(voice.getState().id, 't02')

  // 闪白 315ms 结束
  clock.advance(315)
  assert.equal(fx.isPlaying('flash'), false)
  assert.deepEqual(flashes[flashes.length - 1], [false, 0])

  // L2 语音结束 → 停留 500ms → 选项（语音停掉）
  handlers.onEnded()
  clock.advance(499)
  assert.equal(state.key, 'L2')
  clock.advance(1)
  assert.equal(state.key, 'C')
  assert.equal(state.kind, 'choice')
  assert.equal(voice.isActive(), false)
  assert.deepEqual(history.labels(), ['L1', 'L2', 'C'])

  // 选 A1：抖动 + 语音
  go('A1')
  assert.equal(state.bg, 'cocoa')
  assert.equal(voice.getState().id, 't03')
  clock.advance(256)
  assert.deepEqual(shifts[0], [0, 4])
  assert.equal(fx.isPlaying('shake'), false)
  assert.deepEqual(shifts[shifts.length - 1], [0, 0])

  // 回退：A1 → C 被选项边界挡住（allowChoice=false）
  assert.equal(rewind(), null)
  assert.equal(state.key, 'A1')
  assert.equal(history.blockedReason({ allowChoice: false }), 'choice')

  // 打开 allowChoice 后可以回到选项界面并重选 B1
  const c = history.rewind({ allowChoice: true })
  assert.equal(c.key, 'C')
  assert.equal(c.snapshot.state.kind, 'choice')
  assert.equal(c.snapshot.state.options.length, 2)
  go('B1')
  assert.equal(state.bg, 'coffee')
  assert.equal(voice.getState().id, 't04')
  assert.deepEqual(history.labels(), ['L1', 'L2', 'C', 'B1'])

  // 快进：不演特效、不念语音
  const nFlash = flashes.length
  const nPlay = audioCalls.filter((c) => c[0] === 'play').length
  fx.play('flash', { fast: true })
  voice.play('t01', { fast: true })
  assert.equal(flashes.length, nFlash)
  assert.equal(audioCalls.filter((c) => c[0] === 'play').length, nPlay)

  // 看门狗：语音 onended 丢失也能继续
  go('A2')                                                 // A2 无语音
  assert.equal(voice.isActive(), false)
  go('L2', false)
  voice.play('t02', { fast: false })
  autoLog.length = 0
  voice.waitForEnd((r) => autoLog.push('wd:' + r), 1000)
  clock.advance(1000)
  assert.deepEqual(autoLog, ['wd:timeout'])

  // 收尾：destroy 归位
  fx.stop()
  voice.destroy()
  assert.equal(fx.isPlaying(), false)
  assert.equal(voice.isActive(), false)
  assert.equal(autoLog.length, 1)
})
