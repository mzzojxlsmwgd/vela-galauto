import test from 'node:test'
import assert from 'node:assert/strict'
import { defineConfig, defaultSettings } from '../src/config.js'
import { normalizeSettings, fastLevel, nextFastPatch } from '../src/settings.js'
import { wrapText, paginateText, autoDelay } from '../src/text.js'
import { createStorage, createMemoryStorage, fullKey } from '../src/storage.js'

test('normalizeSettings：默认值与旧存档兼容', () => {
  const cfg = defineConfig()
  const base = defaultSettings(cfg)
  const s0 = normalizeSettings(null, cfg)
  assert.deepEqual(s0, base)

  const old = normalizeSettings({ size: 999, speed: -5, autoMs: 500, fast: true, fastMs: 999, keepOn: undefined, longpress: true, auto: true, autoSpeed: 3 }, cfg)
  assert.equal(old.size, 30)
  assert.equal(old.speed, 0)
  assert.equal(old.autoMs, 200)
  assert.equal(old.fast, false)                 // 快进不持久化
  assert.equal(old.fastMs, 220)                 // 非法档位回默认
  assert.equal(old.keepOn, true)                // 缺键保持默认 true
  assert.equal(old.longpress, 'hide')           // 旧布尔 true → hide
  assert.equal(old.auto, undefined)
  assert.equal(old.autoSpeed, undefined)
  assert.equal(old.fx, false)
  assert.equal(old.shake, false)

  const s2 = normalizeSettings({ longpress: false, fx: true, shake: true, keepOn: false, fastMs: 60 }, cfg)
  assert.equal(s2.longpress, 'off')
  assert.equal(s2.fx, true)
  assert.equal(s2.shake, true)
  assert.equal(s2.keepOn, false)
  assert.equal(s2.fastMs, 60)

  const cfgOn = defineConfig({ fx: { flash: { enabled: true }, shake: { enabled: true } }, reader: { fastGaps: [200, 40] } })
  const s3 = normalizeSettings({}, cfgOn)
  assert.equal(s3.fx, true)
  assert.equal(s3.shake, true)
  assert.equal(s3.fastMs, 200)
})

test('快进档位循环：关 → 快 → 极快 → 关', () => {
  const cfg = defineConfig()
  let s = normalizeSettings(null, cfg)
  assert.equal(fastLevel(s, cfg), 0)
  let patch = nextFastPatch(s, cfg)
  assert.deepEqual(patch, { fast: true, fastMs: 220 })
  s = Object.assign({}, s, patch)
  assert.equal(fastLevel(s, cfg), 1)
  patch = nextFastPatch(s, cfg)
  assert.deepEqual(patch, { fast: true, fastMs: 60 })
  s = Object.assign({}, s, patch)
  assert.equal(fastLevel(s, cfg), 2)
  patch = nextFastPatch(s, cfg)
  assert.deepEqual(patch, { fast: false })
})

test('wrapText / paginateText：优先在标点后断行', () => {
  const lines = wrapText('一二三四五，六七八九十', 7)
  assert.deepEqual(lines, ['一二三四五，', '六七八九十'])
  assert.deepEqual(wrapText('', 10), [''])
  assert.deepEqual(wrapText('第一行\n第二行', 10), ['第一行', '第二行'])
  const pages = paginateText('abcdefghij', 5, 1)
  assert.deepEqual(pages, [['abcde'], ['fghij']])
  assert.deepEqual(paginateText('', 5, 2), [['']])
})

test('autoDelay：基础 + 每字，夹在上下限', () => {
  const cfg = defineConfig()
  assert.equal(autoDelay('十个字十个字十个字', 0, cfg), 1200)    // 9 字：700 → 夹到 1200
  assert.equal(autoDelay('十个字十个字十个字', 100, cfg), 1600)  // 700 + 9×100
  assert.equal(autoDelay('十个字十个字十个字', 200, cfg), 2500)  // 700 + 9×200
  assert.equal(autoDelay('很长'.repeat(200), 200, cfg), 12000)
})

test('storage：设置读写 / fast 不落盘 / 其他键', () => {
  const cfg = defineConfig({ storage: { prefix: 'app_' } })
  const mem = createMemoryStorage()
  const st = createStorage(mem, cfg)
  assert.equal(fullKey('settings', cfg), 'app_settings')
  assert.equal(st.keys.settings, 'app_settings')

  let got = null
  st.saveSettings({ size: 24, fast: true, fx: true }, function (ok) { got = ok })
  assert.equal(got, true)
  const raw = JSON.parse(mem.dump()['app_settings'])
  assert.equal(raw.size, 24)
  assert.equal(raw.fx, true)
  assert.equal(raw.fast, undefined)

  let loaded = null
  st.loadSettings(function (s) { loaded = s })
  assert.equal(loaded.size, 24)
  assert.equal(loaded.fx, true)
  assert.equal(loaded.fast, false)
  assert.equal(loaded.keepOn, true)

  st.saveSeen([1, 2, 3])
  let seen = null
  st.loadSeen(function (v) { seen = v })
  assert.deepEqual(seen, [1, 2, 3])

  st.saveAutoSave({ pc: 10, magic: 'x' })
  let auto = null
  st.loadAutoSave(function (v) { auto = v })
  assert.equal(auto.pc, 10)

  st.markCleared()
  let cleared = false
  st.loadCleared(function (v) { cleared = v })
  assert.equal(cleared, true)

  st.saveSaves([{ pc: 1 }])
  let saves = null
  st.loadSaves(function (v) { saves = v })
  assert.equal(saves.length, 1)

  // 损坏的 JSON 回退默认值
  mem.set('app_settings', '{bad')
  let fallback = null
  st.loadSettings(function (s) { fallback = s })
  assert.equal(fallback.size, 20)
})

test('storage：适配器缺失直接报错', () => {
  assert.throws(() => createStorage(null), /适配器/)
})
