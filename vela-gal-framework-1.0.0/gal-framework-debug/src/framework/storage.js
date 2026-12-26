// vela-gal-framework · 存储层
// 只依赖注入的 storage 适配器：{ get(key, done), set(key, value, done) }
// Vela 下用 vela/storage.js 包装 @system.storage；Node 测试用内存适配器。

import { DEFAULT_CONFIG } from './config.js'
import { normalizeSettings } from './settings.js'

function storageConfig(config) {
  return (config || DEFAULT_CONFIG).storage
}

export function fullKey(name, config) {
  const sc = storageConfig(config)
  return (sc.prefix || '') + name
}

/**
 * @param {{get:Function,set:Function}} adapter 存储适配器
 * @param {object} [config] defineConfig() 的结果
 */
export function createStorage(adapter, config) {
  if (!adapter || typeof adapter.get !== 'function' || typeof adapter.set !== 'function') {
    throw new Error('[vela-gal-framework] createStorage 需要 { get, set } 适配器')
  }
  const cfg = config || DEFAULT_CONFIG
  const sc = cfg.storage
  const K = {
    settings: fullKey(sc.settings, cfg),
    saves: fullKey(sc.saves, cfg),
    autoSave: fullKey(sc.autoSave, cfg),
    seen: fullKey(sc.seen, cfg),
    cleared: fullKey(sc.cleared, cfg)
  }

  function readJSON(key, fallback, done) {
    const cb = typeof done === 'function' ? done : function () {}
    adapter.get(key, function (v) {
      if (!v) { cb(fallback); return }
      try { cb(JSON.parse(v)) } catch (e) { cb(fallback) }
    })
  }

  function writeJSON(key, value, done) {
    const cb = typeof done === 'function' ? done : function () {}
    let text
    try { text = JSON.stringify(value) } catch (e) { cb(false); return }
    adapter.set(key, text, function (ok) { cb(ok !== false) })
  }

  function loadSettings(done) {
    readJSON(K.settings, null, function (v) { done(normalizeSettings(v, cfg)) })
  }

  function saveSettings(s, done) {
    // fast（快进）不持久化：退出时开着快进，下次进来不该直接狂翻剧情
    const t = Object.assign({}, s)
    delete t.fast
    writeJSON(K.settings, t, done)
  }

  function loadSaves(done) {
    readJSON(K.saves, [], function (v) { done(Array.isArray(v) ? v : []) })
  }
  function saveSaves(list, done) { writeJSON(K.saves, list, done) }

  function loadAutoSave(done) { readJSON(K.autoSave, null, done) }
  function saveAutoSave(data, done) { writeJSON(K.autoSave, data, done) }

  function loadSeen(done) {
    readJSON(K.seen, [], function (v) { done(Array.isArray(v) ? v : []) })
  }
  function saveSeen(list, done) { writeJSON(K.seen, list, done) }

  function loadCleared(done) {
    readJSON(K.cleared, null, function (v) { done(!!(v && v.ok)) })
  }
  function markCleared(done) {
    writeJSON(K.cleared, { ok: 1, at: Date.now() }, done)
  }

  return {
    keys: K,
    readJSON: readJSON,
    writeJSON: writeJSON,
    loadSettings: loadSettings,
    saveSettings: saveSettings,
    loadSaves: loadSaves,
    saveSaves: saveSaves,
    loadAutoSave: loadAutoSave,
    saveAutoSave: saveAutoSave,
    loadSeen: loadSeen,
    saveSeen: saveSeen,
    loadCleared: loadCleared,
    markCleared: markCleared
  }
}

/** 内存适配器：单元测试 / 预览 / 不落盘的临时场景 */
export function createMemoryStorage(initial) {
  const map = Object.assign({}, initial || {})
  return {
    get: function (key, done) { done(Object.prototype.hasOwnProperty.call(map, key) ? map[key] : '') },
    set: function (key, value, done) { map[key] = value; if (done) done(true) },
    dump: function () { return Object.assign({}, map) }
  }
}
